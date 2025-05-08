import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep
from app.models.models import (
    Vehicles,
    VehiclesCreate,
    VehiclesPublic,
    VehiclesPublics,
    VehiclesUpdate,
    Message
)

router = APIRouter(prefix="/vehicles", tags=["vehicles"])


@router.get("/", response_model=VehiclesPublics)
def read_vehicles(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> Any:
    """
    Retrieve vehicles.
    """
    count_statement = select(func.count()).select_from(Vehicles)
    count = session.exec(count_statement).one()
    statement = select(Vehicles).offset(skip).limit(limit)
    vehicles = session.exec(statement).all()

    return VehiclesPublics(data=vehicles, count=count)


@router.get("/{id}", response_model=VehiclesPublic)
def read_vehicle(session: SessionDep, current_user: CurrentUser, id: uuid.UUID) -> Any:
    """
    Get vehicle by ID.
    """
    vehicle = session.get(Vehicles, id)
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    return vehicle


@router.post("/", response_model=VehiclesPublic)
def create_vehicle(
    *, session: SessionDep, current_user: CurrentUser, vehicle_in: VehiclesCreate
) -> Any:
    """
    Create new vehicle.
    """
    vehicle = Vehicles.model_validate(vehicle_in)
    session.add(vehicle)
    session.commit()
    session.refresh(vehicle)
    return vehicle


@router.put("/{id}", response_model=VehiclesPublic)
def update_vehicle(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    vehicle_in: VehiclesUpdate,
) -> Any:
    """
    Update a vehicle.
    """
    vehicle = session.get(Vehicles, id)
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    update_dict = vehicle_in.model_dump(exclude_unset=True)
    vehicle.sqlmodel_update(update_dict)
    session.add(vehicle)
    session.commit()
    session.refresh(vehicle)
    return vehicle


@router.delete("/{id}")
def delete_vehicle(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Message:
    """
    Delete a vehicle.
    """
    vehicle = session.get(Vehicles, id)
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    session.delete(vehicle)
    session.commit()
    return Message(message="Vehicle deleted successfully")
