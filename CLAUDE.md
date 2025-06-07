# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**New-TMS** is a comprehensive Traffic Management System built with modern full-stack architecture:

- **Backend**: Python + FastAPI + SQLModel + PostgreSQL + MongoDB
- **Frontend**: TypeScript + React + Vite + Chakra UI v3 with RTL support
- **Infrastructure**: Docker Compose + Traefik + OpenStreetMap tile server
- **Domain**: Traffic management, accident reporting, CCTV monitoring, ANPR, vehicle tracking, AI surveillance

## Essential Development Commands

### Backend Development
```bash
# Setup and development
cd backend
uv sync                               # Install dependencies
source .venv/bin/activate            # Activate virtual environment
fastapi run --reload app/main.py     # Development server on :8000

# Testing and quality
bash ./scripts/test.sh               # Run pytest with coverage
bash ./scripts/lint.sh               # Ruff linting and formatting
bash ./scripts/format.sh             # Code formatting only

# Database management
alembic revision --autogenerate -m "Description"  # Create migration
alembic upgrade head                              # Apply migrations
```

### Frontend Development
```bash
# Setup and development
cd frontend
npm install                          # Install dependencies
npm run dev                          # Development server on :5173

# Code quality and build
npm run lint                         # Biome linting and formatting
npm run build                        # Production build
npm run generate-client              # Generate API client from OpenAPI
```

### Full Stack Development
```bash
# Complete environment
docker compose watch                 # Start full stack with hot reload
docker compose up -d db              # Database only (for local development)

# API client generation
./scripts/generate-client.sh         # Generate TypeScript client from FastAPI
```

### Testing Commands
```bash
# Backend testing
cd backend && pytest                 # All tests
cd backend && pytest app/tests/api/test_accidents.py  # Specific test
cd backend && pytest --cov=app --cov-report=html      # With coverage

# Frontend testing
cd frontend && npx playwright test  # All E2E tests
cd frontend && npx playwright test --headed            # Headed mode
cd frontend && npx playwright test --debug             # Debug mode
```

## Architecture Overview

### Core System Components
1. **FastAPI Backend** - RESTful API with automatic OpenAPI documentation
2. **React Frontend** - TypeScript SPA with RTL Arabic support
3. **PostgreSQL** - Primary relational database with SQLModel ORM
4. **MongoDB** - Document store for ANPR data with Beanie ODM
5. **OpenStreetMap Server** - Local Jordan-focused tile server
6. **Traefik** - Reverse proxy with automatic HTTPS

### Backend Architecture (`backend/app/`)
```
api/
├── deps.py              # FastAPI dependency injection
├── main.py              # Application configuration and middleware
└── routes/              # API endpoints organized by domain
    ├── accidents.py     # Accident management
    ├── cameras.py       # CCTV camera operations
    ├── anpr.py         # ANPR data and analytics
    ├── vehicles.py     # Vehicle management
    └── users.py        # User authentication and management

core/
├── config.py           # Pydantic settings management
├── db.py              # PostgreSQL connection and session management
├── mongo.py           # MongoDB connection and configuration
├── security.py        # JWT authentication and password hashing
└── logger.py          # Structured logging configuration

models/
└── models.py          # SQLModel database models with UUID primary keys

alembic/               # Database migration management
tests/                 # Comprehensive test suite (MUST be in this directory)
```

### Frontend Architecture (`frontend/src/`)
```
components/
├── AISurveillance/    # AI monitoring and alerts
├── Accidents/         # Incident reporting and management
├── Admin/            # User and system administration
├── Map/              # Interactive Leaflet mapping components
├── RoadMaintenance/  # Infrastructure management
└── ui/               # Base Chakra UI components with RTL support

hooks/                # Custom React hooks for API integration
routes/               # TanStack Router page components
client/               # Auto-generated TypeScript API client
styles/               # RTL-specific CSS overrides
```

### Domain-Specific Features
- **Accident Management**: Geographic incident tracking with interactive maps
- **CCTV Monitoring**: Real-time camera feed management and status tracking
- **ANPR System**: Automatic Number Plate Recognition with timeline analytics
- **Vehicle Management**: Fleet tracking with CSV import/export capabilities
- **AI Surveillance**: Intelligent monitoring with alert systems
- **Road Maintenance**: Infrastructure management and scheduling

## Development Workflow Requirements

### FastAPI Template Compliance (MANDATORY)
**100% compliance with official Full Stack FastAPI Template patterns required:**

