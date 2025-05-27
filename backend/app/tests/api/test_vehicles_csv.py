import io
import csv
import pytest
from httpx import AsyncClient
from sqlmodel import Session

from app.main import app
from app.models.models import Vehicles


@pytest.mark.asyncio
async def test_export_vehicles_csv_empty(client: AsyncClient, superuser_token_headers: dict[str, str]):
    """Test exporting CSV when no vehicles exist."""
    response = await client.get("/api/v1/vehicles/export/csv", headers=superuser_token_headers)
    assert response.status_code == 404
    assert "No vehicles found to export" in response.json()["detail"]


@pytest.mark.asyncio
async def test_export_vehicles_csv_success(
    client: AsyncClient, 
    superuser_token_headers: dict[str, str],
    db: Session
):
    """Test successful CSV export."""
    # Create test vehicles
    test_vehicles = [
        Vehicles(
            plat_num_extid=1001,
            plat_num=12345,
            veh_class="سيارة",
            eng_capcity=2000,
            fuel_type="بنزين",
            veh_city="الرياض"
        ),
        Vehicles(
            plat_num_extid=1002,
            plat_num=67890,
            veh_class="شاحنة",
            eng_capcity=3000,
            fuel_type="ديزل",
            veh_city="جدة"
        )
    ]
    
    for vehicle in test_vehicles:
        db.add(vehicle)
    db.commit()
    
    response = await client.get("/api/v1/vehicles/export/csv", headers=superuser_token_headers)
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert "attachment" in response.headers["content-disposition"]
    
    # Parse CSV content
    csv_content = response.content.decode('utf-8')
    csv_reader = csv.DictReader(io.StringIO(csv_content))
    rows = list(csv_reader)
    
    assert len(rows) == 2
    assert rows[0]["plat_num_extid"] == "1001"
    assert rows[0]["plat_num"] == "12345"
    assert rows[0]["veh_class"] == "سيارة"
    assert rows[1]["plat_num_extid"] == "1002"
    assert rows[1]["veh_class"] == "شاحنة"


