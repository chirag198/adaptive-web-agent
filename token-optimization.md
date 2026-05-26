# Token Optimization Strategy - Adaptive Web Automation Agent

## Executive Summary

This document outlines comprehensive strategies to reduce Claude API token usage by **80-90%** compared to baseline automation approaches. The goal is to decrease per-form token usage from ~10,000 tokens to **1,000-2,000 tokens** through aggressive caching, intelligent fallbacks, and selective LLM usage.

**Target Metrics**:
- Baseline: 10,000 tokens per form completion
- Target: 1,000-2,000 tokens per form completion
- Token reduction: 80-90%
- Cost reduction: ~$0.25 → ~$0.025 per form (Claude Opus pricing)

---

## Token Cost Baseline

### Claude API Pricing (as of 2024)

```
Claude Opus (claude-3-opus-20240229):
- Input: $15 per million tokens ($0.015 per 1K tokens)
- Output: $75 per million tokens ($0.075 per 1K tokens)

Claude Sonnet (claude-3-sonnet-20240229):
- Input: $3 per million tokens ($0.003 per 1K tokens)
- Output: $15 per million tokens ($0.015 per 1K tokens)

Claude Haiku (claude-3-haiku-20240307):
- Input: $0.25 per million tokens ($0.00025 per 1K tokens)
- Output: $1.25 per million tokens ($0.00125 per 1K tokens)
```

### Token Usage Breakdown (Baseline)

```
Typical form completion without optimization:

1. Full page HTML parsing: 3,000 tokens
2. Form structure analysis: 2,000 tokens
3. Field-by-field decisions: 4,000 tokens (10 fields × 400 tokens)
4. Validation and retries: 1,000 tokens
-------------------------------------------
Total: ~10,000 tokens per form

Cost (Opus): $0.15 input + $0.10 output = $0.25 per form
Cost (Sonnet): $0.03 input + $0.02 output = $0.05 per form
```

---

## Optimization Strategy Overview

### Optimization Layers

```
┌─────────────────────────────────────────────────┐
│  Layer 1: Zero-Token Operations (Cache Replay)  │ ← 60% of forms
│  Token Usage: 0                                  │
└─────────────────────────────────────────────────┘
                    ↓ (cache miss)
┌─────────────────────────────────────────────────┐
│  Layer 2: Minimal-Token Operations              │ ← 25% of forms
│  (Partial cache + Local inference)               │
│  Token Usage: 200-500                            │
└─────────────────────────────────────────────────┘
                    ↓ (complex scenarios)
┌─────────────────────────────────────────────────┐
│  Layer 3: Optimized LLM Usage                   │ ← 15% of forms
│  (Selective vision, compressed context)          │
│  Token Usage: 1,000-2,000                        │
└─────────────────────────────────────────────────┘
                    ↓ (edge cases)
┌─────────────────────────────────────────────────┐
│  Layer 4: Full LLM Analysis (Fallback)          │ ← <5% of forms
│  Token Usage: 3,000-5,000                        │
└─────────────────────────────────────────────────┘

Weighted Average: ~1,200 tokens per form (88% reduction)
```

---

## Layer 1: Zero-Token Operations

### 1.1 Action Sequence Replay

**Concept**: Replay pre-recorded action sequences without any LLM calls.

**Implementation**:

```python
class ActionSequenceReplay:
    async def can_replay(self, form_signature: str) -> bool:
        """Check if form matches cached sequence"""
        cached_sequence = await self.cache.get_action_sequence(form_signature)
        if not cached_sequence:
            return False

        # Validate form structure hasn't changed
        current_signature = await self.compute_form_signature(page)
        return current_signature == form_signature

    async def replay_sequence(self, sequence: ActionSequence, profile_data: dict):
        """Execute cached sequence with parameter substitution"""
        for step in sequence.steps:
            if step.action == "fill":
                # Substitute parameters from profile
                value = self.substitute_parameter(step.value, profile_data)
                await page.fill(step.selector, value)

            elif step.action == "click":
                await page.click(step.selector)

            elif step.action == "select":
                value = self.substitute_parameter(step.value, profile_data)
                await page.select_option(step.selector, value)

            await page.wait_for_timeout(step.wait_ms)

        # Tokens used: 0
        # Cost: $0.00
```

