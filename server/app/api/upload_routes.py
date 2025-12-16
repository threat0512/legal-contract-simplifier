import io

from common.enums import MimeType
from flask import current_app, request, send_file
from flask_restx import Namespace, Resource
from werkzeug.utils import secure_filename

from app.db import db
from app.db.files_table import File
from app.model.upload_models import register_upload_models
from app.service.pdf_service import PdfService
from app.service.zip_service import ZipService
from app.utils.logger import get_logger

# Create namespace and register models
upload_ns = Namespace("upload", description="File upload operations")
logger = get_logger(__name__)
models = register_upload_models(upload_ns)


# Helper to get the MinIO service from the app context
def get_minio_service():
    if not current_app.minio_service:
        upload_ns.abort(503, "MinIO service is unavailable. Please check the server configuration.")
    return current_app.minio_service


@upload_ns.route("/generate-url")
class GenerateUploadURL(Resource):
    @upload_ns.doc("generate_presigned_url")
    @upload_ns.expect(models["generate_url_request"], validate=True)
    @upload_ns.response(200, "Success", models["generate_url_response"])
    @upload_ns.response(400, "Validation Error", models["error_response"])
    @upload_ns.response(500, "Server Error", models["error_response"])
    def post(self):
        """Generate a presigned URL for direct client-side file upload."""
        logger.info("Generating presigned URL for upload...")
        minio_service = get_minio_service()
        data = request.get_json()
        filename = secure_filename(data["filename"])

        if not filename.lower().endswith((".pdf", ".zip")):
            upload_ns.abort(400, "File type not allowed. Only .pdf and .zip are supported.")

        try:
            object_name = minio_service.generate_object_name(filename)
            presigned_url = minio_service.generate_presigned_put_url(object_name)
            return {
                "success": True,
                "data": {"object_name": object_name, "presigned_url": presigned_url},
            }, 200
        except Exception as e:
            upload_ns.abort(500, f"Failed to generate presigned URL: {str(e)}")


@upload_ns.route("/confirm")
class ConfirmUpload(Resource):
    @upload_ns.doc("confirm_upload")
    @upload_ns.expect(models["confirm_upload_request"], validate=True)
    @upload_ns.response(200, "Success", models["confirm_upload_response"])
    @upload_ns.response(400, "Validation Error", models["error_response"])
    @upload_ns.response(500, "Server Error", models["error_response"])
    def post(self):
        """Confirm uploads, process files from MinIO, and save records to the database."""
        minio_service = get_minio_service()
        zip_service = ZipService()
        uploads = request.get_json()["uploads"]

        processed_files = []  # Track all processed files for response

        for upload in uploads:
            object_name = upload.get("object_name")
            original_filename = upload.get("original_filename")
            print(f"Processing upload: {object_name} ({original_filename})")

            if not object_name or not original_filename:
                print(f"Invalid upload entry: {upload}")
                continue  # Skip malformed entries

            try:
                if not minio_service.check_object_exists(object_name):
                    print(f"Confirmed object {object_name} not found in MinIO. Skipping.")
                    continue

                if original_filename.lower().endswith(".zip"):
                    print(f"Extracting PDFs from ZIP: {object_name}")
                    # Download ZIP from MinIO
                    zip_bytes = minio_service.get_object(object_name)
                    pdf_files = zip_service.extract_pdfs(zip_bytes)

                    if not pdf_files:
                        print(f"No PDFs found in ZIP {object_name}. Deleting ZIP.")
                        minio_service.delete_object(object_name)
                        continue

                    # Process each extracted PDF
                    for pdf_filename, pdf_bytes in pdf_files:
                        new_object_name = minio_service.generate_object_name(pdf_filename)
                        minio_service.put_object(new_object_name, pdf_bytes, MimeType.PDF.value)
                        file_record = File(
                            name=pdf_filename,
                            path=new_object_name,
                            size=len(pdf_bytes),
                            mime_type=MimeType.PDF,
                        )
                        db.session.add(file_record)

                        file_result = PdfService.process_single_pdf(pdf_bytes, pdf_filename)

                        csv_file_record = File(
                            name=file_result["csv"]["object_name"].split("/")[-1],
                            path=file_result["csv"]["object_name"],
                            size=file_result["csv"]["size"],
                            mime_type=MimeType.CSV,
                            parent_id=file_record.id,
                        )
                        db.session.add(csv_file_record)

                        excel_file_record = File(
                            name=file_result["excel"]["object_name"].split("/")[-1],
                            path=file_result["excel"]["object_name"],
                            size=file_result["excel"]["size"],
                            mime_type=MimeType.XLSX,
                            parent_id=file_record.id,
                        )
                        db.session.add(excel_file_record)

                        # Add to processed files list
                        processed_files.append(
                            {
                                "filename": pdf_filename,
                                "object_name": new_object_name,
                                "size": len(pdf_bytes),
                                "mime_type": MimeType.PDF.value,
                                "presigned_urls": file_result,
                                "csv_file_id": csv_file_record.id,
                                "excel_file_id": excel_file_record.id,
                            }
                        )

                    minio_service.delete_object(object_name)  # Clean up original ZIP

                elif original_filename.lower().endswith(".pdf"):
                    print(f"Processing single PDF: {object_name}")
                    # Download PDF from MinIO
                    try:
                        pdf_bytes = minio_service.get_object(object_name)
                    except Exception as e:
                        print(f"Failed to download {object_name} from MinIO: {e}")
                        continue

                    # Use the original filename for processing
                    pdf_filename = original_filename

                    # Optionally create DB record here (was commented out previously)
                    file_record = File(
                        name=original_filename,
                        path=object_name,
                        size=upload.get("file_size"),
                        mime_type=MimeType.PDF,
                    )
                    db.session.add(file_record)

                    # Add to processed files list
                    file_result = PdfService.process_single_pdf(pdf_bytes, pdf_filename)

                    csv_file_record = File(
                        name=file_result["csv"]["object_name"].split("/")[-1],
                        path=file_result["csv"]["object_name"],
                        size=file_result["csv"]["size"],
                        mime_type=MimeType.CSV,
                        parent_id=file_record.id,
                    )
                    db.session.add(csv_file_record)

                    excel_file_record = File(
                        name=file_result["excel"]["object_name"].split("/")[-1],
                        path=file_result["excel"]["object_name"],
                        size=file_result["excel"]["size"],
                        mime_type=MimeType.XLSX,
                        parent_id=file_record.id,
                    )
                    db.session.add(excel_file_record)

                    processed_files.append(
                        {
                            "filename": original_filename,
                            "object_name": object_name,
                            "size": upload.get("file_size"),
                            "mime_type": MimeType.PDF.value,
                            "presigned_urls": file_result,
                            "csv_file_id": csv_file_record.id,
                            "excel_file_id": excel_file_record.id,
                        }
                    )
                db.session.commit()

            except Exception as e:
                db.session.rollback()
                logger.error(f"Failed to process upload for {object_name}: {str(e)}")
                continue  # Continue to the next file
        logger.info(f"Processed files: {processed_files}")
        return {
            "success": True,
            "message": "Uploads processed successfully.",
            "processed_files": processed_files,
        }, 200


