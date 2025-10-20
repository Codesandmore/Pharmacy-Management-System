from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select
from typing import List, Optional
from app.models import User, Item, StockLot, Location
from app.schemas import StockQueryRequest, StockLotResponse
from app.security import get_current_user, require_permission, Permission
from app.db import get_db_session
from datetime import date

router = APIRouter(prefix="/inventory", tags=["Inventory"])


@router.get("/stock", response_model=List[StockLotResponse])
async def query_stock(
    item_code: Optional[str] = Query(None),
    location_code: Optional[str] = Query(None),
    expiry_before: Optional[date] = Query(None),
    include_expired: bool = Query(False),
    current_user: User = Depends(require_permission(Permission.VIEW_STOCK)),
    session: Session = Depends(get_db_session)
):
    """Query stock levels with filtering"""
    query = select(StockLot, Item, Location).join(Item).join(Location)
    
    if item_code:
        query = query.where(Item.item_code == item_code)
    
    if location_code:
        query = query.where(Location.location_code == location_code)
    
    if expiry_before:
        query = query.where(StockLot.expiry_date <= expiry_before)
    
    if not include_expired:
        today = date.today()
        query = query.where(StockLot.expiry_date >= today)
    
    results = session.exec(query).all()
    
    stock_responses = []
    for stock_lot, item, location in results:
        stock_responses.append(StockLotResponse(
            id=stock_lot.id,
            item_code=item.item_code,
            item_name=item.name,
            location_code=location.location_code,
            lot_no=stock_lot.lot_no,
            expiry_date=stock_lot.expiry_date,
            qty_on_hand=stock_lot.qty_on_hand,
            qty_reserved=stock_lot.qty_reserved,
            qty_available=stock_lot.qty_available,
            is_expired=stock_lot.is_expired
        ))
    
    return stock_responses


@router.get("/health")
async def health_check():
    """Basic health check endpoint"""
    return {"status": "healthy", "service": "pharmacy-pms-lite"}