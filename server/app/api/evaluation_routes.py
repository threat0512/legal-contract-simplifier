import io
import json

import pandas as pd
from flask import Response, current_app, send_file, stream_with_context
from flask_restx import Namespace, Resource
from werkzeug.datastructures import FileStorage

from app.model.evaluationlab_models import register_evaluationlab_models
from app.service.evaluation_streaming_service import EvaluationStreamingService

evaluation_ns = Namespace("evaluation", description="Evaluation Lab Operations")

# Register models
models = register_evaluationlab_models(evaluation_ns)

# File upload parser
upload_parser = evaluation_ns.parser()
upload_parser.add_argument(
    "file",
    type=FileStorage,
    location="files",
    required=True,
    help="CSV or XLSX file with classifications to evaluate",
)
upload_parser.add_argument(
    "custom_criteria",
    type=str,
    location="form",
    required=False,
    help="JSON array of custom evaluation criteria (optional)",
)

# Download format parser
download_parser = evaluation_ns.parser()
download_parser.add_argument(
    "format",
    type=str,
    location="args",
    required=False,
    default="csv",
    help="Download format: csv, xlsx, or txt",
    choices=["csv", "xlsx", "txt"],
)


@evaluation_ns.route("/models")
class EvaluatorModelList(Resource):
    @evaluation_ns.doc("list_evaluator_models")
    @evaluation_ns.response(200, "Success", [models["evaluator_model"]])
    @evaluation_ns.response(500, "Error", models["error_response"])
    def get(self):
        """List all available evaluator models"""
        if not hasattr(current_app, "evaluator_registry"):
            evaluation_ns.abort(500, "Evaluator registry not initialized")

        model_list = current_app.evaluator_registry.list()
        return [{"id": m.id, "name": m.name, "description": m.description} for m in model_list], 200