```python
# Required router structure with exact patterns
from app.api.deps import CurrentUser, SessionDep

@router.get("/", response_model=list[ItemPublic])
def read_items(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
) -> list[Item]:
    """Follow exact template patterns for all endpoints."""
```

**Template Requirements:**
- Router structure with proper prefixes and tags
- Dependency injection: `SessionDep`, `CurrentUser`, `TeacherUser`, `AdminUser`
- SQLModel patterns: Base/Create/Update/Public model inheritance
- Standardized CRUD operations with proper permissions
- Alembic migration patterns with up/down methods

### Chakra UI v3 Migration Requirements (MANDATORY)
**Documentation-first approach with compositional patterns:**

```typescript
// ✅ REQUIRED: Chakra UI v3 compositional pattern
import { Drawer } from "@chakra-ui/react"

// v3 compositional structure
<Drawer.Root open={isOpen} onOpenChange={onOpenChange}>
  <Drawer.Backdrop />
  <Drawer.Positioner>
    <Drawer.Content>
      <Drawer.Header>
        <Drawer.Title>Title</Drawer.Title>
      </Drawer.Header>
      <Drawer.Body>Content</Drawer.Body>
    </Drawer.Content>
  </Drawer.Positioner>
</Drawer.Root>
```

**Migration Patterns:**
- Component mapping: `isOpen` → `open`, `onClose` → `onOpenChange`
- Subcomponent requirements: `Drawer.Root`, `Modal.Root`, etc.
- Prop updates: `colorScheme="red"` → `bg="red.500"`
- Always check official v3 migration documentation first

### Mixed Development Environment (MANDATORY)
**Backend and Frontend run locally, infrastructure in Docker:**

```bash
# Allowed Docker services only
docker compose up -d db mailcatcher adminer  # Infrastructure only

# Local development (Developer responsibility)
# Backend: source .venv/bin/activate && fastapi run --reload app/main.py
# Frontend: npm run dev

# Service detection before development
curl http://localhost:8000/health  # Backend check
curl http://localhost:5173        # Frontend check
curl http://localhost:5432        # Database check
```

**Strict Service Rules:**
- **Backend**: FastAPI dev server on localhost:8000 (local only)
- **Frontend**: Vite dev server on localhost:5173 (local only)
- **Database**: PostgreSQL container on localhost:5432 (Docker only)
- **Infrastructure**: Traefik, Adminer, MailCatcher (Docker only)

### Mandatory RTL (Right-to-Left) Support
**ALL frontend components MUST support Arabic RTL interface:**

```typescript
// Required imports for RTL components
import { RTLBox } from "@/components/ui/rtl-box"
import { useRTL } from "@/hooks/useRTL"

// RTL-aware component pattern
function Component() {
  const { getTextAlign, getFlexDirection } = useRTL()
  
  return (
    <RTLBox>
      <Flex direction={getFlexDirection("row")}>
        <Text textAlign={getTextAlign()}>النص العربي</Text>
      </Flex>
    </RTLBox>
  )
}
```

**Critical RTL Requirements:**
- Arabic text must be right-aligned
- Form inputs support RTL except email/URL/number types
- Navigation follows RTL flow (right-to-left)
- Maps and technical content remain LTR
- Test with real Arabic content before committing

### Testing Requirements (MANDATORY)
**Minimum 80% test coverage required for all new code**

#### Backend Testing (pytest)
- **Directory**: All tests MUST be in `backend/app/tests/`
- **Structure**: Organize by `api/`, `models/`, `utils/`, `integration/`
- **Patterns**: Use async/await, proper fixtures, test success and error cases

#### Frontend Testing (Playwright)
- **Directory**: All tests MUST be in `frontend/tests/`
- **Coverage**: E2E user journeys, component behavior, API integration
- **RTL Testing**: Verify Arabic layouts and mixed language content

### Code Quality Standards (MANDATORY)

#### Frontend Standards
**TypeScript requirements:**

```typescript
// ✅ REQUIRED: Explicit interfaces, no 'any' types
interface ComponentProps {
  data: TrafficData[]
  onUpdate: (id: string, data: Partial<TrafficData>) => void
  loading?: boolean
}

// ✅ REQUIRED: Proper component export patterns
export const TrafficComponent = ({ data, onUpdate, loading = false }: ComponentProps) => {
  // Implementation with proper error boundaries
}
```

