# add file table to database
from common.enums import MimeType

from app.db import db
from app.db.base_model import BaseModel


class File(BaseModel):
    __tablename__ = "files"

    # File-specific fields
    name = db.Column(db.String(100), nullable=False)
    path = db.Column(db.String(100), nullable=False)
    size = db.Column(db.Integer, nullable=False)
    # validate mime type through enums only
    mime_type = db.Column(db.Enum(MimeType), nullable=False)
    # Optional parent_id for linking CSV/Excel files to their source PDF
    parent_id = db.Column(db.String(36), nullable=True)

    def __init__(self, name, path, size, mime_type, parent_id=None):
        self.name = name
        self.path = path
        self.size = size
        self.mime_type = mime_type
        self.parent_id = parent_id

    def __repr__(self):
        return f"<File {self.name} {self.path} {self.size} {self.mime_type} {self.created_at} {self.updated_at}>"  # noqa: E501
