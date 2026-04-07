"""
Data models for the SQL Query Environment.

An environment where an AI agent writes SQL queries against an e-commerce
database to answer analytical questions. The agent receives a natural language
question and database schema, then iteratively writes and refines SQL queries
based on execution feedback.
"""

from typing import List, Optional, Dict, Any
from openenv.core.env_server.types import Action, Observation
from pydantic import Field


class SQLAction(Action):
    """Action for the SQL Query environment — a SQL query string."""

    query: str = Field(..., description="SQL query to execute against the database")


class SQLObservation(Observation):
    """Observation from the SQL Query environment after executing a query."""

    # Task description
    task_id: str = Field(default="", description="Current task identifier (easy/medium/hard)")
    task_description: str = Field(default="", description="Natural language question to answer")
    schema_description: str = Field(default="", description="Database schema in CREATE TABLE format")

    # Execution feedback
    query_result: str = Field(default="", description="Query execution result (first 20 rows) or error message")
    query_error: bool = Field(default=False, description="Whether the last query had an execution error")
    row_count: int = Field(default=0, description="Number of rows returned by the query")
    column_names: List[str] = Field(default_factory=list, description="Column names in the result")

    # Progress signals
    steps_remaining: int = Field(default=0, description="Number of steps remaining in this episode")
    current_score: float = Field(default=0.0, description="Current grading score (0.0 to 1.0)")
    hint: str = Field(default="", description="Hint about what's wrong with the current result")

    # History
    previous_queries: List[str] = Field(default_factory=list, description="List of previously attempted queries")
