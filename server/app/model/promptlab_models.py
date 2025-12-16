from flask_restx import fields


def register_promptlab_models(api):
    error_response = api.model(
        "PromptLabErrorResponse",
        {
            "success": fields.Boolean(required=True, example=False),
            "error": fields.String(required=True, example="A detailed error message."),
        },
    )

    evaluate_file_request = api.model(
        "EvaluateFileRequest",
        {
            "agent_id": fields.String(
                required=False,
                description=(
                    "Agent ID for predefined analysis style "
                    "(required if custom_prompt not provided)"
                ),
            ),
            "model_id": fields.String(
                required=True, description="LLM model ID to use for analysis"
            ),
            "custom_prompt": fields.String(
                required=False,
                description=(
                    "Your custom analysis instruction. Just type your instruction "
                    "(e.g., 'Check for compliance issues'). No placeholders needed. "
                    "Required if agent_id not provided."
                ),
                example="Analyze each sentence for legal risks and ambiguity",
            ),
        },
    )

    sentence_evaluation = api.model(
        "SentenceEvaluation",
        {
            "row_number": fields.Integer(required=True),
            "contract_name": fields.String(required=True),
            "sentence": fields.String(required=True),
            "analysis": fields.String(required=True),
        },
    )

    evaluate_file_response = api.model(
        "EvaluateFileResponse",
        {
            "success": fields.Boolean(required=True, example=True),
            "evaluations": fields.List(fields.Nested(sentence_evaluation), required=True),
        },
    )

    evaluate_sentence_request = api.model(
        "EvaluateSentenceRequest",
        {
            "sentence": fields.String(
                required=True, description="The contract sentence to analyze"
            ),
            "contract_name": fields.String(
                required=False, description="Optional contract name for context"
            ),
            "agent_id": fields.String(
                required=True,
                description=(
                    "Agent ID for predefined analysis style (e.g., 'agent_plain', 'agent_legal')"
                ),
            ),
            "model_id": fields.String(
                required=True, description="LLM model ID to use for analysis"
            ),
        },
    )

    evaluate_sentence_response = api.model(
        "EvaluateFileResponse",
        {
            "success": fields.Boolean(required=True, example=True),
            "analysis": fields.String(required=True),
        },
    )

    return {
        "error_response": error_response,
        "evaluate_file_response": evaluate_file_response,
        "evaluate_file_request": evaluate_file_request,
        "evaluate_sentence_request": evaluate_sentence_request,
        "evaluate_sentence_response": evaluate_sentence_response,
    }
