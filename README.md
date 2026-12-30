# FaceType backend

FastAPI service for FaceType authentication, accessibility profiles, facial calibration, virtual keyboard sessions, gesture processing, and offline text-to-speech.

The React client is maintained in the [FaceType frontend repository](https://github.com/PradnyaJadhav289/facetalk-frontend), which includes its local setup and API proxy guide.

## Requirements

- Python 3.10 or newer
- PostgreSQL running locally or at a reachable database host
- An installed operating-system voice supported by `pyttsx3` for offline speech output

## Local setup on Windows

Run these commands in PowerShell from the project root:

```powershell
Set-Location D:\Projects\Facetype-1\backend
py -3 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Set the database URL and a private JWT key in `.env`. For example:

```dotenv
APP_NAME=FaceType
DATABASE_URL=postgresql+psycopg://facetype_user:your_password@127.0.0.1:5432/facetype_db
JWT_SECRET_KEY=paste-a-generated-secret-here
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Create the PostgreSQL role and database if they do not already exist:

```sql
CREATE ROLE facetype_user WITH LOGIN PASSWORD 'your_password';
CREATE DATABASE facetype_db OWNER facetype_user;
```

Generate a JWT key in PowerShell, then paste its output into `JWT_SECRET_KEY`:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Keep `.env` private. It is excluded by `.gitignore`. URL-encode special characters in the PostgreSQL password if needed.

Apply database migrations and start the API from the `backend` directory:

```powershell
alembic upgrade head
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Do not add a trailing backslash to the Uvicorn command in PowerShell. Keep this development server on one worker: pending calibration measurements and live gesture smoother state are stored in process memory.

## Verify the service

With the API running, open [Swagger UI](http://127.0.0.1:8000/docs) or [ReDoc](http://127.0.0.1:8000/redoc). The health endpoints can be checked from another PowerShell window:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/db-health
```

`/health` checks that the application is running. `/db-health` also verifies the configured PostgreSQL connection.

## Connect the frontend

The Vite development server defaults to `http://127.0.0.1:8000` as its API target. In the frontend directory, copy `.env.example` to `.env` and keep `VITE_API_BASE_URL=/api` and `VITE_API_TARGET=http://127.0.0.1:8000` for the default local setup. Vite proxies `/api/*` to this service and removes the `/api` prefix.

The proxy uses one browser origin, so local development does not need a CORS change. For a frontend that calls FastAPI directly from another origin, add that exact origin to the comma-separated `CORS_ORIGINS` value and restart the backend. The API allows bearer authorization headers and does not use cookie credentials.

Camera permission is available on `localhost` or HTTPS. Face landmarks are computed in the browser; the backend receives numeric gesture metrics rather than camera frames.

## API groups

Protected endpoints require `Authorization: Bearer <access_token>`. Request and response schemas are available in Swagger UI.

| Group | Routes |
| --- | --- |
| Health | `GET /`, `GET /health`, `GET /db-health` |
| Authentication | `POST /auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout` |
| User | `GET /users/me`, `PATCH /users/me` |
| Profiles | `GET /profiles/`, `POST /profiles/`, `GET/PATCH/DELETE /profiles/{profile_id}`, `POST /profiles/{profile_id}/activate` |
| Calibration | `POST /calibration/profiles/{profile_id}/start`, `GET /calibration/profiles/{profile_id}/history`, `GET /calibration/{session_id}`, `POST /calibration/{session_id}/complete`, `POST /calibration/{session_id}/samples`, `GET /calibration/{session_id}/progress`, `POST /calibration/{session_id}/auto-complete` |
| Keyboard | `POST /keyboard/start`, `POST /keyboard/{session_id}/detect`, `GET /keyboard/{session_id}/layout`, `/state`, `/sentence`, `POST /keyboard/{session_id}/actions`, `/backspace`, `/clear`, `/stop` |
| Speech | `GET /speech/voices`, `GET /speech/settings`, `POST /speech/speak`, `POST /speech/keyboard/{session_id}/speak` |

Speech endpoints return WAV audio. `pyttsx3` uses voices installed on the host operating system; available voice names can vary by machine.

## Tests

Run the backend tests from the `backend` directory with the virtual environment active:

```powershell
python -m pytest -p no:cacheprovider tests -q
```

The test suite uses an isolated SQLite database for API tests. Local application runs use the PostgreSQL URL configured in `.env`.

## Troubleshooting

- **Database connection fails:** confirm PostgreSQL is running, the database and role exist, and `DATABASE_URL` matches them. Check `/db-health` after fixing the connection.
- **Port 8000 cannot be opened:** inspect the listener with `Get-NetTCPConnection -LocalPort 8000 -State Listen`. Stop only a process you recognize, or choose another port and update `VITE_API_TARGET` in the frontend `.env`.
- **Frontend reports a network error:** keep the backend running and confirm the frontend proxy target and backend port match.
- **Speech generation fails:** confirm the host has a working offline system voice and that `pyttsx3` installed successfully.
- **Calibration progress disappears after an API restart:** pending sample arrays are held in process memory. Start calibration again; completed calibration records remain in PostgreSQL.
