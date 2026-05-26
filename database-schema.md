# Database Schema - Adaptive Web Automation Agent

## Database Technology

**Primary Database**: PostgreSQL 15+
**Extensions Required**:
- `pgvector` - Vector similarity search for embeddings
- `pg_trgm` - Trigram similarity for text search
- `uuid-ossp` - UUID generation
- `timescaledb` - Time-series data optimization (for analytics)

---

## Entity Relationship Diagram

```
┌──────────┐         ┌──────────┐         ┌──────────┐
│  Users   │────┬────│ Profiles │────┬────│ Sessions │
└──────────┘    │    └──────────┘    │    └────┬─────┘
                │                     │         │
                │    ┌──────────┐    │         │
                └────│ Answers  │◄───┘         │
                     └────┬─────┘              │
                          │                     │
                     ┌────▼─────┐         ┌────▼─────┐
                     │Questions │         │Intervention│
                     └──────────┘         │   Logs   │
                                          └────┬─────┘
┌──────────┐                                   │
│  Form    │                              ┌────▼─────┐
│ Patterns │◄─────────────────────────────│ Session  │
└────┬─────┘                              │  Events  │
     │                                     └──────────┘
     │
┌────▼─────┐
│ Action   │
│Sequences │
└──────────┘
```

---

## Core Tables

### 1. Users Table

**Purpose**: Store user account information

```sql
CREATE TABLE users (
    user_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,  -- bcrypt hash
    full_name VARCHAR(255),

    -- Account status
    is_active BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    email_verified_at TIMESTAMPTZ,

    -- Subscription & limits
    subscription_tier VARCHAR(50) DEFAULT 'free',  -- free, pro, enterprise
    monthly_token_limit INTEGER DEFAULT 100000,
    monthly_tokens_used INTEGER DEFAULT 0,
    token_reset_date DATE,

    -- Settings
    default_profile_id UUID REFERENCES profiles(profile_id),
    settings JSONB DEFAULT '{}',  -- User preferences

    -- Audit
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    last_login_at TIMESTAMPTZ,
    deleted_at TIMESTAMPTZ  -- Soft delete
);

-- Indexes
CREATE INDEX idx_users_email ON users(email) WHERE deleted_at IS NULL;
CREATE INDEX idx_users_username ON users(username) WHERE deleted_at IS NULL;
CREATE INDEX idx_users_subscription ON users(subscription_tier) WHERE is_active = TRUE;

-- Example settings JSONB structure
/*
{
  "notifications": {
    "email": true,
    "intervention_required": true,
    "session_complete": false
  },
  "automation": {
    "auto_submit": false,
    "confidence_threshold": 80,
    "max_retry_attempts": 3
  },
  "privacy": {
    "store_form_data": true,
    "share_anonymous_patterns": false
  }
}
*/
```

---

### 2. Profiles Table

**Purpose**: Store user personas/profiles for different contexts

```sql
CREATE TABLE profiles (
    profile_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,

    -- Profile identification
    name VARCHAR(100) NOT NULL,
    description TEXT,
    profile_type VARCHAR(50) DEFAULT 'custom',  -- professional, personal, casual, custom

    -- Profile configuration
    is_default BOOLEAN DEFAULT FALSE,
    parent_profile_id UUID REFERENCES profiles(profile_id),  -- For inheritance

    -- Domain associations
    associated_domains TEXT[],  -- Array of domains
    domain_patterns TEXT[],     -- Regex patterns for domain matching

    -- Profile data (encrypted sensitive fields)
    profile_data JSONB NOT NULL DEFAULT '{}',

    -- Metadata
    color VARCHAR(7),  -- Hex color for UI
    icon VARCHAR(50),  -- Icon identifier

    -- Audit
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    last_used_at TIMESTAMPTZ,
    deleted_at TIMESTAMPTZ
);

-- Indexes
CREATE INDEX idx_profiles_user ON profiles(user_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_profiles_default ON profiles(user_id, is_default) WHERE is_default = TRUE;
CREATE INDEX idx_profiles_domains ON profiles USING GIN(associated_domains);
CREATE INDEX idx_profiles_last_used ON profiles(user_id, last_used_at DESC);

-- Constraints
ALTER TABLE profiles ADD CONSTRAINT unique_default_profile_per_user
    EXCLUDE (user_id WITH =) WHERE (is_default = TRUE AND deleted_at IS NULL);

-- Example profile_data JSONB structure
/*
{
  "personal": {
    "first_name": "John",
    "last_name": "Doe",
    "middle_name": "Michael",
    "email": "john.doe@example.com",
    "phone": "+1-555-0123",
    "date_of_birth": "1990-01-15",
    "gender": "male",
    "nationality": "US"
  },
  "address": {
    "street": "123 Main St",
    "apartment": "Apt 4B",
    "city": "San Francisco",
    "state": "CA",
    "zip": "94105",
    "country": "USA"
  },
  "professional": {
    "title": "Senior Software Engineer",
    "company": "Tech Corp",
    "industry": "Technology",
    "experience_years": 8,
    "linkedin": "https://linkedin.com/in/johndoe",
    "resume_url": "https://example.com/resume.pdf",
    "skills": ["Python", "Machine Learning", "Cloud Architecture"],
    "education": [
      {
        "degree": "BS Computer Science",
        "institution": "MIT",
        "graduation_year": 2012
      }
    ]
  },
  "preferences": {
    "languages": ["English", "Spanish"],
    "timezone": "America/Los_Angeles",
    "formality_level": "professional"
  },
  "sensitive": {
    "ssn": "encrypted:abc123...",  // Application-level encryption
    "passport": "encrypted:def456..."
  }
}
*/
```

---

### 3. Questions Table

**Purpose**: Store unique questions with embeddings for semantic matching

