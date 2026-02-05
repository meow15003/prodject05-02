from pydantic import BaseModel, EmailStr, Field, validator
from datetime import datetime
from typing import List, Optional

# User schemas
class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr

class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=100)
    
    @validator('username')
    def username_alphanumeric(cls, v):
        if not v.isalnum():
            raise ValueError('Username must be alphanumeric')
        return v

class UserLogin(BaseModel):
    username: str
    password: str

class UserResponse(UserBase):
    id: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

# Token schemas
class Token(BaseModel):
    access_token: str
    token_type: str

# Message schemas
class MessageBase(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000)
    session_id: Optional[int] = None
    
    @validator('text')
    def text_not_empty(cls, v):
        if not v.strip():
            raise ValueError('Text cannot be empty')
        return v.strip()

class MessageCreate(MessageBase):
    pass

class MessageResponse(MessageBase):
    id: int
    sender: str
    created_at: datetime
    
    class Config:
        from_attributes = True

# Session schemas
class SessionResponse(BaseModel):
    id: int
    session_uuid: str
    user_id: Optional[int]
    created_at: datetime
    is_active: bool
    messages: List[MessageResponse] = []
    
    class Config:
        from_attributes = True