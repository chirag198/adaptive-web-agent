# Test Specifications - Adaptive Web Automation Agent

## Testing Strategy Overview

**Goal**: Achieve 80%+ code coverage with comprehensive unit, integration, and end-to-end tests.

**Test Pyramid**:
```
         /\
        /  \      E2E Tests (10%)
       /____\     - Full user workflows
      /      \    - Real browser automation
     /________\
    /          \  Integration Tests (30%)
   /____________\ - API endpoints
  /              \- Service interactions
 /________________\
/                  \
 Unit Tests (60%)
 - Individual functions
 - Business logic
 - Edge cases
```

---

## Testing Tools & Frameworks

```yaml
Unit Testing:
  - pytest: Test framework
  - pytest-asyncio: Async test support
  - pytest-cov: Code coverage
  - pytest-mock: Mocking utilities

Integration Testing:
  - httpx: API client for testing
  - testcontainers: Docker containers for tests
  - FastAPI TestClient: API testing

E2E Testing:
  - Playwright: Browser automation
  - pytest-playwright: Playwright + pytest integration

Performance Testing:
  - Locust: Load testing
  - pytest-benchmark: Performance benchmarks

Code Quality:
  - black: Code formatting
  - ruff: Linting
  - mypy: Type checking
  - bandit: Security checks
```

---

## Unit Tests

### Intelligence Service Tests

**File**: `tests/unit/test_intelligence_service.py`

```python
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from src.services.intelligence import IntelligenceService

@pytest.fixture
async def intelligence_service():
    """Fixture for IntelligenceService with mocked dependencies"""
    mock_db = AsyncMock()
    mock_claude_client = AsyncMock()
    mock_vector_store = AsyncMock()

    service = IntelligenceService(
        db=mock_db,
        claude_client=mock_claude_client,
        vector_store=mock_vector_store
    )
    return service

class TestQuestionMatching:
    """Test question matching functionality"""

    @pytest.mark.asyncio
    async def test_find_answer_exact_match(self, intelligence_service):
        """Test finding answer with exact question match"""
        # Arrange
        question = "What is your email?"
        context = "job"
        profile_id = "prof-123"

        intelligence_service.db.fetch_one.return_value = {
            "question_id": "q-1",
            "answer_id": "a-1",
            "answer_text": "john@example.com",
            "confidence_score": 95
        }

        # Act
        result = await intelligence_service.find_answer(question, context, profile_id)

        # Assert
        assert result is not None
        assert result["answer_text"] == "john@example.com"
        assert result["confidence_score"] == 95
        intelligence_service.db.fetch_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_find_answer_semantic_match(self, intelligence_service):
        """Test semantic question matching with embeddings"""
        # Arrange
        question = "Email address?"
        embedding = [0.1, 0.2, 0.3] * 512  # Mock 1536-dim vector

        intelligence_service.generate_embedding = AsyncMock(return_value=embedding)
        intelligence_service.vector_store.similarity_search = AsyncMock(return_value=[
            {"question_id": "q-1", "similarity": 0.92, "answer_id": "a-1"}
        ])
        intelligence_service.db.fetch_one.return_value = {
            "answer_text": "john@example.com",
            "confidence_score": 85
        }

        # Act
        result = await intelligence_service.find_answer(question, "job", "prof-123")

        # Assert
        assert result is not None
        assert result["answer_text"] == "john@example.com"
        intelligence_service.generate_embedding.assert_called_once_with(question)
        intelligence_service.vector_store.similarity_search.assert_called_once()

    @pytest.mark.asyncio
    async def test_find_answer_no_match(self, intelligence_service):
        """Test behavior when no matching question found"""
        # Arrange
        intelligence_service.db.fetch_one.return_value = None
        intelligence_service.vector_store.similarity_search = AsyncMock(return_value=[])

        # Act
        result = await intelligence_service.find_answer("Unknown question", "job", "prof-123")

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_confidence_calculation(self, intelligence_service):
        """Test confidence score calculation"""
        # Arrange
        answer_data = {
            "successful_uses": 15,
            "corrections": 2,
            "last_used": "2024-01-20T10:30:00Z",
            "context": "job"
        }

        # Act
        confidence = await intelligence_service.calculate_confidence(
            answer_data, current_context="job"
        )

        # Assert
        assert 0 <= confidence <= 100
        # Base: 15 * 10 = 150 (capped at 80)
        # Penalty: 2 * 20 = 40
        # Context bonus: 10
        # Expected: 80 - 40 + 10 = 50 (approximately, with time decay)
        assert 40 <= confidence <= 60

class TestLearning:
    """Test learning and correction functionality"""

    @pytest.mark.asyncio
    async def test_learn_from_correction(self, intelligence_service):
        """Test learning from user correction"""
        # Arrange
        question_id = "q-1"
        old_answer_id = "a-1"
        new_answer_text = "Advanced"

        intelligence_service.db.execute = AsyncMock()
        intelligence_service.db.fetch_one = AsyncMock(return_value={
            "answer_id": "a-2"
        })

        # Act
        result = await intelligence_service.learn_from_correction(
            question_id=question_id,
            old_answer_id=old_answer_id,
            new_answer_text=new_answer_text,
            context="job",
            profile_id="prof-123"
        )

        # Assert
        assert result["new_answer_created"] == True
        assert result["new_answer_id"] == "a-2"
        # Verify old answer confidence decreased
        intelligence_service.db.execute.assert_called()

    @pytest.mark.asyncio
    async def test_pattern_recognition(self, intelligence_service):
        """Test pattern recognition across questions"""
        # Arrange
        questions = [
            {"question_id": "q-1", "question_text": "Python experience"},
            {"question_id": "q-2", "question_text": "Java proficiency"},
            {"question_id": "q-3", "question_text": "C++ skills"}
        ]

        # Act
        patterns = await intelligence_service.recognize_patterns(questions)

        # Assert
        assert len(patterns) > 0
        assert patterns[0]["pattern_type"] == "programming_skills"
        assert patterns[0]["frequency"] == 3
```

