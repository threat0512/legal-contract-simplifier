from flask_restx import fields


def register_upload_models(api):
    """Registers all models related to the upload namespace."""

    # Generic error model
    error_response = api.model(
        "ErrorResponse",
        {
            "success": fields.Boolean(required=True, example=False),
            "error": fields.String(required=True, example="A detailed error message."),
        },
    )

    # /generate-url
    generate_url_request = api.model(
        "GenerateURLRequest",
        {
            "filename": fields.String(
                required=True, description="The name of the file to upload.", example="contract.pdf"
            ),
            "content_type": fields.String(
                required=True, description="The MIME type of the file.", example="application/pdf"
            ),
        },
    )
    generate_url_response_data = api.model(
        "GenerateURLResponseData",
        {
            "object_name": fields.String(
                required=True, description="Unique object name for MinIO storage."
            ),
            "presigned_url": fields.String(
                required=True, description="The presigned URL for the client to upload to."
            ),
        },
    )
    generate_url_response = api.model(
        "GenerateURLResponse",
        {
            "success": fields.Boolean(required=True, example=True),
            "data": fields.Nested(generate_url_response_data),
        },
    )

    # /confirm
    upload_item = api.model(
        "UploadItem",
        {
            "object_name": fields.String(
                required=True, description="The object name returned from /generate-url."
            ),
            "original_filename": fields.String(
                required=True, description="The original name of the uploaded file."
            ),
            "file_size": fields.Integer(description="File size in bytes (required for PDFs)."),
        },
    )
    confirm_upload_request = api.model(
        "ConfirmUploadRequest",
        {
            "uploads": fields.List(
                fields.Nested(upload_item),
                required=True,
                description="A list of successfully uploaded files to confirm.",
            )
        },
    )

    file_info = api.model(
        "FileInfo",
        {
            "object_name": fields.String(required=True, description="MinIO object name"),
            "presigned_url": fields.String(required=True, description="Presigned URL for download"),
        },
    )

    presigned_urls = api.model(
        "PresignedURLs",
        {
            "csv": fields.Nested(file_info, required=False, description="CSV file information"),
            "excel": fields.Nested(file_info, required=False, description="Excel file information"),
        },
    )

    processed_file_item = api.model(
        "ProcessedFileItem",
        {
            "filename": fields.String(required=True, description="Original filename"),
            "object_name": fields.String(required=True, description="MinIO object name for PDF"),
            "size": fields.Integer(required=True, description="File size in bytes"),
            "mime_type": fields.String(required=True, description="MIME type"),
            "presigned_urls": fields.Nested(
                presigned_urls,
                required=False,
                description="Presigned URLs for CSV and Excel downloads",
            ),
        },
    )

    confirm_upload_response = api.model(
        "ConfirmUploadResponse",
        {
            "success": fields.Boolean(required=True, example=True),
            "message": fields.String(required=True, example="Uploads processed successfully."),
            "processed_files": fields.List(
                fields.Nested(processed_file_item),
                required=True,
                description="List of processed files with download URLs",
            ),
        },
    )

    # /getdocuments
    document_item = api.model(
        "DocumentItem",
        {
            "id": fields.String(required=True, description="Unique document identifier."),
            "filename": fields.String(required=True, description="The name of the document file."),
            "uploadDate": fields.String(required=True, description="ISO format upload date."),
            "status": fields.String(
                required=True, description="Document status (Complete/Processing/Error)."
            ),
            "size": fields.String(required=True, description="Human-readable file size."),
            "mime_type": fields.String(required=True, description="MIME type of the file."),
        },
    )
    get_documents_response = api.model(
        "GetDocumentsResponse",
        {
            "success": fields.Boolean(required=True, example=True),
            "documents": fields.List(
                fields.Nested(document_item),
                required=True,
                description="List of all uploaded documents.",
            ),
        },
    )

    return {
        "error_response": error_response,
        "generate_url_request": generate_url_request,
        "generate_url_response": generate_url_response,
        "confirm_upload_request": confirm_upload_request,
        "confirm_upload_response": confirm_upload_response,
        "get_documents_response": get_documents_response,
    }
