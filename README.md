# VOX Backend - AI-Powered Communication Practice Platform

A production-ready backend service for AI-powered communication practice, featuring speech-to-text, LLM feedback generation, and comprehensive session management.

## 🚀 Features

- **Speech-to-Text Integration**: Support for OpenAI Whisper, AssemblyAI, and local models
- **LLM Feedback Generation**: Structured feedback on grammar, vocabulary, pronunciation, and fluency
- **Session Management**: Complete lifecycle management for practice sessions
- **Audio Processing Pipeline**: Asynchronous processing with background tasks
- **RESTful API**: Comprehensive API with authentication and rate limiting
- **Production Ready**: Docker, monitoring, logging, and CI/CD pipeline

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend       │    │   FastAPI        │    │   PostgreSQL    │
│   (React/Vue)    │◄──►│   Backend        │◄──►│   Database      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   S3 Storage    │
                       │   (Audio Files) │
                       └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   STT/LLM       │
                       │   Providers     │
                       └─────────────────┘
```

## 🛠️ Tech Stack

- **Framework**: FastAPI (Python 3.11+)
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Storage**: AWS S3 for audio files
- **STT**: OpenAI Whisper, AssemblyAI
- **LLM**: OpenAI GPT-4, local models
- **Background Tasks**: Celery with Redis
- **Monitoring**: Sentry, Prometheus, structured logging
- **Deployment**: Docker, Docker Compose

## 📋 Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- AWS S3 bucket
- OpenAI API key (optional)
- AssemblyAI API key (optional)

## 🚀 Quick Start

### 1. Clone and Setup

```bash
git clone <repository-url>
cd VOX/server
cp env.example .env
# Edit .env with your configuration
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Database Setup

```bash
# Run migrations
alembic upgrade head
```

### 4. Start Development Server

```bash
uvicorn app.main:app --reload
```

### 5. Using Docker Compose

```bash
docker-compose up -d
```

## 🔧 Configuration

Create a `.env` file based on `env.example`:

```env
# Database
DATABASE_URL=postgresql://username:password@localhost:5432/vox_db
DATABASE_URL_ASYNC=postgresql+asyncpg://username:password@localhost:5432/vox_db

# Redis
REDIS_URL=redis://localhost:6379/0

# AWS S3
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
S3_BUCKET_NAME=vox-audio-storage

# API Keys
OPENAI_API_KEY=your_openai_api_key
ASSEMBLYAI_API_KEY=your_assemblyai_api_key

# Security
SECRET_KEY=your_secret_key_here
JWT_SECRET_KEY=your_jwt_secret_key_here
```

## 📚 API Documentation

### Core Endpoints

#### Sessions

- `POST /api/sessions` - Create new session
- `POST /api/sessions/{id}/presign` - Get presigned upload URL
- `POST /api/sessions/{id}/complete` - Complete upload and start processing
- `GET /api/sessions/{id}` - Get session details
- `GET /api/sessions/{id}/status` - Get processing status
- `GET /api/sessions` - List sessions (paginated)

#### Admin

- `POST /api/admin/reprocess/{id}` - Reprocess session
- `GET /api/admin/sessions/stats` - Get processing statistics

### Example Usage

```python
import requests

# Create session
response = requests.post("http://localhost:8000/api/sessions/", json={
    "scenario": "interview"
})
session_id = response.json()["id"]

# Get presigned upload URL
upload_response = requests.post(f"http://localhost:8000/api/sessions/{session_id}/presign")
upload_url = upload_response.json()["upload_url"]

# Upload audio file (using presigned URL)
with open("audio.mp3", "rb") as f:
    requests.put(upload_url, data=f)

# Complete upload
requests.post(f"http://localhost:8000/api/sessions/{session_id}/complete", json={
    "audio_url": "https://bucket.s3.amazonaws.com/sessions/{session_id}/audio.mp3",
    "duration_seconds": 120.0
})

# Check status
status_response = requests.get(f"http://localhost:8000/api/sessions/{session_id}/status")
print(status_response.json())  # {"status": "processing", "stage": "stt", "progress": 25}

# Get results
results = requests.get(f"http://localhost:8000/api/sessions/{session_id}")
print(results.json())  # Complete session with transcript and feedback
```

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_sessions.py -v
```

## 🐳 Docker Deployment

### Development

```bash
docker-compose up -d
```

### Production

```bash
# Build image
docker build -t vox-backend .

# Run container
docker run -p 8000:8000 --env-file .env vox-backend
```

## 📊 Monitoring

### Health Checks

- `GET /health` - Application health status
- `GET /` - Basic API information

### Metrics

- Prometheus metrics available at `/metrics`
- Sentry integration for error tracking
- Structured logging with trace IDs

## 🔒 Security

- JWT authentication for protected endpoints
- Rate limiting per IP and user
- CORS configuration
- Trusted host middleware
- Input validation with Pydantic

## 🚀 Deployment

### Environment Variables

Ensure all required environment variables are set:

```bash
# Required
DATABASE_URL=postgresql://...
SECRET_KEY=...
JWT_SECRET_KEY=...

# Optional (for specific features)
OPENAI_API_KEY=...
ASSEMBLYAI_API_KEY=...
SENTRY_DSN=...
```

### Production Checklist

- [ ] Set up PostgreSQL database
- [ ] Configure Redis for Celery
- [ ] Set up AWS S3 bucket
- [ ] Configure API keys
- [ ] Set up monitoring (Sentry)
- [ ] Configure rate limiting
- [ ] Set up SSL/TLS
- [ ] Configure backup strategy

## 📈 Performance

### Benchmarks

- **Session Processing**: <20s for typical 90s audio
- **API Latency**: <250ms for session retrieval
- **Success Rate**: ≥95% for clean audio samples

### Scaling

- Horizontal scaling with load balancer
- Celery workers for background processing
- Database connection pooling
- Redis for caching and task queue

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Run the test suite
6. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:

- Create an issue in the repository
- Check the API documentation at `/docs`
- Review the logs for debugging

## 🔄 Changelog

### v1.0.0
- Initial release
- Core session management
- STT integration (OpenAI, AssemblyAI)
- LLM feedback generation
- Audio processing pipeline
- RESTful API
- Docker support
- Comprehensive testing
- CI/CD pipeline