@pytest.mark.asyncio
async def test_import_vehicles_csv_success(
    client: AsyncClient, 
    superuser_token_headers: dict[str, str],
    db: Session
):
    """Test successful CSV import."""
    # Create CSV content
    csv_content = """plat_num_extid,plat_num,veh_class,eng_capcity,fuel_type,veh_city
2001,11111,سيارة,1800,بنزين,الرياض
2002,22222,دراجة نارية,250,بنزين,الدمام"""
    
    # Create file-like object
    csv_file = io.BytesIO(csv_content.encode('utf-8'))
    
    response = await client.post(
        "/api/v1/vehicles/import/csv",
        headers=superuser_token_headers,
        files={"file": ("test_vehicles.csv", csv_file, "text/csv")},
        params={"update_existing": False}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "Created 2 vehicles" in data["message"]
    
    # Verify vehicles were created
    from sqlmodel import select
    vehicles = db.exec(select(Vehicles).where(Vehicles.plat_num_extid.in_([2001, 2002]))).all()
    assert len(vehicles) == 2


@pytest.mark.asyncio
async def test_import_vehicles_csv_update_existing(
    client: AsyncClient, 
    superuser_token_headers: dict[str, str],
    db: Session
):
    """Test CSV import with update existing vehicles."""
    # Create existing vehicle
    existing_vehicle = Vehicles(
        plat_num_extid=3001,
        plat_num=33333,
        veh_class="سيارة قديمة",
        eng_capcity=1600,
        fuel_type="بنزين",
        veh_city="الرياض"
    )
    db.add(existing_vehicle)
    db.commit()
    
    # Create CSV with updated data
    csv_content = """plat_num_extid,plat_num,veh_class,eng_capcity,fuel_type,veh_city
3001,33333,سيارة محدثة,2000,هجين,جدة
3002,44444,شاحنة جديدة,3500,ديزل,الدمام"""
    
    csv_file = io.BytesIO(csv_content.encode('utf-8'))
    
    response = await client.post(
        "/api/v1/vehicles/import/csv",
        headers=superuser_token_headers,
        files={"file": ("test_vehicles.csv", csv_file, "text/csv")},
        params={"update_existing": True}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "Updated 1 vehicles" in data["message"]
    assert "Created 1 vehicles" in data["message"]
    
    # Verify update
    from sqlmodel import select
    updated_vehicle = db.exec(select(Vehicles).where(Vehicles.plat_num_extid == 3001)).first()
    assert updated_vehicle.veh_class == "سيارة محدثة"
    assert updated_vehicle.eng_capcity == 2000
    assert updated_vehicle.fuel_type == "هجين"
    assert updated_vehicle.veh_city == "جدة"


@pytest.mark.asyncio
async def test_import_vehicles_csv_invalid_file(
    client: AsyncClient, 
    superuser_token_headers: dict[str, str]
):
    """Test CSV import with invalid file type."""
    # Create non-CSV file
    text_file = io.BytesIO(b"This is not a CSV file")
    
    response = await client.post(
        "/api/v1/vehicles/import/csv",
        headers=superuser_token_headers,
        files={"file": ("test.txt", text_file, "text/plain")},
        params={"update_existing": False}
    )
    
    assert response.status_code == 400
    assert "File must be a CSV file" in response.json()["detail"]


@pytest.mark.asyncio
async def test_import_vehicles_csv_missing_columns(
    client: AsyncClient, 
    superuser_token_headers: dict[str, str]
):
    """Test CSV import with missing required columns."""
    # Create CSV with missing columns
    csv_content = """plat_num_extid,plat_num,veh_class
4001,55555,سيارة"""
    
    csv_file = io.BytesIO(csv_content.encode('utf-8'))
    
    response = await client.post(
        "/api/v1/vehicles/import/csv",
        headers=superuser_token_headers,
        files={"file": ("test_vehicles.csv", csv_file, "text/csv")},
        params={"update_existing": False}
    )
    
    assert response.status_code == 400
    assert "Missing required columns" in response.json()["detail"]


@pytest.mark.asyncio
async def test_import_vehicles_csv_invalid_data(
    client: AsyncClient, 
    superuser_token_headers: dict[str, str]
):
    """Test CSV import with invalid data types."""
    # Create CSV with invalid data
    csv_content = """plat_num_extid,plat_num,veh_class,eng_capcity,fuel_type,veh_city
invalid_number,66666,سيارة,2000,بنزين,الرياض
5002,invalid_number,شاحنة,invalid_capacity,ديزل,جدة"""
    
    csv_file = io.BytesIO(csv_content.encode('utf-8'))
    
    response = await client.post(
        "/api/v1/vehicles/import/csv",
        headers=superuser_token_headers,
        files={"file": ("test_vehicles.csv", csv_file, "text/csv")},
        params={"update_existing": False}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "Failed to process 2 rows" in data["message"]
    assert "Errors:" in data["message"]


@pytest.mark.asyncio
async def test_update_vehicles_csv_endpoint(
    client: AsyncClient, 
    superuser_token_headers: dict[str, str],
    db: Session
):
    """Test the dedicated update CSV endpoint."""
    # Create existing vehicle
    existing_vehicle = Vehicles(
        plat_num_extid=6001,
        plat_num=77777,
        veh_class="سيارة قديمة",
        eng_capcity=1800,
        fuel_type="بنزين",
        veh_city="الرياض"
    )
    db.add(existing_vehicle)
    db.commit()
    
    # Create CSV with updated data
    csv_content = """plat_num_extid,plat_num,veh_class,eng_capcity,fuel_type,veh_city
6001,77777,سيارة محدثة,2200,هجين,الدمام"""
    
    csv_file = io.BytesIO(csv_content.encode('utf-8'))
    
    response = await client.post(
        "/api/v1/vehicles/update/csv",
        headers=superuser_token_headers,
        files={"file": ("test_vehicles.csv", csv_file, "text/csv")}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "Updated 1 vehicles" in data["message"]
    
    # Verify update
    from sqlmodel import select
    updated_vehicle = db.exec(select(Vehicles).where(Vehicles.plat_num_extid == 6001)).first()
    assert updated_vehicle.veh_class == "سيارة محدثة"
    assert updated_vehicle.eng_capcity == 2200


@pytest.mark.asyncio
async def test_export_vehicles_csv_with_pagination(
    client: AsyncClient, 
    superuser_token_headers: dict[str, str],
    db: Session
):
    """Test CSV export with pagination parameters."""
    # Create multiple test vehicles
    for i in range(5):
        vehicle = Vehicles(
            plat_num_extid=7000 + i,
            plat_num=80000 + i,
            veh_class=f"سيارة {i}",
            eng_capcity=2000,
            fuel_type="بنزين",
            veh_city="الرياض"
        )
        db.add(vehicle)
    db.commit()
    
    # Test with limit
    response = await client.get(
        "/api/v1/vehicles/export/csv",
        headers=superuser_token_headers,
        params={"limit": 3}
    )
    
    assert response.status_code == 200
    csv_content = response.content.decode('utf-8')
    csv_reader = csv.DictReader(io.StringIO(csv_content))
    rows = list(csv_reader)
    
    assert len(rows) == 3


@pytest.mark.asyncio
async def test_unauthorized_access(client: AsyncClient):
    """Test that CSV endpoints require authentication."""
    # Test export without authentication
    response = await client.get("/api/v1/vehicles/export/csv")
    assert response.status_code == 401
    
    # Test import without authentication
    csv_file = io.BytesIO(b"test,data")
    response = await client.post(
        "/api/v1/vehicles/import/csv",
        files={"file": ("test.csv", csv_file, "text/csv")}
    )
    assert response.status_code == 401 