**Token Savings**: 10,000 tokens → 0 tokens (100% reduction)

**Success Rate**: 85% for known forms with stable structure

**Requirements**:
- Form signature matching (DOM structure hash)
- Parameter extraction from profiles
- Validation after execution

---

### 1.2 DOM Pattern Matching

**Concept**: Match form fields using cached patterns without LLM analysis.

```python
class PatternMatcher:
    def __init__(self):
        # Pre-defined patterns for common field types
        self.patterns = {
            "email": {
                "selectors": ["input[type=email]", "input[name*=email]", "#email"],
                "labels": ["email", "e-mail", "email address"],
                "validation": r"^[^@]+@[^@]+\.[^@]+$"
            },
            "first_name": {
                "selectors": ["input[name*=firstName]", "#firstName", "#first-name"],
                "labels": ["first name", "given name", "name (first)"],
                "validation": r"^[A-Za-z]+$"
            },
            # ... more patterns
        }

    async def match_fields(self, page) -> List[FieldMatch]:
        """Match form fields using cached patterns"""
        fields = await page.query_selector_all("input, select, textarea")
        matches = []

        for field in fields:
            field_type = await self.detect_field_type(field)
            if pattern := self.patterns.get(field_type):
                matches.append(FieldMatch(
                    selector=field.selector,
                    field_type=field_type,
                    confidence=95,  # High confidence for pattern match
                    source="pattern_cache"
                ))

        # Tokens used: 0
        return matches
```

**Token Savings**: 2,000 tokens (form analysis) → 0 tokens

---

## Layer 2: Minimal-Token Operations

### 2.1 Local Embedding Generation

**Concept**: Use local sentence transformers for question matching instead of Claude API.

```python
from sentence_transformers import SentenceTransformer

class LocalEmbeddingService:
    def __init__(self):
        # Load lightweight model locally (~80MB)
        self.model = SentenceTransformer('all-MiniLM-L6-v2')

    def generate_embedding(self, text: str) -> np.ndarray:
        """Generate embedding locally (no tokens used)"""
        return self.model.encode(text, convert_to_numpy=True)

    async def find_similar_questions(self, query: str, threshold=0.85):
        """Search using local embeddings"""
        query_embedding = self.generate_embedding(query)

        # Search in database (pgvector)
        results = await self.db.fetch("""
            SELECT question_id, question_text,
                   1 - (embedding <=> $1) AS similarity
            FROM questions
            WHERE 1 - (embedding <=> $1) > $2
            ORDER BY similarity DESC
            LIMIT 5
        """, query_embedding.tolist(), threshold)

        # Tokens used: 0 (local computation)
        return results
```

**Token Savings**: 100 tokens per question × 10 fields = 1,000 tokens → 0 tokens

**Trade-off**:
- Local model accuracy: ~90% vs Claude's ~95%
- Acceptable for most cases, fallback to Claude for low confidence

---

### 2.2 Rule-Based Question Categorization

**Concept**: Use keyword matching and regex for simple categorization.

```python
class RuleBasedCategorizer:
    def __init__(self):
        self.rules = {
            "email": {
                "keywords": ["email", "e-mail", "electronic mail"],
                "field_types": ["email"],
                "validation": r"^[^@]+@[^@]+\.[^@]+$"
            },
            "phone": {
                "keywords": ["phone", "mobile", "telephone", "contact number"],
                "field_types": ["tel", "phone"],
                "validation": r"^\+?1?\d{9,15}$"
            },
            "name_first": {
                "keywords": ["first name", "given name", "forename"],
                "field_types": ["text"],
                "indicators": ["firstName", "first-name", "fname"]
            },
            # ... comprehensive rule set
        }

    def categorize_field(self, field_label: str, field_name: str,
                         field_type: str) -> Optional[str]:
        """Categorize field using rules (no LLM needed)"""
        field_text = f"{field_label} {field_name}".lower()

        for category, rule in self.rules.items():
            # Keyword matching
            if any(keyword in field_text for keyword in rule["keywords"]):
                confidence = 0.85 + (0.1 if field_type in rule.get("field_types", []) else 0)
                return category, confidence

        # Tokens used: 0
        return None, 0
```

