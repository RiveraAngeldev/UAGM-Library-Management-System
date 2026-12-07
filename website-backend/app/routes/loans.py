from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import LoanCreate
from app.routes.user import get_current_user

router = APIRouter()


# Display user's loans
def read_loans(user_id: int, db: Session):

    query = text("""
        SELECT l.loan_id, b.title, l.loan_date,
               l.return_date, l.returned_at
        FROM loan l
        JOIN book_copy bc ON l.copy_id = bc.copy_id
        JOIN book b ON bc.book_id = b.book_id
        WHERE l.user_id = :user_id
    """)

    result = db.execute(query, {"user_id": user_id})

    return [dict(row) for row in result.mappings()]


@router.get("/loans/me")
def my_loans(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    return read_loans(user["id"], db)


@router.get("/loans/{user_id}")
def get_loans(user_id: int, user: dict = Depends(get_current_user),
              db: Session = Depends(get_db)):
    if user_id != user["id"] and user["role"] not in ("employee", "admin"):
        raise HTTPException(status_code=403, detail="Access denied")
    return read_loans(user_id, db)


# Borrow a book
@router.post("/loans", status_code=201)
def borrow_book(loan: LoanCreate,
                user: dict = Depends(get_current_user),
                db: Session = Depends(get_db)):

    if loan.user_id != user["id"] and user["role"] not in ("employee", "admin"):
        raise HTTPException(status_code=403, detail="Access denied")

    # Lock the book during copy assignment
    db.execute(text("""
        SELECT book_id FROM book
        WHERE book_id = :book_id
        FOR UPDATE
    """), {"book_id": loan.book_id})

    # Find an available copy
    query = text("""
        SELECT copy_id
        FROM book_copy bc
        WHERE book_id = :book_id
        AND NOT EXISTS (
            SELECT 1 FROM loan l
            WHERE l.copy_id = bc.copy_id
            AND l.returned_at IS NULL
        )
        LIMIT 1
        FOR UPDATE
    """)

    copy = db.execute(query, {
        "book_id": loan.book_id
    }).first()

    if copy is None:
        raise HTTPException(
            status_code=409,
            detail="No available copies"
        )

    # Create the loan
    db.execute(text("""
        INSERT INTO loan
        (user_id, copy_id, loan_date, return_date)
        VALUES (
            :user_id,
            :copy_id,
            NOW(),
            DATE_ADD(NOW(), INTERVAL 14 DAY)
        )
    """), {
        "user_id": loan.user_id,
        "copy_id": copy[0]
    })

    db.commit()

    return {"message": "Book borrowed successfully"}


# Return a book
@router.patch("/loans/{loan_id}/return")
def return_book(loan_id: int,
                user: dict = Depends(get_current_user),
                db: Session = Depends(get_db)):

    if user["role"] not in ("employee", "admin"):
        raise HTTPException(status_code=403, detail="Access denied")

    query = text("""
        UPDATE loan
        SET returned_at = NOW()
        WHERE loan_id = :loan_id
        AND returned_at IS NULL
    """)

    result = db.execute(query, {"loan_id": loan_id})

    if result.rowcount == 0:
        raise HTTPException(
            status_code=404,
            detail="Active loan not found"
        )

    db.commit()

    return {"message": "Book returned successfully"}