```sql
CREATE TABLE questions (
    question_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- Question text
    question_text TEXT NOT NULL,
    normalized_text TEXT NOT NULL,  -- Lowercased, trimmed for exact matching

    -- Semantic search
    embedding VECTOR(1536),  -- Claude embeddings are 1536 dimensions

    -- Classification
    category VARCHAR(100),  -- personal, professional, preferences, account
    subcategory VARCHAR(100),  -- name, email, skills, etc.
    field_type VARCHAR(50),  -- text, email, phone, date, select, etc.

    -- Variations and context
    known_variations TEXT[],  -- Array of question variations
    contexts TEXT[],  -- Array of contexts: job, social, ecommerce, government

    -- Metadata
    language VARCHAR(10) DEFAULT 'en',

    -- Statistics
    use_count INTEGER DEFAULT 0,
    intervention_count INTEGER DEFAULT 0,

    -- Audit
    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_used_at TIMESTAMPTZ,
    created_by UUID REFERENCES users(user_id)  -- NULL if system-generated
);

-- Indexes
CREATE INDEX idx_questions_normalized ON questions(normalized_text);
CREATE INDEX idx_questions_category ON questions(category, subcategory);
CREATE INDEX idx_questions_embedding ON questions USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);  -- Approximate nearest neighbor
CREATE INDEX idx_questions_use_count ON questions(use_count DESC);
CREATE INDEX idx_questions_contexts ON questions USING GIN(contexts);

-- Full-text search
CREATE INDEX idx_questions_fulltext ON questions USING GIN(to_tsvector('english', question_text));

-- Example categories
/*
Categories:
- personal: first_name, last_name, email, phone, address, dob, gender
- professional: title, company, experience, education, skills, salary
- preferences: language, notifications, privacy, communication
- account: username, password, security_questions
- custom: user-defined categories
*/
```

---

### 4. Answers Table

**Purpose**: Store answers to questions with confidence scores

```sql
CREATE TABLE answers (
    answer_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    question_id UUID NOT NULL REFERENCES questions(question_id) ON DELETE CASCADE,
    profile_id UUID NOT NULL REFERENCES profiles(profile_id) ON DELETE CASCADE,

    -- Answer data
    answer_text TEXT NOT NULL,
    answer_type VARCHAR(50) DEFAULT 'text',  -- text, number, date, boolean, select

    -- Context specificity
    context VARCHAR(50),  -- job, social, ecommerce, etc. (NULL = all contexts)
    domain_specific VARCHAR(255),  -- Specific domain if answer is domain-specific

    -- Confidence and learning
    confidence_score INTEGER DEFAULT 50 CHECK (confidence_score BETWEEN 0 AND 100),
    successful_uses INTEGER DEFAULT 0,
    correction_count INTEGER DEFAULT 0,

    -- Validation
    is_validated BOOLEAN DEFAULT FALSE,
    validation_pattern VARCHAR(255),  -- Regex pattern for validation

    -- Metadata
    notes TEXT,
    tags TEXT[],

    -- Audit
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    last_used_at TIMESTAMPTZ,
    last_corrected_at TIMESTAMPTZ
);

-- Indexes
CREATE INDEX idx_answers_question_profile ON answers(question_id, profile_id);
CREATE INDEX idx_answers_profile ON answers(profile_id);
CREATE INDEX idx_answers_confidence ON answers(confidence_score DESC);
CREATE INDEX idx_answers_context ON answers(context, domain_specific);

-- Constraints
-- One answer per question-profile-context combination
CREATE UNIQUE INDEX unique_answer_per_context ON answers(
    question_id, profile_id, COALESCE(context, ''), COALESCE(domain_specific, '')
) WHERE deleted_at IS NULL;
```

---

### 5. Sessions Table

**Purpose**: Track automation sessions

```sql
CREATE TABLE sessions (
    session_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    profile_id UUID REFERENCES profiles(profile_id),

    -- Session configuration
    target_url TEXT NOT NULL,
    domain VARCHAR(255) NOT NULL,
    session_type VARCHAR(50) DEFAULT 'form_fill',  -- form_fill, workflow, navigation

    -- State management
    status VARCHAR(50) DEFAULT 'created',  -- created, initializing, running, paused, completed, failed, cancelled
    current_step INTEGER DEFAULT 0,
    total_steps INTEGER,

    -- Browser context
    browser_context_id VARCHAR(255),  -- Playwright context ID
    viewport_width INTEGER DEFAULT 1920,
    viewport_height INTEGER DEFAULT 1080,

    -- Progress tracking
    fields_total INTEGER DEFAULT 0,
    fields_completed INTEGER DEFAULT 0,
    fields_failed INTEGER DEFAULT 0,
    intervention_count INTEGER DEFAULT 0,

    -- Performance metrics
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    duration_seconds INTEGER,

    -- Token usage
    tokens_used INTEGER DEFAULT 0,
    api_calls_made INTEGER DEFAULT 0,
    cache_hits INTEGER DEFAULT 0,

    -- Result
    success BOOLEAN,
    error_message TEXT,
    final_url TEXT,

    -- Checkpoint for recovery
    checkpoint_data JSONB,

    -- Audit
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_sessions_user ON sessions(user_id, created_at DESC);
CREATE INDEX idx_sessions_status ON sessions(status) WHERE status IN ('running', 'paused');
CREATE INDEX idx_sessions_domain ON sessions(domain);
CREATE INDEX idx_sessions_success ON sessions(user_id, success) WHERE completed_at IS NOT NULL;
CREATE INDEX idx_sessions_created ON sessions(created_at DESC);

-- Partitioning by month (for time-series optimization)
-- Convert to partitioned table for production
-- CREATE TABLE sessions (...) PARTITION BY RANGE (created_at);

-- Example checkpoint_data structure
/*
{
  "current_url": "https://example.com/form/page2",
  "completed_fields": [
    {"selector": "#firstName", "value": "John"},
    {"selector": "#lastName", "value": "Doe"}
  ],
  "pending_fields": [
    {"selector": "#email", "question_id": "uuid..."}
  ],
  "form_state": {
    "page": 2,
    "total_pages": 3
  },
  "timestamp": "2024-01-20T15:30:00Z"
}
*/
```

