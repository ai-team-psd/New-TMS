from datetime import datetime
import uuid
from typing import Any

from app.crud import autogenerate_number_accident
from fastapi import APIRouter, HTTPException
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep
from app.models.models import (
    Accident,
    AccidentCreate,
    AccidentPublic,
    AccidentStatus,
    AccidentsPublic,
    AccidentUpdate,
    Message,
    UserRole,
)
router = APIRouter(prefix="/accidents", tags=["accidents"])


@router.get("/", response_model=AccidentsPublic)
def read_accidents(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> Any:
    """
    Retrieve accidents.
    """

    if not current_user.is_superuser and current_user.role != UserRole.accident:
        raise HTTPException(status_code=400, detail="Not enough permissions")
    
    count_statement = select(func.count()).select_from(Accident)
    count = session.exec(count_statement).one()
    statement = select(Accident).offset(skip).limit(limit)
    accidents = session.exec(statement).all()
    return AccidentsPublic(data=accidents, count=count)


@router.get("/{id}", response_model=AccidentPublic)
def read_accident(session: SessionDep, current_user: CurrentUser, id: uuid.UUID) -> Any:
    """
    Get accident by ID.
    """
    if not current_user.is_superuser and current_user.role != UserRole.accident:
        raise HTTPException(status_code=400, detail="Not enough permissions")
    
    accident = session.get(Accident, id)
    if not accident:
        raise HTTPException(status_code=404, detail="Accident not found")
    return accident


@router.post("/", response_model=AccidentPublic)
def create_accident(
    *, session: SessionDep, current_user: CurrentUser, accident_in: AccidentCreate
) -> Any:
    """
    Create new accident.
    """
    if not current_user.is_superuser and current_user.role != UserRole.accident:
        raise HTTPException(status_code=400, detail="Not enough permissions")
    
    accident = Accident.model_validate(accident_in)
    accident.number_accident = autogenerate_number_accident(session)
    accident.status = AccidentStatus.pending
    session.add(accident)
    session.commit()
    session.refresh(accident)
    return accident


@router.put("/{id}", response_model=AccidentPublic)
def update_accident(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    accident_in: AccidentUpdate,
) -> Any:
    """
    Update an accident.
    """
    if not current_user.is_superuser and current_user.role != UserRole.accident:
        raise HTTPException(status_code=400, detail="Not enough permissions")
    
    accident = session.get(Accident, id)
    if not accident:
        raise HTTPException(status_code=404, detail="Accident not found")
    update_dict = accident_in.model_dump(exclude_unset=True)
    accident.sqlmodel_update(update_dict)
    accident.updated_at = datetime.now()
    session.add(accident)
    session.commit()
    session.refresh(accident)
    return accident


@router.delete("/{id}")
def delete_accident(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Message:
    """
    Delete an accident.
    """
    if not current_user.is_superuser and current_user.role != UserRole.accident:
        raise HTTPException(status_code=400, detail="Not enough permissions")
    
    accident = session.get(Accident, id)
    if not accident:
        raise HTTPException(status_code=404, detail="Accident not found")
    session.delete(accident)
    session.commit()
    return Message(message="Accident deleted successfully")
