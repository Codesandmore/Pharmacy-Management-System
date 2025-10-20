from fastapi import APIRouter, Depends, HTTPException
from app.models import User
from app.schemas import (
    LocationEncodeRequest,
    LocationDecodeRequest, 
    LocationEncodeResponse,
    LocationDecodeResponse,
    LocationValidateRequest,
    LocationValidateResponse,
)
from app.encoding import encode, decode, validate, LocationCodeError
from app.security import get_current_user

router = APIRouter(prefix="/locations", tags=["Locations"])


@router.post("/encode", response_model=LocationEncodeResponse)
async def encode_location(
    request: LocationEncodeRequest,
    current_user: User = Depends(get_current_user)
):
    """Encode cabinet, drawer, box numbers into location code"""
    try:
        location_code = encode(request.cabinet, request.drawer, request.box)
        return LocationEncodeResponse(location_code=location_code)
    except LocationCodeError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/decode", response_model=LocationDecodeResponse)
async def decode_location(
    request: LocationDecodeRequest,
    current_user: User = Depends(get_current_user)
):
    """Decode location code into cabinet, drawer, box numbers"""
    try:
        cabinet, drawer, box = decode(request.location_code)
        return LocationDecodeResponse(cabinet=cabinet, drawer=drawer, box=box)
    except LocationCodeError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/validate", response_model=LocationValidateResponse)
async def validate_location(
    request: LocationValidateRequest,
    current_user: User = Depends(get_current_user)
):
    """Validate location code format"""
    is_valid = validate(request.location_code)
    error_message = None
    
    if not is_valid:
        error_message = f"Invalid location code format: {request.location_code}"
    
    return LocationValidateResponse(
        is_valid=is_valid,
        error_message=error_message
    )