# SecureSpend | Expense Management System 

A full-stack Flask expense tracker with authentication, ownership-protected transactions, email verification, password recovery, and a responsive browser interface.

## Stack

- Python 3.12, Flask 3
- SQLAlchemy 2 and Flask-Migrate/Alembic
- Flask-JWT-Extended cookie authentication
- Pydantic request validation
- pytest
- Docker/Gunicorn

## Local setup

1. Copy `.env.example` to `app/.env` and set local values.
2. Create and activate a virtual environment.
3. Install runtime dependencies: `pip install -r requirements.txt`
   For development and tests, install `pip install -r requirements-dev.txt`.
4. Apply migrations: `flask --app run:createApp db upgrade`
5. Start the app: `python run.py`
6. Open `http://localhost:5000`

Before upgrading an existing database, make a verified backup and check its Alembic
revision with `flask --app run:createApp db current`. Do not stamp an existing
database to a revision unless its schema has been checked against that revision.
The migration chain has been exercised against fresh and legacy schemas in
in-memory SQLite, not against your own database. Check your DB engine and schema
before upgrading production.

For production, set `APP_ENV=production`, `DATABASE_URI`, `SECRET_KEY`,
`JWT_SECRET_KEY`, `RATELIMIT_STORAGE_URL`, `FRONTEND_URL`, `MAIL_USERNAME`, and
`MAIL_PASSWORD`. `FRONTEND_URL` must be an absolute HTTPS URL. Use a shared Redis
URL for rate limits (the in-memory store is intentionally rejected in production),
using a `redis://` or `rediss://` URI,
and configure TLS so secure authentication cookies are delivered over HTTPS.
Browser authentication is cookie-based; access and refresh tokens are not
returned in JSON responses. Configure SMTP through `MAIL_SERVER`, `MAIL_PORT`,
`MAIL_USE_TLS`, and `MAIL_USE_SSL` as needed.
For PostgreSQL, use a SQLAlchemy URL such as
`postgresql+psycopg://user:password@host:5432/database`.

## Bootstrapping the first Super Admin

Create and verify the account through the normal registration flow first. Then,
from a trusted terminal in the project directory, run:

```powershell
.\venv\Scripts\flask.exe --app run:createApp bootstrap-super-admin admin@example.com
```

The command promotes that verified account only when no `SUPER ADMIN` account
already exists. It does not create an account, and it refuses unknown or
unverified emails. Confirm the application environment and database URL before
running it; this command changes the role in the configured database. After
bootstrap, use the authenticated admin-management flow to promote other users.

Never commit `.env` files. If a credential was committed, rotate/revoke it with
its provider; deleting the file from the current revision does not remove it from
Git history. History rewriting must be coordinated with every repository user.

The `/healthz` endpoint checks database connectivity, required application
tables (not just the Alembic revision marker), and rate-limit storage; it is used
by the Docker health check. The container runs Gunicorn as a non-root user.
To check the database, Redis rate-limit store, and SMTP connection from the
deployment environment without sending a test email, run:

```powershell
flask --app run:createApp check-services
```

Build and run the container with your production environment file:

```powershell
docker build -t expense-tracker .
docker run --env-file .env -v expense-tracker-data:/app/instance -p 5000:5000 expense-tracker
```

With SQLite, keep the persistent volume and run a single container instance.
For multi-instance or higher-write workloads, use PostgreSQL instead.

## Tests

```powershell
python -m pytest -q
```

## API

- `POST /auth/verify_email`
- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/logout`
- `POST /auth/refresh`
- `POST /auth/forgot_password`
- `POST /auth/reset_password`
- `GET /accounts/me`
- `PUT /accounts/me`
- `GET/POST /expenses/`
- `PUT/DELETE /expenses/<id>`

`POST /auth/reset_password` expects a JSON body containing both `token` and
`password`. Reset links keep the token in the URL fragment until the reset form
submits it, so it is not sent in the initial page request or its referrer.
