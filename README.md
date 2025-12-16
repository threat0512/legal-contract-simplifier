# Unambiguity - Document Analysis Platform

## Overview

**Unambiguity** is an AI-powered document analysis platform that helps identify and evaluate ambiguous language in legal documents, contracts, and other text-based content. The platform combines modern web technologies with advanced language models to provide comprehensive document analysis, search capabilities, and evaluation tools.

### Key Features

- **Document Upload & Processing**: Upload PDF and ZIP files for AI-powered analysis
- **Intelligent Search**: Search through processed documents with advanced filtering
- **Evaluation Lab**: Compare different AI models for ambiguity detection
- **Prompt Lab**: Create and test custom AI prompts for document analysis
- **Data Analysis**: Comprehensive analytics and insights on document collections
- **Real-time Processing**: Live updates during document analysis
- **Export Capabilities**: Download results in CSV and Excel formats

## System Architecture

Our platform follows a microservices architecture with clear separation of concerns:

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend       │    │   AI Models     │
│   (Next.js)     │◄──►│   (Flask)       │◄──►│   (Ollama)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Object        │    │   Database      │    │   Reverse       │
│   Storage       │    │   (PostgreSQL)  │    │   Proxy         │
│   (MinIO)       │    └─────────────────┘    │   (NGINX)       │
└─────────────────┘                           └─────────────────┘
```

### Technology Stack

#### Frontend
- **Next.js 15.5.4** - React framework with SSR capabilities
- **React 19.1.0** - Modern React with latest features
- **TypeScript** - Type-safe development
- **Jest + RTL** - Comprehensive testing framework

#### Backend
- **Flask** - Python web framework
- **SQLAlchemy** - Database ORM
- **Celery** - Asynchronous task processing
- **Python 3.13** - Latest Python features

#### AI & ML
- **Ollama** - Local LLM hosting and management
- **Multiple LLMs** - Support for various language models
- **Custom Agents** - Specialized AI agents for different tasks

#### Infrastructure
- **Docker Compose** - Service orchestration
- **PostgreSQL 18** - Primary database
- **MinIO** - S3-compatible object storage
- **NGINX** - Reverse proxy and load balancing

## Quick Start

### Prerequisites

- **Docker & Docker Compose** (v2.20+)
- **Git** for version control
- **Node.js 18+** (for local development)
- **Python 3.13+** (for local development)

### Docker Setup (Recommended)

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd capstone-project-25t3-3900-f15b-banana
   ```

2. **Environment Setup**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Start all services**
   ```bash
   # Standard setup
   docker-compose up -d

   # With GPU support (if available)
   docker-compose -f docker-compose.gpu.yml up -d
   ```

4. **Access the application**
   - **Frontend**: http://localhost:3000
   - **Backend API**: http://localhost:5001
   - **MinIO Console**: http://localhost:9001
   - **Database**: localhost:5432

### Local Development

#### Frontend Development
```bash
cd client
npm install
npm run dev
# Access at http://localhost:3000
```

#### Backend Development
```bash
cd server
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
# Access at http://localhost:5001
```

## Project Structure

```
unambiguity/
├── client/                   # Next.js Frontend Application
│   ├── src/app/              # App Router pages and components
│   ├── tests/                # Jest test suites
│   └── public/               # Static assets
├── server/                   # Flask Backend Application
│   ├── app/                  # Application modules
│   │   ├── api/             # REST API routes
│   │   ├── ai/              # AI models and agents
│   │   ├── db/              # Database operations
│   │   └── storage/         # File storage services
│   └── migrations/           # Database migrations
├── object/                   # MinIO object storage configuration
├── ollama/                   # AI model service configuration
├── nginx/                    # Reverse proxy configuration
├── docker-compose.yml        # Service orchestration
└── README.md                 # This file
```

## Testing

### Frontend Testing
```bash
cd client
npm test                      # Run all tests
npm run test:watch           # Watch mode
npm run test:coverage        # With coverage report
```

### Backend Testing
```bash
cd server
python -m pytest tests/     # Run all tests
python -m pytest --cov      # With coverage
```

### End-to-End Testing
```bash
# Start all services first
docker-compose up -d

# Run integration tests
npm run test:e2e
```

## Code Quality

We maintain high code quality through automated tools:

