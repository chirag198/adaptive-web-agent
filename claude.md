# Adaptive Web Automation Agent - Master Specification

## Project Overview

### Vision
Build an intelligent web automation agent that learns from user interactions to progressively reduce human intervention. The system addresses the critical problem of repetitive form-filling and web navigation by building a knowledge base of questions and optimal responses, while implementing aggressive token optimization strategies.

### Core Problem Statement
Current AI assistants (including Claude) are inefficient at web automation because:
1. They ask the same questions repeatedly (e.g., "How well do you know German?")
2. They require constant human intervention for routine decisions
3. They waste tokens by processing entire pages repeatedly
4. They don't learn from past interactions
5. They lack context-awareness for similar questions across different sites

### Solution
A self-learning automation agent with:
- Semantic question-answer database that learns from interactions
- Intelligent caching system to minimize token usage (target: 80-90% reduction)
- Pattern recognition for form structures
- Multi-profile support for different contexts
- Progressive autonomy that improves over time

---

## Success Metrics

### Primary KPIs
- **Autonomy Rate**: % of forms completed without human intervention
  - Week 1: 30% | Month 1: 60% | Month 3: 85%+
- **Token Efficiency**: Token usage per form completion
  - Baseline: 10,000 tokens | Target: 1,000-2,000 tokens
- **Human Intervention Frequency**: Questions per form
  - Baseline: 5-10 questions | Target: 0-2 questions
- **Success Rate**: Forms successfully completed
  - Target: 95%+ completion rate
- **Learning Speed**: Time to recognize new question patterns
  - Target: 3-5 encounters to learn new question type

### Secondary KPIs
- Response time per form field
- Cache hit rate (target: 70%+)
- Question database growth rate
- User satisfaction score
- Cost per form completion

---

## User Stories & Features

### Epic 1: Intelligent Question-Answer System

#### Story 1.1: Semantic Question Matching
**As a user**, I want the agent to recognize similar questions even when worded differently, so I don't have to answer the same question multiple times.

**Acceptance Criteria:**
- System recognizes question variations (e.g., "German skills?", "How well do you know German?", "German proficiency level?")
- Uses semantic embeddings for matching (cosine similarity > 0.85)
- Handles typos and grammatical variations
- Supports 10+ languages for question detection
- Response time < 100ms for question lookup

**Edge Cases:**
- Ambiguous questions that could mean different things
- Questions in different languages
- Mixed language questions (e.g., "Kennst du German?")
- Very short questions (1-2 words)
- Questions with context dependencies

**Technical Requirements:**
- Vector embeddings using Claude API or sentence-transformers
- PostgreSQL with pgvector extension for similarity search
- Minimum similarity threshold configurable (default: 0.85)
- Fallback to keyword matching if embedding fails

#### Story 1.2: Context-Aware Responses
**As a user**, I want different answers to the same question based on context (job application vs social profile), so responses are appropriate for each situation.

**Acceptance Criteria:**
- System detects domain/context (job, dating, social, ecommerce, government)
- Stores multiple answers per question with context tags
- Automatically suggests most appropriate answer based on URL/page content
- Allows user to override context detection
- Learns from corrections when wrong context is chosen

**Context Detection Rules:**
```
Job Sites: linkedin.com, indeed.com, glassdoor.com → Professional profile
Dating Sites: tinder.com, bumble.com, match.com → Casual profile
Government: *.gov → Formal profile
Ecommerce: amazon.com, ebay.com → Shopping profile
Default: → Neutral profile
```

**Edge Cases:**
- New domains not in database
- Multi-purpose sites (e.g., Facebook for jobs and social)
- Subdomains with different purposes
- Context changes mid-form

#### Story 1.3: Learning from Corrections
**As a user**, when I correct an answer, I want the system to remember and improve, so it doesn't make the same mistake again.

**Acceptance Criteria:**
- System detects when user modifies pre-filled answer
- Stores correction with original question and context
- Updates confidence score for answers
- Prompts user to confirm if correction should be saved
- Shows learning history in dashboard
- Allows user to review and edit learned answers

**Correction Tracking:**
```
Event: User changes "Fluent" to "Intermediate" for "German skills"
Action:
1. Log correction event
2. Decrease confidence for "Fluent" answer
3. Increase confidence for "Intermediate" answer
4. Ask: "Should I use 'Intermediate' for German skill questions in the future?"
5. Update database based on user confirmation
```

#### Story 1.4: Confidence Scoring
**As a system**, I want to assign confidence scores to answers, so I know when to ask for human verification.

**Acceptance Criteria:**
- Confidence score 0-100 for each answer
- Auto-fill when confidence > 80
- Ask for verification when confidence 50-80
- Always ask when confidence < 50
- Confidence increases with successful uses
- Confidence decreases with corrections

**Confidence Calculation:**
```python
confidence = (
    (successful_uses * 10) -
    (corrections * 20) -
    (time_decay_factor) +
    (context_match_bonus)
)
# Capped at 0-100
```

### Epic 2: Smart Caching System

#### Story 2.1: DOM Pattern Caching
**As a system**, I want to cache form structures by domain, so I don't re-analyze the same forms repeatedly.

**Acceptance Criteria:**
- Identify and store form patterns (field types, labels, validation rules)
- Cache expires after 30 days or when form structure changes
- Detect form structure changes (hash comparison)
- Support versioning of form patterns
- Store common validation patterns per domain

