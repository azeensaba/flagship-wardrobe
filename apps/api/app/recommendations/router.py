from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import CurrentUser
from app.core.config import get_settings
from app.core.deps import get_db
from app.core.queue import queue
from app.media.models import MediaAsset
from app.wardrobe.models import ClothingItem
from app.wear_tracking.models import WearEvent

from .models import BackgroundJob, ItemPreference, Recommendation
from .rate_limit import enforce_ai_rate_limit
from .rules import evaluate_underuse


VisibleOutcome = Literal["kept", "donated", "remodeled"]


class RuleRecommendation(BaseModel):
    item_id: UUID
    name: str
    decision: Literal["keep", "donate", "reinvent"]
    reason: str
    days_since_worn: int | None
    excluded: bool
    user_outcome: VisibleOutcome | None = None


class OutcomeRequest(BaseModel):
    action: Literal["keep", "donate"]


class OutcomeResponse(BaseModel):
    recommendation_id: UUID
    item_id: UUID
    outcome: Literal["kept", "donated"]


class ReinventRequest(BaseModel):
    target_style: str = Field(
        pattern="^(minimalist|streetwear|feminine|modest|y2k)$"
    )


class ReinventQueued(BaseModel):
    job_id: UUID
    recommendation_id: UUID
    status: str = "queued"


router = APIRouter(prefix="/recommendations", tags=["recommendations"])


async def _owned_item(
    db: AsyncSession,
    user_id: UUID,
    item_id: UUID,
) -> ClothingItem:
    item = await db.scalar(
        select(ClothingItem).where(
            ClothingItem.id == item_id,
            ClothingItem.user_id == user_id,
            ClothingItem.is_archived.is_(False),
        )
    )
    if not item:
        raise HTTPException(404, "clothing item not found")
    return item


async def _rule_for_item(
    db: AsyncSession,
    user_id: UUID,
    item: ClothingItem,
):
    last_worn = await db.scalar(
        select(func.max(WearEvent.worn_at)).where(
            WearEvent.user_id == user_id,
            WearEvent.item_id == item.id,
        )
    )
    preference = await db.scalar(
        select(ItemPreference).where(
            ItemPreference.user_id == user_id,
            ItemPreference.item_id == item.id,
        )
    )
    return evaluate_underuse(
        last_worn,
        item.created_at,
        preference.sentimental if preference else False,
        preference.seasonal_exempt if preference else False,
    )


async def _latest_user_outcome(
    db: AsyncSession,
    user_id: UUID,
    item_id: UUID,
) -> VisibleOutcome | None:
    # "unmarked" is an internal audit state used when a user reverses a
    # donation decision. It intentionally renders as no current outcome.
    outcome = await db.scalar(
        select(Recommendation.user_outcome)
        .where(
            Recommendation.user_id == user_id,
            Recommendation.item_id == item_id,
            Recommendation.user_outcome.is_not(None),
        )
        .order_by(Recommendation.created_at.desc(), Recommendation.id.desc())
        .limit(1)
    )
    if outcome == "kept":
        return "kept"
    if outcome == "donated":
        return "donated"
    if outcome == "remodeled":
        return "remodeled"
    return None


