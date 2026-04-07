"""
Inference Script for SQL Query Environment
===========================================
MANDATORY ENVIRONMENT VARIABLES:
    API_BASE_URL   The API endpoint for the LLM.
    MODEL_NAME     The model identifier to use for inference.
    HF_TOKEN       Your Hugging Face / API key.

This script runs an LLM agent against the SQL Query Environment across
3 tasks (easy, medium, hard). The agent receives a natural-language question
and database schema, then iteratively writes SQL queries using LLM feedback.

Usage:
    export API_BASE_URL="https://router.huggingface.co/v1"
    export MODEL_NAME="Qwen/Qwen2.5-72B-Instruct"
    export HF_TOKEN="hf_..."
    python inference.py
"""

import os
import sys
import json
import time
import textwrap
from typing import List, Dict, Optional

from openai import OpenAI

# ─── Import environment directly (no server needed) ─────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from models import SQLAction, SQLObservation
from server.sql_query_environment import SQLQueryEnvironment

# ─── Configuration ───────────────────────────────────────────────────────────

API_BASE_URL = os.getenv("API_BASE_URL", "https://router.huggingface.co/v1")
API_KEY = os.getenv("HF_TOKEN") or os.getenv("API_KEY") or ""
MODEL_NAME = os.getenv("MODEL_NAME", "Qwen/Qwen2.5-72B-Instruct")

MAX_STEPS = 8
TEMPERATURE = 0.1
MAX_TOKENS = 1024

TASKS = ["easy_1", "easy_2", "medium_1", "medium_2", "medium_3", "hard_1", "hard_2", "expert_1", "expert_2"]

SYSTEM_PROMPT = textwrap.dedent("""\
You are an expert SQL analyst working with SQLite. You will be given a natural
language question about an e-commerce database and its schema. Write a SQL query
to answer the question precisely.

RULES:
- Write ONLY a single SELECT statement (CTEs with WITH...AS are allowed).
- No DML, DDL, or multiple statements.
- Match the requested column names exactly (use AS aliases).
- Match the requested ordering exactly.
- Pay close attention to filters (e.g. completed orders only, active products).
- Use ROUND() when the question asks for rounded values.
- For percentage calculations, multiply by 100.0 (not 100) to avoid integer division.
- Use strftime('%Y-%m', date_col) for month grouping in SQLite.
- Use LAG() window function for previous-row comparisons.
- Use CTEs (WITH...AS) for complex multi-step queries.
- Return ONLY the SQL query. No explanation, no markdown, no backticks.

If you receive feedback that your query has errors or wrong results, analyze
the feedback carefully and fix your query.
""")


def build_user_prompt(
    task_description: str,
    schema: str,
    query_result: str = "",
    query_error: bool = False,
    hint: str = "",
    previous_queries: List[str] = None,
    step: int = 0,
) -> str:
    """Build the user prompt for the LLM."""
    prompt = f"QUESTION: {task_description}\n\n"
    prompt += f"DATABASE SCHEMA:\n{schema}\n\n"

    if step > 0 and previous_queries:
        prompt += "PREVIOUS ATTEMPTS:\n"
        for i, q in enumerate(previous_queries, 1):
            prompt += f"  Attempt {i}: {q.strip()}\n"
        prompt += "\n"

        if query_error:
            prompt += f"LAST RESULT: ERROR\n{query_result}\n\n"
        elif query_result:
            prompt += f"LAST RESULT (execution output):\n{query_result}\n\n"

        if hint and hint != "Looking good!":
            prompt += f"GRADER FEEDBACK: {hint}\n\n"

        prompt += (
            "Analyze the feedback and write an IMPROVED SQL query. "
            "Return ONLY the SQL query, nothing else."
        )
    else:
        prompt += "Write a SQL query to answer this question. Return ONLY the SQL query, nothing else."

    return prompt


def extract_sql(response_text: str) -> str:
    """Extract a SQL query from the LLM response."""
    text = response_text.strip()

    # Remove markdown code fences
    if "```" in text:
        parts = text.split("```")
        for part in parts:
            part = part.strip()
            if part.lower().startswith("sql"):
                part = part[3:].strip()
            if part.upper().lstrip().startswith("SELECT"):
                return part.strip()

    # Remove leading/trailing backticks
    text = text.strip("`").strip()
    if text.lower().startswith("sql"):
        text = text[3:].strip()

    # If it starts with SELECT or WITH (CTE), return as-is
    if text.upper().lstrip().startswith("SELECT") or text.upper().lstrip().startswith("WITH"):
        return text

    # Try to find SELECT or WITH in the text
    upper = text.upper()
    for keyword in ["WITH", "SELECT"]:
        idx = upper.find(keyword)
        if idx >= 0:
            return text[idx:]

    # Fallback: return the whole thing
    return text