**Biome Configuration (biome.json):**
- JavaScript/TypeScript linting and formatting
- Import organization: External libs → Internal utils → Relative imports
- Security scanning for vulnerabilities
- Accessibility validation for UI components

#### Backend Standards
**Python type annotations (mandatory):**

```python
# ✅ REQUIRED: Full type annotations with async patterns
from typing import Optional
from fastapi import HTTPException

async def process_traffic_data(
    incident_id: str,
    session: SessionDep,
    updates: TrafficIncidentUpdate,
) -> TrafficIncidentPublic:
    """Process traffic incident with comprehensive error handling."""
    incident = await get_incident_by_id(session, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    # Type-safe database operations
    updated_incident = await update_incident(session, incident, updates)
    return TrafficIncidentPublic.model_validate(updated_incident)
```

**Ruff + MyPy Configuration (pyproject.toml):**
- PEP 8 compliance with performance optimizations
- Security validations for input handling
- Import sorting and code quality checks
- Strict typing with MyPy integration

#### Testing Standards (>80% Coverage)
**Required testing patterns:**

```python
# Backend: Comprehensive async testing
@pytest.mark.asyncio
async def test_traffic_incident_creation():
    """Test traffic incident creation with proper fixtures."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        incident_data = {
            "latitude": 31.9454,
            "longitude": 35.9284,
            "severity": "medium",
            "description": "Traffic congestion on Highway 1"
        }
        
        response = await client.post("/api/v1/incidents/", json=incident_data)
        
        assert response.status_code == 201
        data = response.json()
        assert data["latitude"] == incident_data["latitude"]
        assert "id" in data
```

```typescript
// Frontend: E2E testing with Playwright
test('should create traffic incident with RTL support', async ({ page }) => {
  await page.goto('/incidents/create')
  
  // Test RTL layout
  const html = page.locator('html')
  await expect(html).toHaveAttribute('dir', 'rtl')
  
  // Test form submission
  await page.getByLabel('وصف الحادث').fill('حادث مروري على الطريق السريع')
  await page.getByRole('button', { name: 'إرسال' }).click()
  
  await expect(page.getByText('تم إنشاء تقرير الحادث بنجاح')).toBeVisible()
})
```

## API Guidelines and Standards

### OpenAPI Integration (MANDATORY)
**Auto-generated TypeScript client from FastAPI OpenAPI spec:**

```bash
# Generate API client after backend changes
npm run generate-client  # Frontend directory
./scripts/generate-client.sh  # Root directory
```

**API Standards:**
- RESTful principles with kebab-case URLs (`/api/v1/traffic-incidents/`)
- Semantic versioning for API changes
- Standardized error responses (400, 401, 403, 404, 500)
- Mandatory authentication unless explicitly public endpoints
- Required pagination for list endpoints (`skip`, `limit` parameters)
- Input validation with Pydantic models and CORS configuration

### Performance and Monitoring Requirements
**Backend optimization patterns:**

```python
# Required patterns for heavy operations
from fastapi import BackgroundTasks

@router.post("/process-anpr/")
async def process_anpr_data(
    background_tasks: BackgroundTasks,
    data: ANPRDataCreate,
    session: SessionDep,
    current_user: CurrentUser,
) -> dict[str, str]:
    """Process ANPR data asynchronously with monitoring."""
    background_tasks.add_task(process_anpr_background, data.id)
    logger.info(f"ANPR processing initiated by {current_user.email}")
    return {"status": "processing", "task_id": str(data.id)}
```

**Required Features:**
- Response caching for expensive queries
- Async operations for heavy tasks (ANPR processing, video analysis)
- Database query optimization with connection pooling
- Size limits for file uploads (images, videos, CSV files)
- Comprehensive logging and metrics collection
- Health checks for all service dependencies

### TMS Domain-Specific Requirements

#### Core Traffic Management Domains
**Real-time Processing Capabilities:**

```typescript
// Required patterns for real-time traffic data
const useTrafficMonitoring = () => {
  const { data: incidents } = useQuery({
    queryKey: ['traffic-incidents'],
    queryFn: fetchIncidents,
    refetchInterval: 30000, // 30-second updates
  })
  
  const { data: anprData } = useQuery({
    queryKey: ['anpr-realtime'],
    queryFn: fetchANPRData,
    refetchInterval: 5000, // 5-second updates for ANPR
  })
  
  return { incidents, anprData }
}
```

