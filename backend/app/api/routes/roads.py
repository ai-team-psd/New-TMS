import uuid
from typing import Any, Dict, List
from datetime import datetime, timedelta

from fastapi import APIRouter, HTTPException, Query
from sqlmodel import func, select, and_, or_
from pydantic import BaseModel

from app.api.deps import CurrentUser, SessionDep
from app.request_api import get_route_matrix_essentials, get_route_matrix_for_roads
from app.models.models import (
    Message,
    Roads,
    RoadsCreate,
    RoadsPublic,
    RoadsPublics,
    RoadsUpdate,
    # Road Maintenance Models
    RoadMaintenance,
    RoadMaintenanceCreate,
    RoadMaintenancePublic,
    RoadMaintenancePublics,
    RoadMaintenanceUpdate,
    MaintenanceUpdate,
    MaintenanceUpdateCreate,
    MaintenanceUpdatePublic,
    MaintenanceUpdatePublics,
    MaintenanceUpdateUpdate,
    MaintenanceDashboard,
    MaintenanceStatistics,
    # Enums
    MaintenanceStatus,
    MaintenancePriority,
    MaintenanceType,
    UserRole,
    HistoryRoads
)

router = APIRouter(prefix="/roads", tags=["roads"])


# ===========================
# REQUEST/RESPONSE MODELS 
# ===========================

class RouteMatrixRequest(BaseModel):
    """Request model for route matrix computation."""
    origins: List[str]
    destinations: List[str]
    travel_mode: str = "DRIVE"
    routing_preference: str = "TRAFFIC_AWARE_OPTIMAL"
    departure_time: str = "now"
    language_code: str = "ar"
    units: str = "METRIC"


class RouteMatrixResponse(BaseModel):
    """Response model for route matrix data."""
    matrix_results: List[Dict[str, Any]]
    request_info: Dict[str, Any]
    timestamp: str | None = None


class BulkRouteMatrixRequest(BaseModel):
    """Request model for bulk route matrix from existing roads."""
    road_ids: List[uuid.UUID] | None = None  # If None, use all roads
    max_roads: int = 25  # Limit for API constraints


class BulkRoadStatusRequest(BaseModel):
    """Request model for bulk road status updates."""
    road_ids: List[uuid.UUID] | None = None  # If None, use all roads
    max_roads: int = 100  # Higher limit for status updates
    batch_size: int = 25  # API batch size
    update_database: bool = True  # Whether to update road records
    include_history: bool = True  # Whether to create history records


class BulkRoadStatusResponse(BaseModel):
    """Response model for bulk road status updates."""
    total_roads_processed: int
    successful_updates: int
    failed_updates: int
    api_calls_made: int
    processing_time_seconds: float
    updated_roads: List[Dict[str, Any]]
    errors: List[Dict[str, Any]]
    summary: Dict[str, Any]


def check_road_permissions(current_user: CurrentUser) -> None:
    """Check if user has road management permissions."""
    if not (current_user.is_superuser or current_user.role in [UserRole.admin, UserRole.road]):
        raise HTTPException(status_code=403, detail="Not enough permissions for road management")


def check_maintenance_permissions(current_user: CurrentUser) -> None:
    """Check if user has maintenance permissions."""
    if not (current_user.is_superuser or current_user.role in [UserRole.admin, UserRole.maintenance, UserRole.road]):
        raise HTTPException(status_code=403, detail="Not enough permissions for maintenance operations")


def generate_maintenance_number() -> str:
    """Generate a unique maintenance number."""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    return f"MAINT-{timestamp}"