def run_task(client: OpenAI, env: SQLQueryEnvironment, task_id: str) -> Dict:
    """
    Run the agent on a single task.

    Returns:
        Dict with task_id, final_score, steps_used, queries
    """
    print(f"\n{'='*60}")
    print(f"  TASK: {task_id.upper()}")
    print(f"{'='*60}")

    # Reset environment
    obs = env.reset(task_id=task_id)
    print(f"Question: {obs.task_description}")
    print(f"Steps available: {obs.steps_remaining}")
    print(f"[START] task={task_id}", flush=True)

    queries_tried = []
    final_score = 0.0

    for step in range(1, MAX_STEPS + 1):
        if obs.done:
            break

        # Build prompt
        user_prompt = build_user_prompt(
            task_description=obs.task_description,
            schema=obs.schema_description,
            query_result=obs.query_result,
            query_error=obs.query_error,
            hint=obs.hint,
            previous_queries=obs.previous_queries,
            step=step - 1,
        )

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ]

        # Call LLM
        try:
            completion = client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages,
                temperature=TEMPERATURE,
                max_tokens=MAX_TOKENS,
                stream=False,
            )
            response_text = completion.choices[0].message.content or ""
        except Exception as exc:
            print(f"  Step {step}: LLM error: {exc}")
            response_text = "SELECT 1"

        # Extract SQL
        sql_query = extract_sql(response_text)
        queries_tried.append(sql_query)

        print(f"\n  Step {step}: {sql_query[:100]}{'...' if len(sql_query) > 100 else ''}")

        # Execute in environment
        obs = env.step(SQLAction(query=sql_query))

        final_score = obs.current_score
        print(f"    Score: {obs.current_score:.4f} | Reward: {obs.reward} | Done: {obs.done}")
        print(f"[STEP] step={step} reward={obs.reward} score={obs.current_score:.4f} done={obs.done}", flush=True)
        if obs.hint and obs.hint != "Looking good!":
            print(f"    Hint: {obs.hint[:120]}")

        if obs.done:
            if obs.current_score >= 0.95:
                print(f"  ✅ SOLVED in {step} steps!")
            else:
                print(f"  ❌ Episode ended. Best score: {obs.current_score:.4f}")
            break

    if not obs.done:
        print(f"  ⏰ Max steps reached. Best score: {final_score:.4f}")

    print(f"[END] task={task_id} score={final_score:.4f} steps={len(queries_tried)}", flush=True)

    return {
        "task_id": task_id,
        "final_score": final_score,
        "steps_used": len(queries_tried),
        "queries": queries_tried,
    }


def main():
    """Run the agent against all 3 tasks and report scores."""
    print("=" * 60)
    print("  SQL Query Agent — OpenEnv Inference")
    print("=" * 60)
    print(f"  Model:    {MODEL_NAME}")
    print(f"  API Base: {API_BASE_URL}")
    print(f"  Tasks:    {', '.join(TASKS)}")
    print()

    # Initialize OpenAI client
    client = OpenAI(base_url=API_BASE_URL, api_key=API_KEY)

    # Initialize environment
    env = SQLQueryEnvironment()

    results = []
    start_time = time.time()

    for task_id in TASKS:
        task_result = run_task(client, env, task_id)
        results.append(task_result)

    elapsed = time.time() - start_time

    # Print summary
    print("\n" + "=" * 60)
    print("  RESULTS SUMMARY")
    print("=" * 60)
    print(f"{'Task':<12} {'Score':<10} {'Steps':<10}")
    print("-" * 32)

    total_score = 0.0
    for r in results:
        score = r["final_score"]
        total_score += score
        status = "✅" if score >= 0.95 else "❌"
        print(f"{r['task_id']:<12} {score:<10.4f} {r['steps_used']:<10} {status}")

    avg_score = total_score / len(results)
    print("-" * 32)
    print(f"{'Average':<12} {avg_score:<10.4f}")
    print(f"\nTotal time: {elapsed:.1f}s")
    print()

    # Output structured results
    output = {
        "model": MODEL_NAME,
        "tasks": results,
        "average_score": round(avg_score, 4),
        "elapsed_seconds": round(elapsed, 1),
    }
    print("JSON Results:")
    print(json.dumps(output, indent=2))

    return output


if __name__ == "__main__":
    main()