**Test Coverage Targets**:
- Question matching: 90%
- Confidence calculation: 95%
- Learning functionality: 85%
- Pattern recognition: 80%

---

### Cache Service Tests

**File**: `tests/unit/test_cache_service.py`

```python
import pytest
from unittest.mock import AsyncMock, patch
import json
from src.services.cache import CacheService

@pytest.fixture
async def cache_service():
    """Fixture for CacheService with mocked Redis"""
    mock_redis = AsyncMock()
    return CacheService(redis=mock_redis)

class TestFormPatternCaching:
    """Test form pattern caching"""

    @pytest.mark.asyncio
    async def test_cache_hit(self, cache_service):
        """Test successful cache hit for form pattern"""
        # Arrange
        domain = "example.com"
        url_pattern = "/form"
        cached_pattern = {"fields": [{"name": "email", "type": "email"}]}

        cache_service.redis.get = AsyncMock(
            return_value=json.dumps(cached_pattern)
        )

        # Act
        result = await cache_service.get_form_pattern(domain, url_pattern)

        # Assert
        assert result == cached_pattern
        cache_service.redis.get.assert_called_once()
        # Verify TTL was extended
        cache_service.redis.expire.assert_called_once()

    @pytest.mark.asyncio
    async def test_cache_miss(self, cache_service):
        """Test cache miss returns None"""
        # Arrange
        cache_service.redis.get = AsyncMock(return_value=None)

        # Act
        result = await cache_service.get_form_pattern("example.com", "/form")

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_set_form_pattern(self, cache_service):
        """Test caching form pattern"""
        # Arrange
        pattern = {"fields": [{"name": "email"}]}
        cache_service.redis.setex = AsyncMock()

        # Act
        await cache_service.set_form_pattern("example.com", "/form", pattern)

        # Assert
        cache_service.redis.setex.assert_called_once()
        args = cache_service.redis.setex.call_args[0]
        assert args[1] == 86400 * 30  # 30 days TTL
        assert json.loads(args[2]) == pattern

class TestCacheInvalidation:
    """Test cache invalidation logic"""

    @pytest.mark.asyncio
    async def test_invalidate_pattern(self, cache_service):
        """Test pattern invalidation"""
        # Arrange
        cache_service.redis.delete = AsyncMock()

        # Act
        await cache_service.invalidate_pattern("example.com", "/form")

        # Assert
        cache_service.redis.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_smart_invalidation_structure_change(self, cache_service):
        """Test invalidation on structure change"""
        # Arrange
        cached_item = {
            "structure_hash": "old_hash",
            "created_at": "2024-01-01T00:00:00Z"
        }
        current_hash = "new_hash"

        # Act
        should_invalidate, reason = await cache_service.should_invalidate(
            cached_item, current_hash
        )

        # Assert
        assert should_invalidate == True
        assert reason == "structure_changed"
```