**Cache Structure:**
```json
{
  "domain": "linkedin.com",
  "form_pattern_id": "profile_edit_v3",
  "last_updated": "2024-01-15T10:30:00Z",
  "structure_hash": "a3f5d9...",
  "fields": [
    {
      "selector": "#firstName",
      "type": "text",
      "label": "First Name",
      "required": true,
      "max_length": 50,
      "validation": "^[A-Za-z]+$"
    }
  ],
  "submit_button": "#save-button",
  "success_indicators": [".success-message", "url_change:/profile/"]
}
```

**Token Savings**: ~5,000 tokens per form (no need to send full DOM)

#### Story 2.2: Incremental Page Updates
**As a system**, I want to cache page state and only process changes, so I minimize redundant data processing.

**Acceptance Criteria:**
- Store baseline page state (DOM snapshot)
- Compute diffs on page changes
- Send only changed elements to LLM
- Reconstruct full context when needed
- Handle dynamic content (AJAX/React updates)

**Implementation:**
- Use DOM diffing library (jsondiffpatch or similar)
- Store compressed DOM snapshots in Redis
- Track mutation observers for changes
- Send minimal context: "Field #email changed from '' to 'user@example.com'"

**Token Savings**: ~3,000-7,000 tokens per interaction

#### Story 2.3: Action Sequence Caching
**As a system**, I want to cache successful action sequences, so I can replay them without LLM inference.

**Acceptance Criteria:**
- Record complete action sequences for successful form completions
- Store with domain + form signature
- Replay cached sequences when form matches
- Validate success after replay
- Fall back to LLM if replay fails
- Support parameterized actions (e.g., {firstName} placeholder)

**Sequence Format:**
```json
{
  "sequence_id": "linkedin_profile_edit_20240115",
  "domain": "linkedin.com",
  "form_signature": "profile_edit_v3",
  "success_rate": 0.95,
  "usage_count": 47,
  "steps": [
    {"action": "click", "selector": "#edit-button", "wait": 500},
    {"action": "fill", "selector": "#firstName", "value": "{firstName}"},
    {"action": "fill", "selector": "#lastName", "value": "{lastName}"},
    {"action": "select", "selector": "#country", "value": "{country}"},
    {"action": "click", "selector": "#save-button"},
    {"action": "wait_for", "selector": ".success-message", "timeout": 5000}
  ],
  "rollback_steps": [
    {"action": "click", "selector": "#cancel-button"}
  ]
}
```

**Token Savings**: ~10,000 tokens per form (zero LLM calls on replay)

#### Story 2.4: Selective Vision Processing
**As a system**, I want to screenshot only relevant page areas, so I minimize image token usage.

**Acceptance Criteria:**
- Identify form boundaries automatically
- Crop screenshots to relevant regions
- Skip unchanged regions
- Use lower resolution for context areas
- Skip images/logos when not needed
- Only full-page screenshot on initial load or errors

**Vision Token Optimization:**
```
Full page screenshot: ~1,500 tokens
Form-only screenshot: ~300 tokens
Individual field screenshot: ~50 tokens
Text-only extraction (no screenshot): ~10 tokens

Strategy: Use text extraction by default, screenshot only when needed
```

#### Story 2.5: Response Caching
**As a system**, I want to cache LLM responses for identical queries, so I avoid redundant API calls.

**Acceptance Criteria:**
- Cache LLM responses with query hash as key
- TTL: 24 hours for form analysis, 7 days for question matching
- Invalidate on user feedback/corrections
- Support cache warming for common patterns
- Track cache hit rate

### Epic 3: Progressive Learning System

#### Story 3.1: Pattern Recognition
**As a system**, I want to identify patterns in questions and forms, so I can generalize learning across sites.

**Acceptance Criteria:**
- Detect common question patterns (personal info, skills, preferences)
- Group similar questions into categories
- Suggest answers based on category matching
- Track pattern accuracy
- Display pattern insights to user

**Question Categories:**
- Personal: name, email, phone, address, DOB, gender
- Professional: title, company, experience, education, skills
- Preferences: language, notifications, privacy settings
- Account: username, password, security questions
- Custom: user-defined categories

#### Story 3.2: Intervention Analytics
**As a user**, I want to see which questions trigger interventions most, so I can proactively add answers.

**Acceptance Criteria:**
- Dashboard showing top intervention triggers
- Frequency and success rate per question
- Suggestions for questions to pre-answer
- Trend analysis (improving or worsening)
- Export analytics data

**Dashboard Metrics:**
```
Top Intervention Triggers:
1. "Years of experience" - 23 interventions (32% of forms)
2. "Salary expectations" - 18 interventions (25% of forms)
3. "Availability date" - 12 interventions (17% of forms)

Suggestions:
→ Add default answer for "Years of experience"
→ Create profile for salary ranges by role
```

#### Story 3.3: Validation Rule Learning
**As a system**, I want to learn validation rules from form feedback, so I provide valid answers proactively.

**Acceptance Criteria:**
- Capture validation error messages
- Extract validation patterns (regex, length, format)
- Store validation rules per field type
- Validate answers before submission
- Warn user if answer likely to fail validation

**Example Learning:**
```
Site: linkedin.com
Field: Phone number
Validation Error: "Phone must be in format +1-XXX-XXX-XXXX"
Learned Pattern: ^\+1-\d{3}-\d{3}-\d{4}$
Application: Auto-format phone numbers for LinkedIn
```

#### Story 3.4: A/B Testing for Strategies
**As a system**, I want to test different form-filling strategies, so I optimize for success rate.