@evaluation_ns.route("/evaluate")
class EvaluateCSV(Resource):
    @evaluation_ns.doc("evaluate_csv_classifications")
    @evaluation_ns.expect(upload_parser)
    @evaluation_ns.response(200, "Success", models["evaluation_preview_response"])
    @evaluation_ns.response(400, "Validation error", models["error_response"])
    @evaluation_ns.response(503, "Service unavailable", models["error_response"])
    def post(self):
        """
        Upload a CSV or XLSX file with classifications and get evaluation results.

        Set stream=true (default) for row-by-row Server-Sent Events streaming.
        Set stream=false for legacy batch processing (may timeout on large files).
        """
        if not hasattr(current_app, "evaluator_registry"):
            evaluation_ns.abort(503, "Evaluator registry not initialized")

        if not current_app.minio_service:
            evaluation_ns.abort(503, "MinIO service not available")

        args = upload_parser.parse_args()
        file: FileStorage = args["file"]
        custom_criteria_json: str = args.get("custom_criteria")

        if not file or file.filename == "":
            evaluation_ns.abort(400, "No file provided")

        # Accept both CSV and XLSX files
        file_lower = file.filename.lower()
        if not (
            file_lower.endswith(".csv")
            or file_lower.endswith(".xlsx")
            or file_lower.endswith(".xls")
        ):
            evaluation_ns.abort(400, "File must be a CSV or XLSX file")

        # Parse custom criteria if provided
        custom_criteria = None
        if custom_criteria_json:
            try:
                custom_criteria = json.loads(custom_criteria_json)
                if not isinstance(custom_criteria, list):
                    evaluation_ns.abort(400, "custom_criteria must be a JSON array")
                if not all(isinstance(c, str) for c in custom_criteria):
                    evaluation_ns.abort(400, "All custom criteria must be strings")
            except json.JSONDecodeError:
                evaluation_ns.abort(400, "Invalid JSON in custom_criteria")

        return self._handle_streaming(file, custom_criteria)

    def _handle_streaming(self, file: FileStorage, custom_criteria: list[str] | None):
        """Handle streaming with model-first processing AND real-time result updates."""
        from app.db import db

        streaming_service = EvaluationStreamingService(
            evaluator_registry=current_app.evaluator_registry,
            prompt_registry=current_app.evaluation_prompt_registry,
            ollama_client=current_app.ollama_client,
            minio_service=current_app.minio_service,
            db=db,
        )

        # Parse file
        try:
            file_content = file.read()
            input_df = streaming_service.parse_file(file.filename, file_content)
        except ValueError as err:
            evaluation_ns.abort(400, str(err))

        # Create job
        job_id = streaming_service.create_job(file.filename, len(input_df), custom_criteria)

        # Prepare all row data upfront
        all_row_data = [
            {
                "contract_name": str(row["Contract Name"]),
                "sentence": str(row["Contract Extracted Sentences"]),
                "predicted_label": str(row["Predicted Label"]),
                "predicted_rationale": str(row["Predicted Rationale"]),
            }
            for _, row in input_df.iterrows()
        ]

        def generate():
            """Generator function for SSE streaming with live results."""
            evaluator_models = current_app.evaluator_registry.list()
            results_by_model = {}

            try:
                # Send job_id first
                yield f"data: {json.dumps({'type': 'job_id', 'job_id': job_id, 'total_models': len(evaluator_models)})}\n\n"  # noqa: E501

                total_operations = len(all_row_data) * len(evaluator_models)
                current_operation = 0

                # Process ALL rows with ONE model before switching
                for model_idx, model_spec in enumerate(evaluator_models):
                    print(f"\n{'=' * 60}")
                    print(
                        f"Processing with {model_spec.name} ({model_idx + 1}/{len(evaluator_models)})"  # noqa: E501
                    )
                    print(f"{'=' * 60}")

                    model_results = []

                    # Process every row with this model
                    for row_idx, row_data in enumerate(all_row_data):
                        result = streaming_service.process_single_row_single_model(
                            job_id=job_id,
                            row_index=row_idx,
                            row_data=row_data,
                            model_spec=model_spec,
                            custom_criteria=custom_criteria,
                        )

                        model_results.append(result)
                        current_operation += 1

                        # Batched DB update
                        if (row_idx + 1) % streaming_service.DB_UPDATE_BATCH_SIZE == 0:
                            streaming_service._update_job_progress(
                                job_id, current_operation, model_idx
                            )

                        # NEW: Send individual row result to frontend
                        row_result_data = {
                            "type": "row_result",
                            "row_index": row_idx,
                            "model_name": model_spec.name,
                            "model_index": model_idx,
                            "sentence": row_data["sentence"],
                            "classification": row_data["predicted_label"],
                            "predicted_class_evaluation": result.get(
                                "predicted_class_evaluation", False
                            ),
                            "status": result.get("status", "success"),
                        }
                        yield f"data: {json.dumps(row_result_data)}\n\n"

                        # Send progress update
                        progress_data = {
                            "type": "progress",
                            "current": current_operation,
                            "total": total_operations,
                            "current_model": model_spec.name,
                            "model_index": model_idx + 1,
                            "total_models": len(evaluator_models),
                            "row": row_idx + 1,
                            "total_rows": len(all_row_data),
                        }
                        yield f"data: {json.dumps(progress_data)}\n\n"

                    # Store results for this model
                    results_by_model[model_spec.name] = model_results

                    # Final update after completing this model
                    streaming_service._update_job_progress(job_id, current_operation, model_idx + 1)

                # Finalize job and save to MinIO
                final_data = streaming_service.finalize_job(
                    job_id, all_row_data, results_by_model, custom_criteria
                )
                final_data["type"] = "complete"
                yield f"data: {json.dumps(final_data)}\n\n"

            except Exception as e:
                error_data = {
                    "type": "error",
                    "message": str(e),
                    "job_id": job_id,
                }
                yield f"data: {json.dumps(error_data)}\n\n"
                streaming_service.mark_job_failed(job_id, str(e))

        return Response(
            stream_with_context(generate()),
            mimetype="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )


@evaluation_ns.route("/download")
class DownloadEvaluationCSV(Resource):
    @evaluation_ns.doc("download_evaluation_results")
    @evaluation_ns.expect(download_parser)
    @evaluation_ns.response(200, "Success - File download")
    @evaluation_ns.response(404, "Not found", models["error_response"])
    @evaluation_ns.response(503, "Service unavailable", models["error_response"])
    def get(self):
        """
        Download the latest evaluation results in CSV, XLSX, or TXT format.

        Query parameters:
        - format: csv (default), xlsx, or txt
        """
        if not current_app.minio_service:
            evaluation_ns.abort(503, "MinIO service not available")

        args = download_parser.parse_args()
        download_format = args.get("format", "csv").lower()

        try:
            object_name = "evaluation-results/latest_evaluation.csv"

            if not current_app.minio_service.file_exists(object_name):
                evaluation_ns.abort(404, "No eval result available. Please run /evaluate first.")

            file_data = current_app.minio_service.download_file(object_name)
            df = pd.read_csv(io.BytesIO(file_data))

            if download_format == "csv":
                file_stream = io.BytesIO(file_data)
                file_stream.seek(0)
                return send_file(
                    file_stream,
                    mimetype="text/csv",
                    as_attachment=True,
                    download_name="evaluation_results.csv",
                )

            elif download_format == "xlsx":
                excel_buffer = io.BytesIO()
                df.to_excel(excel_buffer, index=False, engine="openpyxl")
                excel_buffer.seek(0)
                return send_file(
                    excel_buffer,
                    mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    as_attachment=True,
                    download_name="evaluation_results.xlsx",
                )

            elif download_format == "txt":
                file_stream = io.BytesIO(file_data)
                file_stream.seek(0)
                return send_file(
                    file_stream,
                    mimetype="text/plain",
                    as_attachment=True,
                    download_name="evaluation_results.txt",
                )

            else:
                evaluation_ns.abort(400, f"Unsupported format: {download_format}")

        except Exception as e:
            import traceback

            traceback.print_exc()
            evaluation_ns.abort(500, f"Error downloading file: {str(e)}")


@evaluation_ns.route("/job/<string:job_id>")
class JobStatusResource(Resource):
    @evaluation_ns.doc("get_evaluation_job_status")
    def get(self, job_id):
        """Get the status of an Evaluation Lab job."""
        from app.db import db
        from app.service.evaluation_streaming_service import EvaluationStreamingService

        if not current_app.minio_service:
            evaluation_ns.abort(503, "MinIO service not available")

        streaming_service = EvaluationStreamingService(
            evaluator_registry=current_app.evaluator_registry,
            prompt_registry=current_app.evaluation_prompt_registry,
            ollama_client=current_app.ollama_client,
            minio_service=current_app.minio_service,
            db=db,
        )

        status = streaming_service.get_job_status(job_id)
        if not status:
            evaluation_ns.abort(404, f"Job {job_id} not found")

        return {"success": True, "job": status}, 200


@evaluation_ns.route("/criteria")
class EvaluationCriteria(Resource):
    @evaluation_ns.doc("get_evaluation_criteria")
    @evaluation_ns.response(200, "Success", models["evaluation_criteria_response"])
    def get(self):
        """Get the list of standard evaluation criteria."""
        return {
            "standard_criteria": [
                "Grammar",
                "Word Choice",
                "Cohesion",
                "Conciseness",
                "Completeness",
                "Correctness",
                "Clarity",
            ],
            "description": (
                "These criteria are evaluated for every classification. "
                "You can add custom criteria via the evaluate endpoint."
            ),
        }, 200
