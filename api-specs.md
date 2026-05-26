# API Specifications - Adaptive Web Automation Agent

## API Overview

**Base URL**: `https://api.yourdomain.com/api/v1`
**Protocol**: HTTPS only
**Format**: JSON
**Authentication**: JWT Bearer Token

---

## Authentication

### POST /auth/register

Register a new user account.

**Request**:
```json
{
  "email": "user@example.com",
  "username": "johndoe",
  "password": "SecureP@ssw0rd",
  "full_name": "John Doe"
}
```

**Response** (201 Created):
```json
{
  "user_id": "uuid-here",
  "email": "user@example.com",
  "username": "johndoe",
  "full_name": "John Doe",
  "subscription_tier": "free",
  "created_at": "2024-01-20T10:30:00Z",
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_expires_at": "2024-01-21T10:30:00Z"
}
```

**Errors**:
- 400: Validation error (weak password, invalid email)
- 409: Email or username already exists

---

### POST /auth/login

Authenticate user and receive JWT tokens.

**Request**:
```json
{
  "email": "user@example.com",
  "password": "SecureP@ssw0rd"
}
```

**Response** (200 OK):
```json
{
  "user_id": "uuid-here",
  "email": "user@example.com",
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_expires_at": "2024-01-21T10:30:00Z"
}
```

**Errors**:
- 401: Invalid credentials
- 403: Account not verified or inactive

---

### POST /auth/refresh

Refresh access token using refresh token.

**Request**:
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

