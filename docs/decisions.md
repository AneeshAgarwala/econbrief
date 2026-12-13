
# Engineering Decision Log

## DEC-001: Backend framework

Decision: Use FastAPI.

Reason:
- Automatic OpenAPI documentation.
- Pydantic validation.
- Good Python ecosystem.
- Supports asynchronous endpoints.

## DEC-002: External API client

Decision: Use HTTPX.

Reason:
- HTTP communication.
- Timeout configuration.
- Exception handling.
- Supports synchronous and asynchronous requests.

## DEC-003: Separate service and API layers

Decision: Keep external API communication
separate from FastAPI route handlers.

Reason:
- Separation of concerns.
- Easier unit testing.
- Reusability.
- Easier integration of additional providers.
