"""Database model for Evaluation Lab streaming jobs."""

from app.db import db
from app.db.base_model import BaseModel


class EvaluationJob(BaseModel):
    """Track progress of Evaluation Lab batch jobs."""

    __tablename__ = "evaluation_jobs"

    filename = db.Column(db.String(500), nullable=False)
    total_rows = db.Column(db.Integer, nullable=False)
    processed_rows = db.Column(db.Integer, default=0, nullable=False)
    total_models = db.Column(db.Integer, default=3, nullable=False)
    current_model_index = db.Column(db.Integer, default=0, nullable=False)
    status = db.Column(
        db.String(50), default="processing", nullable=False
    )  # processing, completed, failed
    csv_path = db.Column(db.String(500), nullable=True)  # MinIO path
    excel_path = db.Column(db.String(500), nullable=True)  # MinIO path
    custom_criteria = db.Column(db.Text, nullable=True)  # JSON string
    error_message = db.Column(db.Text, nullable=True)  # NEW: Error tracking

    def __repr__(self):
        return (
            f"<EvaluationJob {self.id} - {self.filename} "
            f"({self.processed_rows}/{self.total_rows} rows, "
            f"model {self.current_model_index}/{self.total_models})>"
        )