@upload_ns.route("/download/<string:object_name>")
class DownloadFile(Resource):
    @upload_ns.doc("download_file")
    @upload_ns.response(200, "Success")
    @upload_ns.response(404, "File Not Found", models["error_response"])
    @upload_ns.response(500, "Server Error", models["error_response"])
    def get(self, object_name):
        minio_service = get_minio_service()

        try:
            # Check if file exists first
            prefix = "pdfs/"
            object_name = prefix + object_name
            if not minio_service.check_object_exists(object_name):
                upload_ns.abort(404, f"File {object_name} not found")

            # Get file bytes from MinIO
            file_bytes = minio_service.get_object(object_name)
            logger.info(f"Downloaded {object_name} from MinIO, preparing to send...")

            # Get the original filename from database if possible
            file_record = File.query.filter_by(path=object_name).first()
            filename = file_record.name if file_record else object_name

            # Create BytesIO object
            file_stream = io.BytesIO(file_bytes)

            # Return file with proper headers
            return send_file(
                file_stream, download_name=filename, as_attachment=True, mimetype="application/pdf"
            )

        except Exception as e:
            upload_ns.abort(500, f"Failed to download file: {str(e)}")


@upload_ns.route("/download-csv/<string:object_name>")
class DownloadCSVFile(Resource):
    @upload_ns.doc("download_csv_file")
    @upload_ns.response(200, "Success - CSV file download")
    @upload_ns.response(404, "File Not Found", models["error_response"])
    @upload_ns.response(500, "Server Error", models["error_response"])
    def get(self, object_name):
        """Download a CSV file from MinIO csv/ directory."""
        minio_service = get_minio_service()

        try:
            if not object_name.startswith("csv/"):
                object_name = f"csv/{object_name}"

            if not minio_service.check_object_exists(object_name):
                upload_ns.abort(404, f"CSV file {object_name} not found")

            file_bytes = minio_service.get_object(object_name)
            logger.info(f"Downloaded CSV {object_name} from MinIO, preparing to send...")

            filename = object_name.split("/")[-1]

            file_stream = io.BytesIO(file_bytes)

            return send_file(
                file_stream, download_name=filename, as_attachment=True, mimetype="text/csv"
            )

        except Exception as e:
            upload_ns.abort(500, f"Failed to download CSV file: {str(e)}")


@upload_ns.route("/download-xlsx/<string:object_name>")
class DownloadExcelFile(Resource):
    @upload_ns.doc("download_excel_file")
    @upload_ns.response(200, "Success - Excel file download")
    @upload_ns.response(404, "File Not Found", models["error_response"])
    @upload_ns.response(500, "Server Error", models["error_response"])
    def get(self, object_name):
        minio_service = get_minio_service()

        try:
            if not object_name.startswith("xlsx/"):
                object_name = f"xlsx/{object_name}"

            if not minio_service.check_object_exists(object_name):
                upload_ns.abort(404, f"Excel file {object_name} not found")

            file_bytes = minio_service.get_object(object_name)

            filename = object_name.split("/")[-1]

            file_stream = io.BytesIO(file_bytes)

            return send_file(
                file_stream,
                download_name=filename,
                as_attachment=True,
                mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

        except Exception as e:
            upload_ns.abort(500, f"Failed to download Excel file: {str(e)}")


@upload_ns.route("/getdocuments")
class GetDocuments(Resource):
    @upload_ns.doc("get_documents")
    @upload_ns.response(200, "Success", models["get_documents_response"])
    @upload_ns.response(500, "Server Error", models["error_response"])
    def get(self):
        """Get all uploaded documents from the database."""
        try:
            # Query all files from the database
            files = File.query.all()

            # Convert to frontend format
            documents = []
            for file in files:
                documents.append(
                    {
                        "id": file.id,  # Already a string from BaseModel
                        "filename": file.name,
                        "uploadDate": file.created_at.isoformat(),
                        "status": "Complete",  # All stored files are complete
                        "size": f"{(file.size / (1024 * 1024)):.1f} MB",
                        "mime_type": file.mime_type.value if file.mime_type else "application/pdf",
                    }
                )

            return {"success": True, "documents": documents}, 200

        except Exception as e:
            upload_ns.abort(500, f"Failed to fetch documents: {str(e)}")
