from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from datetime import datetime


class Item(SQLModel, table=True):
    __tablename__ = "items"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    item_code: str = Field(unique=True, index=True)
    name: str
    form: str  # tablet, capsule, syrup, etc.
    strength: str  # e.g., "500mg", "250mg/5ml"
    unit: str  # pieces, ml, etc.
    is_controlled: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Relationships
    stock_lots: List["StockLot"] = Relationship(back_populates="item")
    prescription_lines: List["PrescriptionLine"] = Relationship(back_populates="item")