@router.get("/", response_model=RoadsPublics)
def read_roads(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> Any:
    """
    Retrieve roads.
    """
    check_road_permissions(current_user)
    
    count_statement = select(func.count()).select_from(Roads)
    count = session.exec(count_statement).one()
    statement = select(Roads).offset(skip).limit(limit)
    roads = session.exec(statement).all()

    return RoadsPublics(data=roads, count=count)


@router.get("/{id}", response_model=RoadsPublic)
def read_road(session: SessionDep, current_user: CurrentUser, id: uuid.UUID) -> Any:
    """
    Get road by ID.
    """
    check_road_permissions(current_user)
    
    road = session.get(Roads, id)
    if not road:
        raise HTTPException(status_code=404, detail="Road not found")
    return road


@router.post("/", response_model=RoadsPublic)
def create_road(
    *, session: SessionDep, current_user: CurrentUser, road_in: RoadsCreate
) -> Any:
    """
    Create new road.
    """
    check_road_permissions(current_user)
    
    road = Roads.model_validate(road_in)
    session.add(road)
    session.commit()
    session.refresh(road)
    return road


@router.put("/{id}", response_model=RoadsPublic)
def update_road(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    road_in: RoadsUpdate,
) -> Any:
    """
    Update a road.
    """
    check_road_permissions(current_user)
    
    road = session.get(Roads, id)
    if not road:
        raise HTTPException(status_code=404, detail="Road not found")
    update_dict = road_in.model_dump(exclude_unset=True)
    road.sqlmodel_update(update_dict)
    session.add(road)
    session.commit()
    session.refresh(road)
    return road


@router.delete("/{id}")
def delete_road(session: SessionDep, current_user: CurrentUser, id: uuid.UUID) -> Message:
    """
    Delete a road.
    """
    check_road_permissions(current_user)
    
    road = session.get(Roads, id)
    if not road:
        raise HTTPException(status_code=404, detail="Road not found")
    session.delete(road)
    session.commit()
    return Message(message="Road deleted successfully")


# ===========================
# GOOGLE ROUTES API MATRIX ENDPOINTS
# ===========================

@router.post("/route-matrix", response_model=RouteMatrixResponse)
def compute_route_matrix(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    request_data: RouteMatrixRequest,
) -> Any:
    """
    Compute route matrix using Google Routes API Compute Route Matrix Essentials.
    
    This endpoint provides route data for multiple origins and destinations,
    including distance, duration, and traffic information.
    
    Args:
        request_data: Route matrix request with origins, destinations, and preferences
        
    Returns:
        RouteMatrixResponse with matrix results and metadata
    """
    check_road_permissions(current_user)
    
    # Validate input limits (Google Routes API constraints)
    if len(request_data.origins) > 25:
        raise HTTPException(
            status_code=400, 
            detail="Maximum 25 origins allowed per request"
        )
    
    if len(request_data.destinations) > 25:
        raise HTTPException(
            status_code=400, 
            detail="Maximum 25 destinations allowed per request"
        )
    
    try:
        # Call the Google Routes API
        matrix_data = get_route_matrix_essentials(
            origins=request_data.origins,
            destinations=request_data.destinations,
            travel_mode=request_data.travel_mode,
            routing_preference=request_data.routing_preference,
            departure_time=request_data.departure_time,
            language_code=request_data.language_code,
            units=request_data.units
        )
        
        return RouteMatrixResponse(**matrix_data)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to compute route matrix: {str(e)}"
        )


@router.post("/route-matrix/roads", response_model=RouteMatrixResponse)
def compute_route_matrix_for_roads(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    request_data: BulkRouteMatrixRequest,
) -> Any:
    """
    Compute route matrix for existing roads in the database.
    
    This endpoint fetches road data from the database and computes
    route matrices for the specified roads using Google Routes API.
    
    Args:
        request_data: Bulk route matrix request with optional road IDs filter
        
    Returns:
        RouteMatrixResponse with route matrix data for roads
    """
    check_road_permissions(current_user)
    
    try:
        # Build query for roads
        statement = select(Roads)
        
        if request_data.road_ids:
            # Filter by specific road IDs
            statement = statement.where(Roads.id.in_(request_data.road_ids))
        
        # Apply limit for API constraints
        statement = statement.limit(request_data.max_roads)
        
        # Execute query
        roads = session.exec(statement).all()
        
        if not roads:
            raise HTTPException(
                status_code=404,
                detail="No roads found matching the criteria"
            )
        
        # Extract start and end locations
        start_locations = [road.start_location for road in roads]
        end_locations = [road.end_location for road in roads]
        
        # Remove duplicates while preserving order
        unique_starts = list(dict.fromkeys(start_locations))
        unique_ends = list(dict.fromkeys(end_locations))
        
        # Call the route matrix function
        matrix_data = get_route_matrix_for_roads(
            road_start_locations=unique_starts,
            road_end_locations=unique_ends
        )
        
        # Add road database information to the response
        matrix_data["request_info"]["roads_processed"] = len(roads)
        matrix_data["request_info"]["unique_origins"] = len(unique_starts)
        matrix_data["request_info"]["unique_destinations"] = len(unique_ends)
        matrix_data["request_info"]["road_details"] = [
            {
                "id": str(road.id),
                "road_name": road.road_name,
                "start_location": road.start_location,
                "end_location": road.end_location
            }
            for road in roads
        ]
        
        return RouteMatrixResponse(**matrix_data)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to compute route matrix for roads: {str(e)}"
        )


