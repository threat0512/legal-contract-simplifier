"""Streaming service for Evaluation Lab that processes all rows with one model before switching."""

import io
import json
import time
from datetime import datetime, timedelta
from typing import Any

import pandas as pd

from app.service.evaluation_service import EvaluationService


class EvaluationStreamingService(EvaluationService):
    """Streaming service optimized to minimize model switching."""

    # Configuration constants
    DB_UPDATE_BATCH_SIZE = 10  # Update database every N rows
    MAX_RETRIES = 3
    RETRY_DELAY = 1

    def __init__(self, evaluator_registry, prompt_registry, ollama_client, minio_service, db):
        super().__init__(evaluator_registry, prompt_registry, ollama_client)
        self.minio_service = minio_service
        self.db = db

    def create_job(
        self, filename: str, total_rows: int, custom_criteria: list[str] | None = None
    ) -> str:
        """Create a job record in the database for tracking progress."""
        from app.db.evaluation_jobs import EvaluationJob

        job = EvaluationJob(
            filename=filename,
            total_rows=total_rows,
            processed_rows=0,
            total_models=len(self.evaluator_registry.list()),
            current_model_index=0,
            status="processing",
            custom_criteria=json.dumps(custom_criteria) if custom_criteria else None,
        )
        self.db.session.add(job)
        self.db.session.commit()
        return job.id

    def process_single_row_single_model(
        self,
        job_id: str,
        row_index: int,
        row_data: dict[str, str],
        model_spec,
        custom_criteria: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Process a single row with a SINGLE model (with retry logic).

        Returns:
            dict with evaluation results for this model
        """
        # Retry loop for LLM inference
        last_error = None
        for attempt in range(self.MAX_RETRIES):
            try:
                evaluation = self.generate_evaluation(
                    model_id=model_spec.id,
                    contract_name=row_data["contract_name"],
                    sentence=row_data["sentence"],
                    predicted_label=row_data["predicted_label"],
                    predicted_rationale=row_data["predicted_rationale"],
                    custom_criteria=custom_criteria,
                )

                return {
                    "predicted_class_evaluation": evaluation["predicted_class_evaluation"],
                    "standard_criteria": evaluation["standard_criteria"],
                    "custom_criteria": evaluation.get("custom_criteria", {}),
                    "status": "success",
                }

            except Exception as e:
                last_error = e
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY * (attempt + 1))
                    print(
                        f"Retry {attempt + 1}/{self.MAX_RETRIES} for row {row_index}, model {model_spec.name}: {str(e)}"  # noqa: E501
                    )

        # All retries exhausted
        print(
            f"Error processing row {row_index} with {model_spec.name} after {self.MAX_RETRIES} attempts: {last_error}"  # noqa: E501
        )
        return {
            "predicted_class_evaluation": False,
            "standard_criteria": {c: False for c in self.STANDARD_CRITERIA},
            "custom_criteria": {c: False for c in (custom_criteria or [])},
            "status": "error",
            "error": str(last_error),
        }

    def _update_job_progress(self, job_id: str, processed_rows: int, current_model_index: int):
        """Update job progress in database (batched commits)."""
        from app.db.evaluation_jobs import EvaluationJob

        job = EvaluationJob.query.get(job_id)
        if job:
            job.processed_rows = processed_rows
            job.current_model_index = current_model_index
            job.updated_at = datetime.utcnow()
            self.db.session.commit()

    def finalize_job(
        self,
        job_id: str,
        all_row_data: list[dict],
        results_by_model: dict[str, list[dict]],
        custom_criteria: list[str] | None = None,
    ) -> dict:
        """
        Finalize the job by building complete DataFrame and saving to MinIO.

        Args:
            all_row_data: List of original row data dictionaries
            results_by_model: Dict mapping model_name -> list of evaluation results
        """
        from app.db.evaluation_jobs import EvaluationJob

        # Build DataFrame from results
        evaluator_models = self.evaluator_registry.list()
        rows = []

        for idx, row_data in enumerate(all_row_data):
            row_dict = {
                "Contract Name": row_data["contract_name"],
                "Contract Extracted Sentences": row_data["sentence"],
                "Predicted Label": row_data["predicted_label"],
                "Predicted Rationale": row_data["predicted_rationale"],
            }

            # Add results from each model
            for model_spec in evaluator_models:
                model_name = model_spec.name
                model_results = (
                    results_by_model.get(model_name, [])[idx]
                    if idx < len(results_by_model.get(model_name, []))
                    else {}
                )

                # Add predicted class evaluation
                row_dict[f"Model {model_name} - Predicted Class Evaluation"] = model_results.get(
                    "predicted_class_evaluation", False
                )

                # Add standard criteria
                for criterion in self.STANDARD_CRITERIA:
                    criterion_display = criterion.replace("_", " ").title()
                    row_dict[f"Model {model_name} - {criterion_display}"] = model_results.get(
                        "standard_criteria", {}
                    ).get(criterion, False)

                # Add custom criteria
                if custom_criteria:
                    for criterion in custom_criteria:
                        row_dict[f"Model {model_name} - {criterion}"] = model_results.get(
                            "custom_criteria", {}
                        ).get(criterion, False)

            rows.append(row_dict)

        df = pd.DataFrame(rows)

        # Convert boolean to Yes/No
        for col in df.columns:
            if col.startswith("Model ") and " - " in col:
                df[col] = df[col].map({True: "Yes", False: "No", None: "N/A"})

        # Save as CSV
        csv_buffer = io.StringIO()
        df.to_csv(csv_buffer, index=False, encoding="utf-8-sig")
        csv_bytes = csv_buffer.getvalue().encode("utf-8-sig")

        csv_object_name = f"evaluation-results/{job_id}_results.csv"
        self.minio_service.put_object(csv_object_name, csv_bytes, "text/csv")

        csv_download_url = self.minio_service.client.presigned_get_object(
            self.minio_service.bucket_name,
            csv_object_name,
            expires=timedelta(hours=24),
        )

        # Save as Excel
        excel_buffer = io.BytesIO()
        df.to_excel(excel_buffer, index=False, engine="openpyxl")
        excel_bytes = excel_buffer.getvalue()

        excel_object_name = f"evaluation-results/{job_id}_results.xlsx"
        self.minio_service.put_object(
            excel_object_name,
            excel_bytes,
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

        excel_download_url = self.minio_service.client.presigned_get_object(
            self.minio_service.bucket_name,
            excel_object_name,
            expires=timedelta(hours=24),
        )

        # Update job status
        job = EvaluationJob.query.get(job_id)
        if job:
            job.status = "completed"
            job.csv_path = csv_object_name
            job.excel_path = excel_object_name
            self.db.session.commit()

        total_processed = sum(len(results) for results in results_by_model.values())
        total_errors = sum(
            sum(1 for r in results if r.get("status") == "error")
            for results in results_by_model.values()
        )

        return {
            "job_id": job_id,
            "csv_download_url": csv_download_url,
            "excel_download_url": excel_download_url,
            "total_processed": total_processed,
            "total_errors": total_errors,
        }

    def mark_job_failed(self, job_id: str, error_message: str):
        """Mark a job as failed with an error message."""
        from app.db.evaluation_jobs import EvaluationJob

        job = EvaluationJob.query.get(job_id)
        if job:
            job.status = "failed"
            job.error_message = error_message
            job.updated_at = datetime.utcnow()
            self.db.session.commit()

    def get_job_status(self, job_id: str) -> dict:
        """Get current status of a job."""
        from app.db.evaluation_jobs import EvaluationJob

        job = EvaluationJob.query.get(job_id)
        if not job:
            return None

        return {
            "job_id": job.id,
            "filename": job.filename,
            "status": job.status,
            "total_rows": job.total_rows,
            "processed_rows": job.processed_rows,
            "total_models": job.total_models,
            "current_model_index": job.current_model_index,
            "progress_percentage": int((job.processed_rows / job.total_rows) * 100)
            if job.total_rows > 0
            else 0,
            "csv_path": job.csv_path,
            "excel_path": job.excel_path,
            "created_at": job.created_at.isoformat(),
            "updated_at": job.updated_at.isoformat(),
        }
