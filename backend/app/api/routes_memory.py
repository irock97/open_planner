from fastapi import APIRouter

router = APIRouter(prefix="/api/memory", tags=["memory"])


@router.get("")
def list_memory() -> list[dict[str, str]]:
    return []
