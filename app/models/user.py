from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from datetime import datetime
from enum import Enum


class UserRole(str, Enum):
    ADMIN = "ADMIN"
    USER = "USER"


class User(SQLModel, table=True):
    __tablename__ = "users"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    password_hash: str
    role: UserRole = Field(default=UserRole.USER)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Relationships
    audit_logs: List["AuditLog"] = Relationship(back_populates="user")
    dispenses: List["Dispense"] = Relationship(back_populates="user")
    orders: List["Order"] = Relationship(back_populates="user", sa_relationship_kwargs={"foreign_keys": "[Order.user_id]"})