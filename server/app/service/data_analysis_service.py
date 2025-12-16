"""Service layer for deriving analytics from uploaded contracts."""

from __future__ import annotations

import statistics
from collections import Counter
from datetime import datetime
from typing import Any

from common.enums.mime_types import MimeType

from app.db.files_table import File
from app.service.nltk_service import NLTKService
from app.storage.minio_service import MinioService
from app.utils.logger import get_logger

try:
    import pymupdf as pdf
except Exception:
    pdf = None


class DataAnalysisService:
    """Compute dataset-level metrics for dashboards."""

    def __init__(self, minio_service: MinioService | None):
        self.minio_service = minio_service
        self.logger = get_logger(self.__class__.__name__)

    def compute_sentence_length_distribution(self) -> dict[str, Any]:
        """
        Build histogram data that groups contracts by their average sentence length.

        Args:
            bucket_size: Size of the histogram bucket in word counts.
        """
        if pdf is None:
            raise RuntimeError("PyMuPDF is not available; unable to analyse PDFs")

        if not self.minio_service:
            raise RuntimeError("MinIO service is not configured")

        nltk_service = NLTKService.get_instance()
        files = File.query.filter_by(mime_type=MimeType.PDF).all()

        contract_stats: list[dict[str, Any]] = []
        skipped_contracts: list[dict[str, str]] = []
        total_sentences = 0
        sentences_per_contract: list[dict[str, Any]] = []

        for file in files:
            try:
                pdf_bytes = self.minio_service.get_object(file.path)
            except Exception as exc:
                skipped_contracts.append(
                    {
                        "contract_id": file.id,
                        "contract_name": file.name,
                        "reason": f"Unable to download PDF from MinIO ({exc})",
                    }
                )
                continue

            try:
                lengths = self._extract_sentence_word_counts(pdf_bytes, nltk_service)
            except Exception as exc:
                skipped_contracts.append(
                    {
                        "contract_id": file.id,
                        "contract_name": file.name,
                        "reason": f"Failed to parse PDF ({exc})",
                    }
                )
                continue

            if not lengths:
                skipped_contracts.append(
                    {
                        "contract_id": file.id,
                        "contract_name": file.name,
                        "reason": "No sentences detected in document",
                    }
                )
                continue

            total_sentences += len(lengths)
            avg_length = sum(lengths) / len(lengths)
            length_counts = Counter(lengths)
            contract_stats.append(
                {
                    "contract_id": file.id,
                    "contract_name": file.name,
                    "sentence_count": len(lengths),
                    "avg_sentence_length": round(avg_length, 2),
                    "median_sentence_length": round(statistics.median(lengths), 2),
                    "min_sentence_length": min(lengths),
                    "max_sentence_length": max(lengths),
                    "sentence_length_distribution": [
                        {"length": length, "count": count}
                        for length, count in sorted(length_counts.items())
                    ],
                }
            )
            sentences_per_contract.append(
                {
                    "contract_id": file.id,
                    "contract_name": file.name,
                    "sentence_count": len(lengths),
                }
            )

        sentences_per_contract.sort(key=lambda entry: entry["sentence_count"], reverse=True)

        processed_count = len(contract_stats)
        average_sentence_length = (
            round(sum(stat["avg_sentence_length"] for stat in contract_stats) / processed_count, 2)
            if processed_count
            else 0
        )
        median_sentence_length = (
            round(statistics.median([stat["avg_sentence_length"] for stat in contract_stats]), 2)
            if processed_count
            else 0
        )

        payload = {
            "total_contracts": len(files),
            "processed_contracts": processed_count,
            "total_sentences": total_sentences,
            "average_sentence_length": average_sentence_length,
            "median_sentence_length": median_sentence_length,
            "contracts": contract_stats,
            "sentences_per_contract": sentences_per_contract,
            "skipped_contracts": skipped_contracts,
            "generated_at": datetime.utcnow().isoformat() + "Z",
        }

        if not files:
            payload["message"] = "No contracts are currently available for analysis."
        elif not contract_stats:
            payload["message"] = "Unable to compute analytics because all contracts were skipped."

        return payload

    def compute_heading_frequencies(self) -> dict[str, Any]:
        """Compute heading frequency statistics across all uploaded contracts."""
        if pdf is None:
            raise RuntimeError("PyMuPDF is not available; unable to analyse PDFs")

        if not self.minio_service:
            raise RuntimeError("MinIO service is not configured")

        nltk_service = NLTKService.get_instance()
        files = File.query.filter_by(mime_type=MimeType.PDF).all()

        heading_counter: Counter[str] = Counter()
        skipped_contracts: list[dict[str, str]] = []

        for file in files:
            self.logger.debug(f"Processing file: {file.id}, {file.name}")
            try:
                pdf_bytes = self.minio_service.get_object(file.path)
            except Exception as exc:
                skipped_contracts.append(
                    {
                        "contract_id": file.id,
                        "contract_name": file.name,
                        "reason": f"Unable to download PDF from MinIO ({exc})",
                    }
                )
                continue

            try:
                headings = self._extract_headings_from_pdf(pdf_bytes, nltk_service)
            except Exception as exc:
                skipped_contracts.append(
                    {
                        "contract_id": file.id,
                        "contract_name": file.name,
                        "reason": f"Failed to parse PDF ({exc})",
                    }
                )
                continue

            if not headings:
                skipped_contracts.append(
                    {
                        "contract_id": file.id,
                        "contract_name": file.name,
                        "reason": "No headings detected in document",
                    }
                )
                continue

            heading_counter.update(headings)

        total_headings = sum(heading_counter.values())
        unique_headings = len(heading_counter)

        # Convert Counter.most_common() tuples to objects expected by frontend
        heading_frequencies = [
            {"heading": heading, "count": count} for heading, count in heading_counter.most_common()
        ]

        payload = {
            "total_contracts": len(files),
            "processed_contracts": len(files) - len(skipped_contracts),
            "total_headings": total_headings,
            "unique_headings": unique_headings,
            "heading_frequencies": heading_frequencies,
            "skipped_contracts": skipped_contracts,
            "generated_at": datetime.utcnow().isoformat() + "Z",
        }

        if not files:
            payload["message"] = "No contracts are currently available for analysis."
        elif unique_headings == 0:
            payload["message"] = (
                "Unable to compute heading frequencies because all contracts were skipped."  # noqa: E501
            )

        return payload

    def compute_page_length_distribution(self) -> dict[str, Any]:
        """Compute page length distribution across all contracts."""
        if pdf is None:
            raise RuntimeError("PyMuPDF is not available; unable to analyse PDFs")

        if not self.minio_service:
            raise RuntimeError("MinIO service is not configured")

        from common.enums import MimeType

        files = File.query.filter_by(mime_type=MimeType.PDF).all()
        page_counts: list[int] = []
        skipped_contracts: list[dict[str, str]] = []

        for file in files:
            try:
                pdf_bytes = self.minio_service.get_object(file.path)
                page_count = self._extract_page_count(pdf_bytes)
                page_counts.append(page_count)
            except Exception as exc:
                skipped_contracts.append(
                    {
                        "contract_id": file.id,
                        "contract_name": file.name,
                        "reason": f"Failed to process PDF ({exc})",
                    }
                )

        # Define page buckets
        buckets = [
            {"range": "1-5", "min": 1, "max": 5},
            {"range": "6-10", "min": 6, "max": 10},
            {"range": "11-20", "min": 11, "max": 20},
            {"range": "21-50", "min": 21, "max": 50},
            {"range": "51+", "min": 51, "max": float("inf")},
        ]

        # Count contracts in each bucket
        histogram: list[dict[str, Any]] = []
        for bucket in buckets:
            count = sum(1 for pc in page_counts if bucket["min"] <= pc <= bucket["max"])
            histogram.append({"page_range": bucket["range"], "contract_count": count})

        payload = {
            "total_contracts": len(files),
            "processed_contracts": len(page_counts),
            "histogram": histogram,
            "skipped_contracts": skipped_contracts,
            "generated_at": datetime.utcnow().isoformat() + "Z",
        }

        if not files:
            payload["message"] = "No contracts are currently available for analysis."
        elif not page_counts:
            payload["message"] = "Unable to compute analytics because all contracts were skipped."

        return payload

    def _extract_page_count(self, pdf_bytes: bytes) -> int:
        """Extract the total page count from a PDF."""
        document = pdf.open(stream=pdf_bytes, filetype="pdf")
        try:
            return len(document)
        finally:
            document.close()

    def _extract_headings_from_pdf(self, pdf_bytes: bytes, nltk_service: NLTKService) -> list[str]:
        """Return a list of headings extracted from the provided PDF."""
        document = pdf.open(stream=pdf_bytes, filetype="pdf")
        headings: list[str] = []

        try:
            for page in document:
                blocks = page.get_text("dict").get("blocks", [])
                for block in blocks:
                    if block.get("type") != 0:  # Text block
                        continue
                    for line in block.get("lines", []):
                        line_text = " ".join(span["text"] for span in line.get("spans", []))
                        cleaned = nltk_service.clean_text(line_text)
                        if self._is_heading(cleaned, nltk_service):
                            headings.append(cleaned)
        finally:
            document.close()

        return headings

    def _is_heading(self, text: str, nltk_service: NLTKService) -> bool:
        """Heuristic check whether a cleaned line of text is a heading.

        Uses simple, robust text-based rules so it works even when font/size
        metadata isn't available from PyMuPDF's spans:
        - short (<= 10 words) lines that are title-cased or ALL CAPS
        - lines that begin with a numbered list like "1." or "1)"
        - lines that do not look like regular sentences (no trailing period)
        """
        if not text:
            return False

        # Avoid long running sentences
        words = nltk_service.tokenize_words(text)
        if not words:
            return False
        if len(words) > 10:
            return False

        stripped = text.strip()
        # Lines that end with a period are likely regular sentences
        if stripped.endswith("."):
            return False

        # Numbered headings: "1. Introduction" or "1) Introduction"
        first = words[0]
        if first.rstrip(".").rstrip(")").isdigit() or first.rstrip(")").endswith("."):
            return True

        # ALL CAPS (ignore non-alpha characters)
        letters = [c for c in stripped if c.isalpha()]
        if letters and all(c.isupper() for c in letters):
            return True

        # Title case heuristic: majority of words start with an uppercase letter
        cap_count = sum(1 for w in words if w[:1].isupper())
        if cap_count / len(words) >= 0.6 and len(words) <= 7:
            return True

        return False

    def _extract_sentence_word_counts(
        self, pdf_bytes: bytes, nltk_service: NLTKService
    ) -> list[int]:
        """Return a list of per-sentence word counts for the provided PDF."""
        document = pdf.open(stream=pdf_bytes, filetype="pdf")
        word_counts: list[int] = []

        try:
            for page in document:
                text = page.get_text()
                cleaned = nltk_service.clean_text(text)
                sentences = nltk_service.tokenize_sentences(cleaned)

                for sentence in sentences:
                    sentence_text = sentence.strip()
                    if not sentence_text:
                        continue
                    tokens = nltk_service.tokenize_words(sentence_text)
                    if tokens:
                        word_counts.append(len(tokens))
        finally:
            document.close()

        return word_counts
