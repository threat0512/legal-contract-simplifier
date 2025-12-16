"""File parser utility for Prompt Lab - handles CSV and Excel uploads."""

import os
from io import BytesIO

import pandas as pd


class PromptLabFileParser:
    """Utility class for parsing uploaded contract sentence files."""

    @staticmethod
    def parse_file(filename: str, file_bytes: bytes) -> pd.DataFrame:
        """
        Parse CSV or Excel file into a DataFrame with contract sentences.

        Args:
            filename: Name of the uploaded file
            file_bytes: Raw file content as bytes

        Returns:
            DataFrame with columns: ['Line Order', 'Sentence']

        Raises:
            ValueError: If file format is unsupported or required columns are missing
        """
        _, ext = os.path.splitext(filename)
        file_ext = ext.lower()

        # Parse file based on extension
        if file_ext == ".csv":
            df = pd.read_csv(BytesIO(file_bytes))
        elif file_ext in [".xlsx", ".xls"]:
            df = pd.read_excel(BytesIO(file_bytes), engine="openpyxl")
        else:
            raise ValueError("File must be CSV or Excel format")

        # Validate required columns
        required = ["Line Order", "Sentence"]
        missing = [col for col in required if col not in df.columns]
        if missing:
            raise ValueError(f"Missing required columns: {', '.join(missing)}")

        # Clean data
        df = df.dropna(subset=["Sentence"])
        df["Sentence"] = df["Sentence"].astype(str).str.strip()
        df = df[df["Sentence"] != ""]

        if df.empty:
            raise ValueError("No valid sentences found in file")

        # Ensure Line Order is numeric and sort
        df["Line Order"] = pd.to_numeric(df["Line Order"], errors="coerce").fillna(0).astype(int)
        df = df.sort_values("Line Order").reset_index(drop=True)

        return df
