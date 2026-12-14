from fastapi import APIRouter
from app.config import settings

router = APIRouter(tags=["Health"])


@router.get("/health")
def health():
    return {
        "status": "ok",
        "azure_di": settings.azure_di_configured,
        "llm_configured": settings.llm_configured,
        "llm_provider": settings.llm_provider if settings.llm_configured else None,
        "llm_model": settings.llm_model if settings.llm_configured else None,
    }
