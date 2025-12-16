"""Streaming service for Prompt Lab that processes sentences row-by-row with CSV formatting."""

import io
import re
import time
from datetime import datetime, timedelta

import pandas as pd

from app.service.promptlab_service import PromptLabService
from app.utils.logger import get_logger


class PromptLabStreamingService(PromptLabService):
    """Streaming service that processes sentences one at a time with CSV-formatted output."""

    # Configuration constants
    DB_UPDATE_BATCH_SIZE = 10  # Update database every N rows
    MAX_RETRIES = 3  # Max retry attempts for LLM calls
    RETRY_DELAY = 1  # Seconds to wait between retries

    def __init__(
        self, ollama_client, model_registry, prompt_registry, agent_registry, minio_service, db
    ):
        super().__init__(ollama_client, model_registry, prompt_registry, agent_registry)
        self.minio_service = minio_service
        self.db = db
        self.logger = get_logger(__name__)

    def create_job(self, filename: str, total_rows: int) -> str:
        """Create a job record in the database for tracking progress."""
        from app.db.promptlab_jobs import PromptLabJob

        job = PromptLabJob(
            filename=filename,
            total_rows=total_rows,
            processed_rows=0,
            status="processing",
        )
        self.db.session.add(job)
        self.db.session.commit()
        return job.id

    def _build_csv_prompt_for_sentence(
        self,
        sentence: str,
        line_order: int,
        agent_name: str = None,
        agent_description: str = None,
        custom_prompt: str = None,
    ) -> tuple[str, str]:
        """Build ultra-strict CSV-formatted prompts to force clean output."""
        if custom_prompt:
            system = (
                "You are a contract analyst. Output ONLY in the exact format shown. "
                "No explanations. No extra text. Just the CSV line."
            )

            user = f"""{custom_prompt}

Analyze: "{sentence}"

OUTPUT FORMAT (copy this EXACTLY):
{line_order},Ambiguous,brief reason here

OR

{line_order},Unambiguous,brief reason here

RULES:
- Just ONE line
- NO "---CSV START---" markers
- NO "Let's break down"
- NO extra commentary
- Rationale: 15 words maximum
- NO commas in rationale"""

        else:
            system = (
                f"You are a {agent_name}. {agent_description}\n\n"
                "Output ONLY in the exact CSV format shown. "
                "No explanations. No markers. Just the single CSV line."
            )

            user = f"""Analyze this sentence for ambiguity: "{sentence}"

OUTPUT FORMAT (copy EXACTLY):
{line_order},Ambiguous,brief reason

OR

{line_order},Unambiguous,brief reason

RULES:
- Output JUST ONE LINE
- NO "---CSV START---" or "---CSV END---"
- NO "Let's break down this contract line"
- NO explanations before or after
- Label: ONLY "Ambiguous" or "Unambiguous"
- Rationale: 5-15 words, NO commas
- Start your response immediately with the line number"""

        return system.strip(), user.strip()

    def _parse_csv_response(self, response: str, line_order: int) -> tuple[str, str]:
        """Parse CSV-formatted response with aggressive cleanup."""
        # Remove CSV markers if present
        response = response.replace("---CSV START---", "").replace("---CSV END---", "")

        # Remove common LLM chattiness
        cleanup_phrases = [
            "Let's break down",
            "Let me analyze",
            "Here's the analysis",
            "Analysis:",
            "Output:",
            "Result:",
            "Here is",
            "The sentence",
        ]

        for phrase in cleanup_phrases:
            response = re.sub(rf"{phrase}[^\n]*\n?", "", response, flags=re.IGNORECASE)

        # Parse the CSV line
        for line in response.splitlines():
            line = line.strip()
            if not line:
                continue

            # Skip obvious explanatory lines
            if any(
                skip in line.lower()
                for skip in ["contract line", "clarity", "simplicity", "break down"]
            ):
                continue

            # Parse CSV format: LineNumber,Label,Rationale
            parts = line.split(",", 2)
            if len(parts) >= 3:
                line_num_str, raw_label, rationale = parts

                # Verify line number
                try:
                    if int(line_num_str.strip()) != line_order:
                        continue
                except ValueError:
                    continue

                # Parse label
                label_lower = raw_label.strip().lower()
                if "ambiguous" in label_lower and "unambiguous" not in label_lower:
                    label = "Ambiguous"
                elif "unambiguous" in label_lower:
                    label = "Unambiguous"
                else:
                    continue

                # Clean rationale
                rationale = rationale.strip()
                # Remove any remaining markers
                rationale = (
                    rationale.replace("---CSV START---", "").replace("---CSV END---", "").strip()
                )
                # Limit length
                words = rationale.split()
                if len(words) > 10:
                    rationale = " ".join(words[:10])

                return label, rationale

        # Fallback: try to find ANY csv-like line with the line number
        csv_pattern = rf"^{line_order}\s*,\s*(ambiguous|unambiguous)\s*,\s*(.+)$"
        for line in response.splitlines():
            match = re.match(csv_pattern, line.strip(), re.IGNORECASE)
            if match:
                label = (
                    "Ambiguous"
                    if "ambiguous" in match.group(1).lower()
                    and "unambiguous" not in match.group(1).lower()
                    else "Unambiguous"
                )
                rationale = match.group(2).strip()
                words = rationale.split()
                if len(words) > 10:
                    rationale = " ".join(words[:10])
                return label, rationale

        # Last resort fallback
        response_lower = response.lower()
        if "ambiguous" in response_lower and "unambiguous" not in response_lower:
            label = "Ambiguous"
        elif "unambiguous" in response_lower:
            label = "Unambiguous"
        else:
            label = "Ambiguous"

        # Try to extract ANY meaningful text as rationale
        lines = [
            line.strip()
            for line in response.splitlines()
            if line.strip() and not line.strip().startswith(str(line_order))
        ]
        rationale = lines[0] if lines else "Analysis provided"

        # Clean up rationale
        rationale = re.sub(
            r"^(the sentence|this|it)\s+(is|contains|has)\s*", "", rationale, flags=re.IGNORECASE
        )
        words = rationale.split()
        if len(words) > 8:
            rationale = " ".join(words[:8])

        return label, rationale

    def process_row(
        self,
        job_id: str,
        row_index: int,
        line_order: int,
        sentence: str,
        agent,
        model,
        contract_name: str,
        custom_prompt: str | None = None,
    ) -> dict:
        """Process a single row with ultra-strict CSV prompts."""
        for attempt in range(self.MAX_RETRIES):
            try:
                # Build CSV-formatted prompts
                if custom_prompt:
                    system_prompt, user_prompt = self._build_csv_prompt_for_sentence(
                        sentence=sentence,
                        line_order=line_order,
                        custom_prompt=custom_prompt,
                    )
                else:
                    system_prompt, user_prompt = self._build_csv_prompt_for_sentence(
                        sentence=sentence,
                        line_order=line_order,
                        agent_name=agent.name,
                        agent_description=agent.description,
                    )

                # Call Ollama with lower temperature for more consistent output
                try:
                    response = self.ollama_client.chat(
                        model=model.id,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        temperature=0.3,  # Lower temperature for consistency
                    )

                    # Extract content
                    if isinstance(response, dict):
                        if "message" in response and isinstance(response["message"], dict):
                            analysis = response["message"]["content"]
                        elif "content" in response:
                            analysis = response["content"]
                        else:
                            self.logger.error(f"Unexpected response structure: {response}")
                            raise ValueError("Cannot extract content from response")
                    elif isinstance(response, str):
                        analysis = response
                    else:
                        raise ValueError(f"Unexpected response type: {type(response)}")

                    analysis = analysis.strip()

                except Exception as api_error:
                    self.logger.error(f"Ollama API error: {api_error}")
                    raise

                # Parse CSV response with aggressive cleanup
                label, rationale = self._parse_csv_response(analysis, line_order)

                # Batched database update
                if (row_index + 1) % self.DB_UPDATE_BATCH_SIZE == 0:
                    self._update_job_progress(job_id, row_index + 1)

                return {
                    "line_order": line_order,
                    "contract_name": contract_name,
                    "sentence": sentence,
                    "label": label,
                    "rationale": rationale,
                    "status": "success",
                }

            except Exception as e:
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY * (attempt + 1))
                    self.logger.warning(
                        f"Retry {attempt + 1}/{self.MAX_RETRIES} for row {row_index}: {str(e)}"
                    )
                else:
                    self.logger.error(
                        f"Error processing row {row_index} after {self.MAX_RETRIES} attempts: {e}"
                    )

        # Return error result
        return {
            "line_order": line_order,
            "contract_name": contract_name,
            "sentence": sentence,
            "label": "Error",
            "rationale": "Processing failed",
            "status": "error",
        }

    def _update_job_progress(self, job_id: str, processed_rows: int):
        """Update job progress in database (batched for performance)."""
        from app.db.promptlab_jobs import PromptLabJob

        job = PromptLabJob.query.get(job_id)
        if job:
            job.processed_rows = processed_rows
            job.updated_at = datetime.utcnow()
            self.db.session.commit()

    def finalize_job(self, job_id: str, results: list[dict], contract_name: str) -> dict:
        """Finalize job and save to MinIO."""
        from app.db.promptlab_jobs import PromptLabJob

        self._update_job_progress(job_id, len(results))

        # Create DataFrame from streamed results
        df = pd.DataFrame(
            [
                {
                    "Contract Name": r.get("contract_name", contract_name),
                    "Contract Extracted Sentences": r["sentence"],
                    "Predicted Label": r["label"],
                    "Predicted Rationale": r["rationale"],
                }
                for r in results
                if r["status"] == "success"
            ]
        )

        # Save to MinIO as CSV
        csv_buffer = io.StringIO()
        df.to_csv(csv_buffer, index=False)
        csv_bytes = csv_buffer.getvalue().encode("utf-8")

        csv_object_name = f"promptlab-results/{job_id}_results.csv"
        self.minio_service.put_object(csv_object_name, csv_bytes, "text/csv")

        csv_download_url = self.minio_service.client.presigned_get_object(
            bucket_name=self.minio_service.bucket_name,
            object_name=csv_object_name,
            expires=timedelta(hours=24),
        )

        # Save as Excel
        excel_buffer = io.BytesIO()
        df.to_excel(excel_buffer, index=False, engine="openpyxl")
        excel_bytes = excel_buffer.getvalue()

        excel_object_name = f"promptlab-results/{job_id}_results.xlsx"
        self.minio_service.put_object(
            excel_object_name,
            excel_bytes,
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

        excel_download_url = self.minio_service.client.presigned_get_object(
            bucket_name=self.minio_service.bucket_name,
            object_name=excel_object_name,
            expires=timedelta(hours=24),
        )

        # Update job status
        job = PromptLabJob.query.get(job_id)
        if job:
            job.status = "completed"
            job.csv_path = csv_object_name
            job.excel_path = excel_object_name
            self.db.session.commit()

        return {
            "job_id": job_id,
            "csv_download_url": csv_download_url,
            "excel_download_url": excel_download_url,
            "total_processed": len([r for r in results if r["status"] == "success"]),
            "total_errors": len([r for r in results if r["status"] == "error"]),
        }

    def mark_job_failed(self, job_id: str, error_message: str):
        """Mark a job as failed."""
        from app.db.promptlab_jobs import PromptLabJob

        job = PromptLabJob.query.get(job_id)
        if job:
            job.status = "failed"
            job.error_message = error_message
            job.updated_at = datetime.utcnow()
            self.db.session.commit()

    def get_job_status(self, job_id: str) -> dict:
        """Get current status of a job."""
        from app.db.promptlab_jobs import PromptLabJob

        job = PromptLabJob.query.get(job_id)
        if not job:
            return None

        return {
            "job_id": job.id,
            "filename": job.filename,
            "status": job.status,
            "total_rows": job.total_rows,
            "processed_rows": job.processed_rows,
            "progress_percentage": int((job.processed_rows / job.total_rows) * 100)
            if job.total_rows > 0
            else 0,
            "csv_path": job.csv_path,
            "excel_path": job.excel_path,
            "error_message": job.error_message,
            "created_at": job.created_at.isoformat(),
            "updated_at": job.updated_at.isoformat(),
        }
