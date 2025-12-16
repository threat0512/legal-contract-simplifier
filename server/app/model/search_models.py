from flask_restx import fields


def register_search_models(api):
    """Register search-related models for Swagger documentation."""

    # Error response
    error_response = api.model(
        "SearchErrorResponse",
        {
            "success": fields.Boolean(required=True, example=False),
            "error": fields.String(required=True, example="Search query cannot be empty"),
        },
    )

    # CSV file info
    csv_file_info = api.model(
        "CSVFileInfo",
        {
            "object_name": fields.String(
                required=True,
                description="MinIO object name",
                example="csv/abc123_contract_sentences.csv",
            ),
            "display_name": fields.String(
                required=True, description="Human-readable filename", example="contract.pdf"
            ),
            "size": fields.Integer(required=True, description="File size in bytes", example=12345),
            "last_modified": fields.String(
                required=True,
                description="ISO timestamp of last modification",
                example="2024-03-15T10:30:00Z",
            ),
        },
    )

    # Search result item
    search_result_item = api.model(
        "SearchResultItem",
        {
            "sentence": fields.String(
                required=True,
                description="The matching sentence text",
                example="This contract is valid for 12 months.",
            ),
            "page": fields.Integer(
                required=True, description="Page number where sentence appears", example=3
            ),
            "position": fields.Integer(
                required=False, description="Global position in document", example=42
            ),
            "word_count": fields.Integer(
                required=True, description="Number of words in sentence", example=7
            ),
            "document_name": fields.String(
                required=True, description="Name of the source document", example="contract.pdf"
            ),
            "csv_object_name": fields.String(
                required=True,
                description="MinIO object name of the CSV",
                example="csv/abc123_contract_sentences.csv",
            ),
            "csv_download_url": fields.String(
                required=False,
                description="Presigned URL to download CSV (1 hour expiry)",
                example="http://minio:9000/...",
            ),
            "excel_download_url": fields.String(
                required=False,
                description="Presigned URL to download Excel (1 hour expiry)",
                example="http://minio:9000/...",
            ),
        },
    )

    # Search request
    search_request = api.model(
        "SearchRequest",
        {
            "query": fields.String(
                required=True,
                description="Search term to find in sentences",
                example="payment terms",
            ),
            "case_sensitive": fields.Boolean(
                required=False,
                description="Whether search should be case-sensitive",
                default=False,
                example=False,
            ),
        },
    )

    # Search response
    search_response = api.model(
        "SearchResponse",
        {
            "success": fields.Boolean(required=True, example=True),
            "query": fields.String(required=True, example="payment terms"),
            "result_count": fields.Integer(required=True, example=5),
            "results": fields.List(
                fields.Nested(search_result_item),
                required=True,
                description="List of matching sentences",
            ),
        },
    )

    # List CSVs response
    list_csvs_response = api.model(
        "ListCSVsResponse",
        {
            "success": fields.Boolean(required=True, example=True),
            "count": fields.Integer(required=True, example=10),
            "files": fields.List(
                fields.Nested(csv_file_info),
                required=True,
                description="List of sentence CSV files",
            ),
        },
    )

    # Sentence item (for document sentences endpoint)
    sentence_item = api.model(
        "SentenceItem",
        {
            "sentence": fields.String(required=True, example="This is a sentence."),
            "page": fields.Integer(required=True, example=1),
            "position": fields.Integer(required=False, example=0),
            "local_position": fields.Integer(required=False, example=0),
            "word_count": fields.Integer(required=True, example=4),
            "char_count": fields.Integer(required=False, example=19),
        },
    )

    # Document sentences response
    document_sentences_response = api.model(
        "DocumentSentencesResponse",
        {
            "success": fields.Boolean(required=True, example=True),
            "object_name": fields.String(
                required=True, example="csv/abc123_contract_sentences.csv"
            ),
            "sentence_count": fields.Integer(required=True, example=150),
            "sentences": fields.List(
                fields.Nested(sentence_item),
                required=True,
                description="All sentences from the document",
            ),
        },
    )

    return {
        "error_response": error_response,
        "csv_file_info": csv_file_info,
        "search_result_item": search_result_item,
        "search_request": search_request,
        "search_response": search_response,
        "list_csvs_response": list_csvs_response,
        "sentence_item": sentence_item,
        "document_sentences_response": document_sentences_response,
    }
