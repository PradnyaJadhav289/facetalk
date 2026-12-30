
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import check_database
from app.routers import auth, users

from app.routers import profiles, calibration
from app.routers import keyboard, speech


app = FastAPI(
    title=settings.APP_NAME,
    description="AI-Powered Assistive Communication System",
    version="1.0.0"
)

cors_origins = [
    origin.strip()
    for origin in settings.CORS_ORIGINS.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


# Authentication APIs
app.include_router(auth.router)
app.include_router(users.router)

#profile and calibration APIs
app.include_router(profiles.router)
app.include_router(calibration.router)

#keyboard APIs
app.include_router(keyboard.router)

# Offline text-to-speech APIs
app.include_router(speech.router)

@app.get("/")
def home():
    return {
        "message": "Welcome to FaceType API",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "application": "FaceType",
        "status": "healthy"
    }


@app.get("/db-health")
def database_health():
    try:
        check_database()

        return {
            "database": "PostgreSQL",
            "status": "connected"
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed"
        )