**Test Coverage Targets**:
- Cache operations: 95%
- Invalidation logic: 90%
- Compression/decompression: 85%

---

### Automation Engine Tests

**File**: `tests/unit/test_automation_engine.py`

```python
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from src.services.automation import AutomationEngine

@pytest.fixture
async def automation_engine():
    """Fixture for AutomationEngine"""
    with patch('src.services.automation.async_playwright') as mock_playwright:
        mock_browser = AsyncMock()
        mock_playwright.return_value.start = AsyncMock()
        mock_playwright.return_value.chromium.launch = AsyncMock(return_value=mock_browser)

        engine = AutomationEngine(browser_type='chromium')
        await engine.initialize()
        return engine

class TestFormAnalysis:
    """Test form analysis functionality"""

    @pytest.mark.asyncio
    async def test_analyze_simple_form(self, automation_engine):
        """Test analysis of simple form"""
        # Arrange
        mock_page = AsyncMock()
        mock_page.query_selector_all = AsyncMock(return_value=[
            MagicMock(get_attribute=AsyncMock(side_effect=[
                "email", "email", "Email Address", "true"
            ])),
            MagicMock(get_attribute=AsyncMock(side_effect=[
                "name", "text", "First Name", "true"
            ]))
        ])

        # Act
        result = await automation_engine.analyze_form(mock_page, "https://example.com/form")

        # Assert
        assert len(result.fields) == 2
        assert result.fields[0]["name"] == "email"
        assert result.fields[0]["type"] == "email"
        assert result.fields[0]["required"] == True

    @pytest.mark.asyncio
    async def test_detect_captcha(self, automation_engine):
        """Test CAPTCHA detection"""
        # Arrange
        mock_page = AsyncMock()
        mock_page.locator = MagicMock(return_value=MagicMock(
            count=AsyncMock(return_value=1)
        ))

        # Act
        has_captcha = await automation_engine.detect_captcha(mock_page)

        # Assert
        assert has_captcha == True

class TestFieldInteraction:
    """Test field filling and interaction"""

    @pytest.mark.asyncio
    async def test_fill_text_field(self, automation_engine):
        """Test filling text field"""
        # Arrange
        mock_page = AsyncMock()
        mock_page.fill = AsyncMock()
        mock_page.wait_for_selector = AsyncMock()

        # Act
        await automation_engine.fill_field(
            mock_page, "#firstName", "John", "text"
        )

        # Assert
        mock_page.wait_for_selector.assert_called_once_with("#firstName")
        mock_page.fill.assert_called_once_with("#firstName", "John")

    @pytest.mark.asyncio
    async def test_fill_select_field(self, automation_engine):
        """Test filling select dropdown"""
        # Arrange
        mock_page = AsyncMock()
        mock_page.select_option = AsyncMock()

        # Act
        await automation_engine.fill_field(
            mock_page, "#country", "USA", "select"
        )

        # Assert
        mock_page.select_option.assert_called_once_with("#country", "USA")

    @pytest.mark.asyncio
    async def test_field_validation_error(self, automation_engine):
        """Test handling of validation errors"""
        # Arrange
        mock_page = AsyncMock()
        mock_page.fill = AsyncMock()
        mock_page.query_selector = AsyncMock(return_value=MagicMock(
            inner_text=AsyncMock(return_value="Invalid email format")
        ))

        # Act & Assert
        with pytest.raises(ValidationError) as exc_info:
            await automation_engine.fill_field(
                mock_page, "#email", "invalid-email", "email"
            )

        assert "Invalid email format" in str(exc_info.value)
```

**Test Coverage Targets**:
- Form analysis: 85%
- Field interaction: 90%
- Error handling: 85%
- Screenshot capture: 80%

---

## Integration Tests

### API Authentication Tests

**File**: `tests/integration/test_api_auth.py`