**Acceptance Criteria:**
- Test multiple approaches for same form
- Track success rate per strategy
- Automatically promote winning strategies
- Support manual strategy override
- Log strategy decisions for debugging

**Example Test:**
```
Strategy A: Fill all fields then submit
Strategy B: Fill and validate field-by-field
Strategy C: Use autofill API first, then manual fill

Results after 50 forms:
A: 85% success, 10s completion time
B: 92% success, 15s completion time ← Winner
C: 78% success, 8s completion time

Decision: Use Strategy B by default
```

### Epic 4: Multi-Profile System

#### Story 4.1: Profile Management
**As a user**, I want to manage multiple profiles (professional, casual, personal), so I can use appropriate information for different sites.

**Acceptance Criteria:**
- Create unlimited profiles with custom names
- Set default profile per domain
- Quick-switch between profiles
- Profile inheritance (e.g., casual extends personal)
- Export/import profiles
- Profile-specific question answers

**Profile Structure:**
```json
{
  "profile_id": "prof_12345",
  "name": "Professional",
  "is_default": false,
  "domains": ["linkedin.com", "indeed.com", "*.jobs"],
  "data": {
    "personal": {
      "first_name": "John",
      "last_name": "Doe",
      "email": "john.doe@professional.com",
      "phone": "+1-555-0123"
    },
    "professional": {
      "title": "Senior Software Engineer",
      "experience_years": 8,
      "skills": ["Python", "AI/ML", "Cloud Architecture"]
    },
    "preferences": {
      "formality": "high",
      "detail_level": "comprehensive"
    }
  },
  "extends": null
}
```

#### Story 4.2: Context-Based Profile Selection
**As a system**, I want to auto-select the appropriate profile based on website context, so users don't need to manually switch.

**Acceptance Criteria:**
- Analyze page content to determine context
- Suggest profile based on domain + content
- Allow user to confirm or override
- Learn from user profile selections
- Handle ambiguous contexts gracefully

**Selection Logic:**
```
1. Check domain-specific profile assignment
2. If no assignment, analyze page content
3. Keyword matching: "job", "career" → Professional
4. If unsure (confidence < 70%), ask user
5. Remember user's choice for this domain
```

### Epic 5: Advanced Features

#### Story 5.1: CAPTCHA Detection
**As a system**, I want to detect CAPTCHAs early, so I don't waste tokens on forms I can't complete.

**Acceptance Criteria:**
- Identify common CAPTCHA services (reCAPTCHA, hCaptcha, etc.)
- Alert user immediately when CAPTCHA detected
- Pause automation until human solves CAPTCHA
- Resume after CAPTCHA completion
- Track CAPTCHA frequency per domain

#### Story 5.2: Progress Checkpointing
**As a user**, I want to resume interrupted form sessions, so I don't lose progress on long forms.

**Acceptance Criteria:**
- Auto-save progress every 30 seconds
- Store partial form data securely
- Detect interrupted sessions on page reload
- Offer to resume or start fresh
- Clear checkpoints after successful submission
- Expire checkpoints after 24 hours

#### Story 5.3: Workflow Orchestration
**As a user**, I want to chain multiple form completions together, so I can automate complex multi-step processes.

**Acceptance Criteria:**
- Define workflows with multiple steps
- Support conditional logic (if/then/else)
- Handle navigation between pages
- Share data between workflow steps
- Pause workflow for human verification
- Resume workflow from any step
- Log complete workflow execution

**Workflow Example:**
```yaml
workflow: job_application
steps:
  - name: search_jobs
    action: navigate
    url: https://indeed.com
    extract: job_listings

  - name: filter_jobs
    action: filter
    criteria:
      - salary > 100000
      - remote == true
    output: filtered_jobs

  - name: apply_to_jobs
    action: loop
    items: filtered_jobs
    max: 10
    steps:
      - action: navigate
        url: {item.url}
      - action: fill_form
        form: application_form
        profile: professional
      - action: submit
      - action: wait_for
        selector: .confirmation
        timeout: 10000
```

#### Story 5.4: Analytics Dashboard
**As a user**, I want to see comprehensive analytics about automation performance, so I can understand and optimize the system.

**Acceptance Criteria:**
- Real-time dashboard with key metrics
- Historical trends (daily/weekly/monthly)
- Form-level and field-level analytics
- Token usage tracking with cost estimates
- Success rate by domain/form type
- Learning progress indicators
- Export data to CSV/JSON

**Dashboard Sections:**
1. Overview: Total forms, success rate, interventions, tokens saved
2. Learning: Questions learned, confidence trends, improvement rate
3. Performance: Response time, cache hit rate, token efficiency
4. Interventions: Top triggers, frequency trends, resolution time
5. Costs: Token usage, API costs, cost per form

#### Story 5.5: Error Recovery
**As a system**, I want to handle errors gracefully and retry intelligently, so I maximize success rate.

**Acceptance Criteria:**
- Detect common error types (validation, timeout, network)
- Implement exponential backoff for retries
- Max 3 retry attempts per action
- Save error context for debugging
- Alert user after max retries
- Suggest solutions based on error type

**Error Handling:**
```
Error Type: Validation Error
Response:
1. Parse error message
2. Identify problematic field
3. Check learned validation rules
4. Auto-correct if pattern known
5. If can't auto-correct, ask user
6. Learn from correction

Error Type: Timeout
Response:
1. Wait additional time (exponential backoff)
2. Check if page still loading
3. Retry action up to 3 times
4. If still failing, alert user

Error Type: Element Not Found
Response:
1. Wait for dynamic content (up to 10s)
2. Try alternative selectors
3. Check if form structure changed
4. If changed, invalidate cache
5. Re-analyze form structure
```