**Token Savings**: 300 tokens per field × 10 fields = 3,000 tokens → 0 tokens

**Success Rate**: 75-80% for common fields

---

### 2.3 Compressed Context Windows

**Concept**: Send only essential context to LLM when needed.

**Before (10,000 tokens)**:
```python
# Send entire page HTML
prompt = f"""
Analyze this form and extract field information:

HTML:
{full_page_html}  # 8,000 tokens

Instructions:
{instructions}  # 2,000 tokens
"""
```

**After (500 tokens)**:
```python
# Extract only form-relevant HTML
form_html = await page.query_selector("form").inner_html()  # 500 tokens

# Use structured extraction
prompt = f"""
Extract fields from this form (respond in JSON):
{form_html}

Expected fields: email, name, phone
"""
```

**Token Savings**: 10,000 → 500 tokens (95% reduction)

---

## Layer 3: Optimized LLM Usage

### 3.1 Selective Vision Processing

**Concept**: Only use Claude's vision capabilities when absolutely necessary.

**Decision Tree**:
```python
class VisionOptimizer:
    async def should_use_vision(self, field) -> bool:
        """Decide if vision processing is needed"""

        # Use vision only for:
        # 1. CAPTCHA detection
        if await self.has_captcha(page):
            return True

        # 2. Complex layouts (tables, grids)
        if await self.is_complex_layout(field):
            return True

        # 3. Visual-only fields (color pickers, sliders)
        if field.type in ["color", "range"]:
            return True

        # 4. Ambiguous fields after text analysis failed
        if field.confidence < 0.5:
            return True

        # Otherwise, use text extraction only
        return False

    async def optimize_screenshot(self, element):
        """Minimize image token usage"""
        # Crop to element bounds only
        bbox = await element.bounding_box()

        # Reduce resolution (text is still readable at 50% size)
        screenshot = await page.screenshot(
            clip=bbox,
            scale="css"  # Use CSS pixels instead of device pixels
        )

        # Compress image
        compressed = await self.compress_image(screenshot, quality=70)

        # Tokens used: ~200-400 (vs 1,500 for full page)
        return compressed
```

**Token Savings**:
- Full page screenshot: 1,500 tokens
- Element screenshot: 200-400 tokens
- Text only: 50 tokens

**Strategy**: Use text extraction 90% of the time, vision for 10%

---

### 3.2 Batch Field Processing

**Concept**: Process multiple fields in single LLM call.

**Before (10 API calls)**:
```python
for field in fields:
    answer = await claude_api.get_answer(field.label)  # 100 tokens × 10 = 1,000 tokens
```

**After (1 API call)**:
```python
# Batch process all fields at once
batch_prompt = {
    "fields": [
        {"id": 1, "label": "First Name", "type": "text"},
        {"id": 2, "label": "Last Name", "type": "text"},
        {"id": 3, "label": "Email", "type": "email"},
        # ... all 10 fields
    ],
    "profile": profile_data,
    "context": "job application"
}

# Single API call
answers = await claude_api.batch_get_answers(batch_prompt)
# Tokens used: 400 (vs 1,000 for individual calls)
```

**Token Savings**: 1,000 → 400 tokens (60% reduction)

**Benefit**: Also reduces API latency (1 call vs 10 calls)

---

### 3.3 Incremental Context Updates

**Concept**: Send only changes, not full context each time.

