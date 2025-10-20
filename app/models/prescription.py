from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from datetime import datetime
from enum import Enum


class PrescriptionStatus(str, Enum):
    PENDING = "pending"
    RESERVED = "reserved"
    DISPENSED = "dispensed"
    CANCELLED = "cancelled"


class PrescriptionLineStatus(str, Enum):
    PENDING = "pending"
    RESERVED = "reserved"
    PARTIALLY_DISPENSED = "partially_dispensed"
    DISPENSED = "dispensed"
    CANCELLED = "cancelled"


class Prescription(SQLModel, table=True):
    __tablename__ = "prescriptions"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    patient_id: str  # Patient identifier
    prescriber: str  # Doctor/prescriber name
    status: PrescriptionStatus = Field(default=PrescriptionStatus.PENDING)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Relationships
    lines: List["PrescriptionLine"] = Relationship(back_populates="prescription")


class PrescriptionLine(SQLModel, table=True):
    __tablename__ = "prescription_lines"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    prescription_id: int = Field(foreign_key="prescriptions.id")
    item_id: int = Field(foreign_key="items.id")
    quantity: int = Field(gt=0)  # Positive quantity
    status: PrescriptionLineStatus = Field(default=PrescriptionLineStatus.PENDING)
    
    # Relationships
    prescription: Prescription = Relationship(back_populates="lines")
    item: "Item" = Relationship(back_populates="prescription_lines")
    dispenses: List["Dispense"] = Relationship(back_populates="prescription_line")
    
    @property
    def qty_dispensed(self) -> int:
        """Total quantity dispensed for this line"""
        return sum(dispense.quantity for dispense in self.dispenses)
    
    @property
    def qty_remaining(self) -> int:
        """Remaining quantity to dispense"""
        return self.quantity - self.qty_dispensed


class Dispense(SQLModel, table=True):
    __tablename__ = "dispenses"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    prescription_line_id: int = Field(foreign_key="prescription_lines.id")
    stock_lot_id: int = Field(foreign_key="stock_lots.id")
    quantity: int = Field(gt=0)  # Positive quantity
    dispensed_at: datetime = Field(default_factory=datetime.utcnow)
    user_id: int = Field(foreign_key="users.id")
    
    # Relationships
    prescription_line: PrescriptionLine = Relationship(back_populates="dispenses")
    stock_lot: "StockLot" = Relationship(back_populates="dispenses")
    user: "User" = Relationship(back_populates="dispenses")