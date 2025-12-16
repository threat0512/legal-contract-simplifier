"""Database model for Prompt Lab streaming jobs."""

from app.db import db
from app.db.base_model import BaseModel


class PromptLabJob(BaseModel):
    """Track progress of Prompt Lab batch analysis jobs."""

    __tablename__ = "promptlab_jobs"

    filename = db.Column(db.String(500), nullable=False)
    total_rows = db.Column(db.Integer, nullable=False)
    processed_rows = db.Column(db.Integer, default=0, nullable=False)
    status = db.Column(
        db.String(50), default="processing", nullable=False
    )  # processing, completed, failed
    csv_path = db.Column(db.String(500), nullable=True)  # MinIO path
    excel_path = db.Column(db.String(500), nullable=True)  # MinIO path
    error_message = db.Column(db.Text, nullable=True)  # Store error details

    def __repr__(self):
        return (
            f"<PromptLabJob {self.id} - {self.filename} ({self.processed_rows}/{self.total_rows})>"
        )