```python
import pytest
from fastapi.testclient import TestClient
from src.api.app import app

client = TestClient(app)

class TestAuthentication:
    """Test authentication endpoints"""

    def test_register_success(self):
        """Test successful user registration"""
        # Arrange
        user_data = {
            "email": "test@example.com",
            "username": "testuser",
            "password": "SecureP@ssw0rd",
            "full_name": "Test User"
        }

        # Act
        response = client.post("/api/v1/auth/register", json=user_data)

        # Assert
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "test@example.com"
        assert data["username"] == "testuser"
        assert "access_token" in data
        assert "refresh_token" in data

    def test_register_duplicate_email(self):
        """Test registration with duplicate email"""
        # Arrange
        user_data = {
            "email": "duplicate@example.com",
            "username": "user1",
            "password": "SecureP@ssw0rd"
        }
        client.post("/api/v1/auth/register", json=user_data)

        # Act - try to register with same email
        user_data["username"] = "user2"
        response = client.post("/api/v1/auth/register", json=user_data)

        # Assert
        assert response.status_code == 409
        assert "already exists" in response.json()["error"]["message"]

    def test_login_success(self):
        """Test successful login"""
        # Arrange - register user first
        client.post("/api/v1/auth/register", json={
            "email": "login@example.com",
            "username": "loginuser",
            "password": "SecureP@ssw0rd"
        })

        # Act
        response = client.post("/api/v1/auth/login", json={
            "email": "login@example.com",
            "password": "SecureP@ssw0rd"
        })

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "token_expires_at" in data

    def test_login_invalid_credentials(self):
        """Test login with invalid password"""
        # Act
        response = client.post("/api/v1/auth/login", json={
            "email": "login@example.com",
            "password": "WrongPassword"
        })

        # Assert
        assert response.status_code == 401
        assert "Invalid credentials" in response.json()["error"]["message"]

    def test_protected_endpoint_without_token(self):
        """Test accessing protected endpoint without auth token"""
        # Act
        response = client.get("/api/v1/profiles")

        # Assert
        assert response.status_code == 401

    def test_protected_endpoint_with_token(self):
        """Test accessing protected endpoint with valid token"""
        # Arrange - register and login
        register_response = client.post("/api/v1/auth/register", json={
            "email": "protected@example.com",
            "username": "protecteduser",
            "password": "SecureP@ssw0rd"
        })
        token = register_response.json()["access_token"]

        # Act
        response = client.get(
            "/api/v1/profiles",
            headers={"Authorization": f"Bearer {token}"}
        )

        # Assert
        assert response.status_code == 200
```

**Test Coverage Targets**:
- Authentication flows: 90%
- Authorization checks: 85%
- Token validation: 90%

---

### Profile API Tests

**File**: `tests/integration/test_api_profiles.py`

```python
import pytest
from fastapi.testclient import TestClient
from src.api.app import app

client = TestClient(app)

@pytest.fixture
def auth_token():
    """Fixture to get auth token"""
    response = client.post("/api/v1/auth/register", json={
        "email": f"test_{uuid.uuid4()}@example.com",
        "username": f"user_{uuid.uuid4()}",
        "password": "SecureP@ssw0rd"
    })
    return response.json()["access_token"]

@pytest.fixture
def auth_headers(auth_token):
    """Fixture to get authorization headers"""
    return {"Authorization": f"Bearer {auth_token}"}

class TestProfileCRUD:
    """Test profile CRUD operations"""

    def test_create_profile(self, auth_headers):
        """Test creating new profile"""
        # Arrange
        profile_data = {
            "name": "Professional",
            "description": "For job applications",
            "profile_type": "professional",
            "associated_domains": ["linkedin.com"],
            "profile_data": {
                "personal": {
                    "first_name": "John",
                    "last_name": "Doe"
                }
            }
        }

        # Act
        response = client.post(
            "/api/v1/profiles",
            json=profile_data,
            headers=auth_headers
        )

        # Assert
        assert response.status_code == 201
        data = response.json()
        assert "profile_id" in data
        assert data["name"] == "Professional"

    def test_list_profiles(self, auth_headers):
        """Test listing user profiles"""
        # Arrange - create some profiles
        for i in range(3):
            client.post(
                "/api/v1/profiles",
                json={"name": f"Profile {i}", "profile_data": {}},
                headers=auth_headers
            )

        # Act
        response = client.get("/api/v1/profiles", headers=auth_headers)

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 3
        assert len(data["profiles"]) >= 3

    def test_get_profile_detail(self, auth_headers):
        """Test getting profile details"""
        # Arrange - create profile
        create_response = client.post(
            "/api/v1/profiles",
            json={"name": "Test Profile", "profile_data": {"test": "data"}},
            headers=auth_headers
        )
        profile_id = create_response.json()["profile_id"]

        # Act
        response = client.get(
            f"/api/v1/profiles/{profile_id}",
            headers=auth_headers
        )

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["profile_id"] == profile_id
        assert data["name"] == "Test Profile"
        assert data["profile_data"]["test"] == "data"

    def test_update_profile(self, auth_headers):
        """Test updating profile"""
        # Arrange - create profile
        create_response = client.post(
            "/api/v1/profiles",
            json={"name": "Original Name", "profile_data": {}},
            headers=auth_headers
        )
        profile_id = create_response.json()["profile_id"]

        # Act
        response = client.put(
            f"/api/v1/profiles/{profile_id}",
            json={"name": "Updated Name"},
            headers=auth_headers
        )

        # Assert
        assert response.status_code == 200

        # Verify update
        get_response = client.get(
            f"/api/v1/profiles/{profile_id}",
            headers=auth_headers
        )
        assert get_response.json()["name"] == "Updated Name"

    def test_delete_profile(self, auth_headers):
        """Test deleting profile"""
        # Arrange - create profile
        create_response = client.post(
            "/api/v1/profiles",
            json={"name": "To Delete", "profile_data": {}},
            headers=auth_headers
        )
        profile_id = create_response.json()["profile_id"]

        # Act
        response = client.delete(
            f"/api/v1/profiles/{profile_id}",
            headers=auth_headers
        )

        # Assert
        assert response.status_code == 204

        # Verify deletion
        get_response = client.get(
            f"/api/v1/profiles/{profile_id}",
            headers=auth_headers
        )
        assert get_response.status_code == 404
```

