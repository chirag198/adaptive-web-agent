# Implementation Guide - Adaptive Web Automation Agent

## Overview

This guide provides step-by-step instructions for implementing the Adaptive Web Automation Agent. Follow these instructions with your company's Copilot to build the system from specifications.

---

## Prerequisites

### Required Software

```bash
# System requirements
- Python 3.11+
- Node.js 18+ (for Playwright)
- PostgreSQL 15+
- Redis 7.2+
- Docker & Docker Compose
- Git

# Development tools
- VS Code or PyCharm
- Postman or similar API testing tool
- pgAdmin or DBeaver (database management)
```

### Required Accounts

- Claude API key (Anthropic)
- GitHub account (for version control)
- AWS/GCP/Azure account (for deployment)

---

## Phase 1: Environment Setup

### Step 1.1: Clone and Setup Project

```bash
# Create project directory
mkdir adaptive-web-agent
cd adaptive-web-agent

# Initialize git repository
git init
git add .
git commit -m "Initial commit with specifications"

# Create Python virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Create .env file
cat > .env << EOF
# Database
DATABASE_URL=postgresql://postgres:password@localhost:5432/adaptive_web_agent
REDIS_URL=redis://localhost:6379/0

# Claude API
ANTHROPIC_API_KEY=your_api_key_here

# Application
SECRET_KEY=generate_random_secret_key_here
ENVIRONMENT=development
DEBUG=True

# Security
JWT_SECRET_KEY=generate_another_random_key_here
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24
EOF

# Add .env to .gitignore
echo ".env" >> .gitignore
echo "venv/" >> .gitignore
echo "__pycache__/" >> .gitignore
echo "*.pyc" >> .gitignore
```

### Step 1.2: Install Dependencies

Create `requirements.txt`:

```txt
# Web Framework
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
pydantic-settings==2.1.0

# Database
sqlalchemy[asyncio]==2.0.23
asyncpg==0.29.0
alembic==1.13.0
psycopg2-binary==2.9.9

# PostgreSQL Extensions
pgvector==0.2.3

# Cache
redis==5.0.1
aioredis==2.0.1

# Task Queue
celery==5.3.4
kombu==5.3.4

# Browser Automation
playwright==1.40.0

# AI/ML
anthropic==0.7.8
sentence-transformers==2.2.2
numpy==1.26.2

# Utilities
python-dotenv==1.0.0
pyjwt==2.8.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.6
httpx==0.25.2

# Monitoring
prometheus-client==0.19.0
structlog==23.2.0

# Testing
pytest==7.4.3
pytest-asyncio==0.21.1
pytest-cov==4.1.0
httpx==0.25.2  # for testing FastAPI

# Development
black==23.12.0
ruff==0.1.8
mypy==1.7.1
```

Install:
```bash
pip install -r requirements.txt
playwright install chromium
```

### Step 1.3: Database Setup

**Instruction for Copilot**:
> "Create a Docker Compose file that sets up PostgreSQL 15 with pgvector extension and Redis 7.2. Include environment variables from .env file."

Expected file: `docker-compose.yml`

```yaml
version: '3.8'

services:
  postgres:
    image: ankane/pgvector:latest
    container_name: adaptive_web_agent_db
    environment:
      POSTGRES_DB: adaptive_web_agent
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./init-db.sql:/docker-entrypoint-initdb.d/init-db.sql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7.2-alpine
    container_name: adaptive_web_agent_cache
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  rabbitmq:
    image: rabbitmq:3.12-management
    container_name: adaptive_web_agent_queue
    environment:
      RABBITMQ_DEFAULT_USER: guest
      RABBITMQ_DEFAULT_PASS: guest
    ports:
      - "5672:5672"
      - "15672:15672"
    volumes:
      - rabbitmq_data:/var/lib/rabbitmq
    healthcheck:
      test: ["CMD", "rabbitmq-diagnostics", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

volumes:
  postgres_data:
  redis_data:
  rabbitmq_data:
```

Start services:
```bash
docker-compose up -d
```

