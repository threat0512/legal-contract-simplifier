import json
from types import SimpleNamespace

import pandas as pd
import pytest
from app.ai.evaluation_models import EvaluatorModelRegistry
from app.ai.evaluation_prompts import EvaluationPromptRegistry
from app.service.evaluation_service import EvaluationService


@pytest.fixture
def fake_evaluator_client():
    """
    Very simple fake client that mimics the evaluator LLM.

    """
    calls = []

    def chat(model, messages, temperature=0.7, max_tokens=1024):
        calls.append(
            {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
        )

        response = {
            "predicted_class_evaluation": True,
            "standard_criteria": {
                "grammar": True,
                "word_choice": True,
                "cohesion": True,
                "conciseness": True,
                "completeness": True,
                "correctness": True,
                "clarity": True,
            },
            "custom_criteria": {},
        }
        return json.dumps(response)

    return SimpleNamespace(chat=chat, calls=calls)


@pytest.fixture
def evaluation_service(fake_evaluator_client):
    evaluator_registry = EvaluatorModelRegistry.default()
    prompt_registry = EvaluationPromptRegistry.default()

    service = EvaluationService(
        evaluator_registry=evaluator_registry,
        prompt_registry=prompt_registry,
        ollama_client=fake_evaluator_client,
    )

    return service


def test_parse_evaluation_response_happy_path(evaluation_service):
    """Test parsing a valid JSON response with some criteria missing."""

    response_dict = {
        "predicted_class_evaluation": False,
        "standard_criteria": {
            "grammar": True,
            "word_choice": False,
        },
        "custom_criteria": {},
    }
    response_text = json.dumps(response_dict)

    result = evaluation_service._parse_evaluation_response(response_text)

    assert isinstance(result, dict)
    assert "predicted_class_evaluation" in result
    assert isinstance(result["predicted_class_evaluation"], bool)

    standard = result.get("standard_criteria")
    assert isinstance(standard, dict)

    expected_keys = {
        "grammar",
        "word_choice",
        "cohesion",
        "conciseness",
        "completeness",
        "correctness",
        "clarity",
    }
    assert expected_keys.issubset(set(standard.keys()))

    assert standard["grammar"] is True
    assert standard["word_choice"] is False


def test_parse_evaluation_response_invalid_json(evaluation_service):
    """Test that invalid JSON raises ValueError."""

    bad_text = "This is not JSON at all"

    with pytest.raises(ValueError):
        evaluation_service._parse_evaluation_response(bad_text)


def test_dataframe_to_preview_json_basic_shape(evaluation_service):
    """Test converting a DataFrame to preview JSON format."""

    data = {
        "Contract Name": ["Contract A", "Contract B"],
        "Contract Extracted Sentences": ["Sentence 1", "Sentence 2"],
        "Predicted Label": ["Ambiguous", "Unambiguous"],
        "Predicted Rationale": ["Because of vague terms.", "Clear and specific."],
        "Model Llama 3.1 8B - Predicted Class Evaluation": [True, False],
    }
    df = pd.DataFrame(data)

    preview = evaluation_service.dataframe_to_preview_json(df, limit=2)

    assert isinstance(preview, list)
    assert len(preview) <= 2

    first = preview[0]

    assert first["Contract Name"] == "Contract A"
    assert first["Contract Extracted Sentences"] == "Sentence 1"
    assert first["Predicted Label"] == "Ambiguous"
    assert first["Predicted Rationale"] == "Because of vague terms."

    assert "Model Llama 3.1 8B - Predicted Class Evaluation" in first
    assert first["Model Llama 3.1 8B - Predicted Class Evaluation"] is True


def test_evaluate_csv_adds_evaluation_columns(evaluation_service, fake_evaluator_client):
    """Test that evaluate_csv adds evaluation columns to the DataFrame."""

    data = {
        "Contract Name": ["Contract A"],
        "Contract Extracted Sentences": ["The payment will be made within a reasonable time."],
        "Predicted Label": ["Ambiguous"],
        "Predicted Rationale": ["Uses vague timeline ('reasonable time')."],
    }
    df = pd.DataFrame(data)

    result_df = evaluation_service.evaluate_csv(
        input_df=df,
        custom_criteria=None,
    )

    assert len(result_df) == len(df)

    assert len(result_df.columns) > len(df.columns)

    eval_columns = [col for col in result_df.columns if "Predicted Class Evaluation" in col]
    assert len(eval_columns) >= 1

    assert len(fake_evaluator_client.calls) >= 1