---

## End-to-End Tests

### Complete Automation Workflow Test

**File**: `tests/e2e/test_full_automation_workflow.py`

```python
import pytest
from playwright.async_api import async_playwright
from src.api.app import app
from fastapi.testclient import TestClient

client = TestClient(app)

@pytest.mark.e2e
@pytest.mark.asyncio
async def test_full_form_automation_workflow():
    """Test complete workflow: register → create profile → automate form"""

    # Step 1: Register user
    register_response = client.post("/api/v1/auth/register", json={
        "email": "e2e@example.com",
        "username": "e2euser",
        "password": "SecureP@ssw0rd"
    })
    assert register_response.status_code == 201
    token = register_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Step 2: Create profile with form data
    profile_response = client.post(
        "/api/v1/profiles",
        json={
            "name": "E2E Test Profile",
            "profile_data": {
                "personal": {
                    "first_name": "John",
                    "last_name": "Doe",
                    "email": "john.doe@example.com"
                }
            }
        },
        headers=headers
    )
    assert profile_response.status_code == 201
    profile_id = profile_response.json()["profile_id"]

    # Step 3: Start automation session
    session_response = client.post(
        "/api/v1/sessions",
        json={
            "target_url": "https://example.com/test-form",
            "profile_id": profile_id,
            "session_type": "form_fill"
        },
        headers=headers
    )
    assert session_response.status_code == 201
    session_id = session_response.json()["session_id"]

    # Step 4: Monitor session progress (polling)
    import time
    max_attempts = 30
    for _ in range(max_attempts):
        status_response = client.get(
            f"/api/v1/sessions/{session_id}",
            headers=headers
        )
        status = status_response.json()["status"]

        if status in ["completed", "failed"]:
            break

        time.sleep(2)

    # Step 5: Verify completion
    assert status == "completed"
    final_status = client.get(
        f"/api/v1/sessions/{session_id}",
        headers=headers
    ).json()

    assert final_status["success"] == True
    assert final_status["fields_completed"] == final_status["fields_total"]
    assert final_status["intervention_count"] <= 2  # Allow up to 2 interventions
```

**Test Coverage Targets**:
- Complete workflows: 80%
- Error recovery: 75%
- Edge cases: 70%

---

## Performance Tests

### Load Testing with Locust

**File**: `tests/performance/locustfile.py`