**Response** (200 OK):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_expires_at": "2024-01-21T10:30:00Z"
}
```

**Errors**:
- 401: Invalid or expired refresh token

---

### POST /auth/logout

Invalidate current session tokens.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (204 No Content)

---

## Profile Management

### GET /profiles

Get all profiles for authenticated user.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Query Parameters**:
- `include_deleted` (boolean, default: false): Include soft-deleted profiles

**Response** (200 OK):
```json
{
  "profiles": [
    {
      "profile_id": "uuid-here",
      "name": "Professional",
      "description": "For job applications",
      "profile_type": "professional",
      "is_default": true,
      "associated_domains": ["linkedin.com", "indeed.com", "*.jobs"],
      "color": "#007bff",
      "icon": "briefcase",
      "last_used_at": "2024-01-20T10:30:00Z",
      "created_at": "2024-01-15T10:30:00Z"
    },
    {
      "profile_id": "uuid-here-2",
      "name": "Personal",
      "description": "For personal use",
      "profile_type": "personal",
      "is_default": false,
      "associated_domains": ["facebook.com", "twitter.com"],
      "color": "#28a745",
      "icon": "user",
      "last_used_at": "2024-01-18T14:20:00Z",
      "created_at": "2024-01-15T10:35:00Z"
    }
  ],
  "total": 2
}
```

---

### GET /profiles/{profile_id}

Get specific profile with full data.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (200 OK):
```json
{
  "profile_id": "uuid-here",
  "name": "Professional",
  "description": "For job applications",
  "profile_type": "professional",
  "is_default": true,
  "parent_profile_id": null,
  "associated_domains": ["linkedin.com", "indeed.com"],
  "domain_patterns": [".*\\.jobs$"],
  "profile_data": {
    "personal": {
      "first_name": "John",
      "last_name": "Doe",
      "email": "john.doe@professional.com",
      "phone": "+1-555-0123"
    },
    "professional": {
      "title": "Senior Software Engineer",
      "company": "Tech Corp",
      "experience_years": 8,
      "skills": ["Python", "AI/ML"]
    }
  },
  "color": "#007bff",
  "icon": "briefcase",
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-20T10:30:00Z",
  "last_used_at": "2024-01-20T10:30:00Z"
}
```

**Errors**:
- 404: Profile not found
- 403: Profile belongs to another user

---

### POST /profiles

Create new profile.

**Headers**:
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request**:
```json
{
  "name": "Casual",
  "description": "For social media",
  "profile_type": "casual",
  "is_default": false,
  "associated_domains": ["facebook.com", "twitter.com"],
  "profile_data": {
    "personal": {
      "first_name": "John",
      "last_name": "D",
      "email": "john.casual@gmail.com"
    }
  },
  "color": "#ffc107",
  "icon": "smile"
}
```

**Response** (201 Created):
```json
{
  "profile_id": "uuid-new",
  "name": "Casual",
  "created_at": "2024-01-20T10:30:00Z",
  "message": "Profile created successfully"
}
```

**Errors**:
- 400: Validation error
- 409: Profile name already exists for user

---

### PUT /profiles/{profile_id}

Update existing profile.

**Headers**:
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request** (partial update supported):
```json
{
  "name": "Professional (Updated)",
  "profile_data": {
    "professional": {
      "title": "Lead Software Engineer",
      "experience_years": 9
    }
  }
}
```

**Response** (200 OK):
```json
{
  "profile_id": "uuid-here",
  "updated_at": "2024-01-20T10:35:00Z",
  "message": "Profile updated successfully"
}
```

**Errors**:
- 404: Profile not found
- 403: Profile belongs to another user

---

### DELETE /profiles/{profile_id}

Soft delete profile.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (204 No Content)

**Errors**:
- 404: Profile not found
- 403: Profile belongs to another user
- 409: Cannot delete default profile (set another as default first)

---

## Session Management

### POST /sessions

Create new automation session.

**Headers**:
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request**:
```json
{
  "target_url": "https://example.com/form",
  "profile_id": "uuid-here",
  "session_type": "form_fill",
  "options": {
    "auto_submit": false,
    "confidence_threshold": 80,
    "headless": true,
    "viewport": {
      "width": 1920,
      "height": 1080
    }
  }
}
```

**Response** (201 Created):
```json
{
  "session_id": "uuid-session",
  "status": "created",
  "target_url": "https://example.com/form",
  "domain": "example.com",
  "profile_id": "uuid-here",
  "created_at": "2024-01-20T10:30:00Z",
  "websocket_url": "wss://api.yourdomain.com/ws/sessions/uuid-session"
}
```

**Errors**:
- 400: Invalid URL or profile_id
- 403: Profile doesn't belong to user
- 429: Rate limit exceeded

---

### GET /sessions

List user's sessions.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Query Parameters**:
- `status` (string): Filter by status (created, running, paused, completed, failed)
- `limit` (integer, default: 50, max: 100): Number of results
- `offset` (integer, default: 0): Pagination offset
- `sort` (string, default: "created_at:desc"): Sort field and direction

**Response** (200 OK):
```json
{
  "sessions": [
    {
      "session_id": "uuid-session",
      "target_url": "https://example.com/form",
      "domain": "example.com",
      "status": "completed",
      "profile_name": "Professional",
      "fields_total": 10,
      "fields_completed": 10,
      "intervention_count": 2,
      "success": true,
      "duration_seconds": 45,
      "tokens_used": 1250,
      "created_at": "2024-01-20T10:30:00Z",
      "completed_at": "2024-01-20T10:30:45Z"
    }
  ],
  "total": 150,
  "limit": 50,
  "offset": 0
}
```

---

### GET /sessions/{session_id}

Get detailed session information.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (200 OK):
```json
{
  "session_id": "uuid-session",
  "user_id": "uuid-user",
  "profile_id": "uuid-profile",
  "target_url": "https://example.com/form",
  "domain": "example.com",
  "session_type": "form_fill",
  "status": "running",
  "current_step": 5,
  "total_steps": 10,
  "fields_total": 10,
  "fields_completed": 5,
  "fields_failed": 0,
  "intervention_count": 1,
  "started_at": "2024-01-20T10:30:00Z",
  "tokens_used": 850,
  "api_calls_made": 3,
  "cache_hits": 7,
  "checkpoint_data": {
    "current_url": "https://example.com/form/page2",
    "completed_fields": [
      {"selector": "#firstName", "value": "John"},
      {"selector": "#lastName", "value": "Doe"}
    ]
  },
  "created_at": "2024-01-20T10:30:00Z",
  "updated_at": "2024-01-20T10:32:00Z"
}
```

**Errors**:
- 404: Session not found
- 403: Session belongs to another user

---

### PATCH /sessions/{session_id}

Update session (pause, resume, cancel).

**Headers**:
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request**:
```json
{
  "action": "pause"  // or "resume", "cancel"
}
```

**Response** (200 OK):
```json
{
  "session_id": "uuid-session",
  "status": "paused",
  "updated_at": "2024-01-20T10:32:00Z",
  "message": "Session paused successfully"
}
```

**Errors**:
- 404: Session not found
- 400: Invalid action or invalid state transition
- 403: Session belongs to another user

---

### GET /sessions/{session_id}/events

Get session event log.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Query Parameters**:
- `event_type` (string): Filter by event type
- `limit` (integer, default: 100): Number of events
- `offset` (integer, default: 0): Pagination offset

**Response** (200 OK):
```json
{
  "events": [
    {
      "event_id": 12345,
      "event_type": "navigation",
      "event_data": {
        "url": "https://example.com/form",
        "method": "goto"
      },
      "timestamp": "2024-01-20T10:30:00Z",
      "duration_ms": 1250,
      "success": true
    },
    {
      "event_id": 12346,
      "event_type": "fill",
      "event_data": {
        "selector": "#firstName",
        "value": "John",
        "confidence": 95
      },
      "timestamp": "2024-01-20T10:30:02Z",
      "duration_ms": 150,
      "success": true
    },
    {
      "event_id": 12347,
      "event_type": "intervention",
      "event_data": {
        "question_text": "Years of experience?",
        "reason": "low_confidence",
        "user_response": "8 years",
        "response_time_seconds": 15
      },
      "timestamp": "2024-01-20T10:30:10Z",
      "duration_ms": 15000,
      "success": true
    }
  ],
  "total": 25,
  "limit": 100,
  "offset": 0
}
```

---

### WebSocket /ws/sessions/{session_id}

Real-time session updates via WebSocket.

**Connection**:
```
wss://api.yourdomain.com/ws/sessions/{session_id}?token={jwt_token}
```

**Messages from Server**:

```json
// Status update
{
  "type": "status_update",
  "session_id": "uuid-session",
  "status": "running",
  "current_step": 5,
  "total_steps": 10,
  "timestamp": "2024-01-20T10:30:00Z"
}