### Pre-commit Hooks
```bash
# Install pre-commit
pip install pre-commit

# Setup hooks
pre-commit install --config .client-pre-commit-config.yml
pre-commit install --config .server-pre-commit-config.yml

# Run manually
pre-commit run --all-files
```

### Linting & Formatting
```bash
# Frontend
cd client
npm run lint                 # ESLint
npm run format               # Prettier
npm run type-check           # TypeScript

# Backend
cd server
black .                      # Code formatting
flake8                       # Linting
mypy .                       # Type checking
```

## Deployment

### Development Environment
```bash
docker-compose up -d
```

### Production Environment
```bash
docker-compose -f docker-compose.prod.yml up -d
```

### Environment Variables

Key environment variables to configure:

```bash
# Database
POSTGRES_USER=banana
POSTGRES_PASSWORD=banana
POSTGRES_DB=banana-db

# MinIO
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin

# AI Models
OLLAMA_HOST=ollama:11434

# Application
FLASK_ENV=production
NEXT_PUBLIC_API_URL=http://localhost:5001
```

## Monitoring & Logging

### Health Checks
- **Database**: `GET /health/db`
- **MinIO**: `GET /health/storage`
- **AI Models**: `GET /health/ai`
- **Overall**: `GET /health`

### Logs
```bash
# View all service logs
docker-compose logs -f

# Specific service logs
docker-compose logs -f server
docker-compose logs -f client
```

## Contributing

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Install pre-commit hooks**: `pre-commit install`
4. **Make your changes** with tests
5. **Ensure all tests pass**: `npm test && python -m pytest`
6. **Commit your changes**: `git commit -m 'Add amazing feature'`
7. **Push to the branch**: `git push origin feature/amazing-feature`
8. **Open a Pull Request**

### Development Guidelines

- **Code Style**: Follow ESLint/Prettier (Frontend) and Black/Flake8 (Backend)
- **Testing**: Maintain >80% test coverage
- **Documentation**: Update README and inline docs
- **Type Safety**: Use TypeScript (Frontend) and type hints (Backend)

## Troubleshooting

### Common Issues

#### Docker Issues
```bash
# Reset all containers
docker-compose down -v
docker-compose up -d --build

# Check service health
docker-compose ps
```

#### Database Connection Issues
```bash
# Check database is running
docker-compose logs db

# Connect to database
docker-compose exec db psql -U banana -d banana-db
```

#### MinIO Access Issues
```bash
# Check MinIO logs
docker-compose logs minio

# Verify bucket creation
docker-compose exec minio mc ls minio/
```

## API Documentation

### REST API Endpoints

#### Upload Service
- `POST /api/upload/generate-url` - Generate presigned upload URL
- `POST /api/upload/confirm` - Confirm successful upload
- `GET /api/upload/documents` - List uploaded documents

#### Search Service
- `GET /api/search` - Search documents
- `POST /api/search/advanced` - Advanced search with filters

#### Evaluation Service
- `POST /api/evaluation/start` - Start evaluation job
- `GET /api/evaluation/results/:id` - Get evaluation results

#### PromptLab Service
- `GET /api/promptlab/prompts` - List custom prompts
- `POST /api/promptlab/prompts` - Create new prompt
- `PUT /api/promptlab/prompts/:id` - Update prompt

## Performance

### Benchmarks
- **Document Processing**: ~2-5 seconds per page
- **Search Response**: <100ms for basic queries
- **AI Evaluation**: ~1-3 seconds per document
- **File Upload**: Supports files up to 100MB

### Scaling Considerations
- **Horizontal Scaling**: Add more worker containers
- **Database**: Connection pooling and read replicas
- **Storage**: MinIO clustering for high availability
- **AI Models**: GPU acceleration support available

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Team

- **Frontend Team**: React/Next.js development
- **Backend Team**: Flask/Python API development  
- **AI/ML Team**: Model integration and optimization
- **DevOps Team**: Infrastructure and deployment

## Links

- **Project Repository**: [GitHub](repository-url)
- **Documentation**: [Wiki](wiki-url)
- **Issue Tracker**: [Issues](issues-url)
- **Deployment**: [Production URL](production-url)

---

## Support

For support, please:

1. Check the [troubleshooting section](#-troubleshooting)
2. Search [existing issues](issues-url)
3. Create a [new issue](issues-url) with:
   - Clear description
   - Steps to reproduce
   - Expected vs actual behavior
   - Environment details

---

**Built with love by Team Banana**