### Epic 6: Automated Job Discovery & Application System

#### Story 6.1: Multi-Source Job Crawling
**As a user**, I want the system to automatically search for relevant jobs across multiple job boards, so I don't have to manually check each site.

**Acceptance Criteria:**
- Supports 10+ job boards (LinkedIn, Indeed, Glassdoor, Monster, Dice, AngelList, WeWorkRemotely, Remote.co, etc.)
- Crawls based on user criteria (job title, keywords, location, salary, experience level)
- Respects rate limits (1 request per 2 seconds per source)
- Discovers 100+ jobs per day automatically
- Deduplicates across sources using URL and title+company matching
- Runs daily automatically via scheduled job
- Supports custom company career pages

**Job Sources:**
```
Tier 1 (High Priority):
- LinkedIn Jobs
- Indeed
- Glassdoor

Tier 2 (Medium Priority):
- Monster
- Dice (Tech focus)
- AngelList/Wellfound (Startups)

Tier 3 (Niche):
- WeWorkRemotely (Remote jobs)
- Remote.co (Remote jobs)
- Stack Overflow Jobs
- Company career pages (user-configured)
```

**Technical Implementation:**
- Use Playwright for dynamic content rendering
- Store raw HTML for later re-parsing if needed
- Extract structured data (title, company, location, salary, description)
- Generate unique job fingerprint (URL + title + company hash)
- Store in `jobs` table with source, discovery timestamp, status

**Edge Cases:**
- Handle JavaScript-heavy sites (wait for content)
- Deal with bot detection (rotate user agents, add delays)
- Parse salary ranges in different formats ($100K-120K, €50.000, etc.)
- Handle "Remote" vs specific locations
- Detect duplicate postings across sites

#### Story 6.2: Intelligent Job Matching & Scoring
**As a user**, I want jobs scored and ranked by relevance to my profile, so I only see opportunities that truly match my goals.

**Acceptance Criteria:**
- Scores every job 0-100 based on multiple factors
- Weighted scoring: Title match (30%), Skills (40%), Location (10%), Experience (10%), Salary (10%)
- Uses semantic matching via vector embeddings for skills and title
- Shows detailed match breakdown for each job
- Filters jobs below configurable threshold (default: 70%)
- Re-scores when user profile changes
- Identifies deal-breakers (e.g., on-site when user wants remote)

**Match Quality Tiers:**
```
Perfect Match (90-100):
- Auto-apply if user enabled (threshold: 95%)
- Send immediate notification
- Priority in dashboard

Great Match (80-89):
- Email recruiter directly
- Show at top of matches
- User review recommended

Good Match (70-79):
- Save for user review
- Include in weekly digest
- Lower priority

Low Match (<70):
- Store but don't show
- Use for analytics only
```

**Scoring Algorithm:**
```python
# Title Matching (30% weight)
title_score = semantic_similarity(job.title, user.desired_roles)
if any(keyword in job.title.lower() for keyword in user.exclude_keywords):
    title_score = 0  # Deal-breaker

# Skills Matching (40% weight)
required_skills = extract_skills_from_description(job.description)
user_skills_matched = count_matching_skills(required_skills, user.skills)
skills_score = (user_skills_matched / len(required_skills)) * 100

# Location Matching (10% weight)
location_score = 100 if matches_location(job.location, user.preferred_locations) else 0
if "remote" in job.location.lower() and "remote" in user.preferred_locations:
    location_score = 100

# Experience Matching (10% weight)
exp_diff = abs(job.required_experience_years - user.experience_years)
experience_score = max(0, 100 - (exp_diff * 10))

# Salary Matching (10% weight)
if job.salary_min >= user.salary_expectation:
    salary_score = 100
else:
    salary_score = (job.salary_min / user.salary_expectation) * 100

# Weighted final score
final_score = (
    title_score * 0.30 +
    skills_score * 0.40 +
    location_score * 0.10 +
    experience_score * 0.10 +
    salary_score * 0.10
)
```

**Technical Requirements:**
- Use sentence-transformers for local semantic matching (zero tokens)
- Store match scores in `job_matches` table with user_id
- Cache embeddings for job titles and descriptions
- Re-compute scores when user updates profile

#### Story 6.3: Recruiter Discovery & Contact Extraction
**As a system**, I want to find recruiter/hiring manager contact information, so we can send direct outreach emails.

**Acceptance Criteria:**
- Successfully finds email in 60%+ of cases
- Uses multiple fallback strategies
- Verifies email validity before storing
- Assigns confidence score to found emails (0-100)
- Respects privacy and GDPR (no unauthorized scraping)
- Stores recruiter info for future reference
- Finds LinkedIn profiles when possible

**Email Finding Strategies (Priority Order):**
```
1. Extract from job posting (if present)
   - Look for "Apply to:" email
   - Parse contact sections
   - Check "mailto:" links

2. Search LinkedIn for recruiter
   - Query: "{company} recruiter {job_title}"
   - Extract name and title
   - Find email if public

3. Use Hunter.io API
   - Lookup by domain + name
   - Returns email + confidence score
   - Rate limit: 50 searches/month (free tier)

4. Use RocketReach API (alternative)
   - Similar to Hunter.io
   - Better for tech companies

5. Pattern-based guessing + SMTP verification
   - Common patterns: first.last@company.com
   - Verify using SMTP VRFY or email validation API
   - Test multiple patterns, return first valid
```