@router.get("/route-matrix/preview")
def preview_route_matrix_roads(
    session: SessionDep,
    current_user: CurrentUser,
    limit: int = Query(10, ge=1, le=25, description="Number of roads to preview"),
) -> Any:
    """
    Preview roads that would be used for route matrix computation.
    
    This endpoint helps users understand which roads will be processed
    before making an actual API call to Google Routes.
    
    Args:
        limit: Maximum number of roads to preview (1-25)
        
    Returns:
        List of roads with their start/end locations
    """
    check_road_permissions(current_user)
    
    try:
        # Get sample roads
        statement = select(Roads).limit(limit)
        roads = session.exec(statement).all()
        
        if not roads:
            raise HTTPException(
                status_code=404,
                detail="No roads found in database"
            )
        
        # Prepare preview data
        preview_data = {
            "total_roads_in_db": session.exec(select(func.count()).select_from(Roads)).one(),
            "preview_count": len(roads),
            "roads": [
                {
                    "id": str(road.id),
                    "road_name": road.road_name,
                    "start_location": road.start_location,
                    "end_location": road.end_location,
                    "last_updated": road.updated_at.isoformat() if road.updated_at else None
                }
                for road in roads
            ],
            "unique_origins": len(set(road.start_location for road in roads)),
            "unique_destinations": len(set(road.end_location for road in roads)),
            "estimated_api_calls": len(set(road.start_location for road in roads)) * len(set(road.end_location for road in roads))
        }
        
        return preview_data
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to preview roads: {str(e)}"
        )


