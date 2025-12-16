"""Prompt Lab API routes with streaming support."""

import json

from flask import Response, current_app, stream_with_context
from flask_restx import Namespace, Resource
from werkzeug.datastructures import FileStorage

from app.model.promptlab_models import register_promptlab_models
from app.service.promptlab_file_parser import PromptLabFileParser
from app.service.promptlab_service import PromptLabService, PromptLabValidator
from app.service.promptlab_streaming_service import PromptLabStreamingService
from app.utils.logger import get_logger

promptlab_ns = Namespace("promptlab", description="Prompt Lab evaluation operations")
models = register_promptlab_models(promptlab_ns)
logger = get_logger(__name__)

# File upload parser
upload_parser = promptlab_ns.parser()
upload_parser.add_argument("file", type=FileStorage, location="files", required=True)
upload_parser.add_argument("agent_id", type=str, location="form", required=False)
upload_parser.add_argument("model_id", type=str, location="form", required=True)
upload_parser.add_argument("custom_prompt", type=str, location="form", required=False)


def validate_promptlab():
    """Validate that Prompt Lab services are initialized."""
    if (
        not current_app.agent_registry
        or not current_app.prompt_registry
        or not current_app.promptlab_model_registry
    ):
        promptlab_ns.abort(503, "Prompt Lab not initialized")

    ollama_client = getattr(current_app, "ollama_client", None)
    if not ollama_client:
        promptlab_ns.abort(503, "Ollama client not configured")

    return ollama_client


def get_agent_model(agent_id: str, model_id: str):
    """Get and validate agent and model."""
    try:
        agent = current_app.agent_registry.get(agent_id)
    except KeyError as err:
        promptlab_ns.abort(400, str(err))

    try:
        model = current_app.promptlab_model_registry.get(model_id)
    except KeyError as err:
        promptlab_ns.abort(400, str(err))

    is_valid, error_msg = PromptLabValidator.validate_agent_model_compatibility(
        agent, model, model_registry=current_app.promptlab_model_registry
    )
    if not is_valid:
        promptlab_ns.abort(400, error_msg)

    return agent, model


@promptlab_ns.route("/evaluate-sentence")
class EvaluateSentenceResource(Resource):
    @promptlab_ns.expect(models["evaluate_sentence_request"], validate=True)
    @promptlab_ns.response(200, "Success", models["evaluate_sentence_response"])
    @promptlab_ns.response(400, "Validation error", models["error_response"])
    @promptlab_ns.response(503, "Service unavailable", models["error_response"])
    def post(self):
        """Evaluate a single sentence using a predefined agent (CHAT ONLY)."""
        ollama_client = validate_promptlab()
        payload = promptlab_ns.payload

        sentence = payload.get("sentence", "").strip()
        contract_name = payload.get("contract_name", "").strip()
        agent_id = payload["agent_id"]
        model_id = payload["model_id"]

        if not sentence:
            promptlab_ns.abort(400, "Sentence cannot be empty")

        agent, model = get_agent_model(agent_id, model_id)

        service = PromptLabService(
            ollama_client=ollama_client,
            model_registry=current_app.promptlab_model_registry,
            prompt_registry=current_app.prompt_registry,
            agent_registry=current_app.agent_registry,
        )

        try:
            analysis = service.evaluate_single_sentence(
                agent=agent,
                model=model,
                sentence=sentence,
                contract_name=contract_name or None,
            )
        except Exception as e:
            promptlab_ns.abort(500, f"AI inference failed: {str(e)}")

        return {"success": True, "analysis": analysis}, 200


