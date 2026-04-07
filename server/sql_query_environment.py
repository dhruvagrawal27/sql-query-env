"""
SQL Query Environment Implementation.

An environment where an AI agent writes SQL queries against an e-commerce
database to answer analytical questions. Provides rich feedback including
execution results, error messages, partial scoring, and hints.
"""

import sqlite3
from uuid import uuid4
from typing import Optional, Any

from openenv.core.env_server.interfaces import Environment
from openenv.core.env_server.types import State

try:
    from ..models import SQLAction, SQLObservation
    from ..tasks import create_database, get_task, SCHEMA_DESCRIPTION, TASKS, Task
except (ImportError, ModuleNotFoundError):
    from models import SQLAction, SQLObservation
    from tasks import create_database, get_task, SCHEMA_DESCRIPTION, TASKS, Task

MAX_STEPS = 10
MAX_RESULT_ROWS = 20


class SQLQueryEnvironment(Environment):
    """
    SQL Query writing environment for e-commerce analytics.

    The agent receives a natural language question and database schema,
    then iteratively writes SQL queries. Each step provides execution
    feedback, partial scoring, and hints to help the agent converge
    on the correct answer.

    Reward Design:
        - Syntax errors: -0.05 (small penalty, agent gets error message)
        - Valid but wrong query: 0.0 to 0.4 (partial credit based on similarity)
        - Perfect answer: 1.0
        - Repeating a previous query: -0.1 penalty
        - Each step without improvement: slight decay

    Episode ends when:
        - Agent achieves a score >= 0.95 (success)
        - Agent runs out of steps (failure with partial score)
    """

    SUPPORTS_CONCURRENT_SESSIONS: bool = True

    def __init__(self):
        """Initialize the SQL Query environment."""
        super().__init__()
        self._conn: Optional[sqlite3.Connection] = None
        self._state = State(episode_id=str(uuid4()), step_count=0)
        self._task: Optional[Task] = None
        self._task_id: str = "easy_1"
        self._previous_queries: list = []
        self._best_score: float = 0.001
        self._done: bool = False
        # Pre-initialize DB and default task so the env is usable immediately
        self._ensure_db()
        self._task = get_task(self._task_id)
        self._task.compute_expected(self._conn)

    def _ensure_db(self):
        """Create a fresh database connection."""
        if self._conn is not None:
            self._conn.close()
        self._conn = create_database()

    def reset(
        self,
        seed: Optional[int] = None,
        episode_id: Optional[str] = None,
        **kwargs: Any,
    ) -> SQLObservation:
        """
        Reset the environment for a new episode.

        Args:
            seed: Optional random seed (unused, tasks are deterministic)
            episode_id: Optional episode ID
            **kwargs: Must include 'task_id' ('easy', 'medium', or 'hard')

        Returns:
            Initial observation with task description and schema
        """
        self._task_id = kwargs.get("task_id", "easy_1")
        self._task = get_task(self._task_id)
        self._previous_queries = []
        self._best_score = 0.001
        self._done = False

        self._state = State(
            episode_id=episode_id or str(uuid4()),
            step_count=0,
        )

        # Fresh database for each episode
        self._ensure_db()

        # Pre-compute expected results
        self._task.compute_expected(self._conn)

        return SQLObservation(
            done=False,
            reward=0.0,
            task_id=self._task_id,
            task_description=self._task.description,
            schema_description=SCHEMA_DESCRIPTION,
            query_result="",
            query_error=False,
            row_count=0,
            column_names=[],
            steps_remaining=MAX_STEPS,
            current_score=0.001,
            hint=f"Write a SQL query to answer: {self._task.description}",
            previous_queries=[],
        )

    def step(
        self,
        action: SQLAction,
        timeout_s: Optional[float] = None,
        **kwargs: Any,
    ) -> SQLObservation:
        """
        Execute a SQL query and return feedback.

        Args:
            action: SQLAction containing the SQL query
            timeout_s: Optional timeout (unused)

        Returns:
            Observation with execution results, score, and hints
        """
        if self._done:
            return SQLObservation(
                done=True,
                reward=0.0,
                task_id=self._task_id,
                task_description=self._task.description if self._task else "",
                schema_description=SCHEMA_DESCRIPTION,
                query_result="Episode already finished. Call reset() to start a new one.",
                query_error=True,
                row_count=0,
                column_names=[],
                steps_remaining=0,
                current_score=self._best_score,
                hint="Episode over.",
                previous_queries=self._previous_queries[-5:],
            )

        self._state.step_count += 1
        query = action.query.strip()

        # Security: only allow SELECT or WITH (CTE) statements
        query_upper = query.upper().lstrip()
        if not (query_upper.startswith("SELECT") or query_upper.startswith("WITH")):
            return self._make_observation(
                query_result="Error: Only SELECT statements are allowed (WITH/CTE is allowed).",
                query_error=True,
                row_count=0,
                column_names=[],
                score=0.0,
                hint="Your query must start with SELECT or WITH (for CTEs).",
                reward=-0.05,
            )

        # Check for repeated query
        is_repeat = query.lower() in [q.lower() for q in self._previous_queries]
        self._previous_queries.append(query)

        # Execute the query
        try:
            cursor = self._conn.execute(query)
            columns = [desc[0] for desc in cursor.description]
            rows = cursor.fetchall()
        except Exception as e:
            return self._make_observation(
                query_result=f"SQL Error: {str(e)}",
                query_error=True,
                row_count=0,
                column_names=[],
                score=0.0,
                hint=f"Fix the SQL syntax error: {str(e)}",
                reward=-0.05,
            )

        # Grade the result
        score, hint = self._task.grade(self._conn, query)

        # Apply repeat penalty
        reward_penalty = -0.1 if is_repeat else 0.0

        # Calculate reward: improvement-based
        improvement = max(0, score - self._best_score)
        if score >= 0.95:
            reward = 1.0  # Full reward for correct answer
        elif improvement > 0:
            reward = improvement + 0.05  # Small bonus for progress
        elif is_repeat:
            reward = -0.1
        else:
            reward = 0.0  # No improvement but not penalized heavily

        reward += reward_penalty
        reward = round(max(-0.2, min(1.0, reward)), 4)

        self._best_score = max(self._best_score, score)

        # Format result for display
        result_str = self._format_result(columns, rows)

        # Check termination
        steps_remaining = MAX_STEPS - self._state.step_count
        done = score >= 0.95 or steps_remaining <= 0
        self._done = done

        if is_repeat:
            hint = "You submitted the same query as before. Try a different approach. " + hint

        return self._make_observation(
            query_result=result_str,
            query_error=False,
            row_count=len(rows),
            column_names=columns,
            score=score,
            hint=hint,
            reward=reward,
            done=done,
        )

    def _make_observation(
        self,
        query_result: str,
        query_error: bool,
        row_count: int,
        column_names: list,
        score: float,
        hint: str,
        reward: float,
        done: bool = False,
    ) -> SQLObservation:
        """Helper to create a consistent observation."""
        steps_remaining = MAX_STEPS - self._state.step_count
        if steps_remaining <= 0 and not done:
            done = True
            self._done = True

        return SQLObservation(
            done=done,
            reward=reward,
            task_id=self._task_id,
            task_description=self._task.description if self._task else "",
            schema_description=SCHEMA_DESCRIPTION,
            query_result=query_result,
            query_error=query_error,
            row_count=row_count,
            column_names=column_names,
            steps_remaining=max(0, steps_remaining),
            current_score=round(self._best_score, 4),
            hint=hint,
            previous_queries=self._previous_queries[-5:],
        )

    def _format_result(self, columns: list, rows: list) -> str:
        """Format query results as a readable table string."""
        if not rows:
            return "(No rows returned)"

        display_rows = rows[:MAX_RESULT_ROWS]
        truncated = len(rows) > MAX_RESULT_ROWS

        # Calculate column widths
        col_widths = [len(str(c)) for c in columns]
        for row in display_rows:
            for i, val in enumerate(row):
                col_widths[i] = max(col_widths[i], len(str(val)))

        # Format header
        header = " | ".join(
            str(c).ljust(w) for c, w in zip(columns, col_widths)
        )
        separator = "-+-".join("-" * w for w in col_widths)

        # Format rows
        row_strs = []
        for row in display_rows:
            row_str = " | ".join(
                str(v).ljust(w) for v, w in zip(row, col_widths)
            )
            row_strs.append(row_str)

        result = f"{header}\n{separator}\n" + "\n".join(row_strs)
        if truncated:
            result += f"\n... ({len(rows) - MAX_RESULT_ROWS} more rows)"
        result += f"\n\n({len(rows)} rows total)"

        return result

    @property
    def state(self) -> State:
        """Get the current environment state."""
        return self._state

    def close(self):
        """Clean up database connection."""
        if self._conn:
            try:
                self._conn.close()
            except Exception:
                pass
            self._conn = None
