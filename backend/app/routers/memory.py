from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.memory import Memory
from app.schemas.common import success
from app.schemas.memory import MemoryCreate, MemoryUpdate
from app.services.memory_service import (
    _delete_from_qdrant,
    _generate_embedding,
    get_memory,
    list_memories,
    serialize_memory,
)


router = APIRouter(prefix="/memory", tags=["memory"])


@router.get("")
def list_memory(
    user_id: int = Query(default=1),
    type: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    items = list_memories(db, user_id=user_id, memory_type=type, keyword=keyword)
    return success({"items": [serialize_memory(item) for item in items]})


@router.post("")
def create_memory(payload: MemoryCreate, db: Session = Depends(get_db)) -> dict[str, object]:
    memory = Memory(
        user_id=payload.user_id,
        type=payload.type,
        content=payload.content,
        note=payload.note,
        importance=payload.importance,
    )
    db.add(memory)
    db.commit()
    db.refresh(memory)
    _generate_embedding(memory, db)
    return success(serialize_memory(memory))


@router.put("/{memory_id}")
def update_memory(memory_id: int, payload: MemoryUpdate, db: Session = Depends(get_db)) -> dict[str, object]:
    memory = get_memory(db, memory_id=memory_id)
    if memory is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found")
    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(memory, key, value)
    db.commit()
    db.refresh(memory)
    return success(serialize_memory(memory))


@router.delete("/{memory_id}")
def delete_memory(memory_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    memory = get_memory(db, memory_id=memory_id)
    if memory is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found")
    memory.is_deleted = True
    db.commit()
    _delete_from_qdrant(memory_id)
    return success({"id": memory_id})