```python
class IncrementalContext:
    def __init__(self):
        self.baseline_context = None
        self.context_hash = None

    async def get_diff(self, new_context):
        """Compute and send only diff"""
        if not self.baseline_context:
            # First call: send full context
            self.baseline_context = new_context
            self.context_hash = hash(json.dumps(new_context))
            return new_context, len(json.dumps(new_context))

        # Subsequent calls: compute diff
        diff = jsonpatch.make_patch(self.baseline_context, new_context)

        # If diff is smaller, send diff. Otherwise send full context
        diff_size = len(str(diff))
        full_size = len(json.dumps(new_context))

        if diff_size < full_size * 0.3:  # 30% threshold
            return {"type": "diff", "patch": diff}, diff_size
        else:
            # Large change, reset baseline
            self.baseline_context = new_context
            return new_context, full_size
```

**Example**:
```
Full context: 2,000 tokens
After field filled: {"field1": "updated"} = 50 tokens
Token savings: 1,950 tokens (97.5% reduction) for subsequent fields
```

---

### 3.4 Model Selection Strategy

**Concept**: Use cheaper models (Haiku/Sonnet) for simple tasks, Opus for complex ones.

```python
class ModelSelector:
    async def select_model(self, task_complexity: str) -> str:
        """Choose appropriate model based on task"""

        complexity_matrix = {
            # Simple tasks → Haiku ($0.00025/1K in)
            "field_extraction": "claude-3-haiku-20240307",
            "simple_categorization": "claude-3-haiku-20240307",
            "validation": "claude-3-haiku-20240307",

            # Medium tasks → Sonnet ($0.003/1K in)
            "question_matching": "claude-3-sonnet-20240229",
            "form_analysis": "claude-3-sonnet-20240229",
            "context_detection": "claude-3-sonnet-20240229",

            # Complex tasks → Opus ($0.015/1K in)
            "ambiguous_fields": "claude-3-opus-20240229",
            "error_recovery": "claude-3-opus-20240229",
            "complex_reasoning": "claude-3-opus-20240229"
        }

        return complexity_matrix.get(task_complexity, "claude-3-sonnet-20240229")

# Cost comparison for 1,000 tokens:
# Haiku: $0.00025 (baseline: $1)
# Sonnet: $0.003 (12x cheaper than Opus)
# Opus: $0.015

# Using Haiku for 70% of tasks:
# Average cost: (0.7 × $0.00025) + (0.2 × $0.003) + (0.1 × $0.015)
# = $0.000175 + $0.0006 + $0.0015 = $0.002275 per 1K tokens
# vs $0.015 (Opus only) = 85% cost reduction
```

---

## Layer 4: Caching Strategies

### 4.1 Multi-Level Cache Hierarchy

```
┌─────────────────────────────────────┐
│  L1: In-Memory Cache (Redis)        │  ← Hit ratio: 60%, Latency: 1ms
│  - Action sequences                  │
│  - Form patterns                     │
│  - Recent Q&A pairs                  │
└─────────────────────────────────────┘
                ↓ miss
┌─────────────────────────────────────┐
│  L2: Database Cache (PostgreSQL)    │  ← Hit ratio: 25%, Latency: 10ms
│  - All questions/answers             │
│  - Historical patterns               │
│  - Validation rules                  │
└─────────────────────────────────────┘
                ↓ miss
┌─────────────────────────────────────┐
│  L3: Computed (with LLM)            │  ← Hit ratio: 15%, Latency: 2s
│  - New questions                     │
│  - Complex analysis                  │
└─────────────────────────────────────┘

Effective cache hit rate: 85%
Average token savings per cache hit: 10,000 tokens
```

### 4.2 Smart Cache Invalidation

```python
class SmartCacheInvalidation:
    async def should_invalidate(self, cached_item, current_context):
        """Intelligent cache invalidation logic"""

        # Time-based expiration
        age_days = (now() - cached_item.created_at).days
        if age_days > 30:
            return True, "expired"

        # Structure change detection
        if cached_item.type == "form_pattern":
            current_hash = await self.compute_structure_hash(page)
            if current_hash != cached_item.structure_hash:
                return True, "structure_changed"

        # Low success rate
        if cached_item.success_rate < 0.7:
            return True, "low_success_rate"

        # Version mismatch (site updates)
        if await self.detect_site_version_change(domain):
            return True, "site_updated"

        # Cache is still valid
        return False, None

# Prevent:
# - Using stale cache (wasted tokens on failures)
# - Over-invalidation (missing cache opportunities)
```