---

### 6. Session Events Table

**Purpose**: Detailed event log for each session (time-series)

```sql
CREATE TABLE session_events (
    event_id BIGSERIAL PRIMARY KEY,
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,

    -- Event details
    event_type VARCHAR(100) NOT NULL,  -- navigation, click, fill, submit, error, intervention, etc.
    event_data JSONB NOT NULL,

    -- Timing
    timestamp TIMESTAMPTZ DEFAULT NOW(),
    duration_ms INTEGER,

    -- Result
    success BOOLEAN DEFAULT TRUE,
    error_message TEXT
);

-- Indexes
CREATE INDEX idx_session_events_session ON session_events(session_id, timestamp);
CREATE INDEX idx_session_events_type ON session_events(event_type);
CREATE INDEX idx_session_events_timestamp ON session_events(timestamp DESC);

-- Convert to TimescaleDB hypertable for better time-series performance
-- SELECT create_hypertable('session_events', 'timestamp');

-- Example event_data structures by event_type
/*
event_type: "navigation"
{
  "url": "https://example.com/form",
  "method": "goto",
  "wait_until": "networkidle"
}

event_type: "fill"
{
  "selector": "#firstName",
  "value": "John",
  "field_type": "text",
  "question_id": "uuid...",
  "answer_id": "uuid...",
  "confidence": 85
}

event_type: "intervention"
{
  "question_id": "uuid...",
  "question_text": "Years of experience?",
  "reason": "low_confidence",
  "suggested_answers": ["5 years", "8 years"],
  "user_response": "8 years",
  "response_time_seconds": 15
}

event_type: "error"
{
  "error_type": "validation_error",
  "selector": "#email",
  "message": "Invalid email format",
  "attempted_value": "invalid-email",
  "retry_count": 1
}
*/
```

---

### 7. Intervention Logs Table

**Purpose**: Track when human intervention was required

```sql
CREATE TABLE intervention_logs (
    log_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    question_id UUID REFERENCES questions(question_id),

    -- Intervention details
    question_text TEXT NOT NULL,
    context VARCHAR(50),
    suggested_answers JSONB,  -- Array of suggested answers with confidence

    -- User response
    user_response TEXT,
    response_time_seconds INTEGER,

    -- Reason for intervention
    reason VARCHAR(100),  -- low_confidence, no_match, validation_error, user_requested
    original_confidence INTEGER,

    -- Learning
    was_learned BOOLEAN DEFAULT FALSE,
    created_answer_id UUID REFERENCES answers(answer_id),

    -- Audit
    timestamp TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_intervention_logs_session ON intervention_logs(session_id, timestamp);
CREATE INDEX idx_intervention_logs_user ON intervention_logs(user_id, timestamp DESC);
CREATE INDEX idx_intervention_logs_question ON intervention_logs(question_id);
CREATE INDEX idx_intervention_logs_reason ON intervention_logs(reason);
CREATE INDEX idx_intervention_logs_learned ON intervention_logs(was_learned);

-- Time-series optimization
-- SELECT create_hypertable('intervention_logs', 'timestamp');
```

---

### 8. Form Patterns Table

**Purpose**: Cache form structures for fast replay

```sql
CREATE TABLE form_patterns (
    pattern_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- Form identification
    domain VARCHAR(255) NOT NULL,
    url_pattern TEXT NOT NULL,
    form_selector VARCHAR(500),  -- CSS selector for the form

    -- Structure signature
    structure_hash VARCHAR(64) NOT NULL,  -- SHA-256 hash of form structure

    -- Form definition
    form_structure JSONB NOT NULL,  -- Complete form structure

    -- Metadata
    version INTEGER DEFAULT 1,
    is_active BOOLEAN DEFAULT TRUE,
    deprecated_at TIMESTAMPTZ,

    -- Statistics
    success_rate DECIMAL(5,2) DEFAULT 0.00 CHECK (success_rate BETWEEN 0 AND 100),
    usage_count INTEGER DEFAULT 0,
    failure_count INTEGER DEFAULT 0,

    -- Audit
    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_updated_at TIMESTAMPTZ DEFAULT NOW(),
    last_successful_use_at TIMESTAMPTZ,
    created_by UUID REFERENCES users(user_id)  -- NULL if auto-discovered
);

-- Indexes
CREATE INDEX idx_form_patterns_domain ON form_patterns(domain) WHERE is_active = TRUE;
CREATE INDEX idx_form_patterns_hash ON form_patterns(structure_hash);
CREATE INDEX idx_form_patterns_success ON form_patterns(success_rate DESC) WHERE is_active = TRUE;
CREATE INDEX idx_form_patterns_usage ON form_patterns(usage_count DESC);

-- Unique constraint on domain + url_pattern for active patterns
CREATE UNIQUE INDEX unique_active_pattern ON form_patterns(domain, url_pattern)
    WHERE is_active = TRUE AND deprecated_at IS NULL;

-- Example form_structure JSONB
/*
{
  "form_name": "Contact Form",
  "action": "/submit",
  "method": "POST",
  "fields": [
    {
      "name": "firstName",
      "selector": "#firstName",
      "type": "text",
      "label": "First Name",
      "required": true,
      "max_length": 50,
      "validation_pattern": "^[A-Za-z]+$",
      "placeholder": "Enter your first name",
      "question_category": "personal.first_name"
    },
    {
      "name": "email",
      "selector": "#email",
      "type": "email",
      "label": "Email Address",
      "required": true,
      "validation_pattern": "^[^@]+@[^@]+\\.[^@]+$",
      "question_category": "personal.email"
    },
    {
      "name": "experience",
      "selector": "#experience",
      "type": "select",
      "label": "Years of Experience",
      "required": true,
      "options": [
        {"value": "0-2", "label": "0-2 years"},
        {"value": "3-5", "label": "3-5 years"},
        {"value": "5+", "label": "5+ years"}
      ],
      "question_category": "professional.experience_years"
    }
  ],
  "submit_button": {
    "selector": "#submit",
    "text": "Submit"
  },
  "success_indicators": [
    {"type": "url_change", "pattern": "/thank-you"},
    {"type": "element", "selector": ".success-message"},
    {"type": "text", "content": "Form submitted successfully"}
  ],
  "captcha": {
    "present": false,
    "type": null
  }
}
*/
```

