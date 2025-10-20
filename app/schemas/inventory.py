from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import date


class StockQueryRequest(BaseModel):
    item_code: Optional[str] = None
    location_code: Optional[str] = None
    expiry_before: Optional[date] = None
    include_expired: bool = False


class StockLotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    item_code: str
    item_name: str
    location_code: str
    lot_no: str
    expiry_date: date
    qty_on_hand: int
    qty_reserved: int
    qty_available: int
    is_expired: bool


class PutAwayRequest(BaseModel):
    item_code: str
    location_code: str
    lot_no: str
    expiry_date: date
    quantity: int


class PickRequest(BaseModel):
    item_code: str
    location_code: str
    lot_no: str
    quantity: int


class MoveRequest(BaseModel):
    from_location_code: str
    to_location_code: str
    item_code: str
    lot_no: str
    quantity: int


class CycleCountRequest(BaseModel):
    location_code: str
    item_code: str
    lot_no: str
    counted_quantity: int


class InventoryResponse(BaseModel):
    success: bool
    message: str
    reference_id: Optional[str] = None