### 4.3 Predictive Cache Warming

```python
class PredictiveCaching:
    async def warm_cache(self, user_id: str):
        """Pre-load likely-needed cache entries"""

        # Analyze user patterns
        common_domains = await self.get_user_common_domains(user_id)

        # Pre-cache form patterns for common domains
        for domain in common_domains:
            patterns = await self.get_domain_patterns(domain)
            for pattern in patterns:
                await self.cache.set(f"pattern:{domain}", pattern, ttl=3600)

        # Pre-compute embeddings for likely questions
        upcoming_questions = await self.predict_questions(user_id)
        for question in upcoming_questions:
            if not await self.cache.exists(f"embedding:{question.id}"):
                embedding = await self.compute_embedding(question.text)
                await self.cache.set(f"embedding:{question.id}", embedding)

# Benefit: Eliminate first-time computation overhead
```

---

## Cost Projections

### Baseline Cost (No Optimization)

```
Assumptions:
- 1,000 forms/month per user
- 10,000 tokens per form
- 60% input, 40% output
- Using Claude Opus

Calculation:
Input: 1,000 × 10,000 × 0.6 = 6M tokens
Output: 1,000 × 10,000 × 0.4 = 4M tokens

Cost:
Input: 6M × $0.015 = $90
Output: 4M × $0.075 = $300
Total: $390/month per user
```

### Optimized Cost (With All Strategies)

```
Token usage breakdown:
- 60% forms: 0 tokens (cache replay)
- 25% forms: 400 tokens (minimal LLM)
- 15% forms: 1,500 tokens (optimized LLM)

Average tokens per form:
(0.6 × 0) + (0.25 × 400) + (0.15 × 1,500) = 325 tokens

Model selection:
- 70% tasks: Haiku ($0.00025/1K in, $0.00125/1K out)
- 20% tasks: Sonnet ($0.003/1K in, $0.015/1K out)
- 10% tasks: Opus ($0.015/1K in, $0.075/1K out)

Monthly cost:
1,000 forms × 325 tokens = 325K tokens

Haiku (70%): 227.5K tokens
  Input (60%): 136.5K × $0.00025 = $0.03
  Output (40%): 91K × $0.00125 = $0.11

Sonnet (20%): 65K tokens
  Input (60%): 39K × $0.003 = $0.12
  Output (40%): 26K × $0.015 = $0.39

Opus (10%): 32.5K tokens
  Input (60%): 19.5K × $0.015 = $0.29
  Output (40%): 13K × $0.075 = $0.98

Total: $0.03 + $0.11 + $0.12 + $0.39 + $0.29 + $0.98 = $1.92/month

Savings: $390 → $1.92 = 99.5% cost reduction
Per-form cost: $0.390 → $0.002 = 99.5% reduction
```

---

## Implementation Roadmap

### Phase 1: Basic Optimization (Weeks 1-2)
**Target**: 50% token reduction

- [ ] Implement action sequence caching
- [ ] Add DOM pattern matching
- [ ] Deploy compressed context windows
- [ ] Setup Redis cache

**Expected Result**: 10,000 → 5,000 tokens per form

---

### Phase 2: Intelligent Caching (Weeks 3-4)
**Target**: 70% token reduction

- [ ] Implement multi-level cache hierarchy
- [ ] Add smart cache invalidation
- [ ] Deploy local embedding generation
- [ ] Implement rule-based categorization

**Expected Result**: 10,000 → 3,000 tokens per form

---

### Phase 3: Advanced Optimization (Weeks 5-6)
**Target**: 85% token reduction

- [ ] Selective vision processing
- [ ] Batch field processing
- [ ] Incremental context updates
- [ ] Model selection strategy

**Expected Result**: 10,000 → 1,500 tokens per form