// Field completed
{
  "type": "field_completed",
  "session_id": "uuid-session",
  "field": {
    "selector": "#firstName",
    "label": "First Name",
    "value": "John",
    "confidence": 95
  },
  "timestamp": "2024-01-20T10:30:02Z"
}

// Intervention required
{
  "type": "intervention_required",
  "session_id": "uuid-session",
  "intervention_id": "uuid-intervention",
  "question": {
    "question_id": "uuid-question",
    "question_text": "Years of experience?",
    "category": "professional",
    "suggested_answers": [
      {"text": "5 years", "confidence": 45},
      {"text": "8 years", "confidence": 40}
    ]
  },
  "timestamp": "2024-01-20T10:30:10Z"
}

// Session completed
{
  "type": "session_completed",
  "session_id": "uuid-session",
  "success": true,
  "duration_seconds": 45,
  "fields_completed": 10,
  "intervention_count": 2,
  "tokens_used": 1250,
  "timestamp": "2024-01-20T10:30:45Z"
}

// Error occurred
{
  "type": "error",
  "session_id": "uuid-session",
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid email format",
    "field_selector": "#email",
    "attempted_value": "invalid-email"
  },
  "timestamp": "2024-01-20T10:30:20Z"
}
```

**Messages to Server**:

```json
// Provide intervention response
{
  "type": "intervention_response",
  "intervention_id": "uuid-intervention",
  "answer": "8 years",
  "learn": true  // Whether to save this answer
}

// Pause session
{
  "type": "pause_session"
}

