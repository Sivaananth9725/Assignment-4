from pydantic import BaseModel
from typing import Optional

class UserCreate(BaseModel):
    name: str
    email: str
    password: str

class UserLogin(BaseModel):
    email: str
    password: str

class TaskCreate(BaseModel):
    title: str
    description: str
    duedate: str
    priority: str

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    duedate: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None

class Token(BaseModel):
    access_token: str
    token_type: str