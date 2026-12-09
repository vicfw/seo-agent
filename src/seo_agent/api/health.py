from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health",summary="Check the health of the API")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}