```python
from locust import HttpUser, task, between
import random

class WebAutomationUser(HttpUser):
    wait_time = between(1, 3)
    token = None

    def on_start(self):
        """Login before starting tests"""
        response = self.client.post("/api/v1/auth/login", json={
            "email": "loadtest@example.com",
            "password": "TestPassword123"
        })
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}

    @task(3)
    def list_profiles(self):
        """List user profiles"""
        self.client.get("/api/v1/profiles", headers=self.headers)

    @task(2)
    def get_dashboard(self):
        """Get analytics dashboard"""
        self.client.get("/api/v1/analytics/dashboard", headers=self.headers)

    @task(1)
    def create_session(self):
        """Create automation session"""
        self.client.post(
            "/api/v1/sessions",
            json={
                "target_url": "https://example.com/form",
                "profile_id": "prof-123",
                "session_type": "form_fill"
            },
            headers=self.headers
        )

    @task(1)
    def search_questions(self):
        """Search questions"""
        query = random.choice(["email", "name", "phone", "experience"])
        self.client.get(
            f"/api/v1/questions?q={query}",
            headers=self.headers
        )
```

Run load tests:
```bash
# Test with 100 concurrent users
locust -f tests/performance/locustfile.py --users 100 --spawn-rate 10 --run-time 5m
```

**Performance Targets**:
- API response time (P95): < 500ms
- API response time (P99): < 1000ms
- Throughput: > 100 requests/second
- Error rate: < 1%

---

## Test Data Management

### Test Fixtures

**File**: `tests/fixtures/test_data.py`

```python
import pytest
from faker import Faker

fake = Faker()

@pytest.fixture
def sample_user():
    """Generate sample user data"""
    return {
        "email": fake.email(),
        "username": fake.user_name(),
        "password": "SecureP@ssw0rd",
        "full_name": fake.name()
    }

@pytest.fixture
def sample_profile():
    """Generate sample profile data"""
    return {
        "name": "Test Profile",
        "profile_data": {
            "personal": {
                "first_name": fake.first_name(),
                "last_name": fake.last_name(),
                "email": fake.email(),
                "phone": fake.phone_number()
            }
        }
    }

@pytest.fixture
def sample_form_pattern():
    """Generate sample form pattern"""
    return {
        "domain": "example.com",
        "url_pattern": "/form",
        "form_structure": {
            "fields": [
                {
                    "name": "firstName",
                    "selector": "#firstName",
                    "type": "text",
                    "required": True
                },
                {
                    "name": "email",
                    "selector": "#email",
                    "type": "email",
                    "required": True
                }
            ]
        }
    }
```

---

## Continuous Integration

### GitHub Actions Workflow

**File**: `.github/workflows/test.yml`

```yaml
name: Tests

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main, develop ]

jobs:
  test:
    runs-on: ubuntu-latest

    services:
      postgres:
        image: ankane/pgvector:latest
        env:
          POSTGRES_DB: test_db
          POSTGRES_USER: postgres
          POSTGRES_PASSWORD: password
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 5432:5432

      redis:
        image: redis:7.2-alpine
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 6379:6379

    steps:
    - uses: actions/checkout@v3

    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'

    - name: Cache dependencies
      uses: actions/cache@v3
      with:
        path: ~/.cache/pip
        key: ${{ runner.os }}-pip-${{ hashFiles('**/requirements.txt') }}

    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        playwright install chromium

    - name: Run linting
      run: |
        ruff check src/ tests/
        black --check src/ tests/
        mypy src/

    - name: Run unit tests
      env:
        DATABASE_URL: postgresql://postgres:password@localhost:5432/test_db
        REDIS_URL: redis://localhost:6379/0
      run: |
        pytest tests/unit/ -v --cov=src --cov-report=xml

    - name: Run integration tests
      env:
        DATABASE_URL: postgresql://postgres:password@localhost:5432/test_db
        REDIS_URL: redis://localhost:6379/0
      run: |
        pytest tests/integration/ -v

    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
        fail_ci_if_error: true
```

---

## Testing Checklist

### Pre-Commit Checklist
- [ ] All unit tests pass
- [ ] Code coverage > 80%
- [ ] Linting passes (ruff)
- [ ] Formatting correct (black)
- [ ] Type checking passes (mypy)
- [ ] No security issues (bandit)

### Pre-PR Checklist
- [ ] All tests pass (unit + integration)
- [ ] New features have tests
- [ ] Documentation updated
- [ ] No breaking changes (or documented)
- [ ] Performance benchmarks acceptable

### Pre-Release Checklist
- [ ] All tests pass (unit + integration + E2E)
- [ ] Load testing completed
- [ ] Security audit passed
- [ ] Database migrations tested
- [ ] Rollback plan documented

---

## Document Version
- **Version**: 1.0
- **Last Updated**: 2024-01-20
- **Status**: Ready for Implementation
