from flask_restx import fields


def register_delete_models(api):
    """Registers all models related to the delete namespace."""

    # Generic error model from upload namespace can be reused if they are in the same api instance
    error_response = api.model(
        "DeleteErrorResponse",
        {
            "success": fields.Boolean(required=True, example=False),
            "error": fields.String(required=True, example="A detailed error message."),
        },
    )

    # DELETE /pdf/{file_id}
    delete_single_response_data = api.model(
        "DeleteSingleResponseData",
        {
            "file_id": fields.String(required=True),
            "object_name": fields.String(required=True),
        },
    )
    delete_single_response = api.model(
        "DeleteSingleResponse",
        {
            "success": fields.Boolean(required=True, example=True),
            "message": fields.String(required=True, example="Deleted the PDF"),
            "data": fields.Nested(delete_single_response_data),
        },
    )

    # DELETE /pdfs
    delete_many_request = api.model(
        "DeleteManyRequest",
        {
            "ids": fields.List(
                fields.String, required=True, description="A list of file IDs to delete."
            )
        },
    )
    delete_summary = api.model(
        "DeleteSummary",
        {
            "requested": fields.Integer(),
            "minio_removed_count": fields.Integer(),
            "db_deleted_rows": fields.Integer(),
        },
    )
    minio_error_item = api.model(
        "MinioErrorItem",
        {
            "object_name": fields.String(),
            "error": fields.String(),
        },
    )
    delete_many_response = api.model(
        "DeleteManyResponse",
        {
            "success": fields.Boolean(required=True, example=True),
            "message": fields.String(required=True, example="PDFs delete completed"),
            "summary": fields.Nested(delete_summary),
            "removed_ids": fields.List(fields.String),
            "errors": fields.List(fields.Nested(minio_error_item)),
        },
    )

    # DELETE /reset
    reset_summary = api.model(
        "ResetSummary",
        {
            "minio_removed_count": fields.Integer(),
            "minio_error_count": fields.Integer(),
            "db_deleted_rows": fields.Integer(),
        },
    )
    reset_response = api.model(
        "ResetResponse",
        {
            "success": fields.Boolean(required=True, example=True),
            "message": fields.String(
                required=True, example="All files deleted and database cleared."
            ),
            "summary": fields.Nested(reset_summary),
            "removed": fields.List(fields.String),
            "errors": fields.List(fields.Nested(minio_error_item)),
        },
    )

    return {
        "error_response": error_response,
        "delete_single_response": delete_single_response,
        "delete_many_request": delete_many_request,
        "delete_many_response": delete_many_response,
        "reset_response": reset_response,
    }