---

## Phase 2: Database Schema Implementation

### Step 2.1: Create Database Models

**Instruction for Copilot**:
> "Using the schema from database-schema.md, create SQLAlchemy ORM models in src/models/ directory. Implement all tables, relationships, indexes, and triggers as specified."

Expected files:
- `src/models/base.py` - Base model class
- `src/models/user.py` - User model
- `src/models/profile.py` - Profile model
- `src/models/question.py` - Question model
- `src/models/answer.py` - Answer model
- `src/models/session.py` - Session and SessionEvent models
- `src/models/form_pattern.py` - FormPattern and ActionSequence models
- `src/models/__init__.py` - Export all models

### Step 2.2: Database Migrations

**Instruction for Copilot**:
> "Initialize Alembic and create migration scripts for all database models. Include setup for pgvector extension and all indexes from database-schema.md."

```bash
# Initialize Alembic
alembic init alembic

# Update alembic.ini with database URL
# Then create migration
alembic revision --autogenerate -m "Initial schema"

# Apply migration
alembic upgrade head
```

### Step 2.3: Database Connection

**Instruction for Copilot**:
> "Create database connection manager in src/database.py with async connection pooling, health checks, and session management. Reference architecture.md for connection pool configuration."

Expected file: `src/database.py`

---

## Phase 3: Core Services Implementation

### Step 3.1: Intelligence Service

**Instruction for Copilot**:
> "Implement Intelligence Service in src/services/intelligence.py following architecture.md specifications. Include:
> 1. Question-answer matching with semantic search
> 2. Confidence score calculation
> 3. Learning from corrections
> 4. Context detection
> 5. Pattern recognition
> Use Claude API for embeddings and local sentence-transformers as fallback."

Expected file: `src/services/intelligence.py`

Key functions to implement:
```python
class IntelligenceService:
    async def find_answer(self, question, context, profile_id)
    async def generate_embedding(self, text)
    async def learn_from_correction(self, question_id, old_answer, new_answer, ...)
    async def calculate_confidence(self, answer_id)
    async def detect_context(self, url, page_content)
    async def recognize_patterns(self, questions)
```

### Step 3.2: Cache Service

**Instruction for Copilot**:
> "Implement Cache Service in src/services/cache.py following architecture.md and token-optimization.md. Include:
> 1. Form pattern caching
> 2. Action sequence caching
> 3. DOM snapshot caching
> 4. Multi-level cache hierarchy
> 5. Smart cache invalidation
> Use Redis with proper TTLs and compression."

Expected file: `src/services/cache.py`

### Step 3.3: Automation Engine

**Instruction for Copilot**:
> "Implement Automation Engine in src/services/automation.py using Playwright. Include:
> 1. Browser control and navigation
> 2. Form analysis and field extraction
> 3. Action sequence execution
> 4. Screenshot capture (optimized)
> 5. Error detection and recovery
> 6. CAPTCHA detection
> Reference architecture.md for implementation details."

Expected file: `src/services/automation.py`

### Step 3.4: Orchestration Service

**Instruction for Copilot**:
> "Implement Orchestration Service in src/services/orchestration.py. Include:
> 1. Session lifecycle management
> 2. Workflow execution
> 3. Service coordination
> 4. Intervention handling
> 5. Checkpoint management
> Reference architecture.md for state machine implementation."

Expected file: `src/services/orchestration.py`

### Step 3.5: Profile Service

**Instruction for Copilot**:
> "Implement Profile Service in src/services/profile.py with:
> 1. Profile CRUD operations
> 2. Auto-selection logic
> 3. Profile inheritance
> 4. Data encryption for sensitive fields
> Use Fernet encryption from cryptography library."

Expected file: `src/services/profile.py`

### Step 3.6: Analytics Service

**Instruction for Copilot**:
> "Implement Analytics Service in src/services/analytics.py with:
> 1. Metric collection
> 2. Trend analysis
> 3. Dashboard data generation
> 4. Token usage tracking
> Use Prometheus for metrics."