**Technical Implementation:**
```python
class RecruiterFinder:
    async def find_recruiter(self, job: Job) -> Recruiter:
        # Strategy 1: Job posting extraction
        if email := self.extract_from_posting(job.description):
            return Recruiter(email=email, confidence=95, source="posting")

        # Strategy 2: LinkedIn search
        recruiter = await self.search_linkedin(job.company, job.title)
        if recruiter and recruiter.email:
            return recruiter

        # Strategy 3: Hunter.io
        if recruiter:  # We have name from LinkedIn
            email = await self.hunter_io_lookup(
                domain=job.company_domain,
                first_name=recruiter.first_name,
                last_name=recruiter.last_name
            )
            if email:
                recruiter.email = email
                recruiter.confidence = 85
                return recruiter

        # Strategy 4: Pattern guessing
        if recruiter:
            email = await self.guess_and_verify_email(
                company_domain=job.company_domain,
                recruiter=recruiter
            )
            if email:
                recruiter.email = email
                recruiter.confidence = 70
                return recruiter

        return None  # No email found
```

**Privacy & Compliance:**
- Only use publicly available data or paid APIs
- Don't scrape personal data from LinkedIn without consent
- Provide opt-out mechanism in emails
- Follow CAN-SPAM Act requirements
- Store data securely with encryption

#### Story 6.4: Automated Personalized Outreach
**As a user**, I want personalized cold emails sent to recruiters automatically, so I maximize my response rate without manual work.

**Acceptance Criteria:**
- Generates unique, personalized emails using Claude (not templates)
- References specific job requirements and company details
- Highlights 2-3 most relevant achievements/skills
- Includes resume as PDF attachment
- Subject line optimized for open rates
- Sends max 10 emails per day (user configurable)
- Schedules follow-up emails automatically (7 days later)
- Tracks email opens/clicks if using SendGrid
- Respects user's sending schedule (business hours only)

**Email Generation Strategy:**
```python
async def generate_outreach_email(job: Job, user: Profile, recruiter: Recruiter):
    # Use Claude Sonnet for better creative writing
    prompt = f"""
    Generate a compelling, authentic cold email for a job application.

    CRITICAL: This must be personalized and genuine, not a generic template.

    Job Context:
    - Position: {job.title} at {job.company}
    - Industry: {job.industry}
    - Key Requirements: {', '.join(job.top_requirements[:5])}
    - Company Info: {job.company_description}

    Candidate Profile:
    - Name: {user.full_name}
    - Current Role: {user.current_title} at {user.current_company}
    - Experience: {user.experience_years} years
    - Top Skills: {', '.join(user.top_skills[:5])}
    - Notable Achievement: {user.top_achievement}
    - GitHub: {user.github_url} (if relevant)

    Recruiter:
    - Name: {recruiter.full_name}
    - Title: {recruiter.title}

    Guidelines:
    1. Subject line: Specific, intriguing, professional (< 50 chars)
    2. Opening: Personal connection or genuine interest
    3. Body: 2-3 specific achievements matching job requirements
    4. Show knowledge of company/product
    5. Call to action: Brief call this week?
    6. Tone: Professional but warm, confident not arrogant
    7. Length: 150-200 words (short!)
    8. No buzzwords or clichés

    Return JSON:
    {{
        "subject": "...",
        "body": "...",
        "confidence": 0-100
    }}
    """

    response = await claude_api.complete(
        model="claude-sonnet",
        prompt=prompt,
        max_tokens=600
    )

    return json.loads(response)
```

**Email Quality Checks:**
- Reject if too generic (similarity to template > 80%)
- Ensure it mentions specific job details
- Check for typos/grammar (LanguageTool API)
- Validate all links work
- Preview before sending (user setting)

**Sending Infrastructure:**
- Use SendGrid for delivery and tracking
- Authenticate with SPF/DKIM/DMARC
- Warm up sending domain (start with 5/day, increase gradually)
- Monitor bounce rate, keep < 5%
- Provide unsubscribe link (CAN-SPAM compliance)

#### Story 6.5: One-Click Job Application
**As a user**, I want to apply to high-match jobs with a single click, so I don't miss opportunities.

**Acceptance Criteria:**
- Auto-apply when match score > threshold (default: 85%, user configurable)
- Respects daily application limit (default: 10, max: 20)
- Uses existing form automation engine
- Detects and uses "Easy Apply" features (LinkedIn, Indeed)
- Falls back to full form for custom questions
- Requests human intervention for open-ended questions only
- Confirms successful submission
- Tracks application in database
- Attaches correct resume version (tailored if available)

**Auto-Apply Workflow:**
```
1. Job matches threshold (85%+)
2. Check daily limit not exceeded
3. Navigate to application URL
4. Detect application type:
   - Easy Apply (1-click) → Use it
   - Standard Form → Use cached pattern if available
   - Custom Questions → Flag for review
5. Fill form using profile data
6. Attach resume (use tailored version if exists)
7. Preview (if user setting enabled)
8. Submit
9. Verify success (check for confirmation message)
10. Store application record
11. Send notification to user
```

**Safety Features:**
- Preview mode: Show what will be submitted before applying
- Company blacklist: Never apply to certain companies
- Role blacklist: Exclude certain keywords ("manager", "director")
- Undo feature: Withdraw application if possible (first 24 hours)
- Duplicate detection: Don't apply to same company twice in 30 days
- Application log: Full audit trail of all applications

