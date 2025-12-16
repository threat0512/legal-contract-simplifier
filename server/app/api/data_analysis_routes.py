"""REST endpoints for analytics dashboards."""

from flask import current_app
from flask_restx import Namespace, Resource

from app.model.data_analysis_models import register_data_analysis_models

data_analysis_ns = Namespace("data-analysis", description="Data analytics for uploaded contracts")
models = register_data_analysis_models(data_analysis_ns)


@data_analysis_ns.route("/sentence-lengths")
class SentenceLengthDistribution(Resource):
    """Return histogram-ready sentence length data."""

    @data_analysis_ns.doc("sentence_length_distribution")
    @data_analysis_ns.response(200, "Success", models["sentence_distribution_response"])
    @data_analysis_ns.response(400, "Invalid request", models["error_response"])
    @data_analysis_ns.response(503, "Service unavailable", models["error_response"])
    def get(self):
        service = getattr(current_app, "data_analysis_service", None)
        if not service:
            data_analysis_ns.abort(503, "Data analysis service is not available")

        try:
            payload = service.compute_sentence_length_distribution()
            return payload, 200
        except ValueError as exc:
            data_analysis_ns.abort(400, str(exc))
        except RuntimeError as exc:
            data_analysis_ns.abort(503, str(exc))
        except Exception as exc:  # pragma: no cover - defensive clause
            data_analysis_ns.abort(500, f"Unable to build histogram: {str(exc)}")


@data_analysis_ns.route("/heading-frequencies")
class HeadingFrequencies(Resource):
    """Return most common headings across all uploaded contracts."""

    @data_analysis_ns.doc("heading_frequencies")
    @data_analysis_ns.response(200, "Success", models["heading_frequencies_response"])
    @data_analysis_ns.response(400, "Invalid request", models["error_response"])
    @data_analysis_ns.response(503, "Service unavailable", models["error_response"])
    def get(self):
        service = getattr(current_app, "data_analysis_service", None)
        if not service:
            data_analysis_ns.abort(503, "Data analysis service is not available")

        try:
            payload = service.compute_heading_frequencies()
            return payload, 200
        except ValueError as exc:
            data_analysis_ns.abort(400, str(exc))
        except RuntimeError as exc:
            data_analysis_ns.abort(503, str(exc))
        except Exception as exc:  # pragma: no cover - defensive clause
            data_analysis_ns.abort(500, f"Unable to compute heading frequencies: {str(exc)}")


@data_analysis_ns.route("/page-lengths")
class PageLengthDistribution(Resource):
    """Return page length distribution across all contracts."""

    @data_analysis_ns.doc("page_length_distribution")
    @data_analysis_ns.response(200, "Success", models["page_distribution_response"])
    @data_analysis_ns.response(400, "Invalid request", models["error_response"])
    @data_analysis_ns.response(503, "Service unavailable", models["error_response"])
    def get(self):
        service = getattr(current_app, "data_analysis_service", None)
        if not service:
            data_analysis_ns.abort(503, "Data analysis service is not available")

        try:
            payload = service.compute_page_length_distribution()
            return payload, 200
        except ValueError as exc:
            data_analysis_ns.abort(400, str(exc))
        except RuntimeError as exc:
            data_analysis_ns.abort(503, str(exc))
        except Exception as exc:
            data_analysis_ns.abort(500, f"Unable to build page distribution: {str(exc)}")