// Resume session
{
  "type": "resume_session"
}
```

---

## Question & Answer Management

### GET /questions

Search questions in knowledge base.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Query Parameters**:
- `q` (string): Search query (semantic or keyword)
- `category` (string): Filter by category
- `context` (string): Filter by context
- `limit` (integer, default: 20): Number of results

**Response** (200 OK):
```json
{
  "questions": [
    {
      "question_id": "uuid-q1",
      "question_text": "How well do you know German?",
      "category": "language_skills",
      "subcategory": "german",
      "field_type": "select",
      "known_variations": [
        "German proficiency?",
        "German skill level?"
      ],
      "contexts": ["job", "education"],
      "use_count": 47,
      "answers_count": 2
    }
  ],
  "total": 1
}
```

---

### GET /questions/{question_id}/answers

Get all answers for a question.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Query Parameters**:
- `profile_id` (string, optional): Filter by profile
- `context` (string, optional): Filter by context

**Response** (200 OK):
```json
{
  "question_id": "uuid-q1",
  "question_text": "How well do you know German?",
  "answers": [
    {
      "answer_id": "uuid-a1",
      "profile_id": "uuid-profile-professional",
      "profile_name": "Professional",
      "answer_text": "Intermediate (B1)",
      "context": "job",
      "confidence_score": 85,
      "successful_uses": 15,
      "correction_count": 2,
      "last_used_at": "2024-01-20T10:30:00Z"
    },
    {
      "answer_id": "uuid-a2",
      "profile_id": "uuid-profile-casual",
      "profile_name": "Casual",
      "answer_text": "Basic",
      "context": "social",
      "confidence_score": 70,
      "successful_uses": 8,
      "correction_count": 0,
      "last_used_at": "2024-01-18T14:20:00Z"
    }
  ],
  "total": 2
}
```

---

### POST /questions/{question_id}/answers

Add new answer to question.

**Headers**:
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request**:
```json
{
  "profile_id": "uuid-profile",
  "answer_text": "Advanced (C1)",
  "context": "job",
  "domain_specific": "linkedin.com"
}
```

**Response** (201 Created):
```json
{
  "answer_id": "uuid-new-answer",
  "question_id": "uuid-q1",
  "confidence_score": 50,
  "created_at": "2024-01-20T10:30:00Z",
  "message": "Answer created successfully"
}
```

---

### PUT /answers/{answer_id}

Update existing answer.

**Headers**:
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request**:
```json
{
  "answer_text": "Fluent (C2)",
  "confidence_score": 95
}
```

**Response** (200 OK):
```json
{
  "answer_id": "uuid-answer",
  "updated_at": "2024-01-20T10:35:00Z",
  "message": "Answer updated successfully"
}
```

---

### DELETE /answers/{answer_id}

Delete answer.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (204 No Content)

**Errors**:
- 404: Answer not found
- 403: Answer belongs to another user's profile

---

## Intelligence & Learning

### POST /intelligence/match-question

Find best matching question and answer using semantic search.

**Headers**:
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request**:
```json
{
  "question_text": "What's your German proficiency level?",
  "context": "job",
  "profile_id": "uuid-profile",
  "domain": "linkedin.com"
}
```

**Response** (200 OK):
```json
{
  "matched_question": {
    "question_id": "uuid-q1",
    "question_text": "How well do you know German?",
    "similarity_score": 0.92,
    "category": "language_skills"
  },
  "recommended_answer": {
    "answer_id": "uuid-a1",
    "answer_text": "Intermediate (B1)",
    "confidence_score": 85,
    "source": "profile"
  },
  "alternative_answers": [
    {
      "answer_id": "uuid-a2",
      "answer_text": "Advanced (C1)",
      "confidence_score": 45,
      "source": "similar_context"
    }
  ]
}
```

**Response** (404 Not Found) when no match:
```json
{
  "matched_question": null,
  "recommended_answer": null,
  "suggestion": "create_new",
  "suggested_category": "language_skills"
}
```

---

### POST /intelligence/learn-correction

Record user correction for learning.

**Headers**:
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request**:
```json
{
  "session_id": "uuid-session",
  "question_id": "uuid-q1",
  "original_answer_id": "uuid-a1",
  "corrected_answer_text": "Advanced (C1)",
  "context": "job",
  "profile_id": "uuid-profile"
}
```

**Response** (200 OK):
```json
{
  "learning_event_id": "uuid-learning",
  "old_confidence": 85,
  "new_confidence": 65,
  "new_answer_created": true,
  "new_answer_id": "uuid-new-answer",
  "message": "Correction learned successfully"
}
```

---

### GET /intelligence/patterns

Get recognized patterns and insights.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (200 OK):
```json
{
  "patterns": [
    {
      "pattern_type": "question_category",
      "category": "language_skills",
      "frequency": 23,
      "trend": "increasing",
      "suggestion": "Consider adding more language skill defaults"
    },
    {
      "pattern_type": "validation_rule",
      "field_type": "phone",
      "domain": "linkedin.com",
      "rule": "^\\+1-\\d{3}-\\d{3}-\\d{4}$",
      "confidence": 92,
      "learned_from_count": 15
    }
  ]
}
```

---

## Analytics

### GET /analytics/dashboard

Get dashboard summary metrics.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Query Parameters**:
- `period` (string, default: "30d"): Time period (7d, 30d, 90d)

**Response** (200 OK):
```json
{
  "period": "30d",
  "summary": {
    "total_sessions": 150,
    "successful_sessions": 142,
    "success_rate": 94.67,
    "total_forms_completed": 142,
    "autonomy_rate": 87.5,
    "avg_interventions_per_form": 1.2,
    "total_tokens_used": 185000,
    "tokens_saved": 1315000,
    "token_savings_percentage": 87.7,
    "cache_hit_rate": 72.3,
    "avg_session_duration_seconds": 38
  },
  "trends": {
    "autonomy_rate": {
      "current": 87.5,
      "previous": 82.1,
      "change_percentage": 6.6,
      "trend": "improving"
    },
    "token_usage": {
      "current": 185000,
      "previous": 220000,
      "change_percentage": -15.9,
      "trend": "improving"
    }
  },
  "top_intervention_triggers": [
    {
      "question_text": "Years of experience",
      "category": "professional",
      "intervention_count": 23,
      "percentage": 15.3
    },
    {
      "question_text": "Salary expectations",
      "category": "professional",
      "intervention_count": 18,
      "percentage": 12.0
    }
  ]
}
```

---

### GET /analytics/autonomy-trend

Get autonomy rate over time.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Query Parameters**:
- `period` (string, default: "30d"): Time period
- `granularity` (string, default: "day"): Data points (day, week)

**Response** (200 OK):
```json
{
  "period": "30d",
  "granularity": "day",
  "data_points": [
    {
      "date": "2024-01-01",
      "autonomy_rate": 75.5,
      "sessions_count": 5,
      "interventions_count": 8
    },
    {
      "date": "2024-01-02",
      "autonomy_rate": 78.2,
      "sessions_count": 6,
      "interventions_count": 7
    }
    // ... more data points
  ]
}
```

---

### GET /analytics/token-usage

Get token usage breakdown and costs.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Query Parameters**:
- `period` (string, default: "30d"): Time period

**Response** (200 OK):
```json
{
  "period": "30d",
  "total_tokens_used": 185000,
  "tokens_by_operation": {
    "form_analysis": 45000,
    "question_matching": 35000,
    "semantic_search": 55000,
    "error_recovery": 25000,
    "other": 25000
  },
  "baseline_tokens_without_optimization": 1500000,
  "tokens_saved": 1315000,
  "savings_percentage": 87.7,
  "cost_analysis": {
    "actual_cost_usd": 4.62,
    "baseline_cost_usd": 37.50,
    "savings_usd": 32.88,
    "cost_per_form": 0.033
  },
  "cache_performance": {
    "cache_hits": 1085,
    "cache_misses": 415,
    "hit_rate": 72.3,
    "tokens_saved_by_cache": 1085000
  }
}
```

---

### GET /analytics/learning-progress

Get learning and improvement metrics.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (200 OK):
```json
{
  "total_questions_learned": 127,
  "total_answers_in_kb": 385,
  "avg_confidence_score": 78.5,
  "questions_with_high_confidence": 98,
  "questions_needing_attention": 15,
  "recent_learning_events": [
    {
      "date": "2024-01-20",
      "new_questions": 3,
      "new_answers": 5,
      "corrections": 2
    }
  ],
  "learning_velocity": {
    "new_patterns_per_week": 8.5,
    "trend": "stable"
  }
}
```

---

## Form Pattern Management

### GET /patterns

List cached form patterns.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Query Parameters**:
- `domain` (string, optional): Filter by domain
- `active_only` (boolean, default: true): Only active patterns

**Response** (200 OK):
```json
{
  "patterns": [
    {
      "pattern_id": "uuid-pattern",
      "domain": "linkedin.com",
      "url_pattern": "/in/*/edit/profile",
      "version": 3,
      "success_rate": 95.5,
      "usage_count": 67,
      "last_successful_use_at": "2024-01-20T10:30:00Z",
      "fields_count": 12,
      "has_captcha": false
    }
  ],
  "total": 25
}
```

---

### GET /patterns/{pattern_id}

Get detailed pattern information.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (200 OK):
```json
{
  "pattern_id": "uuid-pattern",
  "domain": "linkedin.com",
  "url_pattern": "/in/*/edit/profile",
  "form_structure": {
    "fields": [
      {
        "name": "firstName",
        "selector": "#firstName",
        "type": "text",
        "label": "First Name",
        "required": true,
        "question_category": "personal.first_name"
      }
      // ... more fields
    ],
    "submit_button": {
      "selector": "#save-button"
    }
  },
  "version": 3,
  "success_rate": 95.5,
  "usage_count": 67,
  "action_sequences_count": 2,
  "created_at": "2024-01-10T10:30:00Z",
  "last_updated_at": "2024-01-18T10:30:00Z"
}
```

---

### DELETE /patterns/{pattern_id}

Invalidate cached pattern.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (204 No Content)

---

## Admin Endpoints (Enterprise Only)

### GET /admin/users

List all users (admin only).

**Headers**:
```
Authorization: Bearer {admin_access_token}
```

**Query Parameters**:
- `subscription_tier` (string): Filter by tier
- `limit`, `offset`: Pagination

**Response** (200 OK):
```json
{
  "users": [
    {
      "user_id": "uuid-user",
      "email": "user@example.com",
      "subscription_tier": "pro",
      "is_active": true,
      "total_sessions": 150,
      "monthly_tokens_used": 185000,
      "created_at": "2024-01-01T10:30:00Z"
    }
  ],
  "total": 1250
}
```

---

### GET /admin/metrics

System-wide metrics (admin only).

**Headers**:
```
Authorization: Bearer {admin_access_token}
```

**Response** (200 OK):
```json
{
  "total_users": 1250,
  "active_users_30d": 890,
  "total_sessions_30d": 45000,
  "avg_autonomy_rate": 82.5,
  "total_tokens_used_30d": 12500000,
  "total_forms_automated": 42500,
  "cache_hit_rate": 75.2,
  "avg_session_duration": 42,
  "system_health": {
    "api_latency_p95": 350,
    "error_rate": 0.8,
    "uptime_percentage": 99.95
  }
}
```

---

## Error Responses

All errors follow this format:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable error message",
    "details": {
      // Additional context
    },
    "request_id": "uuid-request"
  }
}
```

