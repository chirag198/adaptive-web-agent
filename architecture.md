# System Architecture - Adaptive Web Automation Agent

## Architecture Overview

### Architecture Style
**Microservices + Event-Driven Architecture**

The system uses a modular microservices approach with event-driven communication for scalability and loose coupling. Core services are separated by domain responsibility and communicate via message queues and REST APIs.

### High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         Client Layer                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │ Web Dashboard│  │  CLI Tool    │  │  Browser Ext │          │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘          │
└─────────┼──────────────────┼──────────────────┼─────────────────┘
          │                  │                  │
          └──────────────────┼──────────────────┘
                             │
                    ┌────────▼────────┐
                    │   API Gateway   │
                    │  (FastAPI/Kong) │
                    └────────┬────────┘
                             │
        ┏━━━━━━━━━━━━━━━━━━━━┻━━━━━━━━━━━━━━━━━━━━┓
        ┃         Service Layer (Microservices)    ┃
        ┃                                           ┃
        ┃  ┌─────────────────┐  ┌───────────────┐ ┃
        ┃  │ Orchestration   │  │  Automation   │ ┃
        ┃  │    Service      │  │    Engine     │ ┃
        ┃  └────────┬────────┘  └───────┬───────┘ ┃
        ┃           │                    │          ┃
        ┃  ┌────────▼────────┐  ┌───────▼───────┐ ┃
        ┃  │   Intelligence  │  │    Cache      │ ┃
        ┃  │     Service     │  │   Service     │ ┃
        ┃  │  (Q&A, Learn)   │  │  (Redis)      │ ┃
        ┃  └────────┬────────┘  └───────┬───────┘ ┃
        ┃           │                    │          ┃
        ┃  ┌────────▼────────┐  ┌───────▼───────┐ ┃
        ┃  │    Profile      │  │   Analytics   │ ┃
        ┃  │    Service      │  │    Service    │ ┃
        ┃  └─────────────────┘  └───────────────┘ ┃
        ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
                             │
        ┌────────────────────┼────────────────────┐
        │         Data & Integration Layer        │
        │                                          │
        │  ┌──────────┐ ┌──────────┐ ┌─────────┐ │
        │  │PostgreSQL│ │  Redis   │ │RabbitMQ │ │
        │  │ (+pgvector)│ │  Cache   │ │  Queue  │ │
        │  └──────────┘ └──────────┘ └─────────┘ │
        └──────────────────────────────────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │         External Services               │
        │  ┌──────────┐ ┌──────────┐            │
        │  │Claude API│ │ Playwright│            │
        │  │Anthropic │ │  Browser  │            │
        │  └──────────┘ └──────────┘            │
        └──────────────────────────────────────────┘