**Custom Question Handling:**
```
Question Types:
- Standard (name, email, etc.) → Auto-fill
- Multiple choice → Auto-select if confidence high
- Short text (< 500 chars) → Use Claude to generate
- Long text / Essay → Flag for human review
- File upload (cover letter) → Generate or use template
- Salary expectations → Use profile data + job salary
```

#### Story 6.6: Application Tracking Dashboard
**As a user**, I want a comprehensive dashboard showing my entire job search pipeline, so I can manage applications and follow up appropriately.

**Acceptance Criteria:**
- Real-time stats: jobs found, matched, applied, responses, interviews
- Kanban board: Applied → Screening → Interview → Offer → Accepted/Rejected
- Drag-and-drop to update status
- Calendar view for upcoming interviews
- Activity timeline with all actions
- Email thread integration (link to sent emails)
- Response rate analytics
- Company comparison view
- Automated follow-up reminders
- Export to CSV, Notion, Airtable

**Dashboard Sections:**

**1. Overview Stats (Top Cards)**
```
┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│ Jobs Found  │ │  Matched    │ │  Applied    │ │  Responses  │
│   1,247     │ │    89       │ │     23      │ │      5      │
│  ↑ +127     │ │   (7.1%)    │ │ Today: 5    │ │   (21.7%)   │
└─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘
```

**2. Application Pipeline (Kanban)**
```
┌──────────┬──────────┬──────────┬──────────┬──────────┐
│ Applied  │Screening │Interview │  Offer   │ Accepted │
│   (23)   │   (8)    │   (2)    │   (0)    │   (0)    │
├──────────┼──────────┼──────────┼──────────┼──────────┤
│ OpenAI   │  Meta    │Anthropic │          │          │
│ Google   │  Apple   │Microsoft │          │          │
│ Amazon   │ Netflix  │          │          │          │
│  ...     │   ...    │          │          │          │
└──────────┴──────────┴──────────┴──────────┴──────────┘
```

**3. Top Matches (Pending Action)**
- Show jobs with 80%+ match that haven't been applied to
- Sort by match score descending
- One-click apply button
- Email recruiter button
- Save for later / Pass buttons

**4. Interview Calendar**
- Upcoming interviews with date/time
- Company, role, interview type (phone, video, onsite)
- Preparation checklist
- Auto-populate from email invites if possible

**5. Analytics Graphs**
- Applications over time (line chart)
- Response rate by company/industry (bar chart)
- Match score distribution (histogram)
- Time to response (funnel)

**Technical Implementation:**
- WebSocket for real-time updates
- React + Recharts for visualizations
- Drag-and-drop using react-beautiful-dnd
- Calendar using FullCalendar or similar
- Export using Papa Parse (CSV) or custom JSON

#### Story 6.7: Smart Follow-up System
**As a system**, I want to automatically send follow-up emails at optimal times, so applications don't go cold.

**Acceptance Criteria:**
- First follow-up after 7 days (if no response)
- Second follow-up after 14 days total (if still no response)
- Stop after 2 follow-ups to avoid spam
- Different message templates for each follow-up
- Personalize based on original email
- Pause follow-ups if company responds
- Track which follow-ups get responses
- Optimize timing based on historical data

**Follow-up Timeline:**
```
Day 0:  Initial application + cold email sent
Day 3:  Check if email was opened (SendGrid tracking)
Day 7:  First follow-up (if no response)
        - Gentle reminder
        - Express continued interest
        - Add 1 new relevant detail
Day 14: Second follow-up (if no response)
        - Final check-in
        - Provide additional value
        - Alternative contact method (LinkedIn?)
Day 21: Mark as "no response", move on
        - Update status to "rejected"
        - Learn from lack of response
```

**Follow-up Message Strategy:**
```python
# First Follow-up (Day 7)
prompt = f"""
Generate a brief follow-up email (100 words max).

Context:
- Sent application 7 days ago
- No response yet
- Original email focused on: {original_focus}

Tone: Polite, brief, professional
Include:
- Quick reminder
- One new detail about why I'm great fit
- Gentle CTA

Avoid: Desperation, pressure, repeating original email
"""

# Second Follow-up (Day 14)
prompt = f"""
Generate final follow-up email (80 words max).

Context:
- 14 days since application
- This is last follow-up

Tone: Professional, graceful
Include:
- Express continued interest
- Provide additional value (article, project, etc.)
- Suggest alternative (LinkedIn connect, brief call)
- Leave door open

Avoid: Negativity, pressure, burning bridges
"""
```

**Smart Timing Optimization:**
- Track response times by industry/company size
- Learn optimal send times (e.g., Tuesday 10am gets best response)
- Avoid sending during holidays/weekends
- Adjust timing based on user's response patterns

---

## Technical Requirements

### Performance Requirements
- **Response Time**: < 2s for question lookup
- **Form Analysis**: < 10s for new form structure
- **Action Execution**: < 500ms per field
- **Cache Access**: < 50ms for cache hits
- **API Latency**: < 3s for Claude API calls
- **Concurrent Sessions**: Support 10+ simultaneous automations

### Scalability Requirements
- Support 10,000+ questions in database
- Handle 100,000+ cached form patterns
- Store 1M+ action sequences
- Process 1,000 forms/day per user
- Database query performance: < 100ms for 99th percentile