Expected file: `src/services/analytics.py`

---

## Phase 4: API Implementation

### Step 4.1: API Structure

**Instruction for Copilot**:
> "Create FastAPI application structure in src/api/ with:
> 1. Main app in src/api/app.py
> 2. Router files for each resource
> 3. Dependency injection for services
> 4. Middleware for authentication, logging, CORS
> 5. Error handlers
> Reference api-specs.md for all endpoints."

Expected structure:
```
src/api/
├── app.py              # Main FastAPI app
├── dependencies.py     # Dependency injection
├── middleware.py       # Custom middleware
├── routers/
│   ├── auth.py        # Authentication endpoints
│   ├── profiles.py    # Profile management
│   ├── sessions.py    # Session management
│   ├── questions.py   # Q&A management
│   ├── intelligence.py # Intelligence endpoints
│   ├── analytics.py   # Analytics endpoints
│   └── patterns.py    # Form patterns
└── schemas/           # Pydantic models
    ├── auth.py
    ├── profile.py
    ├── session.py
    └── ...
```

### Step 4.2: Authentication

**Instruction for Copilot**:
> "Implement JWT-based authentication in src/api/auth.py with:
> 1. User registration with password hashing (bcrypt)
> 2. Login with JWT token generation
> 3. Token refresh
> 4. Token validation middleware
> Reference api-specs.md for endpoints."

### Step 4.3: API Routers

For each router file, use this instruction:

**Instruction for Copilot**:
> "Implement all endpoints from api-specs.md for [resource name]. Include:
> 1. Request/response models using Pydantic
> 2. Input validation
> 3. Authentication decorators
> 4. Error handling
> 5. OpenAPI documentation
> Follow exact API specifications including query parameters, request bodies, and response formats."

### Step 4.4: WebSocket Support

**Instruction for Copilot**:
> "Implement WebSocket endpoint in src/api/websocket.py for real-time session updates. Follow api-specs.md WebSocket specification with:
> 1. Connection authentication
> 2. Status updates
> 3. Intervention requests
> 4. Error notifications"

---

## Phase 5: Testing Implementation

### Step 5.1: Unit Tests

**Instruction for Copilot**:
> "Create unit tests in tests/unit/ for all services. Use pytest and pytest-asyncio. Mock external dependencies (Claude API, Playwright). Aim for 80%+ code coverage."

Structure:
```
tests/
├── unit/
│   ├── test_intelligence_service.py
│   ├── test_cache_service.py
│   ├── test_automation_engine.py
│   ├── test_orchestration_service.py
│   ├── test_profile_service.py
│   └── test_analytics_service.py
├── integration/
│   ├── test_api_auth.py
│   ├── test_api_profiles.py
│   ├── test_api_sessions.py
│   └── ...
└── e2e/
    ├── test_full_form_automation.py
    └── test_learning_workflow.py
```

### Step 5.2: Integration Tests

**Instruction for Copilot**:
> "Create integration tests in tests/integration/ for API endpoints. Use TestClient from FastAPI. Test database interactions and service integration. Reference api-specs.md for expected behaviors."

### Step 5.3: E2E Tests

**Instruction for Copilot**:
> "Create end-to-end tests in tests/e2e/ that test complete user workflows:
> 1. User registration → Profile creation → Form automation
> 2. Question learning workflow
> 3. Cache effectiveness
> Use real database (test container) and Playwright."

---

## Phase 6: Token Optimization Implementation

### Step 6.1: Caching Layer

**Instruction for Copilot**:
> "Implement all caching strategies from token-optimization.md:
> 1. Action sequence replay (zero tokens)
> 2. Multi-level cache hierarchy
> 3. Smart cache invalidation
> 4. Predictive cache warming
> Add metrics to track token savings."

### Step 6.2: Local Inference

**Instruction for Copilot**:
> "Implement local embedding generation using sentence-transformers in src/services/local_inference.py. Use 'all-MiniLM-L6-v2' model. Add fallback to Claude API if confidence is low."

### Step 6.3: Model Selection

