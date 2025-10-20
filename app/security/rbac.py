from enum import Enum
from typing import List
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlmodel import Session, select
from app.models import User, UserRole
from app.db import get_db_session
from app.security.auth import verify_token

security = HTTPBearer()


class Permission(str, Enum):
    # Admin permissions
    MANAGE_USERS = "manage_users"
    MANAGE_ITEMS = "manage_items"
    
    # Inventory permissions
    PUT_AWAY = "put_away"
    PICK_STOCK = "pick_stock"
    MOVE_STOCK = "move_stock"
    CYCLE_COUNT = "cycle_count"
    VIEW_STOCK = "view_stock"
    
    # Prescription permissions
    INTAKE_PRESCRIPTION = "intake_prescription"
    RESERVE_STOCK = "reserve_stock"
    DISPENSE = "dispense"
    
    # Audit permissions
    VIEW_AUDIT = "view_audit"
    
    # Location permissions
    MANAGE_LOCATIONS = "manage_locations"


# Role-based permission mapping
ROLE_PERMISSIONS = {
    UserRole.ADMIN: [
        Permission.MANAGE_USERS,
        Permission.MANAGE_ITEMS,
        Permission.PUT_AWAY,
        Permission.PICK_STOCK,
        Permission.MOVE_STOCK,
        Permission.CYCLE_COUNT,
        Permission.VIEW_STOCK,
        Permission.INTAKE_PRESCRIPTION,
        Permission.RESERVE_STOCK,
        Permission.DISPENSE,
        Permission.VIEW_AUDIT,
        Permission.MANAGE_LOCATIONS,
    ],
    UserRole.USER: [
        # Users can only view prescriptions and place orders
        Permission.INTAKE_PRESCRIPTION,  # Place prescription orders
        Permission.VIEW_STOCK,  # View available items (read-only)
    ],
}


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    session: Session = Depends(get_db_session)
) -> User:
    """Get current authenticated user"""
    token = credentials.credentials
    username = verify_token(token)
    
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = session.exec(select(User).where(User.username == username)).first()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Require ADMIN role - blocks USER role"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required. This action is restricted to administrators only."
        )
    return current_user


def require_permission(permission: Permission):
    """Decorator to require specific permission"""
    def permission_checker(current_user: User = Depends(get_current_user)) -> User:
        user_permissions = ROLE_PERMISSIONS.get(current_user.role, [])
        if permission not in user_permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required: {permission.value}"
            )
        return current_user
    
    return permission_checker


def require_permissions(permissions: List[Permission]):
    """Decorator to require multiple permissions (ALL required)"""
    def permission_checker(current_user: User = Depends(get_current_user)) -> User:
        user_permissions = ROLE_PERMISSIONS.get(current_user.role, [])
        missing_permissions = [p for p in permissions if p not in user_permissions]
        
        if missing_permissions:
            missing_perms_str = ", ".join([p.value for p in missing_permissions])
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Missing: {missing_perms_str}"
            )
        return current_user
    
    return permission_checker


def has_permission(user: User, permission: Permission) -> bool:
    """Check if user has specific permission"""
    user_permissions = ROLE_PERMISSIONS.get(user.role, [])
    return permission in user_permissions