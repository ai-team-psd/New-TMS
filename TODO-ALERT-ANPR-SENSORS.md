# TODO: ANPR Sensors Alert System Implementation

## Overview
Implement an intelligent alert system that monitors ANPR sensor data to detect vehicles of interest based on:
- Vehicle need flags (`veh_need = True`)
- Configurable vehicle classes (`veh_class` matching alert rules)
- Real-time sensor detection from ANPRData table
- Superuser-configurable alert rules

## Phase 1: Database Models & Schema

### 1.1 Alert Configuration Models
- [ ] **AlertRuleBase** - Base model for alert configuration rules
  - `rule_name`: str - Name of the alert rule
  - `description`: str - Description of the rule
  - `is_active`: bool - Whether rule is active
  - `alert_priority`: enum (low, medium, high, critical)
  - `vehicle_classes`: list[str] - Vehicle classes to monitor
  - `check_veh_need`: bool - Whether to check veh_need flag
  - `alert_message_template`: str - Template for alert messages
  - `notification_channels`: list[str] - How to notify (email, sms, dashboard)

- [ ] **AlertRule** - Database table model
  - Inherit from AlertRuleBase
  - Add standard fields (id, created_at, updated_at)
  - Add relationship to User (created_by)

- [ ] **AlertRulePublic/Create/Update** - API schemas

### 1.2 Alert Instance Models
- [ ] **ANPRAlertBase** - Base model for generated alerts
  - `alert_rule_id`: uuid - Reference to AlertRule
  - `anpr_data_id`: uuid - Reference to ANPRData detection
  - `vehicle_id`: uuid - Reference to Vehicles table
  - `camera_number`: int - Camera that detected vehicle
  - `plate_number`: str - Detected plate number
  - `alert_type`: enum (veh_need, veh_class, both)
  - `alert_priority`: enum - Priority level
  - `alert_message`: str - Generated alert message
  - `is_acknowledged`: bool - Whether alert is acknowledged
  - `acknowledged_by`: uuid - User who acknowledged
  - `acknowledged_at`: datetime - When acknowledged
  - `detection_timestamp`: datetime - When vehicle was detected
  - `location_data`: dict - Camera location info
  - `vehicle_metadata`: dict - Vehicle details snapshot

- [ ] **ANPRAlert** - Database table model
  - Inherit from ANPRAlertBase
  - Add standard fields (id, created_at, updated_at)
  - Add relationships to AlertRule, ANPRData, Vehicles, User

- [ ] **ANPRAlertPublic/Create/Update** - API schemas

### 1.3 Alert Statistics Models
- [ ] **AlertStatistics** - Model for analytics
  - `total_alerts_today`: int
  - `alerts_by_priority`: dict
  - `alerts_by_camera`: dict
  - `alerts_by_vehicle_class`: dict
  - `response_time_avg`: float
  - `acknowledgment_rate`: float

### 1.4 Database Migration
- [ ] Create Alembic migration script
- [ ] Add indexes for performance:
  - `ANPRAlert.detection_timestamp`
  - `ANPRAlert.camera_number`
  - `ANPRAlert.is_acknowledged`
  - `AlertRule.is_active`
  - `AlertRule.vehicle_classes` (if using PostgreSQL arrays)

## Phase 2: Backend Alert Processing Engine

### 2.1 Alert Processing Service
- [ ] **AlertProcessor** class in `backend/app/services/alert_processor.py`
  - `process_anpr_detection(anpr_data: ANPRData)` - Main processing method
  - `match_vehicle_by_plate(plate_number: str)` - Find vehicle in database
    - **IMPORTANT**: ANPRData has `plate_number` field (e.g., '39-22814')
    - **IMPORTANT**: Vehicles has TWO plate fields: `plat_num_extid` and `plat_num`
    - **CRITICAL**: Must concatenate vehicle plate fields with '-' for matching:
      - `WHERE CONCAT(plat_num_extid, '-', plat_num) = anpr_data.plate_number`
      - Example: plat_num_extid='39' + '-' + plat_num='22814' = '39-22814'
    - Consider case-insensitive matching: `WHERE LOWER(CONCAT(plat_num_extid, '-', plat_num)) = LOWER(anpr_data.plate_number)`
    - Handle edge cases: NULL values, empty strings, missing components
    - Consider fuzzy matching for OCR errors in plate recognition
  - `evaluate_alert_rules(vehicle: Vehicles, anpr_data: ANPRData)` - Check rules
  - `generate_alert(rule: AlertRule, vehicle: Vehicles, anpr_data: ANPRData)` - Create alert
  - `send_notifications(alert: ANPRAlert)` - Send notifications