### HTTP Status Codes

- **200 OK**: Request succeeded
- **201 Created**: Resource created successfully
- **204 No Content**: Request succeeded, no content to return
- **400 Bad Request**: Invalid request parameters
- **401 Unauthorized**: Missing or invalid authentication
- **403 Forbidden**: Authenticated but not authorized
- **404 Not Found**: Resource not found
- **409 Conflict**: Resource already exists or conflict
- **422 Unprocessable Entity**: Validation error
- **429 Too Many Requests**: Rate limit exceeded
- **500 Internal Server Error**: Server error
- **503 Service Unavailable**: Service temporarily unavailable

### Error Codes

```
AUTH_001: Invalid credentials
AUTH_002: Token expired
AUTH_003: Token invalid
AUTH_004: Account not verified
AUTH_005: Account inactive

VALIDATION_001: Missing required field
VALIDATION_002: Invalid field format
VALIDATION_003: Field value out of range

RESOURCE_001: Resource not found
RESOURCE_002: Resource already exists
RESOURCE_003: Resource conflict

RATE_LIMIT_001: Too many requests
RATE_LIMIT_002: Token quota exceeded

SESSION_001: Session not found
SESSION_002: Invalid session state
SESSION_003: Session timeout

INTERNAL_001: Database error
INTERNAL_002: External API error
INTERNAL_003: Unknown error
```

---

## Rate Limiting

**Rate Limits by Tier**:

```
Free Tier:
- 100 requests/hour
- 1,000 requests/day
- 10 concurrent sessions

Pro Tier:
- 1,000 requests/hour
- 10,000 requests/day
- 50 concurrent sessions

Enterprise Tier:
- Unlimited requests
- Custom concurrent sessions
```