@router.post("/bulk-status-update", response_model=BulkRoadStatusResponse)
def bulk_update_road_status(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    request_data: BulkRoadStatusRequest,
) -> Any:
    """
    Update status for all roads in bulk using Google Routes API.
    
    This endpoint efficiently processes multiple roads in batches,
    updates their traffic data, and optionally stores historical records.
    
    Args:
        request_data: Bulk status update request with processing options
        
    Returns:
        BulkRoadStatusResponse with processing results and statistics
    """
    check_road_permissions(current_user)
    
    import time
    
    start_time = time.time()
    
    try:
        # Build query for roads
        statement = select(Roads)
        
        if request_data.road_ids:
            # Filter by specific road IDs
            statement = statement.where(Roads.id.in_(request_data.road_ids))
        
        # Apply limit
        statement = statement.limit(request_data.max_roads)
        
        # Execute query
        all_roads = session.exec(statement).all()
        
        if not all_roads:
            raise HTTPException(
                status_code=404,
                detail="No roads found matching the criteria"
            )
        
        # Initialize response tracking
        total_roads = len(all_roads)
        successful_updates = 0
        failed_updates = 0
        api_calls_made = 0
        updated_roads = []
        errors = []
        
        # Process roads in batches
        batch_size = min(request_data.batch_size, 25)  # Respect API limits
        
        for i in range(0, len(all_roads), batch_size):
            batch_roads = all_roads[i:i + batch_size]
            
            try:
                # Extract unique locations for this batch
                start_locations = list(dict.fromkeys([road.start_location for road in batch_roads]))
                end_locations = list(dict.fromkeys([road.end_location for road in batch_roads]))
                
                # Skip if too many unique locations
                if len(start_locations) > 25 or len(end_locations) > 25:
                    # Process individually for this batch
                    for road in batch_roads:
                        try:
                            matrix_data = get_route_matrix_for_roads([road.start_location], [road.end_location])
                            api_calls_made += 1
                            
                            if matrix_data["matrix_results"]:
                                route_info = matrix_data["matrix_results"][0]
                                
                                if route_info["condition"] == "OK" and request_data.update_database:
                                    # Update road data
                                    old_duration = road.duration
                                    old_distance = road.distance
                                    
                                    if route_info["distance"]:
                                        road.distance = route_info["distance"]["text"]
                                    if route_info["duration"]:
                                        road.duration = route_info["duration"]["text"]
                                    if route_info["duration_in_traffic"]:
                                        road.duration_in_traffic = route_info["duration_in_traffic"]["text"]
                                        road.duration_in_traffic_time = str(route_info["duration_in_traffic"]["seconds"])
                                    if route_info["duration"]:
                                        road.duration_time = str(route_info["duration"]["seconds"])
                                    
                                    road.updated_at = datetime.now()
                                    
                                    # Save to database
                                    session.add(road)
                                    session.commit()
                                    session.refresh(road)
                                    
                                    # Create history record if requested
                                    if request_data.include_history:
                                        history_road = HistoryRoads(
                                            road_id=road.id,
                                            road_name=road.road_name,
                                            start_location=road.start_location,
                                            end_location=road.end_location,
                                            distance=road.distance,
                                            duration=road.duration,
                                            duration_in_traffic=road.duration_in_traffic,
                                            duration_in_traffic_time=road.duration_in_traffic_time,
                                            duration_time=road.duration_time,
                                            polyline=route_info.get("polyline", ""),
                                            traffic_conditions="Real-time",
                                            weather_conditions="Unknown",
                                            source="Google Routes API Bulk Update",
                                            api_response=matrix_data
                                        )
                                        session.add(history_road)
                                        session.commit()
                                    
                                    successful_updates += 1
                                    updated_roads.append({
                                        "road_id": str(road.id),
                                        "road_name": road.road_name,
                                        "old_duration": old_duration,
                                        "new_duration": road.duration,
                                        "old_distance": old_distance,
                                        "new_distance": road.distance,
                                        "traffic_duration": road.duration_in_traffic,
                                        "updated_at": road.updated_at.isoformat()
                                    })
                                else:
                                    failed_updates += 1
                                    errors.append({
                                        "road_id": str(road.id),
                                        "road_name": road.road_name,
                                        "error": f"API returned condition: {route_info['condition']}"
                                    })
                            else:
                                failed_updates += 1
                                errors.append({
                                    "road_id": str(road.id),
                                    "road_name": road.road_name,
                                    "error": "No matrix results returned"
                                })
                                
                        except Exception as e:
                            failed_updates += 1
                            errors.append({
                                "road_id": str(road.id),
                                "road_name": road.road_name,
                                "error": str(e)
                            })
                    continue
                
                # Process batch efficiently
                matrix_data = get_route_matrix_for_roads(start_locations, end_locations)
                api_calls_made += 1
                
                # Create lookup for results
                results_lookup = {}
                for result in matrix_data["matrix_results"]:
                    key = (result["origin_address"], result["destination_address"])
                    results_lookup[key] = result
                
                # Update each road in the batch
                for road in batch_roads:
                    try:
                        key = (road.start_location, road.end_location)
                        route_info = results_lookup.get(key)
                        
                        if route_info and route_info["condition"] == "OK" and request_data.update_database:
                            # Update road data
                            old_duration = road.duration
                            old_distance = road.distance
                            
                            if route_info["distance"]:
                                road.distance = route_info["distance"]["text"]
                            if route_info["duration"]:
                                road.duration = route_info["duration"]["text"]
                            if route_info["duration_in_traffic"]:
                                road.duration_in_traffic = route_info["duration_in_traffic"]["text"]
                                road.duration_in_traffic_time = str(route_info["duration_in_traffic"]["seconds"])
                            if route_info["duration"]:
                                road.duration_time = str(route_info["duration"]["seconds"])
                            
                            road.updated_at = datetime.now()
                            
                            # Save to database
                            session.add(road)
                            session.commit()
                            session.refresh(road)
                            
                            # Create history record if requested
                            if request_data.include_history:
                                history_road = HistoryRoads(
                                    road_id=road.id,
                                    road_name=road.road_name,
                                    start_location=road.start_location,
                                    end_location=road.end_location,
                                    distance=road.distance,
                                    duration=road.duration,
                                    duration_in_traffic=road.duration_in_traffic,
                                    duration_in_traffic_time=road.duration_in_traffic_time,
                                    duration_time=road.duration_time,
                                    polyline=route_info.get("polyline", ""),
                                    traffic_conditions="Real-time",
                                    weather_conditions="Unknown",
                                    source="Google Routes API Bulk Update",
                                    api_response=matrix_data
                                )
                                session.add(history_road)
                                session.commit()
                            
                            successful_updates += 1
                            updated_roads.append({
                                "road_id": str(road.id),
                                "road_name": road.road_name,
                                "old_duration": old_duration,
                                "new_duration": road.duration,
                                "old_distance": old_distance,
                                "new_distance": road.distance,
                                "traffic_duration": road.duration_in_traffic,
                                "updated_at": road.updated_at.isoformat()
                            })
                        else:
                            failed_updates += 1
                            condition = route_info["condition"] if route_info else "No data"
                            errors.append({
                                "road_id": str(road.id),
                                "road_name": road.road_name,
                                "error": f"API returned condition: {condition}"
                            })
                            
                    except Exception as e:
                        failed_updates += 1
                        errors.append({
                            "road_id": str(road.id),
                            "road_name": road.road_name,
                            "error": str(e)
                        })
                
            except Exception as batch_error:
                # Handle batch-level errors
                for road in batch_roads:
                    failed_updates += 1
                    errors.append({
                        "road_id": str(road.id),
                        "road_name": road.road_name,
                        "error": f"Batch processing error: {str(batch_error)}"
                    })
        
        # Calculate processing time
        processing_time = time.time() - start_time
        
        # Create summary
        summary = {
            "success_rate": (successful_updates / total_roads * 100) if total_roads > 0 else 0,
            "average_processing_time_per_road": processing_time / total_roads if total_roads > 0 else 0,
            "api_efficiency": total_roads / api_calls_made if api_calls_made > 0 else 0,
            "batch_count": (total_roads + batch_size - 1) // batch_size,
            "database_updated": request_data.update_database,
            "history_created": request_data.include_history
        }
        
        return BulkRoadStatusResponse(
            total_roads_processed=total_roads,
            successful_updates=successful_updates,
            failed_updates=failed_updates,
            api_calls_made=api_calls_made,
            processing_time_seconds=round(processing_time, 2),
            updated_roads=updated_roads,
            errors=errors,
            summary=summary
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process bulk road status update: {str(e)}"
        )


