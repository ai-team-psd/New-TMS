# Traffic Management System (TMS) - AI Copilot Instructions

## Project Architecture

This is a comprehensive **Arabic-first Traffic Management System** with:
- **Backend**: FastAPI + SQLModel + PostgreSQL + Alembic migrations
- **Frontend**: React + TypeScript + Vite + Chakra UI v3 with RTL support
- **Infrastructure**: Docker Compose + Traefik + OpenStreetMap tile server
- **Domain**: Traffic monitoring, accident reporting, CCTV surveillance, ANPR, AI detection

## Essential Development Workflows

### Backend Development (Python)
```bash
cd backend
uv sync && source .venv/bin/activate    # Setup environment
fastapi run --reload app/main.py        # Dev server (:8000)
alembic revision --autogenerate -m "..."  # Create migration
alembic upgrade head                     # Apply migrations
bash ./scripts/test.sh                  # Run tests with coverage
```

### Frontend Development (TypeScript)
```bash
cd frontend
npm install && npm run dev              # Dev server (:5173)
npm run generate-client                 # Generate API client from OpenAPI
biome check --apply-unsafe --no-errors-on-unmatched --files-ignore-unknown=true ./  # Lint/format
```

### Full Stack Operations
```bash
docker compose watch                    # Hot-reload development
./scripts/generate-client.sh           # Regenerate TypeScript API client
```

## Critical Patterns & Conventions

### Arabic/RTL Support (Frontend)
- **Always use `useRTL()` hook** for directional layouts:
```typescript
const { getTextAlign, getMarginStart, isRTL } = useRTL()
// Apply: textAlign={getTextAlign()}, style={getMarginStart("16px")}
```
- **Arabic content is primary** - all UI text should be in Arabic
- **Cairo/Tajawal fonts** are pre-configured for Arabic typography

### API Integration Pattern
- **Generated TypeScript client** in `frontend/src/client/` from OpenAPI
- **TanStack Query hooks** in `frontend/src/hooks/` with consistent naming:
```typescript
// Pattern: use[Domain] hook
export const useAccidents = (options?: UseAccidentsOptions) => {
  const { data: accidents, isLoading: isLoadingAccidents, error: AccidentsError } = useQuery({
    queryKey: ["accidents"],
    queryFn: () => AccidentsService.readAccidents(),
    enabled: options?.enabled ?? true,
  })
  return { accidents, isLoadingAccidents, AccidentsError }
}
```

### Backend API Structure
- **Domain-based routes** in `backend/app/api/routes/` (accidents.py, cameras.py, etc.)
- **FastAPI dependency injection** pattern:
```python
@router.get("/", response_model=AccidentsPublic)
def read_accidents(
    session: SessionDep, 
    current_user: CurrentUser, 
    skip: int = 0, 
    limit: int = 100
) -> Any:
```
- **SQLModel models** in `backend/app/models/models.py` with Create/Update/Public variants

### Component Organization
- **Domain-based components** in `frontend/src/components/`: Accidents/, Cctv/, Map/, RoadStatus/, AISurveillance/
- **Chakra UI v3 compositional patterns**:
```typescript
// Use new composition API, not deprecated components
<Card.Root>
  <Card.Body>
    <Accordion.Root>
      <Accordion.Item>
        <Accordion.ItemTrigger />
        <Accordion.ItemContent />
```

### Map Integration (React Leaflet)
- **Custom tile server**: `http://localhost:88/tile/{z}/{x}/{y}.png`
- **Domain-specific markers**: Camera positions, accident locations, traffic sensors
- **State-based filtering**: `stateFilter` prop controls which data layer to display
- **Mock data fallbacks** for weather/maintenance when real APIs unavailable

## Testing Requirements

### Backend (Pytest)
- **Mandatory location**: `backend/app/tests/` with subdirectories:
  - `test_api/` - Endpoint tests
  - `test_models/` - SQLModel tests  
  - `test_integration/` - Workflow tests
- **Run with**: `cd backend && pytest --cov=app --cov-report=html`

### Frontend (Playwright)
- **E2E tests**: `frontend/tests/` directory
- **Run with**: `cd frontend && npx playwright test --headed`

## Data Flow Architecture

1. **PostgreSQL** → SQLModel models → FastAPI routes → OpenAPI spec
2. **OpenAPI spec** → Generated TypeScript client → TanStack Query hooks → React components
3. **All data** (including ANPR/AI surveillance) stored in PostgreSQL via SQLModel
4. **Background tasks** in `backend/app/tasks.py` for data processing
5. **Real-time updates** via periodic refetch intervals in Query hooks

## Development Gotchas

- **Always regenerate API client** after backend model changes: `source backend/.venv/bin/activate && ./scripts/generate-client.sh`
- **RTL layout issues**: Use `useRTL()` helpers, never hardcode left/right values
- **Chakra UI v3 breaking changes**: Use compositional components, avoid deprecated ones
- **Database migrations**: Always create via `alembic revision --autogenerate` 
- **Single database**: All data (traffic, ANPR, AI surveillance) unified in PostgreSQL
- **Arabic fonts**: Ensure Cairo/Tajawal are loaded for proper text rendering
- **Mock data**: Weather/maintenance use fallback data when `stateFilter` matches

## Key Files for Understanding
- `frontend/src/hooks/useRTL.ts` - RTL layout management
- `backend/app/api/deps.py` - FastAPI dependency injection
- `frontend/src/components/Map/MapComponent.tsx` - Complex state management example
- `backend/app/models/models.py` - SQLModel patterns
- `.cursorrules` & `CLAUDE.md` - Extended development guidelines
