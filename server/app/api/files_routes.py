"""Files API routes for accessing processed files (CSV/Excel)."""

import io

from flask import current_app, send_file
from flask_restx import Namespace, Resource

from app.db.files_table import File

files_ns = Namespace("files", description="File download operations")


def get_minio_service():
    if not current_app.minio_service:
        files_ns.abort(503, "MinIO service is unavailable. Please check the server configuration.")
    return current_app.minio_service


@files_ns.route("/download/<string:file_id>")
class DownloadFileByID(Resource):
    @files_ns.doc("download_file_by_id")
    @files_ns.response(200, "Success - File download")
    @files_ns.response(404, "File Not Found")
    @files_ns.response(500, "Server Error")
    def get(self, file_id):
        """Download a CSV or Excel file by database file ID.

        This endpoint is used by PromptLab to download processed CSV/Excel files.
        It looks up the file path from the database and retrieves it from MinIO.
        """
        minio_service = get_minio_service()

        try:
            file_record = File.query.filter_by(id=file_id).first()

            if not file_record:
                files_ns.abort(404, f"File with ID {file_id} not found in database")

            object_name = file_record.path

            if not minio_service.check_object_exists(object_name):
                files_ns.abort(404, f"File {object_name} not found in MinIO")

            file_bytes = minio_service.get_object(object_name)

            filename = file_record.name
            if filename.endswith(".csv"):
                mimetype = "text/csv"
            elif filename.endswith((".xlsx", ".xls")):
                mimetype = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            else:
                mimetype = "application/octet-stream"

            file_stream = io.BytesIO(file_bytes)

            return send_file(
                file_stream, download_name=filename, as_attachment=True, mimetype=mimetype
            )

        except Exception as e:
            files_ns.abort(500, f"Failed to download file: {str(e)}")