**Instruction for Copilot**:
> "Implement model selection strategy from token-optimization.md in src/services/model_selector.py. Route tasks to Haiku/Sonnet/Opus based on complexity. Track cost savings."

---

## Phase 7: Monitoring & Observability

### Step 7.1: Prometheus Metrics

**Instruction for Copilot**:
> "Add Prometheus metrics to all services:
> 1. Request counters
> 2. Latency histograms
> 3. Business metrics (forms completed, interventions, tokens used)
> 4. Cache hit rates
> Expose metrics endpoint at /metrics"

### Step 7.2: Structured Logging

**Instruction for Copilot**:
> "Implement structured logging using structlog:
> 1. JSON formatted logs
> 2. Correlation IDs for request tracing
> 3. Log levels (DEBUG, INFO, WARNING, ERROR)
> 4. Context managers for session tracking
> Configure log output to stdout and file."

### Step 7.3: Health Checks

**Instruction for Copilot**:
> "Implement health check endpoints:
> 1. /health - basic liveness check
> 2. /health/detailed - check all dependencies
> Include database, Redis, RabbitMQ, Claude API checks."

---

## Phase 8: Deployment Setup

### Step 8.1: Docker Images

**Instruction for Copilot**:
> "Create multi-stage Dockerfile for production:
> 1. Build stage with all dependencies
> 2. Runtime stage with minimal footprint
> 3. Non-root user
> 4. Health check
> Create docker-compose.prod.yml for production deployment."

### Step 8.2: Kubernetes Manifests

**Instruction for Copilot**:
> "Create Kubernetes manifests in k8s/ directory:
> 1. Deployments for each service
> 2. Services for networking
> 3. ConfigMaps for configuration
> 4. Secrets for sensitive data
> 5. Ingress for external access
> 6. HorizontalPodAutoscaler for scaling"

### Step 8.3: CI/CD Pipeline

**Instruction for Copilot**:
> "Create GitHub Actions workflow in .github/workflows/ci.yml:
> 1. Run tests on PR
> 2. Build Docker images
> 3. Push to registry
> 4. Deploy to staging on merge to main
> 5. Deploy to production on tag"

---

## Phase 9: Documentation

### Step 9.1: API Documentation

**Instruction for Copilot**:
> "Ensure all FastAPI endpoints have proper OpenAPI documentation:
> 1. Descriptions for each endpoint
> 2. Request/response examples
> 3. Error codes
> 4. Authentication requirements
> Documentation will be auto-generated at /docs"

### Step 9.2: Developer Guide

**Instruction for Copilot**:
> "Create docs/developer-guide.md with:
> 1. Local development setup
> 2. Running tests
> 3. Debugging tips
> 4. Contributing guidelines
> 5. Code style guide"

### Step 9.3: User Guide

**Instruction for Copilot**:
> "Create docs/user-guide.md with:
> 1. Getting started tutorial
> 2. Creating profiles
> 3. Running automations
> 4. Understanding analytics
> 5. FAQ"

---

## Phase 10: Optimization & Tuning

### Step 10.1: Performance Testing

**Instruction for Copilot**:
> "Create performance tests using Locust in tests/performance/:
> 1. Load test API endpoints
> 2. Stress test concurrent sessions
> 3. Test cache performance
> 4. Profile token usage
> Generate performance reports."

### Step 10.2: Database Optimization

**Instruction for Copilot**:
> "Review and optimize database:
> 1. Analyze slow queries with EXPLAIN
> 2. Add missing indexes
> 3. Optimize pgvector queries
> 4. Configure connection pooling
> 5. Setup read replicas for analytics"

### Step 10.3: Cache Tuning

**Instruction for Copilot**:
> "Tune Redis cache:
> 1. Adjust TTLs based on usage patterns
> 2. Configure eviction policy
> 3. Optimize memory usage
> 4. Setup cache warming scripts"

---

## Phase 11: Job Discovery System Implementation (Epic 6)

### Step 11.1: Database Schema for Jobs

