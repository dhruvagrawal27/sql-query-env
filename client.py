"""SQL Query Environment Client."""

from typing import Dict

from openenv.core import EnvClient
from openenv.core.client_types import StepResult
from openenv.core.env_server.types import State

from .models import SQLAction, SQLObservation


class SQLQueryEnv(
    EnvClient[SQLAction, SQLObservation, State]
):
    """
    Client for the SQL Query Environment.

    Connects via WebSocket to the environment server for efficient
    multi-step SQL query refinement sessions.

    Example:
        >>> async with SQLQueryEnv(base_url="http://localhost:8000") as client:
        ...     result = await client.reset(task_id="easy")
        ...     print(result.observation.task_description)
        ...
        ...     result = await client.step(SQLAction(query="SELECT * FROM customers"))
        ...     print(result.observation.query_result)
    """

    def _step_payload(self, action: SQLAction) -> Dict:
        """Convert SQLAction to JSON payload."""
        return {
            "query": action.query,
        }

    def _parse_result(self, payload: Dict) -> StepResult[SQLObservation]:
        """Parse server response into StepResult[SQLObservation]."""
        obs_data = payload.get("observation", {})
        observation = SQLObservation(
            task_id=obs_data.get("task_id", ""),
            task_description=obs_data.get("task_description", ""),
            schema_description=obs_data.get("schema_description", ""),
            query_result=obs_data.get("query_result", ""),
            query_error=obs_data.get("query_error", False),
            row_count=obs_data.get("row_count", 0),
            column_names=obs_data.get("column_names", []),
            steps_remaining=obs_data.get("steps_remaining", 0),
            current_score=obs_data.get("current_score", 0.0),
            hint=obs_data.get("hint", ""),
            previous_queries=obs_data.get("previous_queries", []),
            done=payload.get("done", False),
            reward=payload.get("reward"),
            metadata=obs_data.get("metadata", {}),
        )

        return StepResult(
            observation=observation,
            reward=payload.get("reward"),
            done=payload.get("done", False),
        )

    def _parse_state(self, payload: Dict) -> State:
        """Parse server response into State."""
        return State(
            episode_id=payload.get("episode_id"),
            step_count=payload.get("step_count", 0),
        )
