import io
import json
import re
from typing import Any

import pandas as pd

from app.ai.evaluation_models import EvaluatorModelRegistry
from app.ai.evaluation_prompts import EvaluationPromptRegistry
from app.service.ollama_client import OllamaClient
from app.utils.logger import get_logger


class EvaluationService:
    """Service for evaluating sentence classifications using Ollama models."""

    # Standard evaluation criteria (fixed)
    STANDARD_CRITERIA = [
        "grammar",
        "word_choice",
        "cohesion",
        "conciseness",
        "completeness",
        "correctness",
        "clarity",
    ]

    def __init__(
        self,
        evaluator_registry: EvaluatorModelRegistry,
        prompt_registry: EvaluationPromptRegistry,
        ollama_client: OllamaClient,
    ):
        self.evaluator_registry = evaluator_registry
        self.prompt_registry = prompt_registry
        self.ollama_client = ollama_client
        self.logger = get_logger(__name__)

    def _clean_text(self, text: str) -> str:
        """
        Clean text by replacing smart quotes, special characters, and other problematic unicode.
        Handles text copied from Word, PDF, and other sources.
        """
        if not isinstance(text, str):
            return str(text)

        # Replace smart quotes and apostrophes
        text = text.replace("\u2018", "'")  # Left single quotation mark
        text = text.replace("\u2019", "'")  # Right single quotation mark
        text = text.replace("\u201a", "'")  # Single low-9 quotation mark
        text = text.replace("\u201b", "'")  # Single high-reversed-9 quotation mark
        text = text.replace("\u201c", '"')  # Left double quotation mark
        text = text.replace("\u201d", '"')  # Right double quotation mark
        text = text.replace("\u201e", '"')  # Double low-9 quotation mark
        text = text.replace("\u201f", '"')  # Double high-reversed-9 quotation mark

        # Replace dashes
        text = text.replace("\u2010", "-")  # Hyphen
        text = text.replace("\u2011", "-")  # Non-breaking hyphen
        text = text.replace("\u2012", "-")  # Figure dash
        text = text.replace("\u2013", "-")  # En dash
        text = text.replace("\u2014", "--")  # Em dash
        text = text.replace("\u2015", "--")  # Horizontal bar

        # Replace other punctuation
        text = text.replace("\u2026", "...")  # Ellipsis
        text = text.replace("\u2032", "'")  # Prime (used as apostrophe)
        text = text.replace("\u2033", '"')  # Double prime

        # Replace bullet points and special markers
        text = text.replace("\u2022", "*")  # Bullet
        text = text.replace("\u2023", "*")  # Triangular bullet
        text = text.replace("\u2043", "*")  # Hyphen bullet
        text = text.replace("\u25e6", "*")  # White bullet
        text = text.replace("\u25aa", "*")  # Black small square
        text = text.replace("\u25ab", "*")  # White small square

        # Replace spaces
        text = text.replace("\u00a0", " ")  # Non-breaking space
        text = text.replace("\u2000", " ")  # En quad
        text = text.replace("\u2001", " ")  # Em quad
        text = text.replace("\u2002", " ")  # En space
        text = text.replace("\u2003", " ")  # Em space
        text = text.replace("\u2004", " ")  # Three-per-em space
        text = text.replace("\u2005", " ")  # Four-per-em space
        text = text.replace("\u2006", " ")  # Six-per-em space
        text = text.replace("\u2007", " ")  # Figure space
        text = text.replace("\u2008", " ")  # Punctuation space
        text = text.replace("\u2009", " ")  # Thin space
        text = text.replace("\u200a", " ")  # Hair space
        text = text.replace("\u202f", " ")  # Narrow no-break space
        text = text.replace("\u205f", " ")  # Medium mathematical space

        # Replace fractions with text equivalents
        text = text.replace("\u00bc", "1/4")
        text = text.replace("\u00bd", "1/2")
        text = text.replace("\u00be", "3/4")
        text = text.replace("\u2153", "1/3")
        text = text.replace("\u2154", "2/3")

        # Replace currency and symbols
        text = text.replace("\u00a3", "GBP")  # Pound sign
        text = text.replace("\u20ac", "EUR")  # Euro sign
        text = text.replace("\u00a5", "YEN")  # Yen sign

        # Remove zero-width characters
        text = text.replace("\u200b", "")  # Zero width space
        text = text.replace("\u200c", "")  # Zero width non-joiner
        text = text.replace("\u200d", "")  # Zero width joiner
        text = text.replace("\ufeff", "")  # Zero width no-break space (BOM)

        # Normalize whitespace (replace multiple spaces with single space)
        text = re.sub(r"\s+", " ", text)

        # Strip leading/trailing whitespace
        text = text.strip()

        return text

    def parse_file(self, filename: str, file_content: bytes) -> pd.DataFrame:
        """
        Parse CSV or XLSX file with robust encoding detection and text cleaning.
        Expected columns:
        - Contract Name
        - Contract Extracted Sentences
        - Predicted Label
        - Predicted Rationale

        Args:
            filename: Name of the uploaded file
            file_content: Raw bytes of the file

        Returns:
            DataFrame with required columns
        """
        file_lower = filename.lower()

        # Determine file type and parse accordingly
        if file_lower.endswith(".xlsx") or file_lower.endswith(".xls"):
            df = self._parse_excel(file_content)
        elif file_lower.endswith(".csv"):
            df = self._parse_csv(file_content)
        else:
            raise ValueError(
                f"Unsupported file format: {filename}. Please upload a CSV or XLSX file."
            )

        # Validate required columns
        required_columns = [
            "Contract Name",
            "Contract Extracted Sentences",
            "Predicted Label",
            "Predicted Rationale",
        ]
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise ValueError(
                f"Missing required columns: {missing_columns}. Found columns: {list(df.columns)}"
            )

        # Clean all text columns
        text_columns = [
            "Contract Name",
            "Contract Extracted Sentences",
            "Predicted Label",
            "Predicted Rationale",
        ]
        for col in text_columns:
            if col in df.columns:
                # Convert to string and clean
                df[col] = df[col].astype(str).apply(self._clean_text)

        # Remove any completely empty rows
        df = df.dropna(how="all")

        # Replace NaN with empty string for text columns
        for col in text_columns:
            if col in df.columns:
                df[col] = df[col].fillna("")

        self.logger.info(f"Parsed {len(df)} rows from {filename}")
        return df

    def _parse_excel(self, file_content: bytes) -> pd.DataFrame:
        """Parse XLSX/XLS file."""
        try:
            df = pd.read_excel(io.BytesIO(file_content), engine="openpyxl")
            self.logger.info("Successfully parsed XLSX file")
            return df
        except Exception as e:
            raise ValueError(f"Failed to parse Excel file: {str(e)}") from e

    def _parse_csv(self, file_content: bytes) -> pd.DataFrame:
        """Parse CSV file with multiple encoding attempts."""
        encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252", "iso-8859-1", "windows-1252"]
        df = None
        last_error = None

        for encoding in encodings:
            try:
                df = pd.read_csv(io.BytesIO(file_content), encoding=encoding)
                self.logger.info(f"Successfully parsed CSV with encoding: {encoding}")
                return df
            except UnicodeDecodeError as e:
                last_error = e
                continue
            except Exception as e:
                last_error = e
                continue

        raise ValueError(
            f"Failed to parse CSV with any standard encoding. "
            f"Last error: {last_error}. "
            f"Please ensure the CSV is saved in UTF-8 format."
        )

    def generate_evaluation(
        self,
        model_id: str,
        contract_name: str,
        sentence: str,
        predicted_label: str,
        predicted_rationale: str,
        custom_criteria: list[str] | None = None,
        prompt_id: str = "default_evaluator",
    ) -> dict[str, Any]:
        """
        Generate an evaluation using an Ollama model.
        """
        # Clean all input text
        contract_name = self._clean_text(contract_name)
        sentence = self._clean_text(sentence)
        predicted_label = self._clean_text(predicted_label)
        predicted_rationale = self._clean_text(predicted_rationale)

        # Get the prompt template
        prompt_template = self.prompt_registry.get(prompt_id)

        # Render the prompt
        prompts = prompt_template.render(
            contract_name=contract_name,
            sentence=sentence,
            predicted_label=predicted_label,
            predicted_rationale=predicted_rationale,
            custom_criteria=custom_criteria,
        )

        # Generate using Ollama
        try:
            messages = [
                {"role": "system", "content": prompts["system"]},
                {"role": "user", "content": prompts["user"]},
            ]
            response = self.ollama_client.chat(
                model=model_id, messages=messages, temperature=0.7, max_tokens=1024
            )

            # Parse JSON response
            evaluation_result = self._parse_evaluation_response(response, custom_criteria)
        except Exception as e:
            self.logger.error(f"Failed to generate evaluation: {e}")
            self.logger.debug(
                f"Raw response: {response[:500] if 'response' in locals() else 'N/A'}..."
            )
            # Fallback structure
            evaluation_result = {
                "predicted_class_evaluation": False,
                "standard_criteria": {c: False for c in self.STANDARD_CRITERIA},
                "custom_criteria": {c: False for c in (custom_criteria or [])},
            }

        return evaluation_result

    def _parse_evaluation_response(
        self, response: str, custom_criteria: list[str] | None = None
    ) -> dict[str, Any]:
        """Parse the JSON evaluation response from the model."""
        # Try to find JSON in the response
        start_idx = response.find("{")
        end_idx = response.rfind("}")

        if start_idx == -1 or end_idx == -1:
            raise ValueError("No JSON found in response")

        json_str = response[start_idx : end_idx + 1]
        parsed = json.loads(json_str)

        # Ensure all standard criteria are present
        if "standard_criteria" not in parsed:
            parsed["standard_criteria"] = {}

        for criterion in self.STANDARD_CRITERIA:
            if criterion not in parsed["standard_criteria"]:
                parsed["standard_criteria"][criterion] = False

        # Handle custom criteria
        if custom_criteria:
            if "custom_criteria" not in parsed:
                parsed["custom_criteria"] = {}
            for criterion in custom_criteria:
                if criterion not in parsed["custom_criteria"]:
                    parsed["custom_criteria"][criterion] = False
        else:
            parsed["custom_criteria"] = {}

        return parsed

    def evaluate_csv(
        self, input_df: pd.DataFrame, custom_criteria: list[str] | None = None
    ) -> pd.DataFrame:
        """
        Evaluate all rows in the CSV with all evaluator models.
        Processes all rows with one model before switching to the next model for speed.
        This prevents constant model loading/unloading.
        Returns DataFrame with original columns plus evaluation columns for each model
        """
        result_df = input_df.copy()  # Start with original data
        evaluator_models = self.evaluator_registry.list()  # Get all evaluator models
        total_rows = len(input_df)

        # Initialize ALL columns upfront
        for model_spec in evaluator_models:
            model_name = model_spec.name
            result_df[f"Model {model_name} - Predicted Class Evaluation"] = None

            for criterion in self.STANDARD_CRITERIA:
                criterion_display = criterion.replace("_", " ").title()
                result_df[f"Model {model_name} - {criterion_display}"] = None

            if custom_criteria:
                for criterion in custom_criteria:
                    result_df[f"Model {model_name} - {criterion}"] = None

        # OPTIMIZATION: Process all rows with ONE model before switching
        for model_idx, model_spec in enumerate(evaluator_models, 1):
            self.logger.info(f"\n{'=' * 60}")
            self.logger.info(
                f"Processing with {model_spec.name} ({model_idx}/{len(evaluator_models)})"
            )
            self.logger.info(f"{'=' * 60}")

            model_name = model_spec.name

            # Evaluate ALL rows with this ONE model
            for idx, row in input_df.iterrows():
                self.logger.info(f"  [{model_spec.name}] Row {idx + 1}/{total_rows}...")

                contract_name = str(row["Contract Name"])
                sentence = str(row["Contract Extracted Sentences"])
                predicted_label = str(row["Predicted Label"])
                predicted_rationale = str(row["Predicted Rationale"])

                try:
                    evaluation = self.generate_evaluation(
                        model_id=model_spec.id,
                        contract_name=contract_name,
                        sentence=sentence,
                        predicted_label=predicted_label,
                        predicted_rationale=predicted_rationale,
                        custom_criteria=custom_criteria,
                    )

                    # Store results
                    result_df.at[idx, f"Model {model_name} - Predicted Class Evaluation"] = (
                        evaluation["predicted_class_evaluation"]
                    )

                    for criterion in self.STANDARD_CRITERIA:
                        criterion_display = criterion.replace("_", " ").title()
                        result_df.at[idx, f"Model {model_name} - {criterion_display}"] = evaluation[
                            "standard_criteria"
                        ].get(criterion, False)

                    if custom_criteria:
                        for criterion in custom_criteria:
                            result_df.at[idx, f"Model {model_name} - {criterion}"] = evaluation[
                                "custom_criteria"
                            ].get(criterion, False)

                    self.logger.info("Done")

                except Exception as e:
                    self.logger.error(f"Error: {e}")
                    import traceback

                    self.logger.error(traceback.format_exc())
                    # Fill with False values on error
                    result_df.at[idx, f"Model {model_name} - Predicted Class Evaluation"] = False

                    for criterion in self.STANDARD_CRITERIA:
                        criterion_display = criterion.replace("_", " ").title()
                        result_df.at[idx, f"Model {model_name} - {criterion_display}"] = False

                    if custom_criteria:
                        for criterion in custom_criteria:
                            result_df.at[idx, f"Model {model_name} - {criterion}"] = False

            self.logger.info(f"Completed {model_spec.name} for all {total_rows} rows\n")

        return result_df

    def dataframe_to_csv_bytes(self, df: pd.DataFrame) -> bytes:
        """
        Convert DataFrame to CSV bytes for MinIO storage.
        Boolean values are converted to Yes/No.
        """
        # Convert boolean values to Yes/No for CSV
        df_export = df.copy()

        # Find all boolean columns (evaluation columns)
        for col in df_export.columns:
            if col.startswith("Model:"):
                df_export[col] = df_export[col].map({True: "Yes", False: "No", None: "N/A"})

        # Convert to CSV bytes (UTF-8 with BOM for Excel compatibility)
        output = io.StringIO()
        df_export.to_csv(output, index=False, encoding="utf-8-sig")
        csv_string = output.getvalue()
        return csv_string.encode("utf-8-sig")

    def dataframe_to_preview_json(self, df: pd.DataFrame, limit: int = 30) -> list[dict[str, Any]]:
        """
        Convert DataFrame to JSON format for frontend preview.
        Returns first N rows with:
        - Original 4 columns
        - Predicted Class Evaluation columns (boolean) for each model

        Args:
            df: Full evaluation results
            limit: Number of rows to return (default 30)
        """
        # Get column names for predicted class evaluation
        eval_columns = [col for col in df.columns if "Predicted Class Evaluation" in col]

        # Select original columns + evaluation columns
        original_columns = [
            "Contract Name",
            "Contract Extracted Sentences",
            "Predicted Label",
            "Predicted Rationale",
        ]
        preview_columns = original_columns + eval_columns

        # Get first N rows with selected columns
        preview_df = df[preview_columns].head(limit)

        # Convert to dict records (keeps boolean values)
        return preview_df.to_dict(orient="records")