**Instruction for Copilot**:
> "Create SQLAlchemy models for Epic 6 tables from database-schema.md (Tables 13-19):
> 1. jobs - Job listings with vector embeddings
> 2. job_search_criteria - User search preferences
> 3. job_matches - Match scores and breakdowns
> 4. recruiters - Recruiter contact information
> 5. applications - Application tracking with status flow
> 6. outreach_emails - Email tracking with SendGrid integration
> 7. job_search_campaigns - Campaign management
> Include all indexes, especially vector indexes for semantic search."

Expected files:
```
src/models/job.py
src/models/job_search_criteria.py
src/models/job_match.py
src/models/recruiter.py
src/models/application.py
src/models/outreach_email.py
src/models/job_search_campaign.py
```

Migration:
```bash
alembic revision --autogenerate -m "Add job discovery tables (Epic 6)"
alembic upgrade head
```

### Step 11.2: Job Crawler Service

**Instruction for Copilot**:
> "Implement Job Crawler Service in src/services/job_crawler.py following Epic 6 specifications. Include:
> 1. Multi-source job board crawling (LinkedIn, Indeed, Glassdoor, etc.)
> 2. Playwright-based dynamic content handling
> 3. Rate limiting (1 request per 2 seconds per source)
> 4. Job data extraction (title, company, salary, description, location)
> 5. Deduplication using SHA-256 fingerprints
> 6. Respect robots.txt and implement random delays
> 7. Extract structured data and store in jobs table
>
> Target: Discover 100+ jobs per day per user."

Key functions to implement:
```python
class JobCrawlerService:
    async def crawl_all_sources(self, criteria: JobSearchCriteria)
    async def crawl_source(self, source: str, criteria, max_pages: int)
    async def extract_job_listings(self, page_html: str, source: str)
    async def deduplicate_jobs(self, new_jobs: List[Job])
    async def generate_fingerprint(self, job: Job) -> str
```

### Step 11.3: Job Matcher Service

**Instruction for Copilot**:
> "Implement Job Matcher Service in src/services/job_matcher.py following Epic 6 scoring algorithm. Include:
> 1. Weighted scoring: Title (30%), Skills (40%), Location (10%), Experience (10%), Salary (10%)
> 2. Semantic matching using sentence-transformers for job titles/descriptions
> 3. Skills extraction from job descriptions
> 4. Deal-breaker detection (exclude keywords, on-site vs remote)
> 5. Store scores in job_matches table with detailed breakdown
> 6. Re-scoring on profile updates
>
> Target: Score every job 0-100 with detailed breakdown."

Key functions to implement:
```python
class JobMatcherService:
    async def score_job(self, job: Job, user_profile: Profile) -> JobMatch
    async def score_title_match(self, job_title: str, desired_roles: List[str]) -> int
    async def score_skills_match(self, job_skills: List[str], user_skills: List[str]) -> int
    async def score_location_match(self, job_location: str, preferred: List[str]) -> int
    async def score_experience_match(self, required_yrs: int, user_yrs: int) -> int
    async def score_salary_match(self, job_salary: int, user_min: int) -> int
    async def extract_skills_from_description(self, description: str) -> List[str]
```

### Step 11.4: Recruiter Finder Service

**Instruction for Copilot**:
> "Implement Recruiter Finder Service in src/services/recruiter_finder.py with 5-strategy fallback approach:
> 1. Extract email from job posting (confidence: 95%)
> 2. LinkedIn search for recruiter profile
> 3. Hunter.io API lookup (integrate Hunter.io SDK)
> 4. Pattern-based guessing (first.last@company.com variants)
> 5. SMTP verification for guessed emails
>
> Store recruiter info with confidence scores. Target: 60%+ email discovery rate."

Key functions to implement:
```python
class RecruiterFinderService:
    async def find_recruiter(self, job: Job) -> Optional[Recruiter]
    async def extract_from_posting(self, description: str) -> Optional[str]
    async def search_linkedin(self, company: str, job_title: str) -> Optional[Recruiter]
    async def hunter_io_lookup(self, domain: str, first: str, last: str) -> Optional[str]
    async def guess_and_verify_email(self, domain: str, recruiter: Recruiter) -> Optional[str]
    async def verify_email_smtp(self, email: str) -> bool
```

