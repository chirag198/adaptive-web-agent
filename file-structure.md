# Project File Structure - Adaptive Web Automation Agent

## Complete Directory Layout

```
adaptive-web-agent/
├── README.md                          # Project overview and quick start
├── claude.md                          # Master specification document
├── architecture.md                    # System architecture and design
├── database-schema.md                 # Database schema specifications
├── api-specs.md                       # API endpoint specifications
├── token-optimization.md              # Token usage optimization strategies
├── implementation-guide.md            # Step-by-step implementation guide
├── test-specs.md                      # Testing strategy and specifications
├── file-structure.md                  # This file
│
├── .env                               # Environment variables (gitignored)
├── .env.example                       # Example environment variables
├── .gitignore                         # Git ignore patterns
├── requirements.txt                   # Python dependencies
├── pyproject.toml                     # Python project configuration
├── setup.py                           # Package setup script
├── Dockerfile                         # Docker image definition
├── docker-compose.yml                 # Docker Compose for development
├── docker-compose.prod.yml            # Docker Compose for production
│
├── alembic/                           # Database migrations
│   ├── versions/                      # Migration version files
│   │   ├── 001_initial_schema.py
│   │   ├── 002_add_indexes.py
│   │   └── ...
│   ├── env.py                         # Alembic environment config
│   ├── script.py.mako                 # Migration template
│   └── alembic.ini                    # Alembic configuration
│
├── src/                               # Source code
│   ├── __init__.py
│   │
│   ├── config.py                      # Configuration management
│   ├── database.py                    # Database connection and session
│   ├── constants.py                   # Application constants
│   ├── exceptions.py                  # Custom exceptions
│   │
│   ├── models/                        # SQLAlchemy ORM models
│   │   ├── __init__.py                # Export all models
│   │   ├── base.py                    # Base model class
│   │   ├── user.py                    # User model
│   │   ├── profile.py                 # Profile model
│   │   ├── question.py                # Question model
│   │   ├── answer.py                  # Answer model
│   │   ├── session.py                 # Session and SessionEvent models
│   │   ├── intervention_log.py        # InterventionLog model
│   │   ├── form_pattern.py            # FormPattern model
│   │   ├── action_sequence.py         # ActionSequence model
│   │   ├── learning_event.py          # LearningEvent model
│   │   ├── validation_rule.py         # ValidationRule model
│   │   ├── cache_metadata.py          # CacheMetadata model
│   │   ├── job.py                     # Job model (Epic 6)
│   │   ├── job_search_criteria.py     # JobSearchCriteria model (Epic 6)
│   │   ├── job_match.py               # JobMatch model (Epic 6)
│   │   ├── recruiter.py               # Recruiter model (Epic 6)
│   │   ├── application.py             # Application model (Epic 6)
│   │   ├── outreach_email.py          # OutreachEmail model (Epic 6)
│   │   └── job_search_campaign.py     # JobSearchCampaign model (Epic 6)
│   │
│   ├── services/                      # Business logic services
│   │   ├── __init__.py
│   │   │
│   │   ├── intelligence.py            # IntelligenceService
│   │   │   ├── QuestionMatcher
│   │   │   ├── AnswerSelector
│   │   │   ├── ConfidenceCalculator
│   │   │   ├── LearningEngine
│   │   │   └── PatternRecognizer
│   │   │
│   │   ├── cache.py                   # CacheService
│   │   │   ├── FormPatternCache
│   │   │   ├── ActionSequenceCache
│   │   │   ├── DOMSnapshotCache
│   │   │   └── SmartInvalidator
│   │   │
│   │   ├── automation.py              # AutomationEngine
│   │   │   ├── BrowserPool
│   │   │   ├── FormAnalyzer
│   │   │   ├── FieldInteractor
│   │   │   ├── ScreenshotCapture
│   │   │   └── ErrorRecovery
│   │   │
│   │   ├── orchestration.py           # OrchestrationService
│   │   │   ├── SessionManager
│   │   │   ├── WorkflowExecutor
│   │   │   ├── InterventionHandler
│   │   │   └── CheckpointManager
│   │   │
│   │   ├── profile.py                 # ProfileService
│   │   │   ├── ProfileCRUD
│   │   │   ├── ProfileSelector
│   │   │   ├── DataEncryption
│   │   │   └── ProfileMerger
│   │   │
│   │   ├── analytics.py               # AnalyticsService
│   │   │   ├── MetricsCollector
│   │   │   ├── TrendAnalyzer
│   │   │   ├── DashboardGenerator
│   │   │   └── TokenTracker
│   │   │
│   │   ├── local_inference.py         # Local model inference
│   │   │   ├── LocalEmbeddings
│   │   │   ├── QuestionClassifier
│   │   │   └── PatternMatcher
│   │   │
│   │   ├── model_selector.py          # LLM model selection
│   │   │   ├── ComplexityAnalyzer
│   │   │   ├── ModelRouter
│   │   │   └── CostOptimizer
│   │   │
│   │   ├── job_crawler.py             # JobCrawlerService (Epic 6)
│   │   │   ├── SourceScanner
│   │   │   ├── JobExtractor
│   │   │   ├── DeduplicationEngine
│   │   │   └── RateLimiter
│   │   │
│   │   ├── job_matcher.py             # JobMatcherService (Epic 6)
│   │   │   ├── ScoreCalculator
│   │   │   ├── SkillsMatcher
│   │   │   ├── SemanticMatcher
│   │   │   └── DealBreakerDetector
│   │   │
│   │   ├── recruiter_finder.py        # RecruiterFinderService (Epic 6)
│   │   │   ├── EmailExtractor
│   │   │   ├── LinkedInSearcher
│   │   │   ├── HunterIOClient
│   │   │   ├── EmailValidator
│   │   │   └── PatternGuesser
│   │   │
│   │   ├── email_outreach.py          # EmailOutreachService (Epic 6)
│   │   │   ├── EmailGenerator
│   │   │   ├── SendGridClient
│   │   │   ├── TrackingManager
│   │   │   └── FollowupScheduler
│   │   │
│   │   └── job_application.py         # JobApplicationService (Epic 6)
│   │       ├── QuickApplyHandler
│   │       ├── FormAutomation
│   │       ├── CustomQuestionHandler
│   │       └── ApplicationTracker
│   │
│   ├── api/                           # FastAPI application
│   │   ├── __init__.py
│   │   ├── app.py                     # Main FastAPI application
│   │   ├── dependencies.py            # Dependency injection
│   │   ├── middleware.py              # Custom middleware
│   │   ├── websocket.py               # WebSocket handler
│   │   │
│   │   ├── routers/                   # API route handlers
│   │   │   ├── __init__.py
│   │   │   ├── auth.py                # Authentication endpoints
│   │   │   ├── users.py               # User management
│   │   │   ├── profiles.py            # Profile management
│   │   │   ├── sessions.py            # Session management
│   │   │   ├── questions.py           # Question management
│   │   │   ├── answers.py             # Answer management
│   │   │   ├── intelligence.py        # Intelligence endpoints
│   │   │   ├── analytics.py           # Analytics endpoints
│   │   │   ├── patterns.py            # Form patterns
│   │   │   ├── job_search.py          # Job search endpoints (Epic 6)
│   │   │   ├── applications.py        # Applications endpoints (Epic 6)
│   │   │   ├── outreach.py            # Outreach endpoints (Epic 6)
│   │   │   └── admin.py               # Admin endpoints
│   │   │
│   │   └── schemas/                   # Pydantic models
│   │       ├── __init__.py
│   │       ├── auth.py                # Auth request/response models
│   │       ├── user.py                # User models
│   │       ├── profile.py             # Profile models
│   │       ├── session.py             # Session models
│   │       ├── question.py            # Question models
│   │       ├── answer.py              # Answer models
│   │       ├── intelligence.py        # Intelligence models
│   │       ├── analytics.py           # Analytics models
│   │       ├── form_pattern.py        # Form pattern models
│   │       ├── job.py                 # Job models (Epic 6)
│   │       ├── job_match.py           # Job match models (Epic 6)
│   │       ├── application.py         # Application models (Epic 6)
│   │       ├── recruiter.py           # Recruiter models (Epic 6)
│   │       ├── outreach.py            # Outreach email models (Epic 6)
│   │       ├── common.py              # Common/shared models
│   │       └── errors.py              # Error response models
│   │
│   ├── utils/                         # Utility functions
│   │   ├── __init__.py
│   │   ├── auth.py                    # Auth utilities (JWT, hashing)
│   │   ├── encryption.py              # Encryption utilities
│   │   ├── validation.py              # Validation utilities
│   │   ├── serialization.py           # Serialization helpers
│   │   ├── logging.py                 # Logging configuration
│   │   ├── metrics.py                 # Prometheus metrics
│   │   └── helpers.py                 # General helpers
│   │
│   ├── workers/                       # Background workers
│   │   ├── __init__.py
│   │   ├── celery_app.py              # Celery application
│   │   ├── tasks.py                   # Celery tasks
│   │   │   ├── automation_tasks.py    # Form automation tasks
│   │   │   ├── analytics_tasks.py     # Analytics computation tasks
│   │   │   ├── cache_tasks.py         # Cache maintenance tasks
│   │   │   ├── learning_tasks.py      # Learning/training tasks
│   │   │   ├── job_crawling_tasks.py  # Job crawling tasks (Epic 6)
│   │   │   ├── job_matching_tasks.py  # Job matching tasks (Epic 6)
│   │   │   ├── email_outreach_tasks.py # Email sending tasks (Epic 6)
│   │   │   └── followup_tasks.py      # Follow-up scheduling (Epic 6)
│   │   └── scheduler.py               # Task scheduling
│   │
│   └── cli/                           # Command-line interface
│       ├── __init__.py
│       ├── main.py                    # CLI entry point
│       ├── commands/                  # CLI commands
│       │   ├── db.py                  # Database commands
│       │   ├── user.py                # User management commands
│       │   ├── cache.py               # Cache management commands
│       │   └── dev.py                 # Development commands
│       └── utils.py                   # CLI utilities
│
├── tests/                             # Test suite
│   ├── __init__.py
│   ├── conftest.py                    # pytest configuration and fixtures
│   │
│   ├── fixtures/                      # Test fixtures
│   │   ├── __init__.py
│   │   ├── test_data.py               # Sample test data
│   │   ├── factories.py               # Model factories
│   │   └── mocks.py                   # Mock objects
│   │
│   ├── unit/                          # Unit tests
│   │   ├── __init__.py
│   │   ├── test_intelligence_service.py
│   │   ├── test_cache_service.py
│   │   ├── test_automation_engine.py
│   │   ├── test_orchestration_service.py
│   │   ├── test_profile_service.py
│   │   ├── test_analytics_service.py
│   │   ├── test_local_inference.py
│   │   ├── test_model_selector.py
│   │   └── test_utils.py
│   │
│   ├── integration/                   # Integration tests
│   │   ├── __init__.py
│   │   ├── test_api_auth.py
│   │   ├── test_api_profiles.py
│   │   ├── test_api_sessions.py
│   │   ├── test_api_questions.py
│   │   ├── test_api_analytics.py
│   │   ├── test_database.py
│   │   ├── test_cache.py
│   │   └── test_websocket.py
│   │
│   ├── e2e/                           # End-to-end tests
│   │   ├── __init__.py
│   │   ├── test_full_automation_workflow.py
│   │   ├── test_learning_workflow.py
│   │   ├── test_multi_profile_workflow.py
│   │   └── test_error_recovery.py
│   │
│   └── performance/                   # Performance tests
│       ├── __init__.py
│       ├── locustfile.py              # Locust load tests
│       ├── benchmarks.py              # pytest-benchmark tests
│       └── profiling.py               # Performance profiling
│
├── docs/                              # Additional documentation
│   ├── api/                           # API documentation
│   │   ├── openapi.json               # OpenAPI specification
│   │   └── postman_collection.json    # Postman collection
│   │
│   ├── guides/                        # User and developer guides
│   │   ├── quickstart.md              # Quick start guide
│   │   ├── user-guide.md              # User manual
│   │   ├── developer-guide.md         # Developer guide
│   │   ├── deployment-guide.md        # Deployment guide
│   │   └── troubleshooting.md         # Troubleshooting guide
│   │
│   ├── diagrams/                      # Architecture diagrams
│   │   ├── system-architecture.png
│   │   ├── data-flow.png
│   │   ├── deployment.png
│   │   └── sequence-diagrams/
│   │       ├── form-automation.png
│   │       ├── learning-flow.png
│   │       └── cache-strategy.png
│   │
│   └── adr/                           # Architecture Decision Records
│       ├── 001-database-choice.md
│       ├── 002-caching-strategy.md
│       ├── 003-authentication-method.md
│       └── ...
│
├── scripts/                           # Utility scripts
│   ├── setup_dev.sh                   # Development environment setup
│   ├── run_tests.sh                   # Run test suite
│   ├── deploy.sh                      # Deployment script
│   ├── backup_db.sh                   # Database backup
│   ├── seed_data.py                   # Seed database with test data
│   ├── generate_embeddings.py         # Pre-generate embeddings
│   ├── warm_cache.py                  # Warm up cache
│   └── benchmark.py                   # Run benchmarks
│├── frontend/                          # React SPA dashboard (see frontend-spec.md)
│   ├── index.html                     # Vite entry HTML
│   ├── package.json                   # NPM dependencies (React, Vite, Tailwind, Recharts, dnd-kit, FullCalendar)
│   ├── tsconfig.json                  # TypeScript config
│   ├── vite.config.ts                 # Vite config (proxies /api and /ws to backend in dev)
│   ├── tailwind.config.ts             # Tailwind + design tokens
│   ├── postcss.config.js
│   ├── .env.example                   # VITE_API_URL, VITE_WS_URL
│   ├── public/                        # Static assets (favicon, og image)
│   ├── dist/                          # Production build output (served by FastAPI)
│   └── src/
│       ├── main.tsx                   # Bootstrap: Router + QueryClient + Zustand
│       ├── App.tsx                    # Route table + AppShell
│       ├── routes/                    # One file per top-level view
│       │   ├── Login.tsx
│       │   ├── Register.tsx
│       │   ├── Overview.tsx           # KPI cards + charts + live activity
│       │   ├── Discover.tsx           # Criteria + crawl + import-by-URL
│       │   ├── Matches.tsx            # Scored jobs list + apply CTA
│       │   ├── Pipeline.tsx           # Kanban board (Applied→Screening→Interview→Offer)
│       │   ├── Interviews.tsx         # FullCalendar view
│       │   ├── Knowledge.tsx          # Q&A KB browser
│       │   ├── Profiles.tsx
│       │   ├── Sessions.tsx
│       │   └── Settings.tsx
│       ├── components/
│       │   ├── layout/                # AppShell, Sidebar, TopBar
│       │   ├── kpi/                   # KpiCard, AutonomyGauge, TokenSavingsBar
│       │   ├── charts/                # Recharts wrappers (autonomy, tokens, funnel, triggers)
│       │   ├── kanban/                # KanbanBoard, KanbanColumn, ApplicationCard (dnd-kit)
│       │   ├── jobs/                  # JobCard, JobFilters, ImportJobModal, ApplyModal
│       │   ├── forms/                 # CriteriaForm, ProfileForm, FieldArray (chip input)
│       │   └── ui/                    # Primitives: Button, Input, Modal, Toast, Tabs
│       ├── api/                       # Typed API client
│       │   ├── client.ts              # ky instance with auth header + 401 refresh
│       │   ├── auth.ts
│       │   ├── jobs.ts                # crawl, list, import
│       │   ├── matches.ts
│       │   ├── applications.ts        # create, list, updateStatus
│       │   ├── analytics.ts
│       │   ├── profiles.ts
│       │   ├── intelligence.ts
│       │   ├── sessions.ts
│       │   └── types.ts               # Generated from openapi.json (CI-enforced)
│       ├── hooks/
│       │   ├── useAuth.ts
│       │   ├── useWebSocket.ts        # Auto-reconnect WS client
│       │   ├── useLiveApplications.ts # Patches TanStack cache from WS events
│       │   └── useDebounced.ts
│       ├── stores/
│       │   ├── authStore.ts           # Zustand: token, user
│       │   └── notificationStore.ts   # Toast queue
│       ├── styles/
│       │   ├── globals.css            # Tailwind + design tokens
│       │   └── theme.ts               # Token mirror for Recharts
│       ├── lib/
│       │   ├── format.ts              # currency, relative time, percent
│       │   ├── score.ts               # score → color/label bucket
│       │   └── ws.ts                  # WebSocket client w/ exponential backoff
│       └── test/                      # Vitest + Testing Library + Playwright E2E
│├── k8s/                               # Kubernetes manifests
│   ├── namespace.yaml                 # Namespace definition
│   ├── configmap.yaml                 # Configuration
│   ├── secrets.yaml                   # Secrets (template)
│   │
│   ├── deployments/                   # Deployment manifests
│   │   ├── api-gateway.yaml
│   │   ├── orchestration-service.yaml
│   │   ├── automation-engine.yaml
│   │   ├── intelligence-service.yaml
│   │   ├── profile-service.yaml
│   │   └── analytics-service.yaml
│   │
│   ├── services/                      # Service manifests
│   │   ├── api-gateway-service.yaml
│   │   ├── database-service.yaml
│   │   ├── redis-service.yaml
│   │   └── rabbitmq-service.yaml
│   │
│   ├── ingress.yaml                   # Ingress configuration
│   ├── hpa.yaml                       # Horizontal Pod Autoscaler
│   ├── pvc.yaml                       # Persistent Volume Claims
│   └── jobs/                          # Kubernetes Jobs
│       ├── db-migration.yaml
│       └── cache-warming.yaml
│
├── .github/                           # GitHub configuration
│   ├── workflows/                     # GitHub Actions workflows
│   │   ├── ci.yml                     # Continuous Integration
│   │   ├── cd.yml                     # Continuous Deployment
│   │   ├── test.yml                   # Test workflow
│   │   ├── security-scan.yml          # Security scanning
│   │   └── release.yml                # Release workflow
│   │
│   ├── PULL_REQUEST_TEMPLATE.md       # PR template
│   ├── ISSUE_TEMPLATE/                # Issue templates
│   │   ├── bug_report.md
│   │   ├── feature_request.md
│   │   └── question.md
│   │
│   └── CODEOWNERS                     # Code ownership
│
├── monitoring/                        # Monitoring configuration
│   ├── prometheus/                    # Prometheus config
│   │   ├── prometheus.yml
│   │   ├── alerts.yml
│   │   └── rules.yml
│   │
│   ├── grafana/                       # Grafana dashboards
│   │   ├── dashboards/
│   │   │   ├── system-overview.json
│   │   │   ├── api-metrics.json
│   │   │   ├── automation-metrics.json
│   │   │   └── token-usage.json
│   │   └── datasources.yml
│   │
│   └── alertmanager/                  # Alert manager config
│       └── alertmanager.yml
│
├── migrations/                        # Data migrations (separate from schema)
│   ├── 001_import_default_questions.py
│   ├── 002_migrate_legacy_data.py
│   └── ...
│
├── logs/                              # Application logs (gitignored)
│   ├── app.log
│   ├── error.log
│   ├── access.log
│   └── automation.log
│
├── data/                              # Data files (gitignored)
│   ├── embeddings/                    # Cached embeddings
│   ├── models/                        # Local ML models
│   │   └── all-MiniLM-L6-v2/
│   ├── cache/                         # File-based cache
│   └── exports/                       # Data exports
│
└── tmp/                               # Temporary files (gitignored)
    ├── screenshots/                   # Temporary screenshots
    ├── sessions/                      # Session checkpoints
    └── uploads/                       # Temporary uploads
```

