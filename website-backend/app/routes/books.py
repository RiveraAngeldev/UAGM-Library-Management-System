from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import get_db

router = APIRouter()

# available books
@router.get("/books")
def get_books(db: Session = Depends(get_db)):

    query = text("""
        SELECT DISTINCT b.*
        FROM book b
        JOIN book_copy bc
            ON b.book_id = bc.book_id
        WHERE NOT EXISTS (
            SELECT 1
            FROM loan l
            WHERE l.copy_id = bc.copy_id
            AND l.returned_at IS NULL
        )
    """)

    result = db.execute(query)

    return [dict(row) for row in result.mappings()]