**Rate Limit Headers**:
```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 985
X-RateLimit-Reset: 1705756800
```

**Rate Limit Error** (429):
```json
{
  "error": {
    "code": "RATE_LIMIT_001",
    "message": "Rate limit exceeded",
    "details": {
      "limit": 1000,
      "remaining": 0,
      "reset_at": "2024-01-20T11:00:00Z"
    }
  }
}
```

---

## Pagination

All list endpoints support pagination:

**Query Parameters**:
- `limit` (integer): Number of results per page
- `offset` (integer): Number of results to skip

**Response Format**:
```json
{
  "data": [...],
  "total": 150,
  "limit": 50,
  "offset": 0,
  "has_more": true
}
```

---

## Filtering and Sorting

**Query Parameters**:
- `sort` (string): Field and direction (e.g., `created_at:desc`, `name:asc`)
- `filter[field]` (string): Filter by field value

**Examples**:
```
GET /sessions?sort=created_at:desc&filter[status]=completed
GET /questions?sort=use_count:desc&filter[category]=professional
```

---

## Webhooks (Enterprise)

Configure webhooks to receive real-time notifications.

**Events**:
- `session.completed`: Session finished
- `session.failed`: Session failed
- `intervention.required`: Human intervention needed
- `learning.new_pattern`: New pattern learned

**Webhook Payload Example**:
```json
{
  "event": "session.completed",
  "timestamp": "2024-01-20T10:30:45Z",
  "data": {
    "session_id": "uuid-session",
    "user_id": "uuid-user",
    "success": true,
    "duration_seconds": 45,
    "interventions_count": 2
  }
}
```

---

## API Versioning

**Current Version**: v1

**Version Header** (optional):
```
Accept-Version: v1
```

**Breaking Changes**: New major version (v2)
**Non-Breaking Changes**: Same version with backward compatibility

---

## OpenAPI Specification

Full OpenAPI 3.0 specification available at:
```
GET /api/v1/openapi.json
```

Interactive API documentation (Swagger UI):
```
https://api.yourdomain.com/docs
```

---

---

## Job Discovery & Application System (Epic 6)

### GET /job-search/dashboard

Get comprehensive job search overview with statistics and recent activity.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (200 OK):
```json
{
  "overview": {
    "jobs_discovered": 1247,
    "jobs_discovered_today": 127,
    "jobs_matched": 89,
    "match_rate_percentage": 7.1,
    "applications_sent": 23,
    "applications_today": 5,
    "response_rate_percentage": 21.7,
    "interviews_scheduled": 2
  },
  "recent_matches": [
    {
      "job_id": "uuid-job1",
      "title": "Senior ML Engineer",
      "company": "OpenAI",
      "location": "San Francisco, CA (Remote)",
      "salary_range": "$150K - $200K",
      "match_score": 92,
      "matched_skills": ["Python", "TensorFlow", "MLOps"],
      "missing_skills": ["Kubernetes"],
      "discovered_at": "2024-01-20T10:30:00Z",
      "application_status": null,
      "recruiter_email_found": true
    }
  ],
  "pending_applications": [
    {
      "application_id": "uuid-app1",
      "job_title": "AI Research Engineer",
      "company": "Anthropic",
      "status": "screening",
      "applied_at": "2024-01-18T10:30:00Z",
      "days_since_applied": 2,
      "last_activity": "Screening email sent",
      "next_followup_date": "2024-01-25T10:00:00Z"
    }
  ],
  "upcoming_interviews": [
    {
      "interview_id": "uuid-int1",
      "company": "Anthropic",
      "job_title": "AI Research Engineer",
      "interview_type": "technical",
      "scheduled_at": "2024-01-22T14:00:00Z",
      "duration_minutes": 60,
      "interviewer_name": "Jane Smith",
      "meeting_link": "https://zoom.us/j/123456789"
    }
  ],
  "campaign_status": {
    "campaign_id": "uuid-campaign",
    "status": "running",
    "schedule": "daily",
    "last_run": "2024-01-20T06:00:00Z",
    "next_run": "2024-01-21T06:00:00Z",
    "auto_apply_enabled": true,
    "auto_apply_threshold": 85
  }
}
```

---

### POST /job-search/start

Start automated job search campaign with criteria.

**Headers**:
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Request**:
```json
{
  "job_titles": ["Software Engineer", "ML Engineer", "AI Engineer"],
  "keywords": ["Python", "AI", "Machine Learning", "Remote"],
  "exclude_keywords": ["Manager", "Director", "On-site"],
  "locations": ["USA", "Remote", "San Francisco"],
  "salary_min": 100000,
  "experience_level": "senior",
  "auto_apply_enabled": true,
  "auto_apply_threshold": 85,
  "max_applications_per_day": 10,
  "schedule": "daily",
  "start_time": "06:00:00"
}
```

**Response** (201 Created):
```json
{
  "campaign_id": "uuid-campaign",
  "status": "created",
  "criteria_saved": true,
  "first_run_scheduled_at": "2024-01-21T06:00:00Z",
  "message": "Job search campaign started successfully"
}
```