External integrations needed:
```python
# src/integrations/hunter_io.py
class HunterIOClient:
    def __init__(self, api_key: str)
    async def email_finder(self, domain: str, first_name: str, last_name: str)
    async def email_verifier(self, email: str)

# src/integrations/linkedin.py
class LinkedInSearcher:
    async def search_people(self, company: str, keywords: List[str])
```

### Step 11.5: Email Outreach Service

**Instruction for Copilot**:
> "Implement Email Outreach Service in src/services/email_outreach.py with Claude-powered personalization:
> 1. Generate personalized emails using Claude Sonnet (not templates!)
> 2. Reference specific job requirements and company details
> 3. Highlight 2-3 relevant achievements from user profile
> 4. SendGrid integration with tracking (opens, clicks, replies)
> 5. Follow-up scheduling (7 days, 14 days)
> 6. CAN-SPAM compliance (unsubscribe link, sender info)
>
> Target: 30%+ open rate, 15-25% response rate."

Key functions to implement:
```python
class EmailOutreachService:
    async def generate_cold_email(self, job: Job, user: Profile, recruiter: Recruiter) -> dict
    async def send_email(self, to: str, subject: str, body: str, attachments: List) -> str
    async def schedule_followup(self, application_id: str, days: int) -> None
    async def track_email_opens(self, email_id: str) -> dict
    async def generate_followup_email(self, original_email: OutreachEmail, attempt: int) -> dict
```

SendGrid integration:
```python
# src/integrations/sendgrid.py
class SendGridClient:
    def __init__(self, api_key: str)
    async def send_email(self, to, subject, html_body, tracking=True)
    async def get_email_stats(self, message_id: str)
```

### Step 11.6: Job Application Service

**Instruction for Copilot**:
> "Implement Job Application Service in src/services/job_application.py for one-click applications:
> 1. Auto-apply workflow for jobs above threshold (default: 85%)
> 2. Use existing form automation engine for form filling
> 3. Detect and use 'Easy Apply' features (LinkedIn, Indeed)
> 4. Handle custom questions (flag for human review if open-ended)
> 5. Attach appropriate resume version
> 6. Track application in applications table with full pipeline
> 7. Respect daily application limits (default: 10, max: 20)
>
> Target: 90%+ automation (human only for interviews, custom questions)."

Key functions to implement:
```python
class JobApplicationService:
    async def quick_apply(self, job_id: str, profile_id: str) -> Application
    async def auto_apply_if_threshold_met(self, job_match: JobMatch) -> Optional[Application]
    async def handle_custom_questions(self, questions: List[dict]) -> dict
    async def track_application(self, application_id: str) -> Application
    async def check_daily_limit(self, user_id: str) -> bool
```

---

## Phase 12: Job Search Dashboard & Analytics

### Step 12.1: API Endpoints Implementation

**Instruction for Copilot**:
> "Implement all job search API endpoints from api-specs.md in src/api/routers/:
> 1. job_search.py - Campaign management and dashboard
> 2. applications.py - Application CRUD and status tracking
> 3. outreach.py - Email sending and tracking
>
> Include all query parameters, filters, sorting, pagination."

Router files to create:
```
src/api/routers/job_search.py
src/api/routers/applications.py
src/api/routers/outreach.py
```

Key endpoints:
- GET /job-search/dashboard
- POST /job-search/start
- GET /job-search/matches
- POST /applications/quick-apply/{job_id}
- PATCH /applications/{application_id}
- GET /job-search/analytics

### Step 12.2: Pydantic Schemas

**Instruction for Copilot**:
> "Create Pydantic request/response models in src/api/schemas/ for all job discovery endpoints. Follow api-specs.md specifications exactly for field names, types, and validation rules."