### Security Requirements
- Encrypt all stored credentials and sensitive data (AES-256)
- HTTPS only for all communications
- OAuth 2.0 for authentication
- Role-based access control (RBAC)
- Audit logging for all data access
- Secure credential storage (no plaintext passwords)
- Rate limiting on API endpoints
- Input validation and sanitization
- CSRF protection
- XSS prevention

### Reliability Requirements
- 99.5% uptime SLA
- Automated backups every 6 hours
- Point-in-time recovery (7 days)
- Graceful degradation on service failures
- Circuit breaker pattern for external APIs
- Health check endpoints
- Automated error alerting

### Browser Compatibility
- Chrome 90+ (primary)
- Firefox 88+ (secondary)
- Edge 90+ (secondary)
- Safari 14+ (limited support)

### API Rate Limits
- Claude API: Respect rate limits, implement backoff
- Database: Connection pooling (max 20 connections)
- Cache: No hard limits (Redis configured to 2GB)

---

## Data Models

### Question Entity
```json
{
  "question_id": "q_12345",
  "question_text": "How well do you know German?",
  "question_embedding": [0.123, 0.456, ...], // 1536-dim vector
  "category": "language_skills",
  "variations": [
    "German proficiency?",
    "German skill level?",
    "Rate your German skills"
  ],
  "contexts": ["job", "education", "social"],
  "created_at": "2024-01-15T10:30:00Z",
  "last_used": "2024-01-20T15:45:00Z",
  "use_count": 47
}
```

### Answer Entity
```json
{
  "answer_id": "a_67890",
  "question_id": "q_12345",
  "answer_text": "Intermediate (B1)",
  "profile_id": "prof_12345",
  "context": "job",
  "confidence_score": 85,
  "successful_uses": 15,
  "corrections": 2,
  "created_at": "2024-01-15T10:30:00Z",
  "last_updated": "2024-01-20T15:45:00Z",
  "validated": true
}
```

### Form Pattern Entity
```json
{
  "pattern_id": "fp_11111",
  "domain": "linkedin.com",
  "url_pattern": "/in/*/edit/profile",
  "form_signature": "sha256_hash",
  "structure": { /* DOM structure */ },
  "fields": [ /* field definitions */ ],
  "validation_rules": { /* rules per field */ },
  "success_rate": 0.95,
  "last_successful_use": "2024-01-20T15:45:00Z",
  "version": 3,
  "deprecated": false
}
```

### Action Sequence Entity
```json
{
  "sequence_id": "seq_22222",
  "pattern_id": "fp_11111",
  "steps": [ /* action steps */ ],
  "success_rate": 0.92,
  "average_duration": 12.5,
  "usage_count": 67,
  "last_used": "2024-01-20T15:45:00Z",
  "parameters": ["firstName", "lastName", "email"],
  "validated": true
}
```

### Profile Entity
```json
{
  "profile_id": "prof_12345",
  "user_id": "user_99999",
  "name": "Professional",
  "data": { /* profile data */ },
  "domains": ["linkedin.com", "indeed.com"],
  "is_default": false,
  "created_at": "2024-01-10T08:00:00Z",
  "last_updated": "2024-01-20T15:45:00Z"
}
```

### Intervention Log Entity
```json
{
  "log_id": "log_33333",
  "session_id": "session_44444",
  "question_id": "q_12345",
  "timestamp": "2024-01-20T15:45:23Z",
  "reason": "low_confidence",
  "user_response": "Intermediate (B1)",
  "resolution_time_seconds": 15,
  "was_learned": true
}
```

---

## Non-Functional Requirements

### Usability
- Onboarding: < 10 minutes to first successful automation
- Learning curve: Non-technical users can operate
- Error messages: Clear, actionable guidance
- Dashboard: Intuitive, no training required

### Maintainability
- Code coverage: > 80%
- Documentation: All APIs documented (OpenAPI spec)
- Logging: Structured logs with correlation IDs
- Monitoring: Prometheus metrics + Grafana dashboards

### Observability
- Request tracing (distributed tracing with Jaeger)
- Performance monitoring (APM)
- Error tracking (Sentry or similar)
- Audit logs for compliance

### Compliance
- GDPR compliant (data export, deletion)
- CCPA compliant (California privacy)
- SOC 2 Type II (if enterprise)
- Data residency options

---

## Edge Cases & Error Handling

### Question Matching Edge Cases
1. **No Match Found**: Confidence < 50 → Ask user
2. **Multiple Matches**: Confidence similar → Show options
3. **Ambiguous Context**: Can't determine → Ask user
4. **New Language**: Not in training data → Keyword fallback
5. **Malformed Question**: Can't parse → Treat as new question

### Form Automation Edge Cases
1. **Dynamic Forms**: Fields appear based on previous answers → Wait and watch for changes
2. **Multi-Page Forms**: Data across pages → Maintain session state
3. **Conditional Fields**: Optional fields based on logic → Detect and adapt
4. **Infinite Scrolling**: Lazy-loaded content → Scroll and wait pattern
5. **Shadow DOM**: Hidden from normal DOM access → Use specialized selectors
6. **iFrames**: Forms inside iframes → Switch context
7. **JavaScript Validation**: Client-side validation → Trigger events properly
8. **Rate Limiting**: Site blocks automation → Implement delays, backoff
9. **Session Timeout**: Long forms timeout → Keep-alive pings
10. **Browser Crashes**: Unexpected closure → Checkpoint recovery

