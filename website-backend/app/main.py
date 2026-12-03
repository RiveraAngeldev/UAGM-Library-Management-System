from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.database import engine
from app.routes import books, user, loans

#api entry point

app = FastAPI(title="UAGM Library API")
app.include_router(books.router)
app.include_router(user.router)
app.include_router(loans.router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(books.router)


@app.get("/")
def home():
    return {"message": "UAGM Library API"}


@app.get("/database-test")
def database_test():

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    return {"message": "Database connection successful"}