```

---

## Core Components

### 1. API Gateway

**Purpose**: Single entry point for all client requests, handles routing, authentication, rate limiting.

**Technology**: FastAPI + Kong/Traefik

**Responsibilities**:
- Request routing to appropriate services
- Authentication & authorization (JWT)
- Rate limiting and throttling
- Request/response transformation
- API versioning
- CORS handling
- Request logging and tracing

**Endpoints**:
```
/api/v1/sessions/*      → Orchestration Service
/api/v1/questions/*     → Intelligence Service
/api/v1/profiles/*      → Profile Service
/api/v1/analytics/*     → Analytics Service
/api/v1/cache/*         → Cache Service
```

**Configuration**:
```yaml
rate_limiting:
  per_user: 1000 requests/hour
  per_ip: 100 requests/minute

authentication:
  method: JWT
  token_expiry: 24h
  refresh_enabled: true

cors:
  allowed_origins: ["https://app.yourdomain.com"]
  allowed_methods: ["GET", "POST", "PUT", "DELETE"]
```

---

### 2. Orchestration Service

**Purpose**: Manages automation sessions, coordinates between services, handles workflow execution.

**Technology**: Python + FastAPI + Celery

**Responsibilities**:
- Session lifecycle management (create, pause, resume, terminate)
- Task queue management
- Workflow execution
- Service coordination
- Progress tracking
- Error handling and retries
- Checkpoint management

**Key Functions**:

```python
class OrchestrationService:
    async def create_session(self, user_id, profile_id, target_url):
        """Create new automation session"""
        # 1. Validate user and profile
        # 2. Initialize browser context
        # 3. Create session record
        # 4. Queue first task
        # 5. Return session_id

    async def execute_workflow(self, session_id, workflow_def):
        """Execute multi-step workflow"""
        # 1. Parse workflow definition
        # 2. Execute steps sequentially
        # 3. Handle conditional logic
        # 4. Checkpoint progress
        # 5. Handle errors with retry logic

    async def handle_intervention(self, session_id, question, context):
        """Request human intervention"""
        # 1. Pause session
        # 2. Query Intelligence Service for suggestions
        # 3. Send notification to user
        # 4. Wait for user response
        # 5. Resume session with answer

    async def checkpoint_session(self, session_id, state):
        """Save session state for recovery"""
        # 1. Serialize current state
        # 2. Store in database
        # 3. Mark checkpoint timestamp
```

**State Machine**:
```
States: CREATED → INITIALIZING → RUNNING → PAUSED →
        COMPLETED / FAILED / CANCELLED

Transitions:
- CREATED → INITIALIZING: on session creation
- INITIALIZING → RUNNING: browser ready
- RUNNING → PAUSED: intervention needed or user pause
- PAUSED → RUNNING: user provides input
- RUNNING → COMPLETED: workflow finished successfully
- RUNNING → FAILED: unrecoverable error
- ANY → CANCELLED: user cancellation
```

---

### 3. Automation Engine

**Purpose**: Executes browser automation, form filling, navigation, and action sequences.

**Technology**: Python + Playwright + AsyncIO

**Responsibilities**:
- Browser control and navigation
- DOM interaction (click, fill, select)
- Screenshot capture
- Form analysis and extraction
- Action sequence execution
- Dynamic content handling
- Error detection and recovery

**Key Functions**:

```python
class AutomationEngine:
    def __init__(self, browser_type='chromium'):
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright[browser_type].launch()

    async def analyze_form(self, page, url):
        """Analyze form structure"""
        # 1. Navigate to URL
        # 2. Wait for page load
        # 3. Identify forms on page
        # 4. Extract field definitions
        # 5. Detect validation rules
        # 6. Generate form signature
        # Return FormPattern object

    async def fill_field(self, page, selector, value, field_type):
        """Fill single form field"""
        # 1. Wait for field to be visible
        # 2. Clear existing value
        # 3. Type new value based on field_type
        # 4. Trigger change events
        # 5. Validate input
        # 6. Handle validation errors

    async def execute_sequence(self, page, sequence):
        """Execute cached action sequence"""
        # 1. Validate sequence against current page
        # 2. Execute steps in order
        # 3. Wait for animations/transitions
        # 4. Verify each step success
        # 5. Rollback on failure

    async def capture_screenshot(self, page, selector=None):
        """Capture page or element screenshot"""
        # 1. If selector provided, locate element
        # 2. Crop to element bounds
        # 3. Compress image
        # 4. Return base64 or save to storage

    async def detect_captcha(self, page):
        """Detect CAPTCHA presence"""
        # Check for common CAPTCHA selectors
        captcha_selectors = [
            'iframe[src*="recaptcha"]',
            'iframe[src*="hcaptcha"]',
            '.g-recaptcha',
            '#captcha'
        ]
        return await page.locator(','.join(captcha_selectors)).count() > 0
```

**Browser Pool Management**:
```python
class BrowserPool:
    """Manage pool of browser instances for concurrent sessions"""
    def __init__(self, pool_size=10):
        self.pool_size = pool_size
        self.browsers = []
        self.available = asyncio.Queue()

    async def acquire(self):
        """Get browser from pool"""
        if self.available.empty() and len(self.browsers) < self.pool_size:
            browser = await self._create_browser()
            return browser
        return await self.available.get()

    async def release(self, browser):
        """Return browser to pool"""
        await self.available.put(browser)
```

---

### 4. Intelligence Service

**Purpose**: Question-answer matching, learning, semantic search, confidence scoring.

**Technology**: Python + FastAPI + pgvector + Claude API

**Responsibilities**:
- Question embedding generation
- Semantic similarity search
- Answer confidence calculation
- Learning from corrections
- Pattern recognition
- Context detection
- Category classification

**Key Functions**:

```python
class IntelligenceService:
    def __init__(self):
        self.db = DatabaseConnection()
        self.claude_client = AnthropicClient()
        self.vector_store = PgVectorStore()

    async def find_answer(self, question, context, profile_id):
        """Find best answer for question"""
        # 1. Generate question embedding
        # 2. Search vector database (cosine similarity)
        # 3. Filter by context and profile
        # 4. Calculate confidence scores
        # 5. Return top answer with confidence

    async def generate_embedding(self, text):
        """Generate vector embedding for text"""
        response = await self.claude_client.embeddings.create(
            model="claude-3-opus-20240229",
            input=text
        )
        return response.embedding

    async def learn_from_correction(self, question_id, old_answer,
                                    new_answer, context, profile_id):
        """Update system based on user correction"""
        # 1. Decrease confidence of old answer
        # 2. Create or increase confidence of new answer
        # 3. Log correction event
        # 4. Update pattern recognition
        # 5. Notify analytics service

    async def calculate_confidence(self, answer_id):
        """Calculate confidence score for answer"""
        answer = await self.db.get_answer(answer_id)

        # Base confidence from usage
        base_confidence = min(answer.successful_uses * 10, 80)

        # Penalty for corrections
        correction_penalty = answer.corrections * 20

        # Time decay (older answers less confident)
        days_since_use = (now() - answer.last_used).days
        time_decay = min(days_since_use * 0.5, 20)

        # Context match bonus
        context_bonus = 10 if answer.context == current_context else 0

        confidence = max(0, min(100,
            base_confidence - correction_penalty - time_decay + context_bonus
        ))

        return confidence

    async def detect_context(self, url, page_content):
        """Detect context from URL and page content"""
        # 1. Check domain patterns (e.g., linkedin.com → job)
        # 2. Analyze page keywords using Claude
        # 3. Check meta tags
        # 4. Return context with confidence

    async def recognize_patterns(self, questions):
        """Identify patterns across questions"""
        # 1. Cluster similar questions
        # 2. Extract common themes
        # 3. Generate category suggestions
        # 4. Update pattern database
```

**Embedding Strategy**:
- Use Claude API for initial embeddings (high quality)
- Cache embeddings in PostgreSQL pgvector
- Fallback to sentence-transformers for offline mode
- Re-embed questions quarterly to capture language drift

**Similarity Search**:
```sql
-- pgvector query for semantic search
SELECT
    question_id,
    question_text,
    1 - (embedding <=> $1) AS similarity,
    category,
    use_count
FROM questions
WHERE
    1 - (embedding <=> $1) > 0.85  -- threshold
    AND contexts @> ARRAY[$2]       -- context filter
ORDER BY similarity DESC
LIMIT 10;
```

---

### 5. Cache Service

**Purpose**: High-performance caching for form patterns, action sequences, and temporary data.

**Technology**: Redis + Redis Modules (RedisJSON, RedisSearch)

**Responsibilities**:
- Form pattern caching
- Action sequence caching
- Session state caching
- API response caching
- DOM snapshot caching
- Temporary data storage

**Cache Strategy**:

```python
class CacheService:
    def __init__(self):
        self.redis = Redis(
            host='localhost',
            port=6379,
            decode_responses=True,
            max_connections=50
        )

    async def get_form_pattern(self, domain, url_pattern):
        """Get cached form pattern"""
        cache_key = f"form_pattern:{domain}:{hash(url_pattern)}"
        pattern = await self.redis.get(cache_key)

        if pattern:
            # Cache hit
            await self.redis.expire(cache_key, 86400 * 30)  # extend TTL
            return json.loads(pattern)
        return None

    async def set_form_pattern(self, domain, url_pattern, pattern):
        """Cache form pattern"""
        cache_key = f"form_pattern:{domain}:{hash(url_pattern)}"
        await self.redis.setex(
            cache_key,
            86400 * 30,  # 30 days TTL
            json.dumps(pattern)
        )

    async def get_action_sequence(self, form_signature):
        """Get cached action sequence"""
        cache_key = f"action_seq:{form_signature}"
        sequence = await self.redis.get(cache_key)

        if sequence:
            # Increment usage counter
            await self.redis.hincrby(
                f"action_seq_stats:{form_signature}",
                "usage_count",
                1
            )
            return json.loads(sequence)
        return None

    async def invalidate_pattern(self, domain, url_pattern):
        """Invalidate cached pattern when form changes"""
        cache_key = f"form_pattern:{domain}:{hash(url_pattern)}"
        await self.redis.delete(cache_key)

    async def cache_dom_snapshot(self, session_id, page_url, dom_data):
        """Cache DOM snapshot for incremental updates"""
        cache_key = f"dom_snapshot:{session_id}:{hash(page_url)}"
        await self.redis.setex(
            cache_key,
            3600,  # 1 hour TTL
            compress(json.dumps(dom_data))  # compress to save memory
        )
```

**Cache Keys Pattern**:
```
form_pattern:{domain}:{url_hash}
action_seq:{form_signature}
action_seq_stats:{form_signature}
dom_snapshot:{session_id}:{url_hash}
session_state:{session_id}
api_response:{endpoint}:{params_hash}
question_answer:{question_id}:{context}:{profile_id}
```

**Cache Eviction Policy**:
- LRU (Least Recently Used) for general cache
- TTL-based for time-sensitive data
- Manual invalidation for changed forms
- Max memory: 2GB (configurable)

---

### 6. Profile Service

**Purpose**: Manage user profiles, persona data, context-specific information.

**Technology**: Python + FastAPI + PostgreSQL

**Responsibilities**:
- Profile CRUD operations
- Profile selection logic
- Domain-profile associations
- Profile inheritance
- Profile export/import
- Data encryption

**Key Functions**:

```python
class ProfileService:
    async def create_profile(self, user_id, name, profile_data):
        """Create new profile"""
        # 1. Validate profile data
        # 2. Encrypt sensitive fields
        # 3. Insert into database
        # 4. Return profile_id

    async def select_profile(self, user_id, domain, page_context):
        """Auto-select appropriate profile"""
        # 1. Check domain-specific assignment
        # 2. If none, analyze page context
        # 3. Score profiles based on context match
        # 4. Return best match with confidence
        # 5. If confidence < 70, return multiple options

    async def get_profile_data(self, profile_id):
        """Get profile data with decryption"""
        # 1. Fetch from database
        # 2. Decrypt sensitive fields
        # 3. Return profile object

    async def merge_profiles(self, base_profile_id, override_profile_id):
        """Merge two profiles (inheritance)"""
        # 1. Get both profiles
        # 2. Deep merge data (override takes precedence)
        # 3. Return merged profile
```

**Profile Data Encryption**:
```python
from cryptography.fernet import Fernet

class ProfileEncryption:
    def __init__(self, encryption_key):
        self.cipher = Fernet(encryption_key)

    def encrypt_field(self, value):
        """Encrypt sensitive field"""
        return self.cipher.encrypt(value.encode()).decode()

    def decrypt_field(self, encrypted_value):
        """Decrypt sensitive field"""
        return self.cipher.decrypt(encrypted_value.encode()).decode()

    @property
    def sensitive_fields(self):
        """Fields that require encryption"""
        return [
            'ssn', 'passport_number', 'credit_card',
            'bank_account', 'tax_id', 'password'
        ]
```

---

### 7. Analytics Service

**Purpose**: Track metrics, generate insights, provide reporting.

**Technology**: Python + FastAPI + TimescaleDB + Prometheus

**Responsibilities**:
- Event tracking
- Metric aggregation
- Trend analysis
- Dashboard data generation
- Alert triggering
- Report generation

**Key Metrics Tracked**:
```python
class MetricsCollector:
    # Session metrics
    total_sessions: Counter
    active_sessions: Gauge
    completed_sessions: Counter
    failed_sessions: Counter

    # Performance metrics
    session_duration: Histogram
    action_latency: Histogram
    api_call_duration: Histogram

    # Business metrics
    forms_completed: Counter
    interventions_requested: Counter
    questions_learned: Counter
    token_usage: Counter
    cache_hit_rate: Gauge

    # Autonomy metrics
    autonomy_rate: Gauge  # % forms without intervention
    learning_velocity: Gauge  # new patterns per day

    def record_session_completion(self, session_id, duration,
                                   interventions, success):
        """Record session completion metrics"""
        self.completed_sessions.inc()
        self.session_duration.observe(duration)
        self.interventions_requested.inc(interventions)

        # Calculate autonomy for this session
        autonomy = 1.0 - (interventions / max_expected_interventions)
        self.autonomy_rate.set(autonomy)
```

**Analytics Queries**:
```python
class AnalyticsService:
    async def get_autonomy_trend(self, user_id, days=30):
        """Get autonomy rate trend over time"""
        query = """
        SELECT
            DATE(created_at) as date,
            1.0 - (SUM(intervention_count)::float /
                   SUM(total_questions)::float) as autonomy_rate
        FROM sessions
        WHERE user_id = $1
            AND created_at > NOW() - INTERVAL '{days} days'
        GROUP BY DATE(created_at)
        ORDER BY date
        """
        return await self.db.fetch(query, user_id)

    async def get_top_intervention_triggers(self, user_id, limit=10):
        """Get questions that trigger most interventions"""
        query = """
        SELECT
            q.question_text,
            q.category,
            COUNT(*) as intervention_count,
            AVG(il.resolution_time_seconds) as avg_resolution_time
        FROM intervention_logs il
        JOIN questions q ON il.question_id = q.question_id
        WHERE il.user_id = $1
        GROUP BY q.question_id, q.question_text, q.category
        ORDER BY intervention_count DESC
        LIMIT $2
        """
        return await self.db.fetch(query, user_id, limit)

    async def calculate_token_savings(self, user_id):
        """Calculate token savings from caching"""
        # Without caching: ~10,000 tokens per form
        # With caching: ~1,000-2,000 tokens per form
        baseline_tokens = forms_completed * 10000
        actual_tokens = get_actual_token_usage(user_id)
        savings = baseline_tokens - actual_tokens
        savings_percentage = (savings / baseline_tokens) * 100

        return {
            'baseline_tokens': baseline_tokens,
            'actual_tokens': actual_tokens,
            'tokens_saved': savings,
            'savings_percentage': savings_percentage,
            'cost_saved_usd': savings * COST_PER_TOKEN
        }
```

---

## Data Flow Diagrams

### 1. Form Automation Flow

```
User initiates automation
        │
        ▼
┌───────────────────┐
│  API Gateway      │ ◄── JWT Authentication
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  Orchestration    │
│    Service        │
└────────┬──────────┘
         │
         ├─► Check Cache Service
         │   ├─► Form Pattern cached?
         │   └─► Action Sequence cached?
         │
         ▼
   [Cache Hit?]
         │
    ┌────┴────┐
    │         │
   YES       NO
    │         │
    │         ▼
    │   ┌────────────────┐
    │   │  Automation    │
    │   │    Engine      │
    │   │ - Analyze form │
    │   │ - Generate     │
    │   │   pattern      │
    │   └───────┬────────┘
    │           │
    │           ▼
    │   Store in Cache
    │           │
    └───────────┘
         │
         ▼
   For each field:
         │
         ├─► Intelligence Service
         │   └─► Find answer with confidence
         │
         ▼
   [Confidence > 80?]
         │
    ┌────┴────┐
    │         │
   YES       NO
    │         │
    │         ▼
    │   ┌────────────────┐
    │   │  Request       │
    │   │  Intervention  │
    │   │  - Pause       │
    │   │  - Notify user │
    │   │  - Wait input  │
    │   └───────┬────────┘
    │           │
    │           ▼
    │   Learn from answer
    │           │
    └───────────┘
         │
         ▼
   Automation Engine
   - Fill field
   - Validate
         │
         ▼
   Submit form
         │
         ▼
   Validate success
         │
         ▼
   Analytics Service
   - Record metrics
   - Update stats
         │
         ▼
   Return results
   to user
```

### 2. Learning Flow

```
User corrects answer
        │
        ▼
┌───────────────────┐
│  API Gateway      │
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  Intelligence     │
│    Service        │
└────────┬──────────┘
         │
         ├─► Get original question & answer
         │
         ├─► Calculate confidence delta
         │   - Decrease old answer confidence
         │   - Increase/create new answer confidence
         │
         ├─► Store correction event
         │
         ├─► Update question embeddings
         │   (if question is new variation)
         │
         ├─► Pattern Recognition
         │   - Check if pattern emerges
         │   - Update category classification
         │
         ├─► Invalidate related cache entries
         │
         └─► Analytics Service
             └─► Record learning event
                 - Learning velocity
                 - Correction frequency
```

### 3. Cache Invalidation Flow

```
Form structure change detected
        │
        ▼
┌───────────────────┐
│  Automation       │
│    Engine         │
└────────┬──────────┘
         │
         ├─► Compute new form signature
         │
         ├─► Compare with cached signature
         │
         ▼
   [Signatures match?]
         │
    ┌────┴────┐
    │         │
   YES       NO
    │         │
    │         ▼
    │   ┌────────────────┐
    │   │  Cache Service │
    │   │ - Invalidate   │
    │   │   old pattern  │
    │   │ - Version      │
    │   │   increment    │
    │   └───────┬────────┘
    │           │
    │           ▼
    │   ┌────────────────┐
    │   │  Re-analyze    │
    │   │  form          │
    │   └───────┬────────┘
    │           │
    │           ▼
    │   Store new pattern
    │   with v(n+1)
    │           │
    └───────────┘
         │
         ▼
   Continue automation
```

---

## Technology Stack

### Backend Services
```yaml
Language: Python 3.11+
Framework: FastAPI 0.104+
Async Runtime: AsyncIO + Uvicorn
Task Queue: Celery 5.3+ with RabbitMQ
Browser Automation: Playwright 1.40+
API Client: httpx (async HTTP client)
```

### Databases
```yaml
Primary Database: PostgreSQL 15+
  Extensions:
    - pgvector (for embeddings)
    - pg_trgm (for text search)
    - timescaledb (for time-series analytics)

Cache: Redis 7.2+
  Modules:
    - RedisJSON (for complex objects)
    - RedisSearch (for full-text search)

ORM: SQLAlchemy 2.0+ (async)
Migrations: Alembic
```

### External Services
```yaml
LLM: Claude API (Anthropic)
  Model: claude-3-opus-20240229 (for embeddings & reasoning)
  Fallback: claude-3-sonnet-20240229 (for cost optimization)

Browser: Chromium (via Playwright)
  Headless: True (production)
  Headless: False (development/debugging)
```

### Monitoring & Observability
```yaml
Metrics: Prometheus + Grafana
Logging: Structured JSON logs (loguru)
Tracing: OpenTelemetry + Jaeger
Error Tracking: Sentry
Health Checks: Custom /health endpoints
```

### Infrastructure
```yaml
Containerization: Docker + Docker Compose
Orchestration: Kubernetes (production) / Docker Compose (dev)
Reverse Proxy: Nginx / Traefik
Load Balancer: HAProxy / AWS ALB
CI/CD: GitHub Actions
```

### Development Tools
```yaml
Code Quality:
  - Linting: ruff
  - Formatting: black
  - Type Checking: mypy
  - Security: bandit

Testing:
  - Unit: pytest
  - Integration: pytest + testcontainers
  - E2E: pytest + playwright
  - Coverage: pytest-cov (target: 80%+)

Documentation:
  - API: OpenAPI/Swagger (auto-generated)
  - Code: Sphinx
```

---

## Deployment Architecture

### Development Environment
```
┌─────────────────────────────────────┐
│  Developer Workstation              │
│  ┌────────────────────────────────┐ │
│  │  Docker Compose                │ │
│  │  - All services in containers  │ │
│  │  - Local volume mounts         │ │
│  │  - Hot reload enabled          │ │
│  └────────────────────────────────┘ │
└─────────────────────────────────────┘
```

### Production Environment (AWS Example)
```
┌────────────────────────────────────────────────────┐
│                    AWS Cloud                       │
│                                                     │
│  ┌──────────────────────────────────────────────┐ │
│  │  Route 53 (DNS)                              │ │
│  └─────────────────┬────────────────────────────┘ │
│                    │                               │
│  ┌─────────────────▼────────────────────────────┐ │
│  │  CloudFront (CDN) + WAF                      │ │
│  └─────────────────┬────────────────────────────┘ │
│                    │                               │
│  ┌─────────────────▼────────────────────────────┐ │
│  │  Application Load Balancer                   │ │
│  │  - SSL Termination (ACM)                     │ │
│  │  - Health checks                             │ │
│  └─────────────────┬────────────────────────────┘ │
│                    │                               │
│  ┌─────────────────▼────────────────────────────┐ │
│  │  EKS Cluster (Kubernetes)                    │ │
│  │                                               │ │
│  │  ┌─────────────┐  ┌─────────────┐           │ │
│  │  │   Ingress   │  │   Service   │           │ │
│  │  │  Controller │  │    Mesh     │           │ │
│  │  └─────────────┘  └─────────────┘           │ │
│  │                                               │ │
│  │  Pods:                                        │ │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐    │ │
│  │  │   API    │ │Orchestra-│ │Automation│    │ │
│  │  │ Gateway  │ │  tion    │ │  Engine  │    │ │
│  │  └──────────┘ └──────────┘ └──────────┘    │ │
│  │                                               │ │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐    │ │
│  │  │Intelligen│ │  Profile │ │Analytics │    │ │
│  │  │   ce     │ │  Service │ │  Service │    │ │
│  │  └──────────┘ └──────────┘ └──────────┘    │ │
│  │                                               │ │
│  │  Auto-scaling: HPA (CPU/Memory based)        │ │
│  └───────────────────────────────────────────────┘ │
│                    │                               │
│  ┌─────────────────▼────────────────────────────┐ │
│  │  Data Layer                                  │ │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐    │ │
│  │  │   RDS    │ │ElastiCache│ │  SQS     │    │ │
│  │  │PostgreSQL│ │  Redis   │ │RabbitMQ  │    │ │
│  │  └──────────┘ └──────────┘ └──────────┘    │ │
│  │                                               │ │
│  │  ┌──────────┐ ┌──────────┐                  │ │
│  │  │   S3     │ │CloudWatch│                  │ │
│  │  │ Storage  │ │   Logs   │                  │ │
│  │  └──────────┘ └──────────┘                  │ │
│  └───────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────┘
```

### Scaling Strategy
```yaml
Horizontal Scaling:
  API Gateway: 2-10 pods (based on CPU)
  Orchestration Service: 3-15 pods (based on queue depth)
  Automation Engine: 5-20 pods (based on active sessions)
  Intelligence Service: 2-8 pods (based on CPU/memory)

Vertical Scaling:
  Database: Scale instance size as needed
  Cache: Add more Redis nodes in cluster mode

Auto-scaling Triggers:
  - CPU > 70% for 2 minutes
  - Memory > 80% for 2 minutes
  - Queue depth > 100 messages
  - Response time > 5s (P95)
```

---

## Security Architecture

### Authentication Flow
```
User Login
    │
    ▼
┌─────────────┐
│   Auth0 /   │
│  Keycloak   │
└──────┬──────┘
       │
       ▼
  JWT Token Generated
  (expires in 24h)
       │
       ▼
Client stores token
       │
       ▼
Each API request:
  Authorization: Bearer <token>
       │
       ▼
┌─────────────┐
│API Gateway  │ ◄── Validate JWT
│             │     - Signature
│             │     - Expiry
│             │     - Claims
└──────┬──────┘
       │
       ▼
[Token Valid?]
       │
  ┌────┴────┐
  │         │
 YES       NO
  │         │
  │         ▼
  │    Return 401
  │    Unauthorized
  │
  ▼
Extract user_id
from token claims
  │
  ▼
Process request
```

### Data Encryption

**At Rest**:
- Database: Transparent Data Encryption (TDE)
- Backups: AES-256 encryption
- Sensitive fields: Application-level encryption (Fernet)

**In Transit**:
- TLS 1.3 for all communications
- Certificate pinning for mobile apps
- Mutual TLS for service-to-service communication

**Key Management**:
```python
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

class KeyManager:
    def __init__(self):
        # Use AWS KMS, Azure Key Vault, or HashiCorp Vault
        self.kms_client = boto3.client('kms')

    def get_encryption_key(self, key_id):
        """Retrieve encryption key from KMS"""
        response = self.kms_client.decrypt(
            CiphertextBlob=encrypted_key,
            KeyId=key_id
        )
        return response['Plaintext']

    def rotate_keys(self):
        """Rotate encryption keys quarterly"""
        # 1. Generate new key
        # 2. Re-encrypt all data with new key
        # 3. Archive old key (for decryption only)
        # 4. Update application configuration
```

### Security Best Practices

1. **Input Validation**: Validate all inputs (Pydantic models)
2. **SQL Injection Prevention**: Use parameterized queries (SQLAlchemy)
3. **XSS Prevention**: Sanitize all outputs
4. **CSRF Protection**: CSRF tokens for state-changing operations
5. **Rate Limiting**: Per-user and per-IP limits
6. **DDoS Protection**: CloudFlare or AWS Shield
7. **Secrets Management**: Never commit secrets, use environment variables
8. **Dependency Scanning**: Automated vulnerability scanning (Snyk/Dependabot)
9. **Penetration Testing**: Annual third-party pentests
10. **Security Audits**: Quarterly internal audits

---

## Error Handling & Resilience

### Retry Strategy
```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True
)
async def call_external_api(url, payload):
    """Call external API with exponential backoff retry"""
    response = await httpx.post(url, json=payload)
    response.raise_for_status()
    return response.json()
```

### Circuit Breaker
```python
from pybreaker import CircuitBreaker

claude_api_breaker = CircuitBreaker(
    fail_max=5,  # Open circuit after 5 failures
    timeout_duration=60,  # Keep open for 60 seconds
    recovery_timeout=10,  # Try recovery after 10 seconds
    expected_exception=APIError
)

@claude_api_breaker
async def call_claude_api(prompt):
    """Call Claude API with circuit breaker"""
    # If circuit open, raise CircuitBreakerError immediately
    # Don't waste time on failing API
    return await claude_client.complete(prompt)
```

### Graceful Degradation
```python
async def get_answer_with_fallback(question, context, profile_id):
    """Get answer with multiple fallback strategies"""
    try:
        # Primary: Semantic search with Claude embeddings
        answer = await intelligence_service.find_answer(
            question, context, profile_id
        )
        if answer and answer.confidence > 80:
            return answer
    except Exception as e:
        logger.error(f"Primary answer lookup failed: {e}")

    try:
        # Fallback 1: Keyword-based search (no embeddings)
        answer = await keyword_search(question, context, profile_id)
        if answer:
            return answer
    except Exception as e:
        logger.error(f"Keyword search failed: {e}")

    try:
        # Fallback 2: Category-based default answers
        category = detect_category_from_keywords(question)
        answer = await get_default_answer(category, profile_id)
        if answer:
            answer.confidence = 30  # Low confidence
            return answer
    except Exception as e:
        logger.error(f"Category fallback failed: {e}")

    # Last resort: Request human intervention
    return None  # Triggers intervention
```

### Health Checks
```python
from fastapi import APIRouter

health_router = APIRouter()

@health_router.get("/health")
async def health_check():
    """Basic health check"""
    return {"status": "healthy", "timestamp": datetime.now()}

@health_router.get("/health/detailed")
async def detailed_health_check():
    """Detailed health check for all dependencies"""
    checks = {
        "database": await check_database(),
        "cache": await check_cache(),
        "queue": await check_queue(),
        "claude_api": await check_claude_api(),
        "disk_space": await check_disk_space(),
    }

    all_healthy = all(check["status"] == "healthy" for check in checks.values())
    status_code = 200 if all_healthy else 503

    return {
        "status": "healthy" if all_healthy else "unhealthy",
        "checks": checks,
        "timestamp": datetime.now()
    }, status_code

async def check_database():
    try:
        await db.execute("SELECT 1")
        return {"status": "healthy", "latency_ms": 5}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}
```

---

## Performance Optimization

### Database Optimization
```sql
-- Indexes for fast lookups
CREATE INDEX idx_questions_embedding ON questions USING ivfflat (embedding vector_cosine_ops)
  WITH (lists = 100);  -- Approximate nearest neighbor index

CREATE INDEX idx_questions_category ON questions(category);
CREATE INDEX idx_answers_question_profile ON answers(question_id, profile_id);
CREATE INDEX idx_sessions_user_created ON sessions(user_id, created_at DESC);
CREATE INDEX idx_intervention_logs_user_timestamp ON intervention_logs(user_id, timestamp DESC);

-- Partitioning for time-series data
CREATE TABLE intervention_logs (
    log_id BIGSERIAL,
    session_id UUID,
    timestamp TIMESTAMPTZ NOT NULL,
    -- other columns
) PARTITION BY RANGE (timestamp);

CREATE TABLE intervention_logs_2024_01 PARTITION OF intervention_logs
    FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');
```

### API Response Caching
```python
from fastapi_cache import FastAPICache
from fastapi_cache.backends.redis import RedisBackend
from fastapi_cache.decorator import cache

@app.get("/api/v1/analytics/dashboard")
@cache(expire=300)  # Cache for 5 minutes
async def get_dashboard_data(user_id: str):
    """Get dashboard data with caching"""
    return await analytics_service.generate_dashboard(user_id)
```

### Connection Pooling
```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_size=20,  # Max connections in pool
    max_overflow=10,  # Extra connections if pool exhausted
    pool_timeout=30,  # Wait 30s for connection
    pool_recycle=3600,  # Recycle connections after 1 hour
    pool_pre_ping=True  # Verify connection before use
)

AsyncSessionLocal = sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)
```

### Background Task Optimization
```python
from fastapi import BackgroundTasks

@app.post("/api/v1/sessions/{session_id}/complete")
async def complete_session(
    session_id: str,
    background_tasks: BackgroundTasks
):
    """Complete session and trigger background tasks"""
    # Main response (fast)
    result = await orchestration_service.complete_session(session_id)

    # Offload heavy tasks to background
    background_tasks.add_task(analytics_service.process_session, session_id)
    background_tasks.add_task(cleanup_temp_files, session_id)
    background_tasks.add_task(send_completion_notification, session_id)

    return result
```

---

## Monitoring & Observability

### Prometheus Metrics
```python
from prometheus_client import Counter, Histogram, Gauge

# Business Metrics
forms_completed = Counter(
    'forms_completed_total',
    'Total number of forms completed',
    ['user_id', 'domain', 'success']
)

interventions_requested = Counter(
    'interventions_requested_total',
    'Total interventions requested',
    ['user_id', 'question_category']
)

# Performance Metrics
api_latency = Histogram(
    'api_request_duration_seconds',
    'API request latency',
    ['method', 'endpoint', 'status_code']
)

cache_hit_rate = Gauge(
    'cache_hit_rate',
    'Cache hit rate percentage',
    ['cache_type']
)

# System Metrics
active_sessions = Gauge(
    'active_sessions_count',
    'Number of currently active sessions'
)

token_usage = Counter(
    'claude_api_tokens_used_total',
    'Total tokens used via Claude API',
    ['model', 'operation']
)
```

### Structured Logging
```python
import structlog

logger = structlog.get_logger()

async def process_form(session_id, form_url):
    logger.info(
        "processing_form_start",
        session_id=session_id,
        form_url=form_url,
        timestamp=datetime.now()
    )

    try:
        result = await automation_engine.analyze_form(form_url)
        logger.info(
            "processing_form_success",
            session_id=session_id,
            form_url=form_url,
            fields_found=len(result.fields),
            duration_ms=result.duration
        )
        return result
    except Exception as e:
        logger.error(
            "processing_form_error",
            session_id=session_id,
            form_url=form_url,
            error=str(e),
            stack_trace=traceback.format_exc()
        )
        raise
```

### Distributed Tracing
```python
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

tracer = trace.get_tracer(__name__)

@app.post("/api/v1/sessions")
async def create_session(request: SessionRequest):
    with tracer.start_as_current_span("create_session") as span:
        span.set_attribute("user_id", request.user_id)
        span.set_attribute("profile_id", request.profile_id)

        with tracer.start_as_current_span("database_insert"):
            session = await db.create_session(request)

        with tracer.start_as_current_span("initialize_browser"):
            await automation_engine.initialize(session.id)

        return session
```

---

## Document Version
- **Version**: 1.0
- **Last Updated**: 2024-01-20
- **Status**: Ready for Implementation