---

### Phase 4: Fine-Tuning (Weeks 7-8)
**Target**: 90% token reduction

- [ ] Predictive cache warming
- [ ] Advanced pattern recognition
- [ ] Zero-shot classification
- [ ] Comprehensive monitoring

**Expected Result**: 10,000 → 1,000 tokens per form

---

## Monitoring & Metrics

### Key Metrics to Track

```python
class TokenMetrics:
    def track(self):
        return {
            # Usage metrics
            "total_tokens_per_form": Gauge(),
            "tokens_by_operation": Histogram(buckets=["analysis", "matching", "vision"]),
            "cache_hit_rate": Gauge(),

            # Cost metrics
            "cost_per_form_usd": Gauge(),
            "monthly_token_budget_used": Gauge(),

            # Optimization effectiveness
            "zero_token_operations_percentage": Gauge(),
            "avg_tokens_saved_by_cache": Gauge(),
            "model_selection_distribution": Counter(labels=["haiku", "sonnet", "opus"]),

            # Quality metrics
            "success_rate_by_token_level": Histogram(),
            "confidence_score_correlation": Gauge()
        }
```

### Alerting Thresholds

```yaml
alerts:
  - name: High Token Usage
    condition: avg_tokens_per_form > 2000
    action: Investigate cache misses, check for new form patterns

  - name: Low Cache Hit Rate
    condition: cache_hit_rate < 0.65
    action: Review cache invalidation logic, warm cache

  - name: Budget Exceeded
    condition: monthly_tokens_used > monthly_token_limit * 0.9
    action: Throttle non-essential operations, notify user

  - name: Poor Optimization
    condition: tokens_saved_percentage < 0.75
    action: Review optimization strategies, check for regressions
```

---

## Best Practices

### 1. Cache First, Compute Second
```python
# GOOD: Try cache first
cached = await cache.get(key)
if cached:
    return cached

result = await expensive_llm_call()
await cache.set(key, result)
return result

# BAD: Compute first
result = await expensive_llm_call()
return result
```

### 2. Batch When Possible
```python
# GOOD: Batch processing
answers = await claude_api.batch_process(all_fields)

# BAD: Individual calls
for field in fields:
    answer = await claude_api.process(field)
```

### 3. Progressive Enhancement
```python
# Start with cheap methods, escalate only if needed
result = try_cache() or \
         try_pattern_match() or \
         try_local_model() or \
         try_haiku() or \
         try_sonnet() or \
         try_opus()
```

### 4. Monitor and Iterate
```python
# Log token usage for every operation
@track_tokens
async def process_field(field):
    # implementation
    pass

# Review logs monthly, identify optimization opportunities
```

---

## Edge Cases & Trade-offs

### When to NOT Optimize

1. **First-time users**: Invest tokens upfront to build good cache
2. **Complex forms**: Don't sacrifice accuracy for token savings
3. **High-stakes scenarios**: Use Opus for critical decisions
4. **Debugging**: Full context helpful for troubleshooting

### Trade-offs

| Strategy | Token Savings | Accuracy Impact | Latency Impact |
|----------|---------------|-----------------|----------------|
| Cache replay | 100% | None | -95% (faster) |
| Local embeddings | 90% | -5% | None |
| Compressed context | 80% | -2% | None |
| Batch processing | 60% | None | -50% (faster) |
| Haiku vs Opus | 98% cost | -10% | None |

---

## Conclusion

By implementing these optimization strategies in phases, we can achieve:

✅ **88% reduction in token usage** (10,000 → 1,200 tokens average)
✅ **99% reduction in cost** ($0.39 → $0.002 per form)
✅ **Maintained accuracy** (>95% success rate)
✅ **Improved latency** (cache hits are instant)
✅ **Scalable system** (handle 10x more users at same cost)

The key is aggressive caching combined with intelligent fallbacks and selective use of LLM capabilities only when truly necessary.

---

## Document Version
- **Version**: 1.0
- **Last Updated**: 2024-01-20
- **Status**: Ready for Implementation
