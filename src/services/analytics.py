"""Analytics service: dashboard metrics, trends, learning progress."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import (
    Answer,
    InterventionLog,
    Question,
    Session as SessionModel,
)


class AnalyticsService:
    def __init__(self, db: AsyncSession):
        self.db = db

    @staticmethod
    def _period_to_days(period: str) -> int:
        return {"7d": 7, "30d": 30, "90d": 90}.get(period, 30)

    async def dashboard(self, user_id: uuid.UUID, period: str = "30d") -> dict:
        days = self._period_to_days(period)
        since = datetime.now(UTC) - timedelta(days=days)
        prev_since = since - timedelta(days=days)

        async def _summary(start: datetime, end: datetime | None = None) -> dict:
            stmt = select(
                func.count(SessionModel.session_id).label("total"),
                func.sum(case((SessionModel.success.is_(True), 1), else_=0)).label("succ"),
                func.coalesce(func.sum(SessionModel.fields_total), 0).label("ftot"),
                func.coalesce(func.sum(SessionModel.fields_completed), 0).label("fcomp"),
                func.coalesce(func.sum(SessionModel.intervention_count), 0).label("iv"),
                func.coalesce(func.sum(SessionModel.tokens_used), 0).label("tok"),
                func.coalesce(func.sum(SessionModel.cache_hits), 0).label("hits"),
                func.coalesce(func.sum(SessionModel.api_calls_made), 0).label("apis"),
                func.coalesce(func.avg(SessionModel.duration_seconds), 0).label("dur"),
            ).where(SessionModel.user_id == user_id, SessionModel.created_at >= start)
            if end:
                stmt = stmt.where(SessionModel.created_at < end)
            row = (await self.db.execute(stmt)).one()
            total = row.total or 0
            succ = row.succ or 0
            ftot = row.ftot or 0
            iv = row.iv or 0
            hits = row.hits or 0
            apis = row.apis or 0
            autonomy = 1.0 - (iv / ftot) if ftot else 0.0
            cache_hit_rate = (hits / (hits + apis)) if (hits + apis) else 0.0
            return {
                "total_sessions": total,
                "successful_sessions": succ,
                "success_rate": round((succ / total) * 100, 2) if total else 0.0,
                "total_forms_completed": succ,
                "autonomy_rate": round(autonomy * 100, 2),
                "avg_interventions_per_form": round(iv / total, 2) if total else 0.0,
                "total_tokens_used": int(row.tok or 0),
                "cache_hit_rate": round(cache_hit_rate * 100, 2),
                "avg_session_duration_seconds": int(row.dur or 0),
            }

        current = await _summary(since)
        previous = await _summary(prev_since, since)
        # 88% optimization baseline assumption (token-optimization.md): ~10k per form pre-optimization
        baseline = max(current["total_forms_completed"], 1) * 10_000
        tokens_saved = max(0, baseline - current["total_tokens_used"])
        current["tokens_saved"] = tokens_saved
        current["token_savings_percentage"] = (
            round((tokens_saved / baseline) * 100, 2) if baseline else 0.0
        )

        # Top intervention triggers
        trig_rows = (await self.db.execute(
            select(
                InterventionLog.question_text,
                func.count().label("c"),
            )
            .where(InterventionLog.user_id == user_id, InterventionLog.timestamp >= since)
            .group_by(InterventionLog.question_text)
            .order_by(func.count().desc())
            .limit(5)
        )).all()
        total_iv = sum(r.c for r in trig_rows) or 1
        top_triggers = [
            {
                "question_text": r.question_text,
                "intervention_count": r.c,
                "percentage": round((r.c / total_iv) * 100, 2),
            }
            for r in trig_rows
        ]

        def _trend(curr: float, prev: float) -> dict:
            change = curr - prev
            pct = (change / prev * 100) if prev else 0.0
            return {
                "current": curr,
                "previous": prev,
                "change_percentage": round(pct, 2),
                "trend": "improving" if change >= 0 else "declining",
            }

        return {
            "period": period,
            "summary": current,
            "trends": {
                "autonomy_rate": _trend(current["autonomy_rate"], previous["autonomy_rate"]),
                "token_usage": _trend(current["total_tokens_used"], previous["total_tokens_used"]),
            },
            "top_intervention_triggers": top_triggers,
        }

    async def autonomy_trend(self, user_id: uuid.UUID, period: str = "30d") -> list[dict]:
        days = self._period_to_days(period)
        since = datetime.now(UTC) - timedelta(days=days)
        stmt = (
            select(
                func.date_trunc("day", SessionModel.created_at).label("date"),
                func.count().label("sessions"),
                func.coalesce(func.sum(SessionModel.intervention_count), 0).label("iv"),
                func.coalesce(func.sum(SessionModel.fields_total), 0).label("ftot"),
            )
            .where(SessionModel.user_id == user_id, SessionModel.created_at >= since)
            .group_by("date")
            .order_by("date")
        )
        rows = (await self.db.execute(stmt)).all()
        return [
            {
                "date": r.date.date().isoformat() if r.date else None,
                "autonomy_rate": round((1 - (r.iv / r.ftot)) * 100, 2) if r.ftot else 0.0,
                "sessions_count": r.sessions,
                "interventions_count": int(r.iv),
            }
            for r in rows
        ]

    async def token_usage(self, user_id: uuid.UUID, period: str = "30d") -> dict:
        d = await self.dashboard(user_id, period)
        used = d["summary"]["total_tokens_used"]
        baseline = max(d["summary"]["total_forms_completed"], 1) * 10_000
        saved = max(0, baseline - used)
        return {
            "period": period,
            "total_tokens_used": used,
            "baseline_tokens_without_optimization": baseline,
            "tokens_saved": saved,
            "savings_percentage": round((saved / baseline) * 100, 2) if baseline else 0.0,
            "cache_performance": {
                "cache_hit_rate": d["summary"]["cache_hit_rate"],
            },
        }

    async def learning_progress(self, user_id: uuid.UUID) -> dict:
        total_q = await self.db.scalar(select(func.count(Question.question_id))) or 0
        total_a = await self.db.scalar(select(func.count(Answer.answer_id))) or 0
        avg_conf = float(await self.db.scalar(select(func.coalesce(func.avg(Answer.confidence_score), 0))) or 0)
        high_conf = await self.db.scalar(
            select(func.count(Answer.answer_id)).where(Answer.confidence_score >= 80)
        ) or 0
        low_conf = await self.db.scalar(
            select(func.count(Answer.answer_id)).where(Answer.confidence_score < 50)
        ) or 0
        return {
            "total_questions_learned": int(total_q),
            "total_answers_in_kb": int(total_a),
            "avg_confidence_score": round(avg_conf, 2),
            "questions_with_high_confidence": int(high_conf),
            "questions_needing_attention": int(low_conf),
        }
