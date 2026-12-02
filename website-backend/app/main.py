from fastapi import FastAPI, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import engine, get_db
from app.schemas import UserCreate
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

app = FastAPI()


@app.get("/")
def home():
    return {"message": "Backend is working"}


@app.get("/hello")
def hello():
    return {"message": "Hello World"}


@app.get("/database-test")
def database_test():

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    return {"message": "MariaDB connection successful"}


@app.get("/users")
def get_users(db: Session = Depends(get_db)):

    result = db.execute(text("SELECT * FROM users"))

    return [dict(row) for row in result.mappings()]

@app.post("/users", status_code=201)
def create_user(user: UserCreate,
                db: Session = Depends(get_db)):

    query = text("""
        INSERT INTO users (name, email)
        VALUES (:name, :email)
    """)

    try:
        result = db.execute(query, {
            "name": user.name,
            "email": user.email
        })

        db.commit()

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="User conflicts with an existing record"
        )

    return {
        "message": "User created successfully",
        "id": result.lastrowid
    }