**Errors**:
- 400: Invalid criteria (missing required fields)
- 409: Active campaign already exists (stop existing first)

---

### GET /job-search/matches

Get matched jobs sorted by score.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Query Parameters**:
- `min_score` (integer, default: 70): Minimum match score (0-100)
- `status` (string, default: "new"): Filter by status (new, saved, passed, applied)
- `limit` (integer, default: 20, max: 100): Number of results
- `offset` (integer, default: 0): Pagination offset
- `sort` (string, default: "score:desc"): Sort order

**Response** (200 OK):
```json
{
  "matches": [
    {
      "match_id": "uuid-match1",
      "job": {
        "job_id": "uuid-job1",
        "title": "Senior ML Engineer",
        "company": "OpenAI",
        "location": "San Francisco, CA",
        "remote": true,
        "salary_min": 150000,
        "salary_max": 200000,
        "url": "https://jobs.openai.com/...",
        "source": "linkedin",
        "discovered_at": "2024-01-20T10:30:00Z",
        "description_excerpt": "We're seeking an experienced ML engineer...",
        "easy_apply": true
      },
      "scores": {
        "overall": 92,
        "title_match": 95,
        "skills_match": 90,
        "location_match": 100,
        "experience_match": 85,
        "salary_match": 100
      },
      "matched_skills": ["Python", "TensorFlow", "PyTorch", "MLOps"],
      "missing_skills": ["Kubernetes", "Spark"],
      "recruiter": {
        "recruiter_id": "uuid-rec1",
        "name": "John Doe",
        "title": "Senior Technical Recruiter",
        "email": "john.doe@openai.com",
        "email_confidence": 85,
        "linkedin_url": "https://linkedin.com/in/johndoe"
      },
      "user_status": "new",
      "matched_at": "2024-01-20T10:35:00Z"
    }
  ],
  "total": 89,
  "limit": 20,
  "offset": 0,
  "has_more": true
}
```

---

### POST /applications/quick-apply/{job_id}

One-click apply to a job (automated form filling + outreach).

**Headers**:
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Path Parameters**:
- `job_id` (uuid): Job ID to apply to

**Request** (optional):
```json
{
  "profile_id": "uuid-profile",
  "resume_version": "tech_jobs",
  "cover_letter_template": "ml_engineer",
  "send_outreach_email": true,
  "preview_mode": false
}
```

**Response** (200 OK):
```json
{
  "application_id": "uuid-app1",
  "status": "applied",
  "job_title": "Senior ML Engineer",
  "company": "OpenAI",
  "actions_completed": {
    "form_filled": true,
    "application_submitted": true,
    "outreach_email_sent": true,
    "followup_scheduled": true
  },
  "outreach_email": {
    "email_id": "uuid-email1",
    "to": "john.doe@openai.com",
    "subject": "Excited about ML Engineering at OpenAI",
    "sent_at": "2024-01-20T10:40:00Z",
    "tracking_enabled": true
  },
  "followup_scheduled_at": "2024-01-27T10:00:00Z",
  "applied_at": "2024-01-20T10:40:00Z",
  "message": "Application submitted successfully"
}
```

**Errors**:
- 400: Invalid job_id or already applied
- 404: Job not found
- 409: Daily application limit reached
- 422: Required form fields missing from profile

---

### POST /outreach/send/{job_id}

Send personalized outreach email to recruiter (without applying).

**Headers**:
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Path Parameters**:
- `job_id` (uuid): Job ID for context

**Request** (optional):
```json
{
  "profile_id": "uuid-profile",
  "custom_message": "Additional message to include",
  "attach_resume": true,
  "attach_portfolio": false
}
```

**Response** (200 OK):
```json
{
  "email_id": "uuid-email1",
  "to": "john.doe@openai.com",
  "subject": "Excited about ML Engineering at OpenAI",
  "body": "Hi John,\n\nI came across...",
  "sent_at": "2024-01-20T10:40:00Z",
  "attachments": [
    {
      "filename": "John_Doe_Resume.pdf",
      "size_bytes": 125000
    }
  ],
  "tracking": {
    "tracking_enabled": true,
    "tracking_id": "sg_tracking_123"
  },
  "message": "Outreach email sent successfully"
}
```

**Errors**:
- 404: Job not found or no recruiter email available
- 429: Email sending rate limit exceeded

---

### PATCH /applications/{application_id}

Update application status or add notes.

**Headers**:
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**Path Parameters**:
- `application_id` (uuid): Application ID

**Request**:
```json
{
  "status": "interview",
  "interview_scheduled": true,
  "interview_date": "2024-01-25T14:00:00Z",
  "interview_type": "technical",
  "notes": "Reached out via email, got positive response"
}
```

**Response** (200 OK):
```json
{
  "application_id": "uuid-app1",
  "status": "interview",
  "updated_at": "2024-01-20T10:45:00Z",
  "message": "Application updated successfully"
}
```

---

### GET /applications/{application_id}

