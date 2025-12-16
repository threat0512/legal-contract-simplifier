import hashlib
import io
from datetime import timedelta

import pandas as pd

from app.utils.logger import get_logger


class SearchService:
    """Service for searching sentences across extracted CSV files in MinIO."""

    def __init__(self, minio_service):
        self.minio_service = minio_service
        self.logger = get_logger(__name__)

    def list_sentence_csvs(self) -> list[dict]:
        """
        List all sentence CSV files stored in MinIO.
        Deduplicates identical files based on content hash.

        Returns:
            List of dicts with file metadata: object_name, display_name, size, last_modified
        """
        try:
            # List CSV files from the csv/ prefix
            objects = self.minio_service.client.list_objects(
                self.minio_service.bucket_name, prefix="csv/", recursive=True
            )

            csv_files = []
            seen_hashes = {}  # hash -> first file info

            for obj in objects:
                # Only include _sentences.csv files
                if obj.object_name.endswith("_sentences.csv"):
                    # Extract display name (remove UUID prefix and path)
                    parts = obj.object_name.split("/")[-1]  # Get filename
                    # Remove UUID prefix (format: uuid_filename)
                    if "_" in parts:
                        display_name = "_".join(parts.split("_")[1:])  # Remove first UUID part
                    else:
                        display_name = parts

                    # Remove _sentences.csv suffix for cleaner display
                    if display_name.endswith("_sentences.csv"):
                        display_name = display_name.replace("_sentences.csv", ".pdf")

                    # Download file to check content hash
                    try:
                        file_bytes = self.minio_service.get_object(obj.object_name)
                        content_hash = hashlib.md5(file_bytes).hexdigest()

                        # If hash is duplicate skip it
                        if content_hash in seen_hashes:
                            self.logger.info(
                                f"Skipping duplicate: {obj.object_name} "
                                f"(same as {seen_hashes[content_hash]['object_name']})"
                            )
                            continue

                        # Track this file
                        file_info = {
                            "object_name": obj.object_name,
                            "display_name": display_name,
                            "size": obj.size,
                            "last_modified": obj.last_modified.isoformat()
                            if obj.last_modified
                            else None,
                            "content_hash": content_hash,
                        }
                        seen_hashes[content_hash] = file_info
                        csv_files.append(file_info)

                    except Exception as e:
                        self.logger.error(f"Error checking file {obj.object_name}: {e}")
                        # If we can't check hash, include it anyway
                        csv_files.append(
                            {
                                "object_name": obj.object_name,
                                "display_name": display_name,
                                "size": obj.size,
                                "last_modified": obj.last_modified.isoformat()
                                if obj.last_modified
                                else None,
                            }
                        )

            # Sort by last_modified descending (newest first)
            csv_files.sort(key=lambda x: x.get("last_modified") or "", reverse=True)

            return csv_files
        except Exception as e:
            self.logger.error(f"Error listing sentence CSVs: {e}")
            raise

    def search_sentences(self, query: str, case_sensitive: bool = False) -> list[dict]:
        """
        Search for sentences containing the query across all sentence CSV files.
        Deduplicates identical documents based on content.

        Args:
            query: Search term to find in sentences
            case_sensitive: Whether to perform case-sensitive search

        Returns:
            List of matching results with sentence, document, page, and download info
        """
        if not query or not query.strip():
            return []

        query = query.strip()
        results = []

        # Get all sentence CSV files (already deduplicated)
        csv_files = self.list_sentence_csvs()

        for csv_info in csv_files:
            try:
                # Download CSV from MinIO
                csv_bytes = self.minio_service.get_object(csv_info["object_name"])

                # Parse CSV with pandas
                df = pd.read_csv(io.BytesIO(csv_bytes))

                # Detect column name (handle both old 'text' and new 'Sentence' format)
                text_column = None
                if "Sentence" in df.columns:
                    text_column = "Sentence"
                elif "text" in df.columns:
                    text_column = "text"
                else:
                    self.logger.warning(
                        f"No text/Sentence column found in {csv_info['object_name']}"
                    )
                    continue

                # Search for query in text column
                if case_sensitive:
                    matches = df[df[text_column].str.contains(query, na=False, regex=False)]
                else:
                    matches = df[
                        df[text_column].str.contains(query, case=False, na=False, regex=False)
                    ]

                # If no matches in this file, skip it
                if len(matches) == 0:
                    continue

                # Generate presigned download URLs for both CSV and Excel
                csv_download_url = self._generate_download_url(csv_info["object_name"])

                # Try to find corresponding Excel file in xlsx/ directory
                excel_object_name = (
                    csv_info["object_name"]
                    .replace("csv/", "xlsx/")
                    .replace("_sentences.csv", "_sentences.xlsx")
                )
                excel_download_url = None
                if self.minio_service.file_exists(excel_object_name):
                    excel_download_url = self._generate_download_url(excel_object_name)

                # Add first match from this document (one result per document)
                first_match = matches.iloc[0]

                # Extract sentence text (handle both formats)
                sentence_text = first_match.get(text_column, "")

                results.append(
                    {
                        "sentence": sentence_text,
                        "page": int(first_match.get("page", 0)),
                        "line_order": int(first_match.get("Line Order", 0))
                        if "Line Order" in first_match
                        else None,
                        "local_position": int(first_match.get("local_position", 0))
                        if "local_position" in first_match
                        else None,
                        "word_count": int(first_match.get("word_count", 0)),
                        "char_count": int(first_match.get("char_count", 0))
                        if "char_count" in first_match
                        else None,
                        "document_name": csv_info["display_name"],
                        "csv_object_name": csv_info["object_name"],
                        "csv_download_url": csv_download_url,
                        "excel_download_url": excel_download_url,
                        "match_count": len(matches),  # How many sentences matched in this doc
                    }
                )

            except Exception as e:
                self.logger.error(f"Error searching in {csv_info['object_name']}: {e}")
                import traceback

                traceback.print_exc()
                continue

        return results

    def _generate_download_url(self, object_name: str, expiry_hours: int = 1) -> str:
        """Generate a presigned GET URL for downloading a file from MinIO."""
        try:
            return self.minio_service.client.presigned_get_object(
                bucket_name=self.minio_service.bucket_name,
                object_name=object_name,
                expires=timedelta(hours=expiry_hours),
            )
        except Exception as e:
            self.logger.error(f"Error generating download URL for {object_name}: {e}")
            return None

    def get_document_sentences(self, object_name: str) -> list[dict]:
        """
        Get all sentences from a specific document CSV.

        Args:
            object_name: MinIO object name of the CSV file

        Returns:
            List of all sentences with metadata
        """
        try:
            # Download CSV from MinIO
            csv_bytes = self.minio_service.get_object(object_name)

            # Parse CSV with pandas
            df = pd.read_csv(io.BytesIO(csv_bytes))

            # Detect column name (handle both formats)
            text_column = "Sentence" if "Sentence" in df.columns else "text"

            # Convert to list of dicts
            sentences = []
            for _, row in df.iterrows():
                sentences.append(
                    {
                        "sentence": row.get(text_column, ""),
                        "page": int(row.get("page", 0)),
                        "line_order": int(row.get("Line Order", 0))
                        if "Line Order" in row
                        else None,
                        "local_position": int(row.get("local_position", 0))
                        if "local_position" in row
                        else None,
                        "word_count": int(row.get("word_count", 0)),
                        "char_count": int(row.get("char_count", 0))
                        if "char_count" in row
                        else None,
                    }
                )

            return sentences

        except Exception as e:
            self.logger.error(f"Error getting sentences from {object_name}: {e}")
            raise
