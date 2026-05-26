from fastapi import APIRouter

router = APIRouter(prefix="/api/activity", tags=["activity"])


@router.get("")
def list_activity() -> list[dict[str, str]]:
    return []
