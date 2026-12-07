from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import get_db

router = APIRouter()


@router.get("/books")
def get_books(search: str = "", genre: str = "", available: bool = False,
              db: Session = Depends(get_db)):
    query = text("""
        SELECT b.*,
            (SELECT COUNT(*) FROM book_copy bc
             WHERE bc.book_id = b.book_id) AS total_copies,
            (SELECT COUNT(*) FROM book_copy bc
             WHERE bc.book_id = b.book_id
             AND NOT EXISTS (
                 SELECT 1 FROM loan l
                 WHERE l.copy_id = bc.copy_id AND l.returned_at IS NULL
             )) AS available_copies
        FROM book b
        WHERE (
            b.title LIKE :search OR b.isbn LIKE :search
            OR EXISTS (
                SELECT 1 FROM author_book ab
                JOIN author a ON a.author_id = ab.author_id
                WHERE ab.book_id = b.book_id AND a.name LIKE :search
            )
        ) AND (:genre = '' OR b.genre = :genre)
        ORDER BY b.title
    """)
    # Accept the common "All" option as well as an empty value.
    if genre.strip().lower() in ("all", "all genres"):
        genre = ""
    rows = db.execute(query, {
        "search": "%" + search.strip() + "%",
        "genre": genre
    }).mappings().all()

    books = []
    for row in rows:
        book = dict(row)
        if available and book["available_copies"] == 0:
            continue
        params = {"book_id": book["book_id"]}
        book["authors"] = list(db.execute(text("""
            SELECT a.name FROM author a
            JOIN author_book ab ON ab.author_id = a.author_id
            WHERE ab.book_id = :book_id ORDER BY a.name
        """), params).scalars())
        book["locations"] = list(db.execute(text("""
            SELECT DISTINCT location FROM book_copy
            WHERE book_id = :book_id ORDER BY location
        """), params).scalars())
        books.append(book)
    return books


@router.get("/genres")
def get_genres(db: Session = Depends(get_db)):
    return list(db.execute(text("""
        SELECT DISTINCT genre FROM book ORDER BY genre
    """)).scalars())
