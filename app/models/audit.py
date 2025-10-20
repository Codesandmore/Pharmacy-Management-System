from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, Dict, Any
from datetime import datetime
import json


class AuditLog(SQLModel, table=True):
    __tablename__ = "audit_log"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(default_factory=datetime.utcnow, index=True)
    user_id: Optional[int] = Field(foreign_key="users.id")
    action: str  # PUT_AWAY, PICK, DISPENSE, MOVE, etc.
    entity_type: str  # STOCK_LOT, PRESCRIPTION, ITEM, etc.
    entity_id: Optional[int]  # ID of the entity being acted upon
    details: str  # JSON string with additional details
    correlation_id: Optional[str] = Field(index=True)  # For request tracing
    
    # Relationships
    user: Optional["User"] = Relationship(back_populates="audit_logs")
    
    def set_details(self, details_dict: Dict[str, Any]) -> None:
        """Set details as JSON string"""
        self.details = json.dumps(details_dict)
    
    def get_details(self) -> Dict[str, Any]:
        """Get details as dictionary"""
        try:
            return json.loads(self.details) if self.details else {}
        except json.JSONDecodeError:
            return {}