@router.get("", response_model=list[RuleRecommendation])
async def recommendations(
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    items = list(
        (
            await db.scalars(
                select(ClothingItem).where(
                    ClothingItem.user_id == user.id,
                    ClothingItem.is_archived.is_(False),
                )
            )
        ).all()
    )

    output: list[RuleRecommendation] = []
    for item in items:
        result = await _rule_for_item(db, user.id, item)
        outcome = await _latest_user_outcome(db, user.id, item.id)
        output.append(
            RuleRecommendation(
                item_id=item.id,
                name=item.name,
                decision=result.decision,
                reason=result.reason,
                days_since_worn=result.days_since_worn,
                excluded=result.excluded,
                user_outcome=outcome,
            )
        )

    return sorted(
        output,
        key=lambda row: (
            row.excluded,
            row.decision == "keep",
            -(row.days_since_worn or -1),
        ),
    )


@router.post(
    "/{item_id}/outcome",
    response_model=OutcomeResponse,
    status_code=201,
)
async def record_outcome(
    item_id: UUID,
    data: OutcomeRequest,
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    item = await _owned_item(db, user.id, item_id)
    rule = await _rule_for_item(db, user.id, item)

    outcome: Literal["kept", "donated"] = (
        "donated" if data.action == "donate" else "kept"
    )

    latest = await db.scalar(
        select(Recommendation)
        .where(
            Recommendation.user_id == user.id,
            Recommendation.item_id == item.id,
            Recommendation.user_outcome.is_not(None),
        )
        .order_by(Recommendation.created_at.desc(), Recommendation.id.desc())
        .limit(1)
    )
    if latest and latest.user_outcome == outcome:
        return OutcomeResponse(
            recommendation_id=latest.id,
            item_id=item.id,
            outcome=outcome,
        )

    recommendation = Recommendation(
        user_id=user.id,
        item_id=item.id,
        decision=data.action,
        reason=rule.reason,
        status="completed",
        user_outcome=outcome,
        completed_at=datetime.now(UTC),
    )
    db.add(recommendation)
    await db.commit()
    await db.refresh(recommendation)

    return OutcomeResponse(
        recommendation_id=recommendation.id,
        item_id=item.id,
        outcome=outcome,
    )


@router.delete("/{item_id}/donation", status_code=204)
async def unmark_donation(
    item_id: UUID,
    user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> Response:
    item = await _owned_item(db, user.id, item_id)
    current = await _latest_user_outcome(db, user.id, item.id)

    if current == "donated":
        # Keep a small audit trail rather than mutating the old donation row.
        db.add(
            Recommendation(
                user_id=user.id,
                item_id=item.id,
                decision="keep",
                reason="User unmarked this item for donation.",
                status="completed",
                user_outcome="unmarked",
                completed_at=datetime.now(UTC),
            )
        )
        await db.commit()

    return Response(status_code=204)


@router.post(
    "/{item_id}/reinvent",
    response_model=ReinventQueued,
    status_code=202,
)
async def reinvent(
    item_id: UUID,
    data: ReinventRequest,
    user: CurrentUser,
    idempotency_key: str = Header(alias="Idempotency-Key"),
    db: AsyncSession = Depends(get_db),
):
    await enforce_ai_rate_limit(str(user.id))
    item = await _owned_item(db, user.id, item_id)

    existing = await db.scalar(
        select(BackgroundJob).where(
            BackgroundJob.user_id == user.id,
            BackgroundJob.idempotency_key == idempotency_key,
        )
    )
    if existing:
        return ReinventQueued(
            job_id=existing.id,
            recommendation_id=UUID(str(existing.payload["recommendation_id"])),
            status=existing.status,
        )

    media = await db.scalar(
        select(MediaAsset)
        .where(
            MediaAsset.item_id == item.id,
            MediaAsset.user_id == user.id,
            MediaAsset.status.in_(["uploaded", "ready"]),
        )
        .order_by(MediaAsset.created_at)
        .limit(1)
    )
    if not media:
        raise HTTPException(
            409,
            "upload a garment image before requesting reinvention",
        )

    settings = get_settings()
    recommendation = Recommendation(
        user_id=user.id,
        item_id=item.id,
        decision="reinvent",
        reason="User requested AI-assisted reinvention.",
        target_style=data.target_style,
        provider=("mock" if settings.ai_mode == "mock" else "openai-compatible"),
        model_id=settings.ai_model,
        prompt_version="reinvent-v1",
        status="queued",
    )
    db.add(recommendation)
    await db.flush()

    job = BackgroundJob(
        user_id=user.id,
        item_id=item.id,
        kind="ai_reinvention",
        status="queued",
        idempotency_key=idempotency_key,
        payload={
            "recommendation_id": str(recommendation.id),
            "object_key": media.object_key,
            "content_type": media.content_type,
            "target_style": data.target_style,
        },
    )
    db.add(job)
    await db.commit()

    try:
        queue.send_task(
            "wardrobe.recommend",
            args=[str(job.id)],
            task_id=str(job.id),
        )
    except Exception as exc:
        job.status = "failed"
        job.error = f"Could not enqueue reinvention job: {exc}"[:2000]
        recommendation.status = "failed"
        recommendation.failure_information = job.error
        await db.commit()
        raise HTTPException(503, "reinvention worker is unavailable") from exc

    return ReinventQueued(
        job_id=job.id,
        recommendation_id=recommendation.id,
        status=job.status,
    )
