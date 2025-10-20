from sqlmodel import SQLModel, Field, Relationship, UniqueConstraint
from typing import Optional, List
from datetime import date, datetime
from decimal import Decimal


class StockLot(SQLModel, table=True):
    __tablename__ = "stock_lots"
    __table_args__ = (
        UniqueConstraint("item_id", "lot_no", "location_id"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    item_id: int = Field(foreign_key="items.id")
    location_id: int = Field(foreign_key="locations.id")
    lot_no: str
    expiry_date: date
    qty_on_hand: int = Field(ge=0)  # Non-negative constraint
    qty_reserved: int = Field(default=0, ge=0)  # Non-negative constraint
    unit_cost: Optional[Decimal] = Field(default=None, decimal_places=2)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Relationships
    item: "Item" = Relationship(back_populates="stock_lots")
    location: "Location" = Relationship(back_populates="stock_lots")
    dispenses: List["Dispense"] = Relationship(back_populates="stock_lot")
    
    @property
    def qty_available(self) -> int:
        """Available quantity = on_hand - reserved"""
        return self.qty_on_hand - self.qty_reserved
    
    @property
    def is_expired(self) -> bool:
        """Check if the lot is expired"""
        from datetime import date
        return self.expiry_date < date.today()