---

## File Descriptions

### Root Level Files

**README.md**: Project overview, quick start guide, installation instructions

**claude.md**: Complete product specifications with user stories, features, success metrics

**architecture.md**: System architecture, component descriptions, data flows, technology stack

**database-schema.md**: Database schema with all tables, relationships, indexes, views

**api-specs.md**: API endpoint specifications with request/response examples

**token-optimization.md**: Token usage optimization strategies and cost reduction techniques

**implementation-guide.md**: Step-by-step implementation instructions for Copilot

**test-specs.md**: Testing strategy, test cases, and coverage requirements

**file-structure.md**: This file - complete project directory layout

**.env**: Environment variables (NOT committed to git)

**.env.example**: Example environment variables template

**.gitignore**: Files and directories to ignore in git

**requirements.txt**: Python package dependencies

**pyproject.toml**: Python project metadata and tool configurations

**Dockerfile**: Production Docker image definition

**docker-compose.yml**: Local development Docker setup

**docker-compose.prod.yml**: Production Docker Compose configuration

---

### Source Code (`src/`)

**config.py**: Application configuration management (loads from .env)

**database.py**: Database connection pooling and session management

**constants.py**: Application-wide constants and enumerations

**exceptions.py**: Custom exception classes

---

### Models (`src/models/`)

