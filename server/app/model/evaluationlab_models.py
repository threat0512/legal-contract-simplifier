from flask_restx import fields


def register_evaluationlab_models(api):
    """Registers all models related to the evaluation lab namespace."""

    error_response = api.model(
        "EvaluationLabErrorResponse",
        {
            "error": fields.String(required=True, example="A detailed error message."),
        },
    )

    evaluator_model = api.model(
        "EvaluatorModel",
        {
            "id": fields.String(required=True, example="meta-llama/Llama-3.1-8B-Instruct"),
            "name": fields.String(required=True, example="Llama 3.1 8B Instruct"),
            "description": fields.String(required=True, example="Advanced 8B parameter model"),
        },
    )

    evaluation_criteria_response = api.model(
        "EvaluationCriteriaResponse",
        {
            "standard_criteria": fields.List(fields.String, required=True),
            "description": fields.String(required=True),
        },
    )

    preview_data_item = api.model(
        "PreviewDataItem",
        {
            "Contract Name": fields.String(required=True),
            "Contract Extracted Sentences": fields.String(required=True),
            "Predicted Label": fields.String(required=True),
            "Predicted Rationale": fields.String(required=True),
        },
    )

    evaluation_preview_response = api.model(
        "EvaluationPreviewResponse",
        {
            "preview_data": fields.List(fields.Nested(preview_data_item), required=True),
            "row_count": fields.Integer(required=True, example=100),
            "model_count": fields.Integer(required=True, example=3),
            "download_available": fields.Boolean(required=True, example=True),
        },
    )

    return {
        "error_response": error_response,
        "evaluator_model": evaluator_model,
        "evaluation_criteria_response": evaluation_criteria_response,
        "preview_data_item": preview_data_item,
        "evaluation_preview_response": evaluation_preview_response,
    }
