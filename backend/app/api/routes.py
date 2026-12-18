from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.agents.marketing_content import MarketingContentAgent, MarketingWorkflowError
from app.core.config import get_settings
from app.memory.errors import MemoryServiceError
from app.memory.hindsight import HindsightMemoryService

router = APIRouter()


@router.get("/health", tags=["health"])
def api_health() -> dict[str, str]:
    """Report process health without requiring a database connection."""
    return {"status": "ok", "service": "nexova-api"}


class BrandInput(BaseModel):
    brand_id: str = Field(min_length=1, max_length=100)
    brand_name: str = Field(min_length=1, max_length=200)
    audience: str = Field(min_length=1, max_length=2000)
    tone: str = Field(min_length=1, max_length=500)
    content_style: str = Field(min_length=1, max_length=1000)
    avoid: str = Field(min_length=1, max_length=1000)


class BriefInput(BaseModel):
    brand_id: str = Field(min_length=1, max_length=100)
    brief: str = Field(min_length=1, max_length=2000)


class FeedbackInput(BaseModel):
    brand_id: str = Field(min_length=1, max_length=100)
    draft: str = Field(min_length=1, max_length=5000)
    feedback: str = Field(default="", max_length=2000)
    approved: bool


def _agent() -> MarketingContentAgent:
    settings = get_settings()
    return MarketingContentAgent(HindsightMemoryService(settings), settings)


@router.get("/content-studio/status", tags=["content-studio"])
def content_studio_status() -> dict[str, bool]:
    """Expose configuration presence only; never return configuration values."""
    settings = get_settings()
    return {
        "hindsight_configured": bool(
            settings.hindsight_base_url and settings.hindsight_api_key and settings.hindsight_bank_id
        ),
        "groq_configured": bool(settings.groq_api_key and settings.groq_model),
    }


@router.post("/content-studio/brand", tags=["content-studio"])
async def save_brand(payload: BrandInput) -> dict[str, str | None]:
    try:
        operation_id = await _agent().save_brand(
            brand_id=payload.brand_id,
            brand=payload.model_dump(exclude={"brand_id"}),
        )
        return {"status": "retained", "operation_id": operation_id}
    except (MarketingWorkflowError, MemoryServiceError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from None


@router.post("/content-studio/generate", tags=["content-studio"])
async def generate_content(payload: BriefInput) -> dict[str, object]:
    try:
        return await _agent().generate(brand_id=payload.brand_id, brief=payload.brief)
    except (MarketingWorkflowError, MemoryServiceError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from None


@router.post("/content-studio/feedback", tags=["content-studio"])
async def save_feedback(payload: FeedbackInput) -> dict[str, str]:
    try:
        await _agent().retain_feedback(
            brand_id=payload.brand_id,
            draft=payload.draft,
            feedback=payload.feedback,
            approved=payload.approved,
        )
        return {"status": "retained"}
    except (MarketingWorkflowError, MemoryServiceError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from None
