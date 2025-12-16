from flask import current_app, request
from flask_restx import Namespace, Resource

from app.model.search_models import register_search_models
from app.service.search_service import SearchService

search_ns = Namespace("search", description="Search operations for extracted sentences")
models = register_search_models(search_ns)


def get_search_service():
    """Helper to get search service with MinIO."""
    if not current_app.minio_service:
        search_ns.abort(503, "MinIO service is unavailable")
    return SearchService(current_app.minio_service)


@search_ns.route("/csvs")
class ListSentenceCSVs(Resource):
    @search_ns.doc("list_sentence_csvs")
    @search_ns.response(200, "Success", models["list_csvs_response"])
    @search_ns.response(503, "Service unavailable", models["error_response"])
    def get(self):
        """
        List all sentence CSV files available in MinIO storage.

        Returns CSV files from processed PDFs, showing document names and metadata.
        """
        try:
            search_service = get_search_service()
            files = search_service.list_sentence_csvs()

            return {
                "success": True,
                "count": len(files),
                "files": files,
            }, 200

        except Exception as e:
            import traceback

            traceback.print_exc()
            search_ns.abort(500, f"Failed to list CSV files: {str(e)}")


@search_ns.route("/search")
class SearchSentences(Resource):
    @search_ns.doc("search_sentences")
    @search_ns.expect(models["search_request"], validate=True)
    @search_ns.response(200, "Success", models["search_response"])
    @search_ns.response(400, "Bad request", models["error_response"])
    @search_ns.response(503, "Service unavailable", models["error_response"])
    def post(self):
        """
        Search for sentences containing the query across all extracted sentence files.

        Returns matching sentences with document info and download links.
        Case-insensitive by default.
        """
        try:
            search_service = get_search_service()

            data = request.get_json()
            query = data.get("query", "").strip()
            case_sensitive = data.get("case_sensitive", False)

            if not query:
                search_ns.abort(400, "Search query cannot be empty")

            # Perform search
            results = search_service.search_sentences(query, case_sensitive=case_sensitive)

            return {
                "success": True,
                "query": query,
                "result_count": len(results),
                "results": results,
            }, 200

        except Exception as e:
            import traceback

            traceback.print_exc()
            search_ns.abort(500, f"Search failed: {str(e)}")


@search_ns.route("/document/<path:object_name>")
class GetDocumentSentences(Resource):
    @search_ns.doc("get_document_sentences")
    @search_ns.response(200, "Success", models["document_sentences_response"])
    @search_ns.response(404, "Not found", models["error_response"])
    @search_ns.response(503, "Service unavailable", models["error_response"])
    def get(self, object_name: str):
        """
        Get all sentences from a specific document CSV file.

        Args:
            object_name: MinIO object name (e.g., "csv/abc123_contract_sentences.csv")
        """
        try:
            search_service = get_search_service()

            # Check if file exists
            if not current_app.minio_service.file_exists(object_name):
                search_ns.abort(404, f"Document not found: {object_name}")

            # Get all sentences
            sentences = search_service.get_document_sentences(object_name)

            return {
                "success": True,
                "object_name": object_name,
                "sentence_count": len(sentences),
                "sentences": sentences,
            }, 200

        except Exception as e:
            import traceback

            traceback.print_exc()
            search_ns.abort(500, f"Failed to get document sentences: {str(e)}")
