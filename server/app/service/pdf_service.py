import io
import os
import traceback
from datetime import timedelta

import pymupdf as pdf
from flask import current_app

from app.service.nltk_service import NLTKService
from app.utils.logger import get_logger

try:
    import pandas as pd
except Exception:
    pd = None

# Module-level logger for static methods
logger = get_logger(__name__)


class PdfService:
    @staticmethod
    def process_single_pdf(pdf_bytes: bytes, filename: str) -> str:
        """Args:
            pdf_bytes: PDF file content as bytes
            filename: Original filename of the PDF

        Returns:
            document_id from database"""

        try:
            # Load PDF from bytes
            size_info = f" ({len(pdf_bytes)} bytes)" if pdf_bytes is not None else ""
            logger.info(f"Processing PDF document: {filename}{size_info}")
            pdf_document = pdf.open(stream=pdf_bytes, filetype="pdf")

            # Report number of pages
            try:
                page_count = len(pdf_document)
            except Exception:
                page_count = None
            logger.info(f"Opened PDF; pages: {page_count}")

            # Initialize NLTK service
            logger.info("Initializing NLTK service...")
            nltk_service = NLTKService.get_instance()

            # Extract sentences per-page so we can record page numbers
            sentence_data = []
            global_position = 1  # Start at 1 for human-readable line numbers

            for page_num in range(len(pdf_document)):
                logger.debug(f"Processing page {page_num + 1} of {page_count}")
                page = pdf_document.load_page(page_num)
                page_text = page.get_text()

                # Clean page text and tokenize sentences
                cleaned = nltk_service.clean_text(page_text)
                sentences = nltk_service.tokenize_sentences(cleaned)

                logger.debug(f"  Tokenized {len(sentences)} sentences on page {page_num + 1}")

                for local_pos, sentence in enumerate(sentences):
                    sentence_text = sentence.strip()
                    if not sentence_text:
                        continue
                    words = nltk_service.tokenize_words(sentence_text)
                    sentence_data.append(
                        {
                            "text": sentence_text,
                            "position": global_position,
                            "local_position": local_pos,
                            "page": page_num + 1,  # 1-based page numbering
                            "word_count": len(words),
                            "char_count": len(sentence_text),
                        }
                    )
                    global_position += 1

            logger.info(f"Extracted {len(sentence_data)} sentences from {filename}")

            # Log some metadata for debugging
            if sentence_data:
                total_words = sum(s["word_count"] for s in sentence_data)
                avg_words = total_words / len(sentence_data) if len(sentence_data) > 0 else 0
                logger.info(
                    f"Total words: {total_words}, Average words per sentence: {avg_words:.1f}"
                )
            else:
                logger.warning("No sentences extracted; skipping CSV write.")

            # Write CSV of extracted sentences into MinIO (via current_app.minio_service)
            try:
                base_name = os.path.splitext(filename)[0]
                csv_name = f"{base_name}_sentences.csv"

                # Build a pandas DataFrame (one canonical source for CSV and Excel)
                if pd is None:
                    raise RuntimeError(
                        "pandas is required to generate CSV/Excel but is not installed"
                    )

                rows = [
                    {
                        "Sentence": s["text"].replace("\n", " ").replace("\r", " "),
                        "page": s["page"],
                        "Line Order": s["position"],
                        "local_position": s["local_position"],
                        "word_count": s["word_count"],
                        "char_count": s["char_count"],
                    }
                    for s in sentence_data
                ]

                df = pd.DataFrame(
                    rows,
                    columns=[
                        "Sentence",
                        "page",
                        "Line Order",
                        "local_position",
                        "word_count",
                        "char_count",
                    ],
                )

                try:
                    csv_str = df.to_csv(index=False)
                    csv_bytes = csv_str.encode("utf-8")
                except Exception as e:
                    logger.error(f"Failed to generate CSV from DataFrame: {e}")
                    logger.debug(traceback.format_exc())
                    raise RuntimeError(f"Failed to generate CSV: {e}") from e

                # Attempt to upload to MinIO using current_app.minio_service
                csv_presigned_url = None
                excel_presigned_url = None
                try:
                    minio_service = current_app.minio_service
                except Exception:
                    minio_service = None

                if minio_service:
                    csv_object_name = minio_service.generate_object_name(csv_name, prefix="csv")
                    try:
                        # Upload CSV
                        minio_service.put_object(csv_object_name, csv_bytes, "text/csv")

                        # Generate a presigned GET URL for CSV (default 1 hour expiry)
                        try:
                            csv_presigned_url = minio_service.client.presigned_get_object(
                                bucket_name=minio_service.bucket_name,
                                object_name=csv_object_name,
                                expires=timedelta(hours=1),
                            )
                            logger.info(f"Generated presigned GET URL for CSV: {csv_presigned_url}")
                        except Exception as url_e:
                            logger.error(
                                f"Failed to generate presigned URL for {csv_object_name}: {url_e}"
                            )
                            logger.debug(traceback.format_exc())
                            raise RuntimeError(
                                f"Failed to generate presigned URL: {url_e}"
                            ) from url_e

                        # Also generate an Excel (.xlsx) with identical structure and upload it
                        try:
                            excel_buffer = io.BytesIO()
                            df.to_excel(excel_buffer, index=False)
                        except Exception as excel_e:
                            logger.error(f"Failed to write Excel in-memory: {excel_e}")
                            logger.debug(traceback.format_exc())
                            raise RuntimeError(
                                f"Failed to generate Excel file: {excel_e}"
                            ) from excel_e

                        excel_bytes = excel_buffer.getvalue()
                        excel_name = f"{base_name}_sentences.xlsx"

                        excel_object_name = minio_service.generate_object_name(
                            excel_name, prefix="xlsx"
                        )
                        try:
                            minio_service.put_object(
                                excel_object_name,
                                excel_bytes,
                                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            )
                            logger.info(f"Uploaded Excel to MinIO as: {excel_object_name}")
                            try:
                                excel_presigned_url = minio_service.client.presigned_get_object(
                                    bucket_name=minio_service.bucket_name,
                                    object_name=excel_object_name,
                                    expires=timedelta(hours=1),
                                )
                                logger.info(
                                    f"Generated presigned GET URL for Excel: {excel_presigned_url}"
                                )
                            except Exception as url_e:
                                logger.error(
                                    f"Failed to generate presigned URL for {excel_object_name}"
                                )
                                logger.debug(traceback.format_exc())
                                raise RuntimeError(
                                    f"Failed to generate presigned URL for Excel: {url_e}"
                                ) from url_e
                        except Exception as excel_upload_e:
                            logger.error(
                                f"Failed to upload Excel to MinIO for {filename}: {excel_upload_e}"
                            )
                            logger.debug(traceback.format_exc())
                            raise RuntimeError(
                                f"Failed to upload Excel to MinIO: {excel_upload_e}"
                            ) from excel_upload_e

                    except Exception as upload_e:
                        logger.error(f"Failed to upload CSV to MinIO for {filename}: {upload_e}")
                        logger.debug(traceback.format_exc())
                        # Do not write locally; raise so caller can handle
                        raise RuntimeError(
                            f"Failed to upload CSV to MinIO: {upload_e}"
                        ) from upload_e
                else:
                    # No MinIO available in current_app; raise error so parent can handle
                    raise RuntimeError("MinIO service is not available in application context")
            except Exception as csv_e:
                logger.error(f"Failed to prepare/upload CSV for {filename}: {csv_e}")
                logger.debug(traceback.format_exc())
                # Re-raise so callers can handle the failure
                raise

            result = {
                "csv": {
                    "object_name": csv_object_name,
                    "presigned_url": csv_presigned_url,
                    "size": len(csv_bytes),
                },
                "excel": {
                    "object_name": excel_object_name,
                    "presigned_url": excel_presigned_url,
                    "size": len(excel_bytes),
                },
            }

            return result

        except Exception as e:
            logger.error(f"Error processing {filename}: {e}")
            logger.debug(traceback.format_exc())
            # Re-raise so callers (e.g., upload_routes) can handle the error
            raise
