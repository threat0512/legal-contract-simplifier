import io

import pandas as pd
import pytest
from app.service.promptlab_file_parser import PromptLabFileParser


def _make_simple_csv_bytes():
    """Create a simple CSV file with the expected format for batch processing."""
    df = pd.DataFrame(
        {
            "Line Order": [1, 2],
            "Sentence": [
                "Sentence 1 about payment.",
                "Sentence 2 about termination.",
            ],
        }
    )
    buffer = io.StringIO()
    df.to_csv(buffer, index=False)
    return buffer.getvalue().encode("utf-8")


def test_parse_file_basic():
    """Test that parse_file can read a basic CSV and extract sentences."""

    file_bytes = _make_simple_csv_bytes()
    filename = "test.csv"

    df = PromptLabFileParser.parse_file(filename, file_bytes)

    assert len(df) == 2
    assert "Line Order" in df.columns

    assert df.iloc[0]["Sentence"] == "Sentence 1 about payment."
    assert df.iloc[1]["Sentence"] == "Sentence 2 about termination."


def test_parse_file_validates_required_columns():
    """Test that parse_file raises error when required columns are missing."""

    df = pd.DataFrame({"Wrong Column": ["data1", "data2"]})
    buffer = io.StringIO()
    df.to_csv(buffer, index=False)
    file_bytes = buffer.getvalue().encode("utf-8")

    try:
        PromptLabFileParser.parse_file("test.csv", file_bytes)
        pytest.fail("Should have raised ValueError")
    except ValueError as e:
        assert "Missing required columns" in str(e)


def test_parse_file_removes_empty_sentences():
    """Test that parse_file filters out empty or whitespace-only sentences."""

    df = pd.DataFrame(
        {
            "Line Order": [1, 2, 3, 4],
            "Sentence": [
                "Valid sentence.",
                "",
                "   ",
                "Another valid sentence.",
            ],
        }
    )
    buffer = io.StringIO()
    df.to_csv(buffer, index=False)
    file_bytes = buffer.getvalue().encode("utf-8")

    result_df = PromptLabFileParser.parse_file("test.csv", file_bytes)

    assert len(result_df) == 2
    assert result_df.iloc[0]["Sentence"] == "Valid sentence."
    assert result_df.iloc[1]["Sentence"] == "Another valid sentence."