**Domain Requirements:**
- **Accident Management**: Geographic incident tracking with interactive maps
- **CCTV Monitoring**: Real-time camera feed integration and status tracking
- **ANPR System**: License plate recognition with privacy compliance
- **Vehicle Tracking**: Fleet management with CSV import/export capabilities
- **AI Surveillance**: Intelligent monitoring with configurable alert systems

#### Geographic Integration Patterns
**Map interaction requirements:**

```typescript
// Required geographic data handling
interface TrafficIncident {
  id: string
  latitude: number  // WGS84 coordinate system
  longitude: number // WGS84 coordinate system
  severity: 'low' | 'medium' | 'high' | 'critical'
  description: string
  timestamp: string
  camera_ids?: string[]
}

// RTL-aware map integration
function TrafficMap() {
  return (
    <div className="rtl-dir-ltr"> {/* Force LTR for maps */}
      <MapContainer center={[31.9454, 35.9284]} zoom={8}>
        <TileLayer url="http://localhost:8080/{z}/{x}/{y}.png" />
        {incidents.map(incident => (
          <CustomMarker 
            key={incident.id}
            position={[incident.latitude, incident.longitude]}
            incident={incident}
          />
        ))}
      </MapContainer>
    </div>
  )
}
```

#### Security and Compliance
**Traffic data security requirements:**

```python
# Required security patterns for sensitive traffic data
from app.core.security import verify_camera_access

@router.get("/camera/{camera_id}/feed")
async def get_camera_feed(
    camera_id: str,
    current_user: CurrentUser,
    session: SessionDep,
) -> StreamingResponse:
    """Access camera feed with role-based permissions."""
    if not verify_camera_access(current_user, camera_id):
        raise HTTPException(403, "Insufficient camera permissions")
    
    # ANPR data anonymization
    feed_data = await get_anonymized_feed(camera_id)
    return StreamingResponse(feed_data, media_type="video/mp4")
```

**Security Requirements:**
- Role-based access for camera systems (admin, operator, viewer)
- ANPR data privacy compliance with data anonymization
- Audit logging for all administrative actions
- Data retention policies for traffic recordings
- Secure API endpoints with rate limiting

## Key Patterns and Conventions

### API Development Pattern
```python
@router.get("/items/", response_model=list[ItemPublic])
async def read_items(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_active_user),
    skip: int = 0,
    limit: int = 100,
) -> list[Item]:
    """Retrieve items with pagination."""
    # Implementation with proper error handling
```

### Component Development Pattern
```typescript
interface ComponentProps {
  data: DataType[];
  onAction: (id: string) => void;
  loading?: boolean;
}

export const Component = ({ data, onAction, loading = false }: ComponentProps) => {
  const { getTextAlign } = useRTL()
  
  return (
    <RTLBox>
      <Text textAlign={getTextAlign()}>
        {/* RTL-aware content */}
      </Text>
    </RTLBox>
  )
}
```

### Database Patterns
- **UUID Primary Keys**: All models use UUID for enhanced security
- **Dual Database**: PostgreSQL for relational data, MongoDB for ANPR documents
- **Migrations**: Alembic for schema evolution
- **Async Operations**: All database operations use async/await

## Performance and Security Guidelines

### Frontend Optimization
- Use React Query for server state management
- Implement `useMemo` for expensive calculations
- Virtual scrolling for large datasets
- Code splitting with dynamic imports

### Backend Optimization
- Connection pooling for database operations
- Background tasks with APScheduler
- Proper database indexing
- Efficient query patterns with SQLModel

### Security Requirements
- JWT authentication with 8-day expiration
- Role-based access control (admin, user, camera, accident, etc.)
- Input validation with Pydantic models
- CORS configuration for cross-origin requests
- Never commit secrets or API keys

## Deployment and Infrastructure

### Docker Architecture (MANDATORY)
**Multi-environment setup with Traefik proxy:**

```yaml
# Required Docker services for development
services:
  db:              # PostgreSQL database (required)
  adminer:         # Database admin interface
  mailcatcher:     # Email testing service
  traefik:         # Reverse proxy with SSL

# Local development overrides
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d
```

**Container Strategy:**
- **Multi-stage builds** for production optimization
- **Environment-specific compose files** (dev, staging, prod)
- **Health checks** for all critical services
- **Traefik SSL automation** with Let's Encrypt

### CI/CD and Quality Assurance
**Required pipeline stages:**

