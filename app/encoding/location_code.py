"""
Location encoding for Pharmacy Management System.
Implements deterministic, human-readable location codes with format C{cc}-D{dd}-B{bb}.
"""

import re
from typing import Tuple, Optional


class LocationCodeError(Exception):
    """Exception raised for location encoding/decoding errors"""
    pass


def encode(cabinet: int, drawer: int, box: int) -> str:
    """
    Encode cabinet, drawer, box numbers into a location code.
    
    Args:
        cabinet: Cabinet number (1-99)
        drawer: Drawer number (1-99) 
        box: Box number (1-99)
        
    Returns:
        Location code in format C{cc}-D{dd}-B{bb} (e.g., "C03-D12-B07")
        
    Raises:
        LocationCodeError: If any parameter is out of valid range
    """
    if not (1 <= cabinet <= 99):
        raise LocationCodeError(f"Cabinet number must be 1-99, got {cabinet}")
    if not (1 <= drawer <= 99):
        raise LocationCodeError(f"Drawer number must be 1-99, got {drawer}")
    if not (1 <= box <= 99):
        raise LocationCodeError(f"Box number must be 1-99, got {box}")
    
    return f"C{cabinet:02d}-D{drawer:02d}-B{box:02d}"


def decode(location_code: str) -> Tuple[int, int, int]:
    """
    Decode a location code into cabinet, drawer, box numbers.
    
    Args:
        location_code: Location code in format C{cc}-D{dd}-B{bb}
        
    Returns:
        Tuple of (cabinet, drawer, box) numbers
        
    Raises:
        LocationCodeError: If location code format is invalid
    """
    if not validate(location_code):
        raise LocationCodeError(f"Invalid location code format: {location_code}")
    
    # Extract numeric parts using regex
    match = re.match(r'^C(\d{2})-D(\d{2})-B(\d{2})$', location_code)
    if not match:
        raise LocationCodeError(f"Invalid location code format: {location_code}")
    
    cabinet = int(match.group(1))
    drawer = int(match.group(2))
    box = int(match.group(3))
    
    # Validate ranges (should not be 00)
    if cabinet == 0 or drawer == 0 or box == 0:
        raise LocationCodeError(f"Location code components cannot be 00: {location_code}")
    
    return cabinet, drawer, box


def validate(location_code: str) -> bool:
    """
    Validate a location code format.
    
    Args:
        location_code: Location code to validate
        
    Returns:
        True if valid, False otherwise
    """
    if not isinstance(location_code, str):
        return False
    
    # Check basic format with regex
    pattern = r'^C(\d{2})-D(\d{2})-B(\d{2})$'
    match = re.match(pattern, location_code)
    
    if not match:
        return False
    
    # Extract and validate numeric components
    try:
        cabinet = int(match.group(1))
        drawer = int(match.group(2))
        box = int(match.group(3))
        
        # All components must be in range 1-99 (no 00 allowed)
        return (1 <= cabinet <= 99 and 
                1 <= drawer <= 99 and 
                1 <= box <= 99)
    except ValueError:
        return False


def generate_location_code(cabinet_code: str, drawer_code: str, box_code: str) -> str:
    """
    Generate location code from component codes.
    
    Args:
        cabinet_code: Cabinet code like "C01"
        drawer_code: Drawer code like "D03"  
        box_code: Box code like "B05"
        
    Returns:
        Combined location code like "C01-D03-B05"
        
    Raises:
        LocationCodeError: If any component format is invalid
    """
    # Validate component formats
    if not re.match(r'^C\d{2}$', cabinet_code):
        raise LocationCodeError(f"Invalid cabinet code format: {cabinet_code}")
    if not re.match(r'^D\d{2}$', drawer_code):
        raise LocationCodeError(f"Invalid drawer code format: {drawer_code}")
    if not re.match(r'^B\d{2}$', box_code):
        raise LocationCodeError(f"Invalid box code format: {box_code}")
    
    location_code = f"{cabinet_code}-{drawer_code}-{box_code}"
    
    # Validate the combined code
    if not validate(location_code):
        raise LocationCodeError(f"Generated invalid location code: {location_code}")
    
    return location_code


def next_available_code(existing_codes: list[str], cabinet: int, drawer: int) -> Optional[str]:
    """
    Find the next available box code in a drawer.
    
    Args:
        existing_codes: List of existing location codes
        cabinet: Cabinet number
        drawer: Drawer number
        
    Returns:
        Next available location code or None if drawer is full
    """
    cabinet_drawer_prefix = f"C{cabinet:02d}-D{drawer:02d}-"
    
    # Find existing box numbers in this drawer
    existing_boxes = set()
    for code in existing_codes:
        if code.startswith(cabinet_drawer_prefix):
            try:
                _, _, box = decode(code)
                existing_boxes.add(box)
            except LocationCodeError:
                continue
    
    # Find first available box number
    for box_num in range(1, 100):  # 1-99
        if box_num not in existing_boxes:
            return encode(cabinet, drawer, box_num)
    
    return None  # Drawer is full