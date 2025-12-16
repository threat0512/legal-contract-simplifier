import os

from app.ai import AgentRegistry, PromptRegistry
from app.ai.evaluation_models import EvaluatorModelRegistry
from app.ai.evaluation_prompts import EvaluationPromptRegistry
from app.ai.promptlab_models import PromptLabModelRegistry
from app.api.data_analysis_routes import data_analysis_ns
from app.api.delete_routes import delete_ns
from app.api.evaluation_routes import evaluation_ns
from app.api.files_routes import files_ns
from app.api.promptlab_routes import promptlab_ns
from app.api.search_routes import search_ns
from app.api.upload_routes import upload_ns
from app.db import db
from app.db.evaluation_jobs import EvaluationJob  # noqa: F401 - needed for db.create_all()
from app.db.files_table import File  # noqa: F401 - needed for db.create_all()
from app.db.promptlab_jobs import PromptLabJob  # noqa: F401 - needed for db.create_all()
from app.service.data_analysis_service import DataAnalysisService
from app.service.nltk_service import NLTKService
from app.storage.minio_service import MinioService
from app.utils.logger import get_logger, setup_application_logging
from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS
from flask_restx import Api

# Load environment variables FIRST
load_dotenv()

# Initialize centralized logging BEFORE everything else
logger = setup_application_logging()

# Initialize Flask app
app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Database configuration
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DB_URL")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Store logger in app context for access by other modules
app.logger = get_logger(__name__)

# Initialize Ollama Client for both labs
try:
    from app.service.ollama_client import OllamaClient

    app.ollama_client = OllamaClient(os.getenv("OLLAMA_HOST", "http://ollama:11434"))

    if app.ollama_client.is_available(retries=10, delay=10):
        logger.info("✓ Ollama service connected")

        # Initialize Prompt Lab registries
        app.promptlab_model_registry = PromptLabModelRegistry.default()
        app.prompt_registry = PromptRegistry.default()
        app.agent_registry = AgentRegistry.default()

        logger.info(
            f"✓ Prompt Lab loaded: {len(app.promptlab_model_registry.list())} models, "
            f"{len(app.agent_registry.list())} agents"
        )

        # Initialize Evaluation Lab registries
        app.evaluator_registry = EvaluatorModelRegistry.default()
        app.evaluation_prompt_registry = EvaluationPromptRegistry.default()

        logger.info(f"✓ Evaluation Lab loaded: {len(app.evaluator_registry.list())} models")

        # Initialize evaluation service
        from app.service.evaluation_service import EvaluationService

        app.evaluation_service = EvaluationService(
            evaluator_registry=app.evaluator_registry,
            prompt_registry=app.evaluation_prompt_registry,
            ollama_client=app.ollama_client,
        )
        logger.info("✓ Evaluation service initialized")

    else:
        logger.warning("!!! Ollama service not available")
        app.ollama_client = None
        app.promptlab_model_registry = None
        app.prompt_registry = None
        app.agent_registry = None
        app.evaluator_registry = None
        app.evaluation_prompt_registry = None
        app.evaluation_service = None

except Exception as e:
    logger.error(f"!!! Ollama initialization failed: {e}")
    import traceback

    logger.error(traceback.format_exc())
    app.ollama_client = None
    app.promptlab_model_registry = None
    app.prompt_registry = None
    app.agent_registry = None
    app.evaluator_registry = None
    app.evaluation_prompt_registry = None
    app.evaluation_service = None

# Initialize MinIO service from environment variables
app.data_analysis_service = None

try:
    app.minio_service = MinioService(
        endpoint=os.getenv("MINIO_ENDPOINT"),
        access_key=os.getenv("MINIO_ACCESS_KEY", "minioadmin"),
        secret_key=os.getenv("MINIO_SECRET_KEY", "minioadmin"),
        bucket_name=os.getenv("MINIO_BUCKET_NAME", "contracts"),
    )
    if not app.minio_service.check_connection():
        raise ConnectionError("!!! Unable to connect to MinIO server.")
    logger.info("✓ MinIO connected successfully")
except Exception as e:
    logger.error(f"!!! MinIO connection failed: {e}")
    logger.warning("Upload/delete endpoints will not work until MinIO is running.")
    logger.warning("Start MinIO with docker compose")
    app.minio_service = None

if app.minio_service:
    try:
        app.data_analysis_service = DataAnalysisService(app.minio_service)
        logger.info("✓ Data analysis service ready")
    except Exception as e:
        logger.error(f"!!! Data analysis service initialisation failed: {e}")
else:
    logger.warning("Data analysis service disabled because MinIO is unavailable.")

# Initialize database service
db.init_app(app)

# Handle database service missing
with app.app_context():
    try:
        db.create_all()
        logger.info("✓ Database connected and tables created.")
        app.database_available = True
    except Exception as e:
        logger.error(f"!!! Database connection failed: {e}")
        logger.warning("Application will start, but database-dependent endpoints will not work.")
        app.database_available = False

# Initialize NLTK service
app.nltk_service = None
app.nltk_available = False
try:
    app.nltk_service = NLTKService.get_instance()
    print("✓ NLTK service initialized")
    app.nltk_available = True
except Exception as e:
    print(f"!!! NLTK service initialization failed: {e}")
    app.nltk_service = None
    app.nltk_available = False


# Initialize Flask-RESTX API with Swagger UI
api = Api(
    app,
    version="1.0",
    title="COMP3900 Capstone API",
    description="API for PDF document upload, analysis, and evaluation",
    doc="/api/docs",
    prefix="/api",
)

# Register namespaces
api.add_namespace(upload_ns, path="/upload")
api.add_namespace(delete_ns, path="/delete")
api.add_namespace(files_ns, path="/files")
api.add_namespace(promptlab_ns, path="/promptlab")
api.add_namespace(evaluation_ns, path="/evaluation")
api.add_namespace(data_analysis_ns, path="/data-analysis")
api.add_namespace(search_ns, path="/search")


@app.route("/")
def welcome():
    db_status = "connected" if app.database_available else "disconnected"
    minio_status = "connected" if app.minio_service else "disconnected"
    prompt_status = "connected" if app.promptlab_model_registry else "disconnected"
    eval_status = "connected" if app.evaluator_registry else "disconnected"
    analysis_status = "ready" if app.data_analysis_service else "disabled"
    return (
        "<pre>Welcome to COMP3900 Capstone Project!"
        " Visit /api/docs for API documentation.\n\n"
        "Services Status:\n"
        f"Database:         {db_status}\n"
        f"MinIO:            {minio_status}\n"
        f"Prompt Lab AI:    {prompt_status}\n"
        f"Evaluation Lab:   {eval_status}\n"
        f"Data Analysis:    {analysis_status}</pre>"
    ), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=os.getenv("BACKEND_PORT", 5001), debug=True)
