"""Intelligence: semantic Q&A matching, learning, confidence scoring."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.models import Answer, InterventionLog, LearningEvent, Question
from src.services.cache import CacheService
from src.services.local_inference import cosine_similarity, embed_text
from src.utils.helpers import normalize_text
from src.utils.logging import get_logger

logger = get_logger(__name__)


class IntelligenceService:
    def __init__(self, db: AsyncSession, cache: CacheService | None = None):
        self.db = db
        self.cache = cache or CacheService()

    # ---------- Question matching ----------

    async def find_or_create_question(
        self, question_text: str, context: str | None = None, user_id: uuid.UUID | None = None
    ) -> tuple[Question, float]:
        """Return (question, similarity). Creates a new question if no good match."""
        normalized = normalize_text(question_text)

        # 1) exact normalized text match — zero LLM call
        existing = await self.db.scalar(
            select(Question).where(Question.normalized_text == normalized).limit(1)
        )
        if existing:
            return existing, 1.0

        # 2) semantic match via local embeddings (zero LLM tokens)
        embedding = embed_text(question_text)
        match, similarity = await self._semantic_search(embedding)
        if match and similarity >= settings.similarity_threshold:
            # Track this variation
            variations = list(match.known_variations or [])
            if question_text not in variations:
                variations.append(question_text)
                match.known_variations = variations
                await self.db.flush()
            return match, similarity

        # 3) create new question
        new_q = Question(
            question_text=question_text,
            normalized_text=normalized,
            embedding=embedding,
            contexts=[context] if context else None,
            language="en",
            created_by=user_id,
        )
        self.db.add(new_q)
        await self.db.flush()
        return new_q, 0.0

    async def _semantic_search(
        self, embedding: list[float], limit: int = 5
    ) -> tuple[Question | None, float]:
        # pgvector cosine distance — index-accelerated
        try:
            stmt = (
                select(Question, Question.embedding.cosine_distance(embedding).label("dist"))
                .where(Question.embedding.isnot(None))
                .order_by("dist")
                .limit(limit)
            )
            rows = (await self.db.execute(stmt)).all()
        except Exception as e:
            logger.warning("pgvector_search_failed_falling_back", error=str(e))
            return None, 0.0
        if not rows:
            return None, 0.0
        top_q, dist = rows[0]
        similarity = 1.0 - float(dist or 0.0)
        return top_q, similarity

    # ---------- Answer selection ----------

    async def find_answer(
        self,
        question_text: str,
        profile_id: uuid.UUID,
        context: str | None = None,
        domain: str | None = None,
        user_id: uuid.UUID | None = None,
    ) -> dict:
        """Return matched question + recommended answer (or None)."""
        question, similarity = await self.find_or_create_question(question_text, context, user_id)

        stmt = select(Answer).where(
            Answer.question_id == question.question_id,
            Answer.profile_id == profile_id,
            Answer.deleted_at.is_(None),
        )
        candidates = list(await self.db.scalars(stmt))

        recommended: Answer | None = None
        alternatives: list[Answer] = []

        # Prefer domain_specific → context → general; tie-break by confidence
        def score(a: Answer) -> tuple[int, int]:
            domain_match = 2 if (domain and a.domain_specific == domain) else 0
            context_match = 1 if (context and a.context == context) else 0
            return (domain_match + context_match, a.confidence_score)

        candidates.sort(key=score, reverse=True)
        if candidates:
            recommended = candidates[0]
            alternatives = candidates[1:3]

        return {
            "question": question,
            "similarity": similarity,
            "recommended": recommended,
            "alternatives": alternatives,
        }

    # ---------- Learning ----------

    async def learn_correction(
        self,
        *,
        user_id: uuid.UUID,
        question_id: uuid.UUID,
        original_answer_id: uuid.UUID | None,
        corrected_answer_text: str,
        profile_id: uuid.UUID,
        context: str | None = None,
        session_id: uuid.UUID | None = None,
    ) -> dict:
        """Apply a user correction. Decreases old answer's confidence, creates/updates new."""
        old_confidence = 0
        old_answer = None
        if original_answer_id:
            old_answer = await self.db.get(Answer, original_answer_id)
            if old_answer:
                old_confidence = old_answer.confidence_score
                old_answer.confidence_score = max(0, old_answer.confidence_score - 20)
                old_answer.correction_count += 1
                old_answer.last_corrected_at = datetime.now(UTC)

        # Find or create the corrected answer for this question + profile + context
        stmt = select(Answer).where(
            Answer.question_id == question_id,
            Answer.profile_id == profile_id,
            Answer.answer_text == corrected_answer_text,
            Answer.context == context,
            Answer.deleted_at.is_(None),
        )
        existing = await self.db.scalar(stmt)
        created = False
        if existing:
            new_answer = existing
            new_answer.confidence_score = min(100, new_answer.confidence_score + 10)
            new_answer.successful_uses += 1
        else:
            new_answer = Answer(
                question_id=question_id,
                profile_id=profile_id,
                answer_text=corrected_answer_text,
                context=context,
                confidence_score=65,
            )
            self.db.add(new_answer)
            created = True
        await self.db.flush()

        self.db.add(
            LearningEvent(
                user_id=user_id,
                event_type="correction",
                session_id=session_id,
                question_id=question_id,
                answer_id=new_answer.answer_id,
                before_state={"answer_id": str(original_answer_id) if original_answer_id else None,
                              "confidence": old_confidence},
                after_state={"answer_id": str(new_answer.answer_id),
                             "confidence": new_answer.confidence_score},
                confidence_delta=new_answer.confidence_score - old_confidence,
            )
        )
        await self.db.flush()
        return {
            "old_confidence": old_confidence,
            "new_confidence": new_answer.confidence_score,
            "new_answer_id": new_answer.answer_id,
            "new_answer_created": created,
        }

    async def record_intervention(
        self,
        *,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
        question_id: uuid.UUID | None,
        question_text: str,
        reason: str,
        context: str | None = None,
        user_response: str | None = None,
        response_time_seconds: int | None = None,
        original_confidence: int | None = None,
    ) -> InterventionLog:
        log = InterventionLog(
            session_id=session_id,
            user_id=user_id,
            question_id=question_id,
            question_text=question_text,
            context=context,
            reason=reason,
            user_response=user_response,
            response_time_seconds=response_time_seconds,
            original_confidence=original_confidence,
        )
        self.db.add(log)
        await self.db.flush()
        return log

    # ---------- Confidence scoring (deterministic) ----------

    @staticmethod
    def calculate_confidence(
        *, successful_uses: int, corrections: int, days_since_last_use: int = 0, context_match: bool = False
    ) -> int:
        score = (successful_uses * 10) - (corrections * 20) - days_since_last_use
        if context_match:
            score += 15
        return max(0, min(100, score))
