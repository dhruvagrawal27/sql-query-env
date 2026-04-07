"""
FastAPI application for the SQL Query Environment.

Endpoints:
    - POST /reset: Reset the environment (accepts task_id in body)
    - POST /step: Execute a SQL query action
    - GET /state: Get current environment state
    - GET /health: Health check
    - WS /ws: WebSocket for persistent sessions
"""

try:
    from openenv.core.env_server.http_server import create_app
except Exception as e:
    raise ImportError(
        "openenv is required. Install with: pip install openenv-core[core]"
    ) from e

try:
    from ..models import SQLAction, SQLObservation
    from .sql_query_environment import SQLQueryEnvironment
except (ImportError, ModuleNotFoundError):
    from models import SQLAction, SQLObservation
    from server.sql_query_environment import SQLQueryEnvironment


# Create the app
app = create_app(
    SQLQueryEnvironment,
    SQLAction,
    SQLObservation,
    env_name="sql_query_env",
    max_concurrent_envs=10,
)


def main(host: str = "0.0.0.0", port: int = 8000):
    """Entry point for direct execution."""
    import uvicorn
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
