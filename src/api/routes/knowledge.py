"""Questions & answers admin routes."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_current_user, get_db
from src.api.schemas import AnswerCreate, AnswerOut, QuestionOut
from src.models import Answer, Question, User

router = APIRouter(tags=["knowledge-base"])


@router.get("/questions", response_model=list[QuestionOut])
async def list_questions(
    limit: int = 50,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Question).order_by(Question.use_count.desc()).limit(limit)
    return list(await db.scalars(stmt))


@router.get("/questions/{question_id}", response_model=QuestionOut)
async def get_question(
    question_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    q = await db.get(Question, question_id)
    if not q:
        raise HTTPException(status_code=404, detail={"code": "RESOURCE_001", "message": "Not found"})
    return q


@router.post("/answers", response_model=AnswerOut, status_code=201)
async def create_answer(
    payload: AnswerCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    answer = Answer(**payload.model_dump())
    db.add(answer)
    await db.flush()
    return answer