Each model file defines a SQLAlchemy ORM model corresponding to database tables:
- Relationships between entities
- Validation constraints
- Helper methods

---

### Services (`src/services/`)

Business logic layer containing core application services. Each service is responsible for a specific domain:

**intelligence.py**: Question-answer matching, learning, semantic search

**cache.py**: Multi-level caching with Redis

**automation.py**: Browser automation with Playwright

**orchestration.py**: Session management and workflow execution

**profile.py**: Profile management and selection

**analytics.py**: Metrics collection and analysis

**local_inference.py**: Local ML inference for token optimization

**model_selector.py**: LLM model selection based on task complexity

---

### API (`src/api/`)

FastAPI application with REST endpoints and WebSocket support:

**app.py**: Main FastAPI application initialization

**dependencies.py**: Dependency injection for services, database sessions, authentication

**middleware.py**: Custom middleware (CORS, logging, error handling)

**routers/**: Route handlers for each resource type

**schemas/**: Pydantic models for request/response validation

---

### Utilities (`src/utils/`)

Helper functions and shared utilities:

**auth.py**: JWT token generation, password hashing

**encryption.py**: Data encryption/decryption (Fernet)

**validation.py**: Input validation helpers

**logging.py**: Structured logging configuration

**metrics.py**: Prometheus metrics definitions

---

### Workers (`src/workers/`)

Background task processing with Celery:

**celery_app.py**: Celery application configuration

**tasks.py**: Asynchronous task definitions

---

### Tests (`tests/`)

Comprehensive test suite:

**conftest.py**: pytest fixtures and configuration

**fixtures/**: Reusable test data and mock objects

**unit/**: Unit tests for individual functions/classes

**integration/**: Integration tests for API and services

**e2e/**: End-to-end workflow tests

**performance/**: Load testing and benchmarks

---

### Documentation (`docs/`)

Extended documentation:

**api/**: API documentation (OpenAPI, Postman)

**guides/**: User and developer guides

**diagrams/**: Architecture and flow diagrams

**adr/**: Architecture Decision Records

---

### Scripts (`scripts/`)

Utility scripts for common operations:

**setup_dev.sh**: Automate development environment setup

**run_tests.sh**: Run test suite with coverage

**deploy.sh**: Deployment automation

**seed_data.py**: Populate database with sample data

---

### Kubernetes (`k8s/`)

Kubernetes deployment manifests:

**deployments/**: Deployment specifications for each service

**services/**: Service definitions for networking

**ingress.yaml**: External access configuration

**hpa.yaml**: Auto-scaling configuration

---

### Monitoring (`monitoring/`)

Monitoring and alerting configuration:

**prometheus/**: Metrics collection config

**grafana/**: Dashboards for visualization

**alertmanager/**: Alert routing and notification

---

## Key Principles

### 1. Separation of Concerns
- **Models**: Data structure only
- **Services**: Business logic
- **API**: HTTP layer only
- **Utils**: Shared helpers

### 2. Dependency Injection
- Services receive dependencies via constructor
- Makes testing easier (mock dependencies)
- Improves code reusability

### 3. Configuration Management
- All config in `.env` file
- Never hardcode secrets
- Environment-specific overrides

### 4. Testing Strategy
- Unit tests for each service
- Integration tests for API
- E2E tests for workflows
- 80%+ code coverage

### 5. Documentation
- Code comments for complex logic
- Docstrings for all public functions
- README for each major directory
- ADRs for major decisions

---

## Import Paths

### Absolute Imports

All imports should use absolute paths from `src/`:

```python
# Good
from src.models.user import User
from src.services.intelligence import IntelligenceService
from src.api.dependencies import get_current_user

# Bad
from ..models.user import User
from .intelligence import IntelligenceService
```

### Common Import Patterns

```python
# Models
from src.models import User, Profile, Question, Answer

# Services
from src.services.intelligence import IntelligenceService
from src.services.cache import CacheService

# Schemas
from src.api.schemas.profile import ProfileCreate, ProfileResponse

# Utils
from src.utils.auth import create_access_token
from src.utils.logging import get_logger

# Database
from src.database import get_db
```

---

## Environment Variables

### Required Variables

```bash
# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/dbname
REDIS_URL=redis://localhost:6379/0

# Claude API
ANTHROPIC_API_KEY=sk-ant-...

# Application
SECRET_KEY=random-secret-key-here
ENVIRONMENT=development  # development, staging, production
DEBUG=True

# Security
JWT_SECRET_KEY=another-random-key
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24

# Feature Flags
ENABLE_CACHE=True
ENABLE_LOCAL_INFERENCE=True
ENABLE_ANALYTICS=True
```

### Optional Variables

```bash
# External Services
SENTRY_DSN=https://...  # Error tracking
PROMETHEUS_PORT=9090    # Metrics
GRAFANA_URL=http://...  # Dashboards

# Performance
MAX_WORKERS=4
BROWSER_POOL_SIZE=10
CACHE_TTL_SECONDS=2592000  # 30 days

# Limits
RATE_LIMIT_PER_HOUR=1000
MAX_CONCURRENT_SESSIONS=50
MONTHLY_TOKEN_LIMIT=1000000
```

---

---

## New Files for Epic 6 (Job Discovery System)

### Service Layer
- `src/services/job_crawler.py` - Multi-source job board crawling
- `src/services/job_matcher.py` - AI-powered job scoring and matching
- `src/services/recruiter_finder.py` - Recruiter email discovery
- `src/services/email_outreach.py` - Personalized email generation and sending
- `src/services/job_application.py` - One-click application automation

### Model Layer
- `src/models/job.py` - Job listings with embeddings
- `src/models/job_search_criteria.py` - User search preferences
- `src/models/job_match.py` - Job-user match scores
- `src/models/recruiter.py` - Recruiter contact information
- `src/models/application.py` - Application tracking
- `src/models/outreach_email.py` - Outreach email tracking
- `src/models/job_search_campaign.py` - Campaign management

### API Layer
- `src/api/routers/job_search.py` - Job search endpoints
- `src/api/routers/applications.py` - Application management endpoints
- `src/api/routers/outreach.py` - Email outreach endpoints
- `src/api/schemas/job.py` - Job Pydantic models
- `src/api/schemas/job_match.py` - Match Pydantic models
- `src/api/schemas/application.py` - Application Pydantic models
- `src/api/schemas/recruiter.py` - Recruiter Pydantic models
- `src/api/schemas/outreach.py` - Outreach email Pydantic models

### Worker Layer
- `src/workers/tasks/job_crawling_tasks.py` - Scheduled crawling
- `src/workers/tasks/job_matching_tasks.py` - Background matching
- `src/workers/tasks/email_outreach_tasks.py` - Email sending
- `src/workers/tasks/followup_tasks.py` - Follow-up scheduling

### External API Integrations
- `src/integrations/hunter_io.py` - Hunter.io API client (email finding)
- `src/integrations/sendgrid.py` - SendGrid API client (email sending)
- `src/integrations/linkedin.py` - LinkedIn scraping utilities

---

## Document Version
- **Version**: 2.0 (Added Job Discovery System Files)
- **Last Updated**: 2024-01-20
- **Status**: Ready for Implementation