Schema files to create:
```
src/api/schemas/job.py
src/api/schemas/job_match.py
src/api/schemas/application.py
src/api/schemas/recruiter.py
src/api/schemas/outreach.py
```

### Step 12.3: Background Workers

**Instruction for Copilot**:
> "Implement Celery tasks for job discovery automation:
> 1. job_crawling_tasks.py - Daily scheduled crawling
> 2. job_matching_tasks.py - Background job scoring
> 3. email_outreach_tasks.py - Email sending queue
> 4. followup_tasks.py - Automated follow-ups at 7d and 14d
>
> Use Celery Beat for scheduling. Jobs should run daily at 6am."

Worker files:
```python
# src/workers/tasks/job_crawling_tasks.py
@celery_app.task
def daily_job_crawl(user_id: str):
    # Crawl all sources for active campaigns
    # Store discovered jobs
    # Trigger matching task

@celery_app.task
def crawl_single_source(source: str, criteria: dict):
    # Crawl one job board
    pass

# src/workers/tasks/job_matching_tasks.py
@celery_app.task
def score_new_jobs(user_id: str):
    # Score all new unscored jobs
    # Auto-apply if threshold met
    pass

# src/workers/tasks/email_outreach_tasks.py
@celery_app.task
def send_outreach_batch(application_ids: List[str]):
    # Send batch of outreach emails
    # Respect rate limits
    pass

# src/workers/tasks/followup_tasks.py
@celery_app.task
def send_followups():
    # Find applications needing follow-up
    # Send follow-up emails
    pass
```

Scheduler configuration:
```python
# src/workers/scheduler.py
from celery.schedules import crontab

celery_app.conf.beat_schedule = {
    'daily-job-crawl': {
        'task': 'src.workers.tasks.job_crawling_tasks.daily_job_crawl',
        'schedule': crontab(hour=6, minute=0),  # 6am daily
    },
    'check-followups': {
        'task': 'src.workers.tasks.followup_tasks.send_followups',
        'schedule': crontab(hour=10, minute=0),  # 10am daily
    },
}
```

### Step 12.4: Dashboard Frontend Integration

**Instruction for Copilot**:
> "Ensure WebSocket support for real-time job discovery updates:
> 1. New job match notifications
> 2. Application status changes
> 3. Email open/click/reply events
> 4. Interview scheduling
>
> Add WebSocket events to src/api/websocket.py."

WebSocket events:
```python
# New events to add
{
    "type": "new_job_match",
    "data": {
        "match_id": "...",
        "job_title": "...",
        "company": "...",
        "score": 92
    }
}

{
    "type": "application_status_change",
    "data": {
        "application_id": "...",
        "old_status": "applied",
        "new_status": "screening"
    }
}

{
    "type": "email_opened",
    "data": {
        "email_id": "...",
        "opened_at": "2024-01-20T11:22:00Z"
    }
}
```

### Step 12.5: Testing Job Discovery

**Instruction for Copilot**:
> "Create comprehensive tests for job discovery system:
>
> Unit tests:
> - test_job_crawler.py - Test crawling, deduplication
> - test_job_matcher.py - Test scoring algorithm
> - test_recruiter_finder.py - Test email finding strategies
> - test_email_outreach.py - Test email generation
> - test_job_application.py - Test auto-apply logic
>
> Integration tests:
> - test_api_job_search.py - Test job search endpoints
> - test_api_applications.py - Test application endpoints
> - test_api_outreach.py - Test outreach endpoints
>
> E2E tests:
> - test_full_job_discovery_workflow.py - Complete flow from crawl to apply
> - test_followup_workflow.py - Follow-up automation
>
> Mock external APIs (Hunter.io, SendGrid) in tests."

Test structure:
```bash
tests/unit/
├── test_job_crawler.py
├── test_job_matcher.py
├── test_recruiter_finder.py
├── test_email_outreach.py
└── test_job_application.py

tests/integration/
├── test_api_job_search.py
├── test_api_applications.py
└── test_api_outreach.py

tests/e2e/
├── test_full_job_discovery_workflow.py
└── test_followup_workflow.py
```