---

### 9. Action Sequences Table

**Purpose**: Store successful action sequences for replay

```sql
CREATE TABLE action_sequences (
    sequence_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    pattern_id UUID NOT NULL REFERENCES form_patterns(pattern_id) ON DELETE CASCADE,
    profile_id UUID REFERENCES profiles(profile_id),  -- NULL = works for any profile

    -- Sequence definition
    steps JSONB NOT NULL,  -- Array of action steps
    parameters TEXT[],  -- Parameters that need to be filled

    -- Validation
    is_validated BOOLEAN DEFAULT FALSE,

    -- Statistics
    success_rate DECIMAL(5,2) DEFAULT 0.00 CHECK (success_rate BETWEEN 0 AND 100),
    usage_count INTEGER DEFAULT 0,
    failure_count INTEGER DEFAULT 0,
    average_duration_seconds DECIMAL(8,2),

    -- Audit
    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_used_at TIMESTAMPTZ,
    deprecated_at TIMESTAMPTZ
);

-- Indexes
CREATE INDEX idx_action_sequences_pattern ON action_sequences(pattern_id) WHERE deprecated_at IS NULL;
CREATE INDEX idx_action_sequences_success ON action_sequences(success_rate DESC);
CREATE INDEX idx_action_sequences_usage ON action_sequences(usage_count DESC);

-- Example steps JSONB
/*
[
  {
    "action": "click",
    "selector": "#edit-profile",
    "wait_ms": 500,
    "description": "Click edit profile button"
  },
  {
    "action": "fill",
    "selector": "#firstName",
    "value": "{firstName}",  // Parameter
    "wait_ms": 100,
    "trigger_events": ["input", "change"],
    "description": "Fill first name"
  },
  {
    "action": "fill",
    "selector": "#lastName",
    "value": "{lastName}",  // Parameter
    "wait_ms": 100,
    "trigger_events": ["input", "change"],
    "description": "Fill last name"
  },
  {
    "action": "select",
    "selector": "#country",
    "value": "{country}",  // Parameter
    "wait_ms": 200,
    "description": "Select country"
  },
  {
    "action": "click",
    "selector": "#save-button",
    "wait_ms": 1000,
    "description": "Click save button"
  },
  {
    "action": "wait_for",
    "selector": ".success-message",
    "timeout_ms": 5000,
    "description": "Wait for success message"
  }
]
*/
```

---

### 10. Learning Events Table

**Purpose**: Track learning and model improvements

```sql
CREATE TABLE learning_events (
    event_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,

    -- Event type
    event_type VARCHAR(50) NOT NULL,  -- correction, new_pattern, category_learned, validation_learned

    -- Event data
    before_state JSONB,
    after_state JSONB,

    -- Context
    session_id UUID REFERENCES sessions(session_id),
    question_id UUID REFERENCES questions(question_id),
    answer_id UUID REFERENCES answers(answer_id),

    -- Impact
    confidence_delta INTEGER,  -- Change in confidence score

    -- Audit
    timestamp TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_learning_events_user ON learning_events(user_id, timestamp DESC);
CREATE INDEX idx_learning_events_type ON learning_events(event_type);
CREATE INDEX idx_learning_events_timestamp ON learning_events(timestamp DESC);

-- Time-series optimization
-- SELECT create_hypertable('learning_events', 'timestamp');
```

---

### 11. Validation Rules Table

**Purpose**: Store learned validation rules per field type

```sql
CREATE TABLE validation_rules (
    rule_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- Rule identification
    domain VARCHAR(255),  -- NULL = applies to all domains
    field_name VARCHAR(255),
    field_type VARCHAR(50),

    -- Rule definition
    validation_type VARCHAR(50),  -- regex, length, format, range
    validation_pattern TEXT,  -- Regex or validation expression
    error_message TEXT,

    -- Examples
    valid_examples TEXT[],
    invalid_examples TEXT[],

    -- Learning metadata
    learned_from_domain VARCHAR(255),
    confidence INTEGER DEFAULT 50 CHECK (confidence BETWEEN 0 AND 100),
    application_count INTEGER DEFAULT 0,
    success_count INTEGER DEFAULT 0,

    -- Audit
    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_applied_at TIMESTAMPTZ
);

-- Indexes
CREATE INDEX idx_validation_rules_domain_field ON validation_rules(domain, field_name);
CREATE INDEX idx_validation_rules_type ON validation_rules(field_type);
CREATE INDEX idx_validation_rules_confidence ON validation_rules(confidence DESC);
```

---

### 12. Cache Metadata Table

**Purpose**: Track cache entries for cleanup and analytics

```sql
CREATE TABLE cache_metadata (
    cache_key VARCHAR(255) PRIMARY KEY,
    cache_type VARCHAR(50) NOT NULL,  -- form_pattern, action_sequence, dom_snapshot, api_response

    -- Metadata
    domain VARCHAR(255),
    size_bytes INTEGER,

    -- Statistics
    hit_count INTEGER DEFAULT 0,
    miss_count INTEGER DEFAULT 0,
    last_accessed_at TIMESTAMPTZ,

    -- Lifecycle
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ,
    invalidated_at TIMESTAMPTZ
);

-- Indexes
CREATE INDEX idx_cache_metadata_type ON cache_metadata(cache_type);
CREATE INDEX idx_cache_metadata_domain ON cache_metadata(domain);
CREATE INDEX idx_cache_metadata_expires ON cache_metadata(expires_at) WHERE invalidated_at IS NULL;
CREATE INDEX idx_cache_metadata_hit_rate ON cache_metadata(hit_count DESC);
```

