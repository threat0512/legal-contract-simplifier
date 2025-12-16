from flask import current_app, request
from flask_restx import Namespace, Resource

from app.db import db
from app.db.files_table import File
from app.model.delete_models import register_delete_models
from app.utils.logger import get_logger

# Create namespace and register models
delete_ns = Namespace("delete", description="File deletion operations")
models = register_delete_models(delete_ns)
logger = get_logger(__name__)


# Helper to get the MinIO service from the app context
def get_minio_service():
    if not current_app.minio_service:
        delete_ns.abort(503, "MinIO service is unavailable. Please check the server configuration.")
    return current_app.minio_service


@delete_ns.route("/pdf/<string:file_id>")
@delete_ns.param("file_id", "The unique identifier for the file.")
class DeleteSinglePDF(Resource):
    @delete_ns.doc("delete_pdf_by_id")
    @delete_ns.response(200, "Success", models["delete_single_response"])
    @delete_ns.response(404, "File Not Found", models["error_response"])
    @delete_ns.response(500, "Server Error", models["error_response"])
    def delete(self, file_id: str):
        """Delete a single PDF by its database ID."""
        minio_service = get_minio_service()
        file_record = db.session.get(File, file_id)
        if not file_record:
            delete_ns.abort(404, "File not found in the database.")

        try:
            result = minio_service.delete_object(file_record.path)
            if file_record.path in result["removed"]:
                db.session.delete(file_record)
                db.session.commit()
                return {
                    "success": True,
                    "message": "Deleted the PDF",
                    "data": {"file_id": file_id, "object_name": file_record.path},
                }, 200
            else:
                # If MinIO fails but DB record exists, it's an inconsistency. Log it.
                logger.error(
                    f"Inconsistency: Could not delete {file_record.path} from MinIO "
                    f"for DB ID {file_id}."
                )
                delete_ns.abort(
                    500, "Failed to delete file from storage, but database record exists."
                )

        except Exception as e:
            db.session.rollback()
            delete_ns.abort(500, f"An error occurred during deletion: {str(e)}")


@delete_ns.route("/pdfs")
class DeleteMultiplePDFs(Resource):
    @delete_ns.doc("delete_pdfs_by_ids")
    @delete_ns.expect(models["delete_many_request"], validate=True)
    @delete_ns.response(200, "Success", models["delete_many_response"])
    @delete_ns.response(400, "Validation Error", models["error_response"])
    @delete_ns.response(500, "Server Error", models["error_response"])
    def delete(self):
        """Delete multiple PDFs by a list of database IDs."""
        minio_service = get_minio_service()
        ids = request.get_json()["ids"]
        if not ids:
            return {"success": True, "message": "Nothing to delete, empty ID list provided."}, 200

        try:
            rows = File.query.filter(File.id.in_(ids)).all()
            if not rows:
                return {"success": True, "message": "No matching files found to delete."}, 200

            path_to_id = {r.path: r.id for r in rows if r.path}
            paths = list(path_to_id.keys())

            result = minio_service.delete_object_many(paths)
            removed_paths = set(result["removed"])
            removed_ids = [path_to_id[p] for p in removed_paths if p in path_to_id]

            db_deleted_count = 0
            if removed_ids:
                db_deleted_count = (
                    db.session.query(File)
                    .filter(File.id.in_(removed_ids))
                    .delete(synchronize_session=False)
                )
                db.session.commit()

            return {
                "success": True,
                "message": "PDFs delete completed",
                "summary": {
                    "requested": len(ids),
                    "minio_removed_count": len(removed_paths),
                    "db_deleted_rows": db_deleted_count,
                },
                "removed_ids": removed_ids,
                "errors": result["errors"],
            }, 200

        except Exception as e:
            db.session.rollback()
            delete_ns.abort(500, f"An error occurred during bulk deletion: {str(e)}")


@delete_ns.route("/reset")
class ResetAllData(Resource):
    @delete_ns.doc("reset_all_data")
    @delete_ns.response(200, "Success", models["reset_response"])
    @delete_ns.response(500, "Server Error", models["error_response"])
    def delete(self):
        """Delete ALL files from MinIO and clear the files table in the database."""
        minio_service = get_minio_service()
        try:
            result = minio_service.delete_all()
            db_deleted_count = db.session.query(File).delete(synchronize_session=False)
            db.session.commit()

            return {
                "success": True,
                "message": "All files deleted and database cleared.",
                "summary": {
                    "minio_removed_count": len(result["removed"]),
                    "minio_error_count": len(result["errors"]),
                    "db_deleted_rows": db_deleted_count,
                },
                "removed": result["removed"],
                "errors": result["errors"],
            }, 200
        except Exception as e:
            db.session.rollback()
            delete_ns.abort(500, f"Failed to reset data: {str(e)}")