```bash
# Quality gates that must pass
1. Code Quality:    Biome (frontend) + Ruff (backend)
2. Type Safety:     TypeScript strict + MyPy
3. Security:        Vulnerability scanning
4. Testing:         Playwright E2E + Pytest >80% coverage
5. Build:           Docker multi-stage builds
6. Deploy:          Blue-green deployment strategy
```

**Production Requirements:**
- **Minimum Infrastructure**: 2 CPU / 4GB RAM / SSD storage
- **SSL Certificates**: Automatic renewal with Let's Encrypt
- **Security Headers**: Traefik security middleware
- **Backup Strategy**: Daily database backups with 4-hour RTO
- **Monitoring**: Health checks, logging, and performance metrics

### File Upload Security (MANDATORY)
**Required validation patterns:**

```python
# Backend: Secure file upload handling
from app.core.security import validate_file_upload

@router.post("/upload-incident-image/")
async def upload_incident_image(
    file: UploadFile,
    current_user: CurrentUser,
    session: SessionDep,
) -> dict[str, str]:
    """Upload incident image with security validation."""
    # Required validations
    validate_file_upload(file, 
        allowed_extensions=['.jpg', '.jpeg', '.png', '.webp'],
        max_size_mb=5,
        scan_for_malware=True
    )
    
    # Process and store securely
    file_path = await store_incident_image(file, current_user.id)
    return {"file_url": file_path, "status": "uploaded"}
```

**Security Requirements:**
- File extension validation (images: jpg/png/webp, data: csv/json)
- Maximum file size limits (images: 5MB, CSV: 100MB)
- Malware scanning for uploaded files
- Secure file storage with access controls
- Input sanitization for all user data

## Special Configurations

### Geographic Data Handling
- WGS84 coordinate system for all location data
- Spatial queries for location-based searches
- Viewport-based data loading for performance
- Custom OpenStreetMap tile server for Jordan

### Environment Setup
- **Development**: Local backend/frontend + Docker for infrastructure
- **Docker services**: PostgreSQL, MongoDB, Traefik, map server
- **API client**: Auto-generated from OpenAPI schema
- **Hot reload**: Both frontend and backend support live updates

### Multi-language Support
- Arabic interface with Cairo, Amiri, and Tajawal fonts
- RTL layout system with LTR exceptions for technical content
- Mixed content handling (Arabic + English + numbers)
- Cultural considerations for traffic management UX

## Important File Locations
- `backend/app/core/config.py` - Application settings and environment variables
- `frontend/src/client/` - Auto-generated API client (regenerate after backend changes)
- `backend/app/models/models.py` - Database schema definitions
- `frontend/src/components/ui/` - Base RTL-aware UI components
- `backend/alembic/versions/` - Database migration files
- `frontend/src/styles/rtl.css` - RTL-specific style overrides

## Critical Development Checklist

### Before Starting Any Development
- [ ] **FastAPI Template Compliance**: Follow 100% template patterns for all backend code
- [ ] **Chakra UI v3**: Use compositional patterns, check official migration docs first
- [ ] **Service Environment**: Verify backend/frontend local, database in Docker
- [ ] **RTL Support**: Import RTL utilities and test with Arabic content
- [ ] **API Client**: Regenerate TypeScript client if backend changes made

### Before Committing Code
- [ ] **Code Quality**: Biome (frontend) and Ruff (backend) passing
- [ ] **Type Safety**: No `any` types, full Python annotations
- [ ] **Testing**: >80% coverage, E2E tests for UI changes
- [ ] **RTL Validation**: Arabic layouts working correctly
- [ ] **Security**: Input validation, no secrets in code
- [ ] **Performance**: Optimized queries, async patterns for heavy operations

### TMS Domain Considerations
- [ ] **Geographic Data**: WGS84 coordinates, spatial indexing
- [ ] **Real-time Features**: Proper polling intervals (ANPR: 5s, incidents: 30s)
- [ ] **Privacy Compliance**: ANPR data anonymization, audit logging
- [ ] **Camera Integration**: Role-based access controls
- [ ] **File Security**: Upload validation, size limits, malware scanning

### Production Readiness
- [ ] **Infrastructure**: Health checks, monitoring, backup strategy
- [ ] **Documentation**: OpenAPI spec updated, component patterns documented
- [ ] **Environment**: All secrets in environment variables
- [ ] **Deployment**: Multi-stage Docker builds, Traefik SSL configuration

When working on this codebase, always follow the established patterns, maintain RTL compatibility, ensure comprehensive testing, and prioritize security for traffic management data.