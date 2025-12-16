# Base model with common fields
import uuid
from datetime import datetime

from app.db import db


class BaseModel(db.Model):
    """Base model with common fields for all tables"""

    __abstract__ = True

    # Auto-generate UUID
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )  # noqa: E501

    def __repr__(self):
        class_name = self.__class__.__name__
        return f"<{class_name} {self.id}>"