@promptlab_ns.route("/analyze-file")
class AnalyzeFileResource(Resource):
    @promptlab_ns.expect(upload_parser)
    def post(self):
        """Analyze a file of contract sentences with row-by-row streaming."""
        ollama_client = validate_promptlab()
        args = upload_parser.parse_args()

        uploaded_file: FileStorage = args["file"]
        agent_id: str = args.get("agent_id")
        model_id: str = args["model_id"]
        custom_prompt: str = args.get("custom_prompt")

        # Validation
        has_agent = agent_id is not None and agent_id.strip() != ""
        has_custom = custom_prompt is not None and custom_prompt.strip() != ""

        if has_agent and has_custom:
            promptlab_ns.abort(400, "Cannot specify both agent_id and custom_prompt. Choose one.")
        if not has_agent and not has_custom:
            promptlab_ns.abort(400, "Must specify either agent_id or custom_prompt.")

        try:
            model = current_app.promptlab_model_registry.get(model_id)
        except KeyError as err:
            promptlab_ns.abort(400, str(err))

        # Get agent if using agent mode
        agent = None
        if has_agent:
            agent, model = get_agent_model(agent_id, model_id)

        return self._handle_streaming(uploaded_file, agent, model, custom_prompt, ollama_client)

    def _handle_streaming(self, uploaded_file, agent, model, custom_prompt, ollama_client):
        """Handle streaming row-by-row processing."""
        from app.db import db

        streaming_service = PromptLabStreamingService(
            ollama_client=ollama_client,
            model_registry=current_app.promptlab_model_registry,
            prompt_registry=current_app.prompt_registry,
            agent_registry=current_app.agent_registry,
            minio_service=current_app.minio_service,
            db=db,
        )

        # Parse file using utility
        try:
            df = PromptLabFileParser.parse_file(uploaded_file.filename, uploaded_file.read())
        except ValueError as err:
            promptlab_ns.abort(400, str(err))

        contract_name = (
            uploaded_file.filename.rsplit(".", 1)[0] if uploaded_file.filename else "Unknown"
        )

        # Create job
        job_id = streaming_service.create_job(uploaded_file.filename, len(df))

        def generate():
            """Generator function for SSE streaming."""
            results = []

            try:
                # Send job_id first
                yield f"data: {json.dumps({'type': 'job_id', 'job_id': job_id})}\n\n"

                # Process each row
                for idx, row in df.iterrows():
                    result = streaming_service.process_row(
                        job_id=job_id,
                        row_index=idx,
                        line_order=int(row["Line Order"]),
                        sentence=row["Sentence"],
                        agent=agent,
                        model=model,
                        contract_name=contract_name,
                        custom_prompt=custom_prompt,
                    )

                    results.append(result)

                    # Send progress update
                    progress_data = {
                        "type": "progress",
                        "current": idx + 1,
                        "total": len(df),
                        "result": result,
                    }
                    yield f"data: {json.dumps(progress_data)}\n\n"

                # Finalize job and save to MinIO
                final_data = streaming_service.finalize_job(job_id, results, contract_name)
                final_data["type"] = "complete"
                yield f"data: {json.dumps(final_data)}\n\n"

            except Exception as e:
                # Handle streaming errors gracefully
                error_data = {
                    "type": "error",
                    "message": str(e),
                    "job_id": job_id,
                }
                yield f"data: {json.dumps(error_data)}\n\n"
                streaming_service.mark_job_failed(job_id, str(e))

        return Response(
            stream_with_context(generate()),
            mimetype="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )


@promptlab_ns.route("/job/<string:job_id>")
class JobStatusResource(Resource):
    @promptlab_ns.doc("get_job_status")
    def get(self, job_id):
        """Get the status of a Prompt Lab job."""
        from app.db import db
        from app.service.promptlab_streaming_service import PromptLabStreamingService

        if not current_app.minio_service:
            promptlab_ns.abort(503, "MinIO service not available")

        streaming_service = PromptLabStreamingService(
            ollama_client=current_app.ollama_client,
            model_registry=current_app.promptlab_model_registry,
            prompt_registry=current_app.prompt_registry,
            agent_registry=current_app.agent_registry,
            minio_service=current_app.minio_service,
            db=db,
        )

        status = streaming_service.get_job_status(job_id)
        if not status:
            promptlab_ns.abort(404, f"Job {job_id} not found")

        return {"success": True, "job": status}, 200
