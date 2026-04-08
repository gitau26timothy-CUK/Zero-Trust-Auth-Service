Zero-Trust Auth Service (FastAPI skeleton)

Quick start:

1. Copy `.env.example` to `.env` and edit settings.
2. Start services (dev):


















- The app will export `openapi.json` to the project root on startup. FastAPI also serves `/openapi.json` by default.
OpenAPI
This is a minimal scaffold to iterate on the full Zero-Trust features.- `GET /.well-known/openid-configuration` - OIDC discovery (basic)- `GET /jwks.json` - JWKS for token verification- `POST /auth/refresh` - refresh token rotation (basic)- `POST /auth/login` - username/password login (dev seed user)- `GET /health` - health check
Endpoints:```uvicorn app.main:app --reloadpip install -r requirements.txt
```bash
3. Run the app:
```docker-compose up -d```bash