---

### 13. Jobs Table

**Purpose**: Store discovered job listings from all sources

```sql
CREATE TABLE jobs (
    job_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- Job identification
    external_id VARCHAR(255),  -- ID from job board
    source VARCHAR(100) NOT NULL,  -- linkedin, indeed, glassdoor, etc.
    url TEXT NOT NULL,

    -- Basic information
    title VARCHAR(500) NOT NULL,
    company VARCHAR(255) NOT NULL,
    company_domain VARCHAR(255),
    location VARCHAR(255),
    salary_min INTEGER,
    salary_max INTEGER,
    salary_currency VARCHAR(10) DEFAULT 'USD',

    -- Job details
    description TEXT,
    requirements TEXT[],
    responsibilities TEXT[],
    benefits TEXT[],
    tech_stack TEXT[],

    -- Classification
    job_type VARCHAR(50),  -- full-time, part-time, contract, internship
    experience_level VARCHAR(50),  -- entry, mid, senior, lead, executive
    remote_type VARCHAR(50),  -- remote, hybrid, onsite
    industry VARCHAR(100),
    company_size VARCHAR(50),  -- startup, small, medium, large, enterprise

    -- Recruiter information
    recruiter_name VARCHAR(255),
    recruiter_email VARCHAR(255),
    recruiter_phone VARCHAR(50),
    recruiter_linkedin VARCHAR(500),

    -- Application info
    application_url TEXT,
    application_deadline DATE,
    easy_apply BOOLEAN DEFAULT FALSE,  -- LinkedIn/Indeed Easy Apply

    -- Metadata
    discovered_at TIMESTAMPTZ DEFAULT NOW(),
    posted_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ,
    last_updated_at TIMESTAMPTZ DEFAULT NOW(),

    -- Deduplication
    fingerprint VARCHAR(64) UNIQUE,  -- SHA-256 hash for duplicate detection

    -- Status
    status VARCHAR(50) DEFAULT 'active',  -- active, expired, filled, removed

    -- Raw data for re-parsing
    raw_html TEXT,

    CONSTRAINT unique_job_per_source UNIQUE(source, external_id)
);

-- Indexes
CREATE INDEX idx_jobs_company ON jobs(company);
CREATE INDEX idx_jobs_location ON jobs(location);
CREATE INDEX idx_jobs_discovered ON jobs(discovered_at DESC);
CREATE INDEX idx_jobs_salary ON jobs(salary_min, salary_max);
CREATE INDEX idx_jobs_status ON jobs(status) WHERE status = 'active';
CREATE INDEX idx_jobs_source ON jobs(source);
CREATE INDEX idx_jobs_fingerprint ON jobs(fingerprint);
CREATE INDEX idx_jobs_tech_stack ON jobs USING GIN(tech_stack);
CREATE INDEX idx_jobs_fulltext ON jobs USING GIN(
    to_tsvector('english', title || ' ' || COALESCE(description, ''))
);

-- Embedding for semantic search
ALTER TABLE jobs ADD COLUMN title_embedding VECTOR(384);  -- sentence-transformers dimension
ALTER TABLE jobs ADD COLUMN description_embedding VECTOR(384);

CREATE INDEX idx_jobs_title_embedding ON jobs USING ivfflat (title_embedding vector_cosine_ops)
    WITH (lists = 100);
CREATE INDEX idx_jobs_description_embedding ON jobs USING ivfflat (description_embedding vector_cosine_ops)
    WITH (lists = 100);
```

---

### 14. Job Search Criteria Table

**Purpose**: Store user's job search preferences

```sql
CREATE TABLE job_search_criteria (
    criteria_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,

    -- Search parameters
    job_titles TEXT[] NOT NULL,  -- ["Software Engineer", "ML Engineer"]
    keywords TEXT[],  -- ["Python", "AI", "Machine Learning"]
    exclude_keywords TEXT[],  -- ["manager", "director"]

    -- Location preferences
    locations TEXT[] NOT NULL,  -- ["USA", "Remote", "Germany"]
    remote_only BOOLEAN DEFAULT FALSE,

    -- Experience and salary
    experience_level VARCHAR(50),  -- entry, mid, senior
    salary_min INTEGER,
    salary_currency VARCHAR(10) DEFAULT 'USD',

    -- Job type
    job_types TEXT[],  -- ["full-time", "contract"]

    -- Automation settings
    auto_apply_enabled BOOLEAN DEFAULT FALSE,
    auto_apply_threshold INTEGER DEFAULT 85 CHECK (auto_apply_threshold BETWEEN 0 AND 100),
    send_outreach_emails BOOLEAN DEFAULT TRUE,
    max_applications_per_day INTEGER DEFAULT 10 CHECK (max_applications_per_day BETWEEN 1 AND 20),

    -- Status
    is_active BOOLEAN DEFAULT TRUE,

    -- Audit
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    last_run_at TIMESTAMPTZ
);

-- Indexes
CREATE INDEX idx_job_search_criteria_user ON job_search_criteria(user_id) WHERE is_active = TRUE;
```

---

### 15. Job Matches Table

**Purpose**: Store scored matches between jobs and users

