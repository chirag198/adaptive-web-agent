"""Intelligence router: semantic Q&A matching + learning."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_current_user, get_db
from src.api.schemas import CorrectionRequest, FindAnswerRequest, FindAnswerResponse
from src.models import User
from src.services.intelligence import IntelligenceService

router = APIRouter(prefix="/intelligence", tags=["intelligence"])


@router.post("/find-answer", response_model=FindAnswerResponse)
async def find_answer(
    payload: FindAnswerRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    svc = IntelligenceService(db)
    result = await svc.find_answer(
        question_text=payload.question_text,
        profile_id=payload.profile_id,
        context=payload.context,
        domain=payload.domain,
        user_id=user.user_id,
    )

    def _ans(a):
        return {
            "answer_id": str(a.answer_id),
            "answer_text": a.answer_text,
            "confidence_score": a.confidence_score,
            "context": a.context,
        }

    return FindAnswerResponse(
        question_id=result["question"].question_id,
        similarity=result["similarity"],
        recommended=_ans(result["recommended"]) if result["recommended"] else None,
        alternatives=[_ans(a) for a in result["alternatives"]],
    )


@router.post("/correction")
async def apply_correction(
    payload: CorrectionRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    svc = IntelligenceService(db)
    res = await svc.learn_correction(
        user_id=user.user_id,
        question_id=payload.question_id,
        original_answer_id=payload.original_answer_id,
        corrected_answer_text=payload.corrected_answer_text,
        profile_id=payload.profile_id,
        context=payload.context,
        session_id=payload.session_id,
    )
    return {
        "old_confidence": res["old_confidence"],
        "new_confidence": res["new_confidence"],
        "new_answer_id": str(res["new_answer_id"]),
        "new_answer_created": res["new_answer_created"],
    }