# ========================
# ROAD MAINTENANCE ROUTES
# ========================

@router.get("/maintenance/", response_model=RoadMaintenancePublics)
def read_maintenance_records(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    status: MaintenanceStatus | None = Query(None, description="Filter by maintenance status"),
    priority: MaintenancePriority | None = Query(None, description="Filter by priority"),
    maintenance_type: MaintenanceType | None = Query(None, description="Filter by maintenance type"),
    road_id: uuid.UUID | None = Query(None, description="Filter by road ID"),
    assigned_to: uuid.UUID | None = Query(None, description="Filter by assigned user"),
) -> Any:
    """
    Retrieve road maintenance records with filters.
    """
    check_maintenance_permissions(current_user)
    
    # Build the query with filters
    statement = select(RoadMaintenance)
    
    # Apply filters
    filters = []
    if status:
        filters.append(RoadMaintenance.status == status)
    if priority:
        filters.append(RoadMaintenance.priority == priority)
    if maintenance_type:
        filters.append(RoadMaintenance.maintenance_type == maintenance_type)
    if road_id:
        filters.append(RoadMaintenance.road_id == road_id)
    if assigned_to:
        filters.append(RoadMaintenance.assigned_to == assigned_to)
    
    if filters:
        statement = statement.where(and_(*filters))
    
    # Get count
    count_statement = select(func.count()).select_from(statement.subquery())
    count = session.exec(count_statement).one()
    
    # Apply pagination and execute
    statement = statement.offset(skip).limit(limit).order_by(RoadMaintenance.created_at.desc())
    maintenance_records = session.exec(statement).all()

    return RoadMaintenancePublics(data=maintenance_records, count=count)


