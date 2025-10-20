from sqlmodel import SQLModel, Field, Relationship, UniqueConstraint
from typing import Optional, List


class Cabinet(SQLModel, table=True):
    __tablename__ = "cabinets"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(unique=True, index=True)  # e.g., "C01", "C02"
    description: Optional[str] = None
    
    # Relationships
    drawers: List["Drawer"] = Relationship(back_populates="cabinet")
    locations: List["Location"] = Relationship(back_populates="cabinet")


class Drawer(SQLModel, table=True):
    __tablename__ = "drawers"
    __table_args__ = (UniqueConstraint("cabinet_id", "code"),)
    
    id: Optional[int] = Field(default=None, primary_key=True)
    cabinet_id: int = Field(foreign_key="cabinets.id")
    code: str  # e.g., "D01", "D02" (unique within cabinet)
    description: Optional[str] = None
    
    # Relationships
    cabinet: Cabinet = Relationship(back_populates="drawers")
    boxes: List["Box"] = Relationship(back_populates="drawer")
    locations: List["Location"] = Relationship(back_populates="drawer")


class Box(SQLModel, table=True):
    __tablename__ = "boxes"
    __table_args__ = (UniqueConstraint("drawer_id", "code"),)
    
    id: Optional[int] = Field(default=None, primary_key=True)
    drawer_id: int = Field(foreign_key="drawers.id")
    code: str  # e.g., "B01", "B02" (unique within drawer)
    description: Optional[str] = None
    
    # Relationships
    drawer: Drawer = Relationship(back_populates="boxes")
    locations: List["Location"] = Relationship(back_populates="box")


class Location(SQLModel, table=True):
    __tablename__ = "locations"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    cabinet_id: int = Field(foreign_key="cabinets.id")
    drawer_id: int = Field(foreign_key="drawers.id")
    box_id: int = Field(foreign_key="boxes.id")
    location_code: str = Field(unique=True, index=True)  # e.g., "C01-D03-B05"
    
    # Relationships
    cabinet: Cabinet = Relationship(back_populates="locations")
    drawer: Drawer = Relationship(back_populates="locations")
    box: Box = Relationship(back_populates="locations")
    stock_lots: List["StockLot"] = Relationship(back_populates="location")