import uuid
from typing import Any
import io
import pandas as pd
from datetime import datetime

from fastapi import APIRouter, HTTPException, UploadFile, File, Response
from fastapi.responses import StreamingResponse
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


@router.get("/export/csv")
async def export_vehicles_csv(
    session: SessionDep, 
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 10000
) -> StreamingResponse:
    """
    Export vehicles data to CSV format.
    """
    try:
        # Get vehicles data
        statement = select(Vehicles).offset(skip).limit(limit)
        vehicles = session.exec(statement).all()
        
        if not vehicles:
            raise HTTPException(status_code=404, detail="No vehicles found to export")
        
        # Convert to DataFrame
        vehicles_data = []
        for vehicle in vehicles:
            vehicles_data.append({
                "id": str(vehicle.id),
                "plat_num_extid": vehicle.plat_num_extid,
                "plat_num": vehicle.plat_num,
                "veh_class": vehicle.veh_class,
                "eng_capcity": vehicle.eng_capcity,
                "fuel_type": vehicle.fuel_type,
                "veh_city": vehicle.veh_city,
                "created_at": vehicle.created_at.isoformat() if vehicle.created_at else None,
                "updated_at": vehicle.updated_at.isoformat() if vehicle.updated_at else None,
            })
        
        df = pd.DataFrame(vehicles_data)
        
        # Create CSV content
        csv_buffer = io.StringIO()
        df.to_csv(csv_buffer, index=False, encoding='utf-8')
        csv_content = csv_buffer.getvalue()
        csv_buffer.close()
        
        # Create response
        response = StreamingResponse(
            io.StringIO(csv_content),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=vehicles_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            }
        )
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error exporting vehicles: {str(e)}")


@router.post("/import/csv")
async def import_vehicles_csv(
    session: SessionDep,
    current_user: CurrentUser,
    file: UploadFile = File(...),
    update_existing: bool = False
) -> Message:
    """
    Import vehicles data from CSV file.
    
    Args:
        file: CSV file containing vehicles data
        update_existing: If True, update existing vehicles; if False, only create new ones
    """
    try:
        # Validate file type
        if not file.filename or not file.filename.endswith('.csv'):
            raise HTTPException(status_code=400, detail="File must be a CSV file")
        
        # Read CSV content
        content = await file.read()
        csv_content = content.decode('utf-8')
        
        # Parse CSV with pandas
        df = pd.read_csv(io.StringIO(csv_content))
        
        # Validate required columns
        required_columns = ['plat_num_extid', 'plat_num', 'veh_class', 'eng_capcity', 'fuel_type', 'veh_city']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            raise HTTPException(
                status_code=400, 
                detail=f"Missing required columns: {', '.join(missing_columns)}"
            )
        
        # Process each row
        created_count = 0
        updated_count = 0
        error_count = 0
        errors = []
        
        for index, row in df.iterrows():
            try:
                # Check if vehicle exists (by plat_num_extid)
                existing_vehicle = session.exec(
                    select(Vehicles).where(Vehicles.plat_num_extid == row['plat_num_extid'])
                ).first()
                
                if existing_vehicle and update_existing:
                    # Update existing vehicle
                    update_data = {
                        'plat_num': int(row['plat_num']) if pd.notna(row['plat_num']) else existing_vehicle.plat_num,
                        'veh_class': str(row['veh_class']) if pd.notna(row['veh_class']) else existing_vehicle.veh_class,
                        'eng_capcity': int(row['eng_capcity']) if pd.notna(row['eng_capcity']) else existing_vehicle.eng_capcity,
                        'fuel_type': str(row['fuel_type']) if pd.notna(row['fuel_type']) else existing_vehicle.fuel_type,
                        'veh_city': str(row['veh_city']) if pd.notna(row['veh_city']) else existing_vehicle.veh_city,
                        'updated_at': datetime.now()
                    }
                    
                    for key, value in update_data.items():
                        setattr(existing_vehicle, key, value)
                    
                    session.add(existing_vehicle)
                    updated_count += 1
                    
                elif not existing_vehicle:
                    # Create new vehicle
                    vehicle_data = VehiclesCreate(
                        plat_num_extid=int(row['plat_num_extid']),
                        plat_num=int(row['plat_num']),
                        veh_class=str(row['veh_class']),
                        eng_capcity=int(row['eng_capcity']),
                        fuel_type=str(row['fuel_type']),
                        veh_city=str(row['veh_city'])
                    )
                    
                    vehicle = Vehicles.model_validate(vehicle_data)
                    session.add(vehicle)
                    created_count += 1
                
            except Exception as row_error:
                error_count += 1
                errors.append(f"Row {index + 2}: {str(row_error)}")
                continue
        
        # Commit changes
        session.commit()
        
        # Prepare response message
        message_parts = []
        if created_count > 0:
            message_parts.append(f"Created {created_count} vehicles")
        if updated_count > 0:
            message_parts.append(f"Updated {updated_count} vehicles")
        if error_count > 0:
            message_parts.append(f"Failed to process {error_count} rows")
        
        message = "; ".join(message_parts)
        
        if errors:
            message += f". Errors: {'; '.join(errors[:5])}"  # Show first 5 errors
            if len(errors) > 5:
                message += f" and {len(errors) - 5} more errors"
        
        return Message(message=message)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error importing vehicles: {str(e)}")


@router.post("/update/csv")
async def update_vehicles_csv(
    session: SessionDep,
    current_user: CurrentUser,
    file: UploadFile = File(...)
) -> Message:
    """
    Update existing vehicles data from CSV file.
    This endpoint only updates existing vehicles and does not create new ones.
    """
    return await import_vehicles_csv(session, current_user, file, update_existing=True)