Get detailed application information.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (200 OK):
```json
{
  "application_id": "uuid-app1",
  "job": {
    "job_id": "uuid-job1",
    "title": "Senior ML Engineer",
    "company": "OpenAI",
    "location": "San Francisco, CA",
    "url": "https://jobs.openai.com/..."
  },
  "status": "interview",
  "status_history": [
    {
      "status": "applied",
      "timestamp": "2024-01-18T10:30:00Z"
    },
    {
      "status": "screening",
      "timestamp": "2024-01-19T14:20:00Z"
    },
    {
      "status": "interview",
      "timestamp": "2024-01-20T10:45:00Z"
    }
  ],
  "automated": true,
  "documents": {
    "resume": "John_Doe_Resume_Tech.pdf",
    "cover_letter": null,
    "portfolio_url": "https://github.com/johndoe"
  },
  "outreach_emails": [
    {
      "email_id": "uuid-email1",
      "sent_at": "2024-01-18T10:35:00Z",
      "subject": "Excited about ML Engineering at OpenAI",
      "opened": true,
      "opened_at": "2024-01-18T11:20:00Z",
      "clicked": true,
      "clicked_at": "2024-01-18T11:22:00Z",
      "replied": false
    },
    {
      "email_id": "uuid-email2",
      "sent_at": "2024-01-25T10:00:00Z",
      "subject": "Following up on ML Engineer application",
      "is_followup": true,
      "followup_number": 1,
      "opened": false
    }
  ],
  "interview": {
    "interview_scheduled": true,
    "interview_date": "2024-01-25T14:00:00Z",
    "interview_type": "technical",
    "duration_minutes": 60,
    "meeting_link": "https://zoom.us/j/123"
  },
  "applied_at": "2024-01-18T10:30:00Z",
  "last_updated_at": "2024-01-20T10:45:00Z",
  "notes": "Reached out via email, got positive response"
}
```

---

### GET /applications

List all applications with filters.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Query Parameters**:
- `status` (string): Filter by status
- `company` (string): Filter by company name
- `date_from` (date): Applied after this date
- `date_to` (date): Applied before this date
- `limit` (integer, default: 50): Number of results
- `offset` (integer, default: 0): Pagination offset

**Response** (200 OK):
```json
{
  "applications": [
    {
      "application_id": "uuid-app1",
      "job_title": "Senior ML Engineer",
      "company": "OpenAI",
      "status": "interview",
      "applied_at": "2024-01-18T10:30:00Z",
      "days_since_applied": 2,
      "outreach_sent": true,
      "company_responded": true
    }
  ],
  "total": 23,
  "limit": 50,
  "offset": 0
}
```

---

### POST /job-search/campaign/pause

Pause active job search campaign.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (200 OK):
```json
{
  "campaign_id": "uuid-campaign",
  "status": "paused",
  "paused_at": "2024-01-20T10:50:00Z",
  "message": "Campaign paused successfully"
}
```

---

### POST /job-search/campaign/resume

Resume paused campaign.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Response** (200 OK):
```json
{
  "campaign_id": "uuid-campaign",
  "status": "running",
  "resumed_at": "2024-01-20T10:55:00Z",
  "next_run": "2024-01-21T06:00:00Z",
  "message": "Campaign resumed successfully"
}
```

---

### GET /job-search/analytics

Get job search analytics and insights.

**Headers**:
```
Authorization: Bearer {access_token}
```

**Query Parameters**:
- `period` (string, default: "30d"): Time period (7d, 30d, 90d)

**Response** (200 OK):
```json
{
  "period": "30d",
  "overview": {
    "total_jobs_discovered": 3847,
    "total_jobs_matched": 287,
    "match_rate": 7.5,
    "total_applications": 52,
    "application_rate": 18.1,
    "total_responses": 12,
    "response_rate": 23.1,
    "total_interviews": 3,
    "interview_rate": 5.8
  },
  "trends": {
    "jobs_discovered_per_day": 128,
    "applications_per_day": 1.7,
    "response_rate_trend": "increasing"
  },
  "top_sources": [
    {
      "source": "linkedin",
      "jobs_discovered": 1543,
      "match_rate": 8.2,
      "applications": 23
    },
    {
      "source": "indeed",
      "jobs_discovered": 1102,
      "match_rate": 6.1,
      "applications": 15
    }
  ],
  "top_companies": [
    {
      "company": "OpenAI",
      "jobs_matched": 5,
      "applications": 2,
      "status": "interview"
    }
  ],
  "skill_demand": [
    {
      "skill": "Python",
      "jobs_requiring": 234,
      "percentage": 81.5
    },
    {
      "skill": "Machine Learning",
      "jobs_requiring": 198,
      "percentage": 69.0
    }
  ],
  "email_performance": {
    "emails_sent": 35,
    "open_rate": 31.4,
    "click_rate": 17.1,
    "reply_rate": 22.9,
    "avg_days_to_reply": 3.2
  }
}
```

---

## Document Version
- **Version**: 2.0 (Added Job Discovery System)
- **Last Updated**: 2024-01-20
- **Status**: Ready for Implementation
