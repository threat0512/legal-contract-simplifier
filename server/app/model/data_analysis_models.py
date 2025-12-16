"""RESTX models for the data analysis namespace."""

from flask_restx import fields


def register_data_analysis_models(api):
    """Register Swagger models shared by the analytics endpoints."""

    error_response = api.model(
        "DataAnalysisErrorResponse",
        {
            "error": fields.String(required=True, description="Details about the failure."),
        },
    )

    sentence_length_point = api.model(
        "SentenceLengthPoint",
        {
            "length": fields.Integer(required=True, description="Word count for the sentence."),
            "count": fields.Integer(
                required=True, description="Number of sentences with that length."
            ),
        },
    )

    contract_stats = api.model(
        "ContractSentenceStats",
        {
            "contract_id": fields.String(required=True),
            "contract_name": fields.String(required=True),
            "sentence_count": fields.Integer(required=True),
            "avg_sentence_length": fields.Float(required=True),
            "median_sentence_length": fields.Float(required=True),
            "min_sentence_length": fields.Integer(required=True),
            "max_sentence_length": fields.Integer(required=True),
            "sentence_length_distribution": fields.List(
                fields.Nested(sentence_length_point), required=True
            ),
        },
    )

    sentences_per_contract_item = api.model(
        "SentencesPerContract",
        {
            "contract_id": fields.String(required=True),
            "contract_name": fields.String(required=True),
            "sentence_count": fields.Integer(required=True),
        },
    )

    skipped_contract = api.model(
        "SkippedContract",
        {
            "contract_id": fields.String(required=True),
            "contract_name": fields.String(required=True),
            "reason": fields.String(required=True),
        },
    )

    sentence_distribution_response = api.model(
        "SentenceDistributionResponse",
        {
            "total_contracts": fields.Integer(required=True),
            "processed_contracts": fields.Integer(required=True),
            "total_sentences": fields.Integer(required=True),
            "average_sentence_length": fields.Float(required=True),
            "median_sentence_length": fields.Float(required=True),
            "contracts": fields.List(fields.Nested(contract_stats), required=True),
            "sentences_per_contract": fields.List(
                fields.Nested(sentences_per_contract_item), required=True
            ),
            "skipped_contracts": fields.List(fields.Nested(skipped_contract), required=True),
            "generated_at": fields.DateTime(required=True, description="ISO timestamp"),
            "message": fields.String(required=False),
        },
    )

    heading_frequency_item = api.model(
        "HeadingFrequencyItem",
        {
            "heading": fields.String(required=True, description="Heading text"),
            "count": fields.Integer(required=True, description="Number of occurrences"),
        },
    )

    heading_frequencies_response = api.model(
        "HeadingFrequenciesResponse",
        {
            "total_contracts": fields.Integer(required=True),
            "processed_contracts": fields.Integer(required=True),
            "total_headings": fields.Integer(required=True),
            "unique_headings": fields.Integer(required=True),
            "heading_frequencies": fields.List(
                fields.Nested(heading_frequency_item), required=True
            ),
            "skipped_contracts": fields.List(fields.Nested(skipped_contract), required=True),
            "generated_at": fields.DateTime(required=True, description="ISO timestamp"),
            "message": fields.String(required=False),
        },
    )

    page_bucket = api.model(
        "PageBucket",
        {
            "page_range": fields.String(required=True, description="Page range (e.g., '1-5')"),
            "contract_count": fields.Integer(required=True, description="Number of contracts"),
        },
    )

    page_distribution_response = api.model(
        "PageDistributionResponse",
        {
            "total_contracts": fields.Integer(required=True),
            "processed_contracts": fields.Integer(required=True),
            "histogram": fields.List(fields.Nested(page_bucket), required=True),
            "skipped_contracts": fields.List(fields.Nested(skipped_contract), required=True),
            "generated_at": fields.DateTime(required=True, description="ISO timestamp"),
            "message": fields.String(required=False),
        },
    )

    return {
        "error_response": error_response,
        "contract_stats": contract_stats,
        "skipped_contract": skipped_contract,
        "sentence_length_point": sentence_length_point,
        "sentences_per_contract_item": sentences_per_contract_item,
        "sentence_distribution_response": sentence_distribution_response,
        "heading_frequency_item": heading_frequency_item,
        "heading_frequencies_response": heading_frequencies_response,
        "page_bucket": page_bucket,
        "page_distribution_response": page_distribution_response,
    }