```sql
CREATE TABLE job_matches (
    match_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID NOT NULL REFERENCES jobs(job_id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    profile_id UUID REFERENCES profiles(profile_id),

    -- Match scores (0-100)
    overall_score INTEGER NOT NULL CHECK (overall_score BETWEEN 0 AND 100),
    title_score INTEGER CHECK (title_score BETWEEN 0 AND 100),
    skills_score INTEGER CHECK (skills_score BETWEEN 0 AND 100),
    location_score INTEGER CHECK (location_score BETWEEN 0 AND 100),
    experience_score INTEGER CHECK (experience_score BETWEEN 0 AND 100),
    salary_score INTEGER CHECK (salary_score BETWEEN 0 AND 100),

    -- Match details
    matched_skills TEXT[],  -- Skills that matched
    missing_skills TEXT[],  -- Required skills user doesn't have
    deal_breakers TEXT[],  -- Reasons to reject

    -- User action
    user_status VARCHAR(50) DEFAULT 'new',  -- new, saved, passed, applied, hidden

    -- Audit
    matched_at TIMESTAMPTZ DEFAULT NOW(),
    viewed_at TIMESTAMPTZ,

    CONSTRAINT unique_job_user_match UNIQUE(job_id, user_id)
);

-- Indexes
CREATE INDEX idx_job_matches_user ON job_matches(user_id, overall_score DESC) WHERE user_status != 'hidden';
CREATE INDEX idx_job_matches_user_status ON job_matches(user_id, user_status);
CREATE INDEX idx_job_matches_score ON job_matches(overall_score DESC);
CREATE INDEX idx_job_matches_job ON job_matches(job_id);
```

---

### 16. Recruiters Table

**Purpose**: Store recruiter/hiring manager information

```sql
CREATE TABLE recruiters (
    recruiter_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- Recruiter information
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    full_name VARCHAR(255),
    email VARCHAR(255) UNIQUE,
    phone VARCHAR(50),

    -- Professional details
    title VARCHAR(255),
    company VARCHAR(255),
    company_domain VARCHAR(255),
    linkedin_url VARCHAR(500),

    -- Email validity
    email_confidence INTEGER CHECK (email_confidence BETWEEN 0 AND 100),
    email_verified BOOLEAN DEFAULT FALSE,
    email_source VARCHAR(50),  -- posting, linkedin, hunter_io, pattern_match

    -- Communication history
    times_contacted INTEGER DEFAULT 0,
    last_contacted_at TIMESTAMPTZ,
    response_rate DECIMAL(5,2) DEFAULT 0.00,

    -- Audit
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_recruiters_email ON recruiters(email) WHERE email_verified = TRUE;
CREATE INDEX idx_recruiters_company ON recruiters(company);
CREATE INDEX idx_recruiters_confidence ON recruiters(email_confidence DESC);
```

---

### 17. Applications Table

**Purpose**: Track job applications

```sql
CREATE TABLE applications (
    application_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    job_id UUID NOT NULL REFERENCES jobs(job_id) ON DELETE CASCADE,
    profile_id UUID REFERENCES profiles(profile_id),
    session_id UUID REFERENCES sessions(session_id),

    -- Application details
    application_method VARCHAR(50),  -- form, easy_apply, email, manual
    automated BOOLEAN DEFAULT TRUE,

    -- Status tracking
    status VARCHAR(50) DEFAULT 'applied',
    -- Status flow: applied → screening → phone_screen → technical → onsite → offer → accepted/rejected

    -- Documents
    resume_url TEXT,
    cover_letter_url TEXT,
    portfolio_url TEXT,

    -- Outreach
    outreach_email_sent BOOLEAN DEFAULT FALSE,
    outreach_email_id VARCHAR(255),  -- SendGrid message ID
    follow_up_count INTEGER DEFAULT 0,
    last_followup_at TIMESTAMPTZ,

    -- Response tracking
    company_responded BOOLEAN DEFAULT FALSE,
    response_received_at TIMESTAMPTZ,
    response_type VARCHAR(50),  -- rejection, interested, interview_request

    -- Interview tracking
    interview_scheduled BOOLEAN DEFAULT FALSE,
    interview_date TIMESTAMPTZ,
    interview_type VARCHAR(50),  -- phone, video, onsite, technical
    interview_notes TEXT,

    -- Outcome
    offer_received BOOLEAN DEFAULT FALSE,
    offer_amount INTEGER,
    offer_currency VARCHAR(10),
    offer_deadline DATE,

    -- Audit
    applied_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    CONSTRAINT unique_user_job_application UNIQUE(user_id, job_id)
);

-- Indexes
CREATE INDEX idx_applications_user ON applications(user_id, applied_at DESC);
CREATE INDEX idx_applications_status ON applications(user_id, status);
CREATE INDEX idx_applications_job ON applications(job_id);
CREATE INDEX idx_applications_interview ON applications(user_id, interview_date)
    WHERE interview_scheduled = TRUE;
CREATE INDEX idx_applications_offer ON applications(user_id)
    WHERE offer_received = TRUE;
```

---

### 18. Outreach Emails Table

**Purpose**: Track outreach emails sent to recruiters

```sql
CREATE TABLE outreach_emails (
    email_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    application_id UUID NOT NULL REFERENCES applications(application_id) ON DELETE CASCADE,
    recruiter_id UUID REFERENCES recruiters(recruiter_id),

    -- Email details
    to_email VARCHAR(255) NOT NULL,
    subject VARCHAR(500) NOT NULL,
    body TEXT NOT NULL,

    -- Sending info
    sent_via VARCHAR(50) DEFAULT 'sendgrid',  -- sendgrid, smtp
    sendgrid_message_id VARCHAR(255),

    -- Tracking
    sent_at TIMESTAMPTZ DEFAULT NOW(),
    opened BOOLEAN DEFAULT FALSE,
    opened_at TIMESTAMPTZ,
    clicked BOOLEAN DEFAULT FALSE,
    clicked_at TIMESTAMPTZ,
    replied BOOLEAN DEFAULT FALSE,
    replied_at TIMESTAMPTZ,

    -- Follow-up
    is_followup BOOLEAN DEFAULT FALSE,
    followup_number INTEGER DEFAULT 0,  -- 0 = initial, 1 = first followup, 2 = second
    original_email_id UUID REFERENCES outreach_emails(email_id),

    -- Status
    status VARCHAR(50) DEFAULT 'sent',  -- sent, delivered, bounced, failed
    bounce_reason TEXT,

    -- Audit
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_outreach_emails_application ON outreach_emails(application_id);
CREATE INDEX idx_outreach_emails_sent ON outreach_emails(sent_at DESC);
CREATE INDEX idx_outreach_emails_status ON outreach_emails(status);
CREATE INDEX idx_outreach_emails_followup ON outreach_emails(is_followup, followup_number);
CREATE INDEX idx_outreach_emails_opened ON outreach_emails(opened) WHERE opened = TRUE;
```

