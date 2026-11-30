# NEXORA OPS API Documentation

OpenAPI interactive documentation is served at `/docs` when the FastAPI backend runs.

## Milestone 1 Endpoints
- `GET /health`: Returns service health, active database engine (`sqlite` or `postgresql`), and AI provider mode (`demo` | `cloud` | `local`).
