from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.schemas import UserRegister, UserLogin

router = APIRouter()


# Register a new user
@router.post("/register", status_code=201)
def register(user: UserRegister,
             db: Session = Depends(get_db)):

    query = text("""
        CALL register_user(
            :name,
            :address,
            :phone_number,
            :password,
            :email
        )
    """)

    try:
        db.execute(query, {
            "name": user.name,
            "address": user.address,
            "phone_number": user.phone_number,
            "password": user.password,
            "email": user.email
        })

        db.commit()

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Unable to register user"
        )

    return {"message": "User registered successfully"}


# Verify login credentials
@router.post("/login")
def login(user: UserLogin,
          db: Session = Depends(get_db)):

    query = text("""
        SELECT id, name, email, role
        FROM user
        WHERE email = :email
        AND password = SHA2(
            CONCAT(salt, :password), 512
        )
    """)

    result = db.execute(query, {
        "email": user.email,
        "password": user.password
    })

    account = result.mappings().first()

    if account is None:
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

    return {
        "message": "Login successful",
        "user": dict(account)
    }