---

## Development Workflow

### Daily Development

```bash
# 1. Start development environment
docker-compose up -d

# 2. Run application
uvicorn src.api.app:app --reload --port 8000

# 3. Run tests
pytest tests/ -v --cov=src --cov-report=html

# 4. Check code quality
black src/ tests/
ruff check src/ tests/
mypy src/

# 5. View logs
docker-compose logs -f postgres redis
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "Add new field"

# Review migration file
cat alembic/versions/<revision_id>_*.py

# Apply migration
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

### Testing Strategy

```bash
# Run all tests
pytest tests/

# Run specific test suite
pytest tests/unit/test_intelligence_service.py

# Run with coverage
pytest tests/ --cov=src --cov-report=html
open htmlcov/index.html

# Run integration tests only
pytest tests/integration/ -v

# Run with specific marker
pytest -m "slow" tests/
```

---

## Troubleshooting

### Common Issues

**Issue**: Database connection fails
```bash
# Solution: Check if PostgreSQL is running
docker-compose ps
docker-compose logs postgres

# Restart if needed
docker-compose restart postgres
```

**Issue**: Redis connection timeout
```bash
# Solution: Check Redis
redis-cli ping
# Should return: PONG

# If not running:
docker-compose restart redis
```

**Issue**: Playwright browser not found
```bash
# Solution: Reinstall Playwright
playwright install chromium
```

**Issue**: Import errors
```bash
# Solution: Verify virtual environment
which python
pip list

# Reinstall dependencies
pip install -r requirements.txt
```

---

## Production Deployment Checklist

- [ ] All tests passing (unit, integration, E2E)
- [ ] Code coverage > 80%
- [ ] Security audit completed
- [ ] Environment variables configured
- [ ] Database migrations applied
- [ ] SSL certificates configured
- [ ] Monitoring dashboards setup
- [ ] Alerting configured
- [ ] Backup strategy in place
- [ ] Load testing completed
- [ ] Documentation up to date
- [ ] Rollback plan documented
- [ ] Rate limiting configured
- [ ] CORS properly configured
- [ ] API keys rotated

---

## Next Steps After Implementation

1. **User Acceptance Testing**: Get feedback from beta users
2. **Performance Optimization**: Profile and optimize bottlenecks
3. **Feature Enhancement**: Implement v1.1 features from claude.md
4. **Scale Testing**: Test system at 10x expected load
5. **Security Audit**: Third-party penetration testing
6. **Documentation**: Video tutorials and comprehensive guides

---

## Support & Resources

### Internal Documentation
- `claude.md` - Complete feature specifications
- `architecture.md` - System design and architecture
- `database-schema.md` - Database schema details
- `api-specs.md` - API endpoint specifications
- `token-optimization.md` - Token usage optimization strategies

### External Resources
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Playwright Documentation](https://playwright.dev/python/)
- [Claude API Documentation](https://docs.anthropic.com/)
- [PostgreSQL pgvector](https://github.com/pgvector/pgvector)

---

---

## Phase 11 & 12 Summary (Job Discovery)

**Time Estimate**: 3-4 weeks

**Dependencies**:
- Hunter.io API account (50 free searches/month)
- SendGrid account with tracking enabled
- sentence-transformers for local embeddings
- Additional Celery workers for job crawling

**Key Deliverables**:
1. Multi-source job crawler (10+ boards)
2. AI-powered job matching (0-100 scores)
3. Recruiter email finder (60%+ success rate)
4. Personalized outreach system
5. One-click auto-apply
6. Smart follow-up automation
7. Complete application dashboard

**Success Metrics**:
- 100+ jobs discovered per day per user
- 5-10% match rate (jobs scoring 70%+)
- 5-10 auto-applications per day
- 60%+ recruiter emails found
- 30%+ email open rate
- 15-25% response rate
- 8-12% interview rate

---

## Document Version
- **Version**: 2.0 (Added Job Discovery System - Epic 6)
- **Last Updated**: 2024-01-20
- **Status**: Ready for Implementation
