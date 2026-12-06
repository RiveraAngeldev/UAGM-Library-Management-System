import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy import text

from app.database import engine
from app.routes import books, user, loans

app = FastAPI(title="UAGM Library API")

# User sessions
app.add_middleware(
    SessionMiddleware,
    secret_key=os.environ["SESSION_SECRET"],
    max_age=28800,
    same_site="lax",
    https_only=os.getenv(
        "SESSION_HTTPS_ONLY", "false"
    ).lower() == "true"
)

# API endpoints
app.include_router(books.router, prefix="/api")
app.include_router(user.router, prefix="/api/auth")
app.include_router(loans.router, prefix="/api")


# Test database connection
@app.get("/database-test")
def database_test():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    return {"message": "Database connection successful"}


# Serve frontend
frontend = Path(__file__).resolve().parents[2] / "frontend"

app.mount(
    "/",
    StaticFiles(directory=frontend, html=True),
    name="frontend"
)