@router.get("/maintenance/{id}", response_model=RoadMaintenancePublic)
def read_maintenance_record(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Any:
    """
    Get maintenance record by ID.
    """
    check_maintenance_permissions(current_user)
    
    maintenance = session.get(RoadMaintenance, id)
    if not maintenance:
        raise HTTPException(status_code=404, detail="Maintenance record not found")
    
    return maintenance


@router.post("/maintenance/", response_model=RoadMaintenancePublic)
def create_maintenance_record(
    *, session: SessionDep, current_user: CurrentUser, maintenance_in: RoadMaintenanceCreate
) -> Any:
    """
    Create new maintenance record.
    """
    check_maintenance_permissions(current_user)
    
    # Verify road exists
    road = session.get(Roads, maintenance_in.road_id)
    if not road:
        raise HTTPException(status_code=404, detail="Road not found")
    
    # Create maintenance record
    maintenance = RoadMaintenance.model_validate(maintenance_in)
    maintenance.maintenance_number = generate_maintenance_number()
    maintenance.status = MaintenanceStatus.scheduled
    
    # Set assigned user if not provided
    if not maintenance.assigned_to:
        maintenance.assigned_to = current_user.id
    
    session.add(maintenance)
    session.commit()
    session.refresh(maintenance)
    
    return maintenance


@router.put("/maintenance/{id}", response_model=RoadMaintenancePublic)
def update_maintenance_record(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    maintenance_in: RoadMaintenanceUpdate,
) -> Any:
    """
    Update a maintenance record.
    """
    check_maintenance_permissions(current_user)
    
    maintenance = session.get(RoadMaintenance, id)
    if not maintenance:
        raise HTTPException(status_code=404, detail="Maintenance record not found")
    
    # Check if user has permission to update this specific record
    if not current_user.is_superuser and current_user.role != UserRole.admin:
        if maintenance.assigned_to != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to update this maintenance record")
    
    update_dict = maintenance_in.model_dump(exclude_unset=True)
    maintenance.sqlmodel_update(update_dict)
    maintenance.updated_at = datetime.now()
    
    session.add(maintenance)
    session.commit()
    session.refresh(maintenance)
    
    return maintenance


@router.patch("/maintenance/{id}/status", response_model=RoadMaintenancePublic)
def update_maintenance_status(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    status: MaintenanceStatus,
) -> Any:
    """
    Update maintenance record status.
    """
    check_maintenance_permissions(current_user)
    
    maintenance = session.get(RoadMaintenance, id)
    if not maintenance:
        raise HTTPException(status_code=404, detail="Maintenance record not found")
    
    # Update status with appropriate timestamps
    old_status = maintenance.status
    maintenance.status = status
    maintenance.updated_at = datetime.now()
    
    if status == MaintenanceStatus.in_progress and old_status == MaintenanceStatus.scheduled:
        maintenance.actual_start_date = datetime.now()
    elif status == MaintenanceStatus.completed and old_status != MaintenanceStatus.completed:
        maintenance.actual_end_date = datetime.now()
    
    session.add(maintenance)
    session.commit()
    session.refresh(maintenance)
    
    return maintenance


@router.delete("/maintenance/{id}")
def delete_maintenance_record(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Message:
    """
    Delete a maintenance record.
    """
    check_maintenance_permissions(current_user)
    
    maintenance = session.get(RoadMaintenance, id)
    if not maintenance:
        raise HTTPException(status_code=404, detail="Maintenance record not found")
    
    # Only allow deletion if status is scheduled or cancelled
    if maintenance.status not in [MaintenanceStatus.scheduled, MaintenanceStatus.cancelled]:
        raise HTTPException(
            status_code=400, 
            detail="Cannot delete maintenance record that is in progress or completed"
        )
    
    session.delete(maintenance)
    session.commit()
    return Message(message="Maintenance record deleted successfully")


# =============================
# MAINTENANCE UPDATES/PROGRESS
# =============================

@router.get("/maintenance/{maintenance_id}/updates", response_model=MaintenanceUpdatePublics)
def read_maintenance_updates(
    session: SessionDep,
    current_user: CurrentUser,
    maintenance_id: uuid.UUID,
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """
    Get updates for a specific maintenance record.
    """
    check_maintenance_permissions(current_user)
    
    # Verify maintenance record exists
    maintenance = session.get(RoadMaintenance, maintenance_id)
    if not maintenance:
        raise HTTPException(status_code=404, detail="Maintenance record not found")
    
    count_statement = select(func.count()).select_from(MaintenanceUpdate).where(
        MaintenanceUpdate.maintenance_id == maintenance_id
    )
    count = session.exec(count_statement).one()
    
    statement = select(MaintenanceUpdate).where(
        MaintenanceUpdate.maintenance_id == maintenance_id
    ).offset(skip).limit(limit).order_by(MaintenanceUpdate.created_at.desc())
    
    updates = session.exec(statement).all()
    
    return MaintenanceUpdatePublics(data=updates, count=count)


@router.post("/maintenance/{maintenance_id}/updates", response_model=MaintenanceUpdatePublic)
def create_maintenance_update(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    maintenance_id: uuid.UUID,
    update_in: MaintenanceUpdateCreate,
) -> Any:
    """
    Create a new maintenance update.
    """
    check_maintenance_permissions(current_user)
    
    # Verify maintenance record exists
    maintenance = session.get(RoadMaintenance, maintenance_id)
    if not maintenance:
        raise HTTPException(status_code=404, detail="Maintenance record not found")
    
    update = MaintenanceUpdate.model_validate(update_in)
    update.maintenance_id = maintenance_id
    update.updated_by = current_user.id
    
    session.add(update)
    session.commit()
    session.refresh(update)
    
    return update


# ==================
# DASHBOARD & STATS
# ==================

@router.get("/maintenance/dashboard", response_model=MaintenanceDashboard)
def get_maintenance_dashboard(
    session: SessionDep, current_user: CurrentUser
) -> Any:
    """
    Get maintenance dashboard data.
    """
    check_maintenance_permissions(current_user)
    
    # Count maintenance by status
    total_scheduled = session.exec(
        select(func.count()).select_from(RoadMaintenance).where(
            RoadMaintenance.status == MaintenanceStatus.scheduled
        )
    ).one()
    
    total_in_progress = session.exec(
        select(func.count()).select_from(RoadMaintenance).where(
            RoadMaintenance.status == MaintenanceStatus.in_progress
        )
    ).one()
    
    # Completed this month
    current_month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    total_completed_this_month = session.exec(
        select(func.count()).select_from(RoadMaintenance).where(
            and_(
                RoadMaintenance.status == MaintenanceStatus.completed,
                RoadMaintenance.actual_end_date >= current_month_start
            )
        )
    ).one()
    
    # Overdue maintenance (planned end date passed but not completed)
    total_overdue = session.exec(
        select(func.count()).select_from(RoadMaintenance).where(
            and_(
                RoadMaintenance.planned_end_date < datetime.now(),
                RoadMaintenance.status.not_in([MaintenanceStatus.completed, MaintenanceStatus.cancelled])
            )
        )
    ).one()
    
    urgent_maintenance = session.exec(
        select(func.count()).select_from(RoadMaintenance).where(
            RoadMaintenance.priority == MaintenancePriority.urgent
        )
    ).one()
    
    # Get upcoming maintenance (next 7 days)
    upcoming_date = datetime.now() + timedelta(days=7)
    upcoming_maintenance = session.exec(
        select(RoadMaintenance).where(
            and_(
                RoadMaintenance.planned_start_date <= upcoming_date,
                RoadMaintenance.planned_start_date >= datetime.now(),
                RoadMaintenance.status == MaintenanceStatus.scheduled
            )
        ).limit(10)
    ).all()
    
    # Get recent completions
    recent_completions = session.exec(
        select(RoadMaintenance).where(
            RoadMaintenance.status == MaintenanceStatus.completed
        ).order_by(RoadMaintenance.actual_end_date.desc()).limit(10)
    ).all()
    
    return MaintenanceDashboard(
        total_scheduled=total_scheduled,
        total_in_progress=total_in_progress,
        total_completed_this_month=total_completed_this_month,
        total_overdue=total_overdue,
        urgent_maintenance=urgent_maintenance,
        average_completion_time=0.0,  # TODO: Calculate this
        total_cost_this_month=0.0,  # TODO: Calculate this
        efficiency_score=0.0,  # TODO: Calculate this
        upcoming_maintenance=upcoming_maintenance,
        recent_completions=recent_completions,
        maintenance_by_type={},  # TODO: Calculate this
        maintenance_by_priority={},  # TODO: Calculate this
    )