### Cache Edge Cases
1. **Stale Cache**: Form changed but cache valid → Detect via hash comparison
2. **Cache Corruption**: Invalid data → Invalidate and rebuild
3. **Cache Miss**: No pattern → Fallback to full analysis
4. **Partial Cache**: Some data missing → Hybrid approach
5. **Cache Conflict**: Multiple versions → Use most recent

### Learning Edge Cases
1. **Conflicting Corrections**: User gives different answers → Track history, ask for clarification
2. **Context Confusion**: Same question, different contexts → Store per-context
3. **Overfitting**: Too specific learning → Generalization checks
4. **Negative Learning**: Learning wrong patterns → Confidence decay
5. **Cold Start**: New user, no data → Use defaults, learn quickly

---

## MVP Scope (v1.0)

### Must Have (MVP)
1. Basic question-answer database with exact match
2. Simple form filling with manual intervention
3. DOM caching for single domain
4. Single profile support
5. Basic analytics dashboard
6. Manual profile editing

### Should Have (v1.1)
1. Semantic question matching with embeddings
2. Context-aware responses
3. Learning from corrections
4. Multi-profile support
5. Action sequence caching
6. Intervention analytics

### Could Have (v1.2)
1. Advanced pattern recognition
2. A/B testing for strategies
3. Workflow orchestration
4. Validation rule learning
5. Predictive prefetch

### Won't Have (v1.0)
1. Multi-user collaboration
2. Mobile app
3. Browser extension (web app first)
4. OCR for image-based forms
5. Voice input

---

## Future Enhancements (v2.0+)

1. **Federated Learning**: Share anonymized patterns across users
2. **AI-Powered Form Discovery**: Automatically find forms to automate
3. **Smart Scheduling**: Optimal timing for form submissions
4. **Integration Marketplace**: Connect to CRMs, databases, etc.
5. **Natural Language Workflows**: Describe workflows in plain English
6. **Collaborative Profiles**: Teams share profiles and learnings
7. **Advanced Vision**: Understand complex layouts, tables, charts
8. **Mobile Support**: iOS/Android apps
9. **Browser Extension**: One-click automation
10. **Marketplace**: Community-contributed patterns and workflows

---

## Risks & Mitigations

### Technical Risks
| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| Claude API rate limits | High | Medium | Implement aggressive caching, local fallbacks |
| Form structure changes break cache | Medium | High | Version control, automatic invalidation |
| Semantic matching inaccurate | Medium | Medium | Hybrid approach: embeddings + keywords |
| Token costs exceed budget | High | Medium | Strict optimization, usage limits |
| Browser compatibility issues | Medium | Low | Focus on Chrome, test extensively |

### Business Risks
| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| Sites block automation (ToS) | High | High | Respect robots.txt, rate limiting, user consent |
| Security vulnerabilities | High | Medium | Security audits, penetration testing |
| Poor user adoption | Medium | Medium | Focus on UX, quick wins, onboarding |
| Competitor enters market | Medium | Medium | Speed to market, unique features |

### Operational Risks
| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| Data loss | High | Low | Regular backups, replication |
| Service outages | Medium | Medium | High availability architecture |
| Cost overruns | Medium | Medium | Budget monitoring, alerts |

---

## Success Criteria

### Technical Success
- ✅ 85%+ autonomy rate within 3 months
- ✅ 80%+ token reduction vs baseline
- ✅ 95%+ form completion success rate
- ✅ < 2s average response time
- ✅ 70%+ cache hit rate

### Business Success
- ✅ 100+ active users in first month
- ✅ 80%+ user satisfaction score
- ✅ 1,000+ forms automated in first month
- ✅ < $5 cost per form completion
- ✅ Positive ROI within 6 months

### User Success
- ✅ Users report 50%+ time saved on form filling
- ✅ 90%+ of users complete onboarding
- ✅ 60%+ weekly active user rate
- ✅ Net Promoter Score (NPS) > 40

---

## Glossary

- **Autonomy Rate**: Percentage of forms completed without human intervention
- **Token**: Unit of text processed by LLM (roughly 4 characters)
- **Confidence Score**: 0-100 score indicating certainty of answer
- **Intervention**: Request for human input during automation
- **Form Pattern**: Cached structure of a form for fast replay
- **Action Sequence**: Ordered list of automation steps
- **Context**: Domain-specific category (job, social, etc.)
- **Profile**: Collection of user data for a specific context
- **Semantic Matching**: Finding similar questions using meaning, not exact text
- **Cache Hit**: Successfully retrieving data from cache instead of recomputing

---

## Open Questions

1. Should we support multi-user/team features in MVP or defer to v2?
2. What's the maximum acceptable cost per form completion?
3. Should we use hosted Claude API or self-hosted model for embeddings?
4. Do we need real-time collaboration features?
5. Should profiles be exportable/shareable across users?
6. What's the priority: speed vs accuracy vs cost?
7. Should we build browser extension first or web app?
8. Do we need offline mode support?

---

## Approval Checklist

- [ ] Product requirements reviewed and approved
- [ ] Technical architecture feasible
- [ ] Security requirements adequate
- [ ] Compliance requirements addressed
- [ ] Budget and timeline realistic
- [ ] Success metrics defined and measurable
- [ ] Risks identified and mitigation plans in place
- [ ] Development team has clarity on requirements
- [ ] Stakeholders aligned on scope and priorities

---

**Document Version**: 1.0
**Last Updated**: 2024-01-20
**Author**: AI Specifications
**Status**: Ready for Development
