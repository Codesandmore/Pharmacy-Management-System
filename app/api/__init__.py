from .auth import router as auth_router
from .locations import router as locations_router  
from .inventory import router as inventory_router

__all__ = [
    "auth_router",
    "locations_router",
    "inventory_router",
]