### 2.2 Background Task System
- [ ] **Background task** in `backend/app/tasks.py`
  - `process_new_anpr_detections()` - Periodic task to check new ANPR data
  - `cleanup_old_alerts()` - Archive old alerts
  - `generate_alert_statistics()` - Update daily statistics

### 2.3 Real-time Processing
- [ ] **FastAPI long polling endpoints** for real-time alert updates
  - Long polling endpoint with configurable timeout
  - Alert state synchronization with React frontend
  - Efficient polling with timestamp-based incremental updates

### 2.4 Notification System
- [ ] **Dashboard notifications** (real-time)
- [ ] **Notification templates** with variable substitution
- [ ] **In-app toast notifications** for new alerts
- [ ] **Alert badge counters** in navigation

## Phase 3: API Endpoints

### 3.1 Alert Rules Management (Admin Only)
- [ ] **POST /api/v1/alert-rules/** - Create new alert rule
- [ ] **GET /api/v1/alert-rules/** - List all alert rules
- [ ] **GET /api/v1/alert-rules/{id}** - Get specific alert rule
- [ ] **PUT /api/v1/alert-rules/{id}** - Update alert rule
- [ ] **DELETE /api/v1/alert-rules/{id}** - Delete alert rule
- [ ] **POST /api/v1/alert-rules/{id}/toggle** - Enable/disable rule

### 3.2 Alerts Management
- [ ] **GET /api/v1/anpr-alerts/** - List alerts (with filters)
  - Query parameters: `priority`, `acknowledged`, `camera_number`, `date_range`
- [ ] **GET /api/v1/anpr-alerts/{id}** - Get specific alert
- [ ] **POST /api/v1/anpr-alerts/{id}/acknowledge** - Acknowledge alert
- [ ] **POST /api/v1/anpr-alerts/bulk-acknowledge** - Bulk acknowledge alerts
- [ ] **GET /api/v1/anpr-alerts/statistics** - Get alert statistics
- [ ] **GET /api/v1/anpr-alerts/export** - Export alerts to CSV

### 3.3 Vehicle Classes Management
- [ ] **GET /api/v1/vehicle-classes/** - Get all unique vehicle classes
- [ ] **GET /api/v1/vehicle-classes/statistics** - Get vehicle class statistics

### 3.4 Real-time Endpoints
- [ ] **GET /api/v1/alerts/poll** - Long polling endpoint for alert updates
  - Query parameters: `timeout`, `last_update`, `types`, `priorities`
  - Returns new alerts or empty response after timeout
- [ ] **GET /api/v1/alerts/count** - Get unacknowledged alert count
- [ ] **GET /api/v1/alerts/latest** - Get latest alerts since timestamp
- [ ] **GET /api/v1/alerts/heartbeat** - Connection health check for polling

## Phase 4: Frontend Components

### 4.1 Alert Dashboard
- [ ] **AlertDashboard** component in `frontend/src/components/Alerts/`
  - Real-time alert feed
  - Alert statistics cards
  - Filter and search functionality
  - Acknowledge/dismiss actions

### 4.2 Alert Configuration (Admin)
- [ ] **AlertRulesManager** component
  - Create/edit/delete alert rules
  - Vehicle class selector with autocomplete
  - Rule testing functionality
  - Rule activation/deactivation

### 4.3 Alert Details
- [ ] **AlertDetails** component
  - Full alert information display
  - Vehicle details integration
  - Camera location on map
  - Alert history and acknowledgments

### 4.4 Alert Notifications
- [ ] **AlertNotification** component
  - Toast notifications for new alerts
  - Sound notifications (configurable)
  - Desktop notifications (with permission)

### 4.5 Alert List & Management
- [ ] **AlertList** component
  - Paginated alert table
  - Bulk actions (acknowledge, export)
  - Advanced filtering and sorting
  - Real-time updates

## Phase 5: Frontend Integration

### 5.1 Routes
- [x] **Existing route**: `frontend/src/routes/_layout/anpr.tsx` - ANPR main page
- [ ] **Update existing ANPR route** to include alerts functionality
  - Add alerts dashboard section to existing ANPR page
  - Add alert management components to ANPR layout
- [ ] **Add new alert-specific routes** (if needed):
  - `alert-rules.tsx` - Alert rules management (admin only) 
  - `alert-details.$id.tsx` - Individual alert details modal/page

### 5.2 API Hooks
- [ ] **useAlerts** hook in `frontend/src/hooks/`
  - `useAlerts()` - List alerts with filters
  - `useAlert(id)` - Get specific alert
  - `useAcknowledgeAlert()` - Acknowledge alert mutation
  - `useAlertStatistics()` - Get alert statistics

- [ ] **useAlertRules** hook
  - `useAlertRules()` - List alert rules
  - `useCreateAlertRule()` - Create rule mutation
  - `useUpdateAlertRule()` - Update rule mutation
  - `useDeleteAlertRule()` - Delete rule mutation

### 5.3 Real-time Integration
- [ ] **useAlertPolling** hook
  - Long polling implementation with React Query
  - Configurable polling intervals and timeouts
  - Alert state synchronization and caching
  - Connection management and retry logic
  - Automatic reconnection on failure
  - Efficient polling with timestamp-based updates

### 5.4 Navigation Updates
- [ ] Add alerts navigation item to sidebar
- [ ] Add alert badge/counter for unacknowledged alerts
- [ ] Add quick alert access in header

## Phase 6: Testing

### 6.1 Backend Tests
- [ ] **Unit tests** in `backend/app/tests/`
  - `test_alert_processor.py` - Alert processing logic
    - **CRITICAL**: Test plate number matching with concatenated format:
      - Test matching '39-22814' against plat_num_extid='39' + plat_num='22814'
      - Test case-insensitive matching
      - Test edge cases: NULL values, empty strings, missing components
      - Test OCR errors and fuzzy matching scenarios
  - `test_alert_rules.py` - Alert rule validation
  - `test_alert_api.py` - API endpoint tests
  - `test_alert_notifications.py` - Dashboard notification system tests
  - `test_alert_polling.py` - Long polling endpoint tests

### 6.2 Integration Tests
- [ ] **End-to-end alert flow** tests
  - Create ANPR data → Generate alert → Acknowledge alert
  - **CRITICAL**: Test with realistic plate number format:
    - Create test vehicle with plat_num_extid='39' and plat_num='22814'
    - Create ANPR data with plate_number='39-22814'
    - Verify alert is generated correctly
    - Test with different plate formats and edge cases
  - Alert rule configuration → Alert triggering
  - Real-time notification testing

### 6.3 Frontend Tests
- [ ] **Component tests** in `frontend/tests/`
  - `alert-dashboard.spec.ts` - Dashboard functionality
  - `alert-rules-manager.spec.ts` - Rules management
  - `alert-notifications.spec.ts` - Notification system
  - `alert-polling.spec.ts` - Long polling functionality and error handling

### 6.4 Performance Tests
- [ ] **Load testing** for alert processing
- [ ] **Long polling endpoint** stress testing
- [ ] **Database performance** with large alert volumes
- [ ] **React Query cache** performance testing
- [ ] **Polling timeout** and **connection handling** performance

## Phase 7: Security & Permissions

### 7.1 Access Control
- [ ] **Role-based permissions**
  - Admin: Full alert rules management
  - User: View alerts, acknowledge own alerts
  - Viewer: Read-only access to alerts

### 7.2 Data Privacy
- [ ] **Alert data retention** policies
- [ ] **Personal data protection** in alerts
- [ ] **Audit logging** for alert actions

### 7.3 Rate Limiting
- [ ] **API rate limiting** for alert endpoints
- [ ] **Long polling frequency** limits to prevent abuse
- [ ] **Concurrent polling connections** limits per user
- [ ] **Notification rate limiting** to prevent spam
- [ ] **Polling timeout** restrictions for resource management

## Phase 8: Performance & Optimization

### 8.1 Database Optimization
- [ ] **Database indexes** for alert queries
- [ ] **Partitioning** for large alert tables
- [ ] **Query optimization** for real-time processing

### 8.2 Caching Strategy
- [ ] **Alert rules caching** (in-memory with `@lru_cache` decorator)
  - Small dataset (~10-100 rules), changes infrequently
  - Cache invalidation on rule updates
  - Perfect for in-memory caching
- [ ] **Vehicle lookup optimization** (DATABASE-FIRST approach)
  - **NO in-memory caching** for vehicles (too large dataset, frequent changes)
  - **Rely on PostgreSQL indexes** for fast lookups (expression indexes on plate concatenation)
  - **Connection pooling** for efficient database access
  - **Query optimization** with proper WHERE clauses
- [ ] **Alert statistics caching** (in-memory with TTL)
  - Dashboard statistics (counts, charts)
  - TTL: 5-10 minutes for acceptable freshness
  - Cache key: user_id + date_range for personalized stats

### 8.3 Background Processing
- [ ] **APScheduler integration** for alert processing (no Redis needed)
- [ ] **Asyncio tasks** for real-time ANPR processing
- [ ] **Batch processing** for high-volume periods
- [ ] **Error handling** and retry logic with exponential backoff
- [ ] **Background task monitoring** and health checks

## Phase 9: Monitoring & Logging

### 9.1 System Monitoring
- [ ] **Alert processing metrics**
  - Processing time per alert
  - Queue length monitoring
  - Error rates and types

### 9.2 Business Metrics
- [ ] **Alert effectiveness tracking**
  - False positive rates
  - Response times
  - Acknowledgment rates

### 9.3 Logging
- [ ] **Structured logging** for alert events
- [ ] **Alert processing audit trail**
- [ ] **Performance logging** for optimization

## Phase 10: Documentation & Deployment

### 10.1 API Documentation
- [ ] **OpenAPI schema** updates
- [ ] **Endpoint documentation** with examples
- [ ] **Long polling API** documentation
- [ ] **Real-time integration** examples with React Query
- [ ] **Polling timeout** and **error handling** documentation

### 10.2 User Documentation
- [ ] **Alert system user guide**
- [ ] **Admin configuration guide**
- [ ] **Troubleshooting guide**

### 10.3 Deployment
- [ ] **Environment variables** for alert configuration
- [ ] **Docker configuration** updates
- [ ] **Production deployment** checklist

## Phase 11: Additional Features (Future)

### 11.1 Advanced Analytics
- [ ] **Machine learning** for alert pattern detection
- [ ] **Predictive analytics** for vehicle behavior
- [ ] **Alert clustering** and correlation

### 11.2 Integration Features
- [ ] **External system integration** (police databases)
- [ ] **Mobile app notifications**
- [ ] **Reporting dashboard** for management

### 11.3 Enhanced Notifications
- [ ] **Custom notification channels**
- [ ] **Escalation rules** for unacknowledged alerts
- [ ] **Scheduled reporting** for alert summaries

## Implementation Notes

### Database Considerations
- Use PostgreSQL arrays for vehicle_classes in alert rules
- Implement proper indexing for high-volume ANPR data
- Consider partitioning alerts table by date for performance
- **CRITICAL**: Add database indexes for vehicle plate matching performance:
  - **Primary Index**: Expression index on concatenated plate number:
    - `CREATE INDEX idx_vehicles_full_plate ON vehicles ((plat_num_extid || '-' || plat_num));`
  - **Case-insensitive Index**: For case-insensitive matching:
    - `CREATE INDEX idx_vehicles_full_plate_lower ON vehicles (LOWER(plat_num_extid || '-' || plat_num));`
  - **Individual field indexes** (for fallback queries):
    - `CREATE INDEX idx_vehicles_plat_num_extid ON vehicles (plat_num_extid);`
    - `CREATE INDEX idx_vehicles_plat_num ON vehicles (plat_num);`
  - **Partial indexes** for non-NULL values:
    - `CREATE INDEX idx_vehicles_full_plate_not_null ON vehicles ((plat_num_extid || '-' || plat_num)) WHERE plat_num_extid IS NOT NULL AND plat_num IS NOT NULL;`

### Real-time Processing
- Use Long Polling for real-time updates with efficient resource usage
- Implement proper error handling and retry logic for connections
- Use React Query for efficient polling and caching
- Use in-memory state management for real-time updates (no external pub/sub needed)
- **FastAPI + React Long Polling Approach**:
  - FastAPI: Create long polling endpoint with configurable timeout (30-60 seconds)
  - React: Use `useQuery` with custom polling hook for long polling requests
  - Implement heartbeat mechanism for connection health monitoring
  - Use React Query's `invalidateQueries` for immediate updates after user actions
  - Handle connection failures gracefully with exponential backoff
  - Optimize polling with timestamp-based incremental updates

### Scalability
- Design for high-volume ANPR data processing
- Implement proper queuing for alert processing
- Consider microservices architecture for large deployments

### Testing Strategy
- Mock external dependencies (SMS, email services)
- Use factory patterns for test data generation
- Implement proper cleanup for test databases

### Security
- Validate all inputs to prevent injection attacks
- Implement proper authentication for long polling endpoints
- Encrypt sensitive data in alerts (if required)
- Prevent polling abuse with rate limiting and timeout controls
- Implement proper session management for long-running polling connections
- Use HTTPS for all polling endpoints to prevent data interception

## Success Metrics
- Alert processing time < 5 seconds
- 99.9% uptime for alert system
- Zero false negatives for critical alerts
- User satisfaction > 95% for alert relevance
- Response time improvement > 50% with alerts 

## Tools and Services Required for Implementation

### Backend Development Stack

#### 1. **Python Framework & Libraries**
- **FastAPI** - Main web framework for API development
- **SQLModel** - Database ORM and schema validation
- **Pydantic** - Data validation and parsing
- **Alembic** - Database migrations
- **psycopg2** or **asyncpg** - PostgreSQL database drivers
- **python-multipart** - Form data handling
- **python-jose** - JWT token handling
- **passlib** - Password hashing
- **bcrypt** - Password encryption
- **uvicorn** - ASGI server for FastAPI
- **pytest** - Testing framework
- **pytest-asyncio** - Async testing support
- **httpx** - HTTP client for testing

#### 2. **Database & Storage**
- **PostgreSQL 15+** - Primary database
  - Extensions needed: `pg_trgm` (for fuzzy text matching)
  - Indexes: Expression indexes for plate number concatenation
- **File Storage** - Local filesystem or cloud storage for logs

#### 3. **Background Processing**
- **APScheduler** - Python job scheduler (lightweight alternative to Celery)
- **asyncio** - Built-in async task management
- **Threading** - For background alert processing

#### 4. **Caching & Performance**
- **Python dict/LRU cache** - In-memory caching for alert rules
- **functools.lru_cache** - Built-in Python caching decorator
- **Custom TTL cache** - Time-based cache invalidation

### Frontend Development Stack

#### 1. **React Framework & Libraries**
- **React 18+** - Frontend framework
- **TypeScript** - Type-safe JavaScript
- **Vite** - Build tool and dev server
- **React Router (TanStack Router)** - Client-side routing
- **React Query (TanStack Query)** - Server state management
- **React Hook Form** - Form handling
- **Zod** - Schema validation
- **Zustand** - Client state management

#### 2. **UI Components & Styling**
- **Chakra UI v3** - Component library
- **RTL Support** - Right-to-left layout support
- **Custom CSS** - RTL-specific styling
- **React Icons** - Icon library

#### 3. **Testing & Quality**
- **Playwright** - End-to-end testing
- **Biome** - Linting and formatting
- **TypeScript Compiler** - Type checking

### Development Tools

#### 1. **API Development**
- **OpenAPI/Swagger** - API documentation
- **Postman/Insomnia** - API testing
- **openapi-typescript** - Generate TypeScript types from OpenAPI

#### 2. **Development Environment**
- **Docker** - Containerization (for PostgreSQL)
- **Docker Compose** - Multi-service orchestration
- **VS Code/Cursor** - IDE
- **Git** - Version control

#### 3. **Code Quality**
- **Pre-commit hooks** - Code quality enforcement
- **mypy** - Python type checking
- **ruff** - Python linting/formatting
- **Black** - Python code formatting

### Production/Deployment Stack

#### 1. **Web Server & Proxy**
- **Nginx** - Reverse proxy and static file serving
- **Gunicorn** - WSGI server for FastAPI
- **Traefik** - Load balancer and SSL termination (if using Docker)

#### 2. **Database & Monitoring**
- **PostgreSQL** - Production database
- **Database connection pooling** - pgbouncer or built-in FastAPI pooling
- **Log aggregation** - ELK stack or simple file logging

#### 3. **Security & SSL**
- **Let's Encrypt** - SSL certificates
- **JWT tokens** - Authentication
- **CORS configuration** - Cross-origin resource sharing

### Third-Party Services (Optional)

#### 1. **Notifications**
- **Email service** - SMTP server (Gmail, SendGrid, etc.)
- **SMS service** - Twilio, AWS SNS (if SMS alerts needed)
- **Push notifications** - Firebase Cloud Messaging (for mobile)

#### 2. **Monitoring & Analytics**
- **Application monitoring** - Custom logging or APM tools
- **Database monitoring** - Built-in PostgreSQL statistics
- **Error tracking** - Sentry (optional)

### Infrastructure Requirements

#### 1. **Hardware/Cloud Resources**
- **CPU**: 2+ cores for backend processing
- **RAM**: 4GB+ for database and application
- **Storage**: SSD for database performance
- **Network**: High-speed internet for real-time processing

#### 2. **Operating System**
- **Linux** - Ubuntu 20.04+ or CentOS 8+
- **Docker** - For containerized deployment
- **Python 3.11+** - Runtime environment
- **Node.js 18+** - Frontend build tools

### Implementation Timeline Tools

#### 1. **Phase 1-3: Backend Development (2-3 weeks)**
- PostgreSQL setup and migrations
- FastAPI application structure
- Database models and API endpoints
- Alert processing engine
- Background task system

#### 2. **Phase 4-5: Frontend Development (2-3 weeks)**
- React components and hooks
- Real-time polling implementation
- RTL interface adaptation
- API integration

#### 3. **Phase 6-8: Testing & Optimization (1-2 weeks)**
- Unit and integration tests
- Performance optimization
- Security hardening
- Load testing

#### 4. **Phase 9-10: Deployment & Documentation (1 week)**
- Production deployment
- Documentation and user guides
- Monitoring setup

### Cost Considerations

#### 1. **Free/Open Source Tools**
- All development frameworks and libraries
- PostgreSQL database
- Testing frameworks
- Git version control

#### 2. **Potential Costs**
- **Cloud hosting** - $20-100/month depending on traffic
- **Domain and SSL** - $10-20/year
- **External services** - SMS/email services if needed
- **Monitoring tools** - Optional paid services

### Key Integration Points

#### 1. **Existing TMS System**
- **Database integration** - Connect to existing Vehicles and ANPRData tables
- **Authentication** - Use existing user management system
- **UI integration** - Add to existing ANPR page layout

#### 2. **Data Flow**
- **ANPR Detection** → **Alert Processing** → **Database Storage** → **Real-time Updates** → **Frontend Display**
- **User Actions** → **API Calls** → **Database Updates** → **Cache Invalidation** → **Frontend Refresh**

This comprehensive toolkit provides everything needed to implement the ANPR Alert System without requiring external services like Redis, making it more lightweight and easier to maintain. 