from pydantic import BaseModel


class UserRegister(BaseModel):
    name: str
    address: str
    phone_number: str
    password: str
    email: str


class UserLogin(BaseModel):
    email: str
    password: str

class LoanCreate(BaseModel):
    user_id: int
    book_id: int