---

### 19. Job Search Campaigns Table

**Purpose**: Track automated job search campaigns

```sql
CREATE TABLE job_search_campaigns (
    campaign_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    criteria_id UUID NOT NULL REFERENCES job_search_criteria(criteria_id),

    -- Campaign details
    name VARCHAR(255),
    description TEXT,

    -- Status
    status VARCHAR(50) DEFAULT 'running',  -- running, paused, completed, failed

    -- Statistics
    jobs_discovered INTEGER DEFAULT 0,
    jobs_matched INTEGER DEFAULT 0,
    applications_sent INTEGER DEFAULT 0,
    emails_sent INTEGER DEFAULT 0,
    responses_received INTEGER DEFAULT 0,

    -- Schedule
    frequency VARCHAR(50) DEFAULT 'daily',  -- daily, weekly, manual
    next_run_at TIMESTAMPTZ,

    -- Audit
    created_at TIMESTAMPTZ DEFAULT NOW(),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    last_run_at TIMESTAMPTZ
);

-- Indexes
CREATE INDEX idx_job_search_campaigns_user ON job_search_campaigns(user_id);
CREATE INDEX idx_job_search_campaigns_status ON job_search_campaigns(status)
    WHERE status = 'running';
CREATE INDEX idx_job_search_campaigns_next_run ON job_search_campaigns(next_run_at)
    WHERE status = 'running';
```

---

## Views for Analytics

### 1. User Autonomy View

```sql
CREATE VIEW user_autonomy_stats AS
SELECT
    u.user_id,
    u.email,
    COUNT(DISTINCT s.session_id) as total_sessions,
    COUNT(DISTINCT CASE WHEN s.success THEN s.session_id END) as successful_sessions,
    ROUND(AVG(s.fields_completed::DECIMAL / NULLIF(s.fields_total, 0)) * 100, 2) as avg_completion_rate,
    ROUND(1.0 - (SUM(s.intervention_count)::DECIMAL / NULLIF(SUM(s.fields_total), 0)), 4) as autonomy_rate,
    SUM(s.tokens_used) as total_tokens_used,
    SUM(s.cache_hits) as total_cache_hits,
    ROUND(SUM(s.cache_hits)::DECIMAL / NULLIF(SUM(s.cache_hits + s.api_calls_made), 0), 4) as cache_hit_rate
FROM users u
LEFT JOIN sessions s ON u.user_id = s.user_id
    AND s.created_at > NOW() - INTERVAL '30 days'
WHERE u.deleted_at IS NULL
GROUP BY u.user_id, u.email;
```

### 2. Question Performance View

```sql
CREATE VIEW question_performance AS
SELECT
    q.question_id,
    q.question_text,
    q.category,
    q.subcategory,
    q.use_count,
    COUNT(DISTINCT a.answer_id) as answer_variants,
    ROUND(AVG(a.confidence_score), 2) as avg_confidence,
    COUNT(il.log_id) as intervention_count,
    ROUND(COUNT(il.log_id)::DECIMAL / NULLIF(q.use_count, 0), 4) as intervention_rate,
    q.last_used_at
FROM questions q
LEFT JOIN answers a ON q.question_id = a.question_id
LEFT JOIN intervention_logs il ON q.question_id = il.question_id
GROUP BY q.question_id, q.question_text, q.category, q.subcategory, q.use_count, q.last_used_at;
```

### 3. Form Pattern Success View

```sql
CREATE VIEW form_pattern_success AS
SELECT
    fp.pattern_id,
    fp.domain,
    fp.url_pattern,
    fp.version,
    fp.success_rate,
    fp.usage_count,
    fp.failure_count,
    COUNT(DISTINCT aseq.sequence_id) as action_sequences,
    MAX(aseq.success_rate) as best_sequence_success_rate,
    fp.last_successful_use_at,
    EXTRACT(EPOCH FROM (NOW() - fp.last_successful_use_at)) / 86400 as days_since_last_use
FROM form_patterns fp
LEFT JOIN action_sequences aseq ON fp.pattern_id = aseq.pattern_id
    AND aseq.deprecated_at IS NULL
WHERE fp.is_active = TRUE
GROUP BY fp.pattern_id, fp.domain, fp.url_pattern, fp.version,
         fp.success_rate, fp.usage_count, fp.failure_count, fp.last_successful_use_at;
```

---

## Materialized Views for Dashboard

```sql
-- Refresh every hour for fast dashboard queries
CREATE MATERIALIZED VIEW daily_user_metrics AS
SELECT
    user_id,
    DATE(created_at) as date,
    COUNT(*) as sessions_count,
    SUM(CASE WHEN success THEN 1 ELSE 0 END) as successful_sessions,
    SUM(intervention_count) as total_interventions,
    SUM(tokens_used) as total_tokens,
    AVG(duration_seconds) as avg_duration_seconds,
    SUM(cache_hits) as total_cache_hits
FROM sessions
WHERE created_at > NOW() - INTERVAL '90 days'
GROUP BY user_id, DATE(created_at);

CREATE INDEX idx_daily_user_metrics ON daily_user_metrics(user_id, date DESC);

-- Refresh query
-- REFRESH MATERIALIZED VIEW CONCURRENTLY daily_user_metrics;
```

---

## Functions and Triggers

### 1. Auto-update Timestamps

```sql
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply to relevant tables
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_profiles_updated_at BEFORE UPDATE ON profiles
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_answers_updated_at BEFORE UPDATE ON answers
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_sessions_updated_at BEFORE UPDATE ON sessions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
```

### 2. Update Question Usage Stats

```sql
CREATE OR REPLACE FUNCTION update_question_stats()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE questions
    SET
        use_count = use_count + 1,
        last_used_at = NOW()
    WHERE question_id = NEW.question_id;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER trigger_update_question_stats
AFTER INSERT ON session_events
FOR EACH ROW
WHEN (NEW.event_type = 'fill')
EXECUTE FUNCTION update_question_stats();
```

### 3. Calculate Session Duration on Completion

```sql
CREATE OR REPLACE FUNCTION calculate_session_duration()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status IN ('completed', 'failed', 'cancelled') AND OLD.status != NEW.status THEN
        NEW.completed_at = NOW();
        NEW.duration_seconds = EXTRACT(EPOCH FROM (NEW.completed_at - NEW.started_at));
    END IF;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER trigger_calculate_session_duration
BEFORE UPDATE ON sessions
FOR EACH ROW
EXECUTE FUNCTION calculate_session_duration();
```

### 4. Update Pattern Success Rate

```sql
CREATE OR REPLACE FUNCTION update_pattern_success_rate()
RETURNS TRIGGER AS $$
DECLARE
    pattern UUID;
BEGIN
    IF NEW.status = 'completed' AND OLD.status != NEW.status THEN
        -- Get pattern_id from session (would need to store it in session or derive from form_structure)
        -- This is a simplified version
        UPDATE form_patterns
        SET
            usage_count = usage_count + 1,
            success_rate = (
                (success_rate * usage_count + CASE WHEN NEW.success THEN 100 ELSE 0 END)
                / (usage_count + 1)
            ),
            last_successful_use_at = CASE WHEN NEW.success THEN NOW() ELSE last_successful_use_at END
        WHERE domain = NEW.domain;
    END IF;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER trigger_update_pattern_success
AFTER UPDATE ON sessions
FOR EACH ROW
EXECUTE FUNCTION update_pattern_success_rate();
```

---

## Initial Seed Data

### Default Question Categories

```sql
INSERT INTO questions (question_text, normalized_text, category, subcategory, field_type, known_variations, contexts)
VALUES
    ('First Name', 'first name', 'personal', 'first_name', 'text',
     ARRAY['First Name', 'Given Name', 'Name (First)'],
     ARRAY['job', 'social', 'ecommerce', 'government']),

    ('Last Name', 'last name', 'personal', 'last_name', 'text',
     ARRAY['Last Name', 'Family Name', 'Surname', 'Name (Last)'],
     ARRAY['job', 'social', 'ecommerce', 'government']),

    ('Email Address', 'email address', 'personal', 'email', 'email',
     ARRAY['Email', 'E-mail', 'Email Address', 'Contact Email'],
     ARRAY['job', 'social', 'ecommerce', 'government']),

    ('Phone Number', 'phone number', 'personal', 'phone', 'phone',
     ARRAY['Phone', 'Phone Number', 'Mobile', 'Contact Number'],
     ARRAY['job', 'social', 'ecommerce', 'government']),

    ('Years of Experience', 'years of experience', 'professional', 'experience_years', 'number',
     ARRAY['Experience', 'Years of Experience', 'Work Experience', 'Professional Experience'],
     ARRAY['job']),

    ('Current Job Title', 'current job title', 'professional', 'title', 'text',
     ARRAY['Job Title', 'Position', 'Role', 'Current Position'],
     ARRAY['job']);
```

---

## Backup and Maintenance

### Backup Strategy

```sql
-- Daily full backup
pg_dump -h localhost -U postgres -d adaptive_web_agent -F c -f backup_$(date +%Y%m%d).dump

-- Weekly backup with compression
pg_dump -h localhost -U postgres -d adaptive_web_agent | gzip > backup_$(date +%Y%m%d).sql.gz

-- Backup specific tables
pg_dump -h localhost -U postgres -d adaptive_web_agent -t users -t profiles -t questions -t answers -F c -f core_data_backup.dump
```

### Maintenance Tasks

```sql
-- Vacuum and analyze (run weekly)
VACUUM ANALYZE;

-- Reindex (run monthly)
REINDEX DATABASE adaptive_web_agent;

-- Update table statistics
ANALYZE users;
ANALYZE sessions;
ANALYZE questions;

-- Clean up old sessions (run daily)
DELETE FROM sessions WHERE created_at < NOW() - INTERVAL '90 days' AND status IN ('completed', 'failed');

-- Archive old intervention logs to separate table
INSERT INTO intervention_logs_archive SELECT * FROM intervention_logs WHERE timestamp < NOW() - INTERVAL '1 year';
DELETE FROM intervention_logs WHERE timestamp < NOW() - INTERVAL '1 year';
```

---

## Performance Tuning

### Connection Pooling Configuration

```ini
# postgresql.conf
max_connections = 100
shared_buffers = 256MB
effective_cache_size = 1GB
maintenance_work_mem = 64MB
checkpoint_completion_target = 0.9
wal_buffers = 16MB
default_statistics_target = 100
random_page_cost = 1.1  # For SSD
effective_io_concurrency = 200  # For SSD
work_mem = 4MB
min_wal_size = 1GB
max_wal_size = 4GB
```

### Query Optimization Examples

```sql
-- Explain analyze for slow queries
EXPLAIN ANALYZE
SELECT * FROM questions
WHERE embedding <=> '[0.1, 0.2, ...]'::vector < 0.15
ORDER BY embedding <=> '[0.1, 0.2, ...]'::vector
LIMIT 10;

-- Add missing indexes based on slow query log
CREATE INDEX CONCURRENTLY idx_sessions_user_status ON sessions(user_id, status)
WHERE status IN ('running', 'paused');
```

---

## Document Version
- **Version**: 1.0
- **Last Updated**: 2024-01-20
- **Status**: Ready for Implementation
