# AI Surveillance System

## Overview

The AI Surveillance System is a comprehensive backend feature designed to host and manage AI-powered surveillance capabilities within the Traffic Management System (TMS). This system provides infrastructure for AI model management, detection processing, alert handling, and analytics without implementing the actual AI functionality.

## Features

### 🤖 AI Model Management
- Register and manage multiple AI models
- Support for various detection types (person, vehicle, object, face, license plate, anomaly, crowd, fire, weapon, accident)
- Model versioning and configuration management
- Performance tracking and status monitoring

### 🔍 Detection Processing
- Store and manage AI detection results
- Support for bounding box coordinates and metadata
- Image and video path storage
- Confidence score tracking
- Geographic location data

### 🚨 Alert System
- Automated alert generation based on detections
- Severity levels (low, medium, high, critical)
- Alert acknowledgment workflow
- Action tracking and resolution status

### 📊 Analytics & Reporting
- Performance metrics for AI models
- Detection statistics and trends
- Camera performance monitoring
- Dashboard overview with key metrics

## Architecture

### Database Models

#### AI Models (`AIModels`)
Stores information about registered AI models:
- Model name, type, and version
- Accuracy and confidence thresholds
- Configuration parameters
- Status (active, inactive, training, error, maintenance)

#### AI Detections (`AIDetections`)
Records detection results from AI models:
- Camera and model references
- Detection type and confidence score
- Bounding box coordinates
- Metadata and file paths
- Processing timestamps

#### AI Alerts (`AIAlerts`)
Manages alerts generated from detections:
- Alert type and severity level
- Acknowledgment status and workflow
- Action taken and resolution tracking
- User assignment and timestamps

#### AI Analytics (`AIAnalytics`)
Stores aggregated performance data:
- Detection counts and accuracy rates
- False positive tracking
- Time period analysis
- Camera and model performance metrics

### API Endpoints

#### AI Models
```
GET    /api/v1/ai-surveillance/models              # List AI models
POST   /api/v1/ai-surveillance/models              # Create AI model
GET    /api/v1/ai-surveillance/models/{id}         # Get AI model
PUT    /api/v1/ai-surveillance/models/{id}         # Update AI model
DELETE /api/v1/ai-surveillance/models/{id}         # Delete AI model
GET    /api/v1/ai-surveillance/models/{id}/performance  # Get model performance
```

#### AI Detections
```
GET    /api/v1/ai-surveillance/detections          # List detections
POST   /api/v1/ai-surveillance/detections          # Create detection
GET    /api/v1/ai-surveillance/detections/{id}     # Get detection
PUT    /api/v1/ai-surveillance/detections/{id}     # Update detection
DELETE /api/v1/ai-surveillance/detections/{id}     # Delete detection
```

#### AI Alerts
```
GET    /api/v1/ai-surveillance/alerts              # List alerts
POST   /api/v1/ai-surveillance/alerts              # Create alert
GET    /api/v1/ai-surveillance/alerts/{id}         # Get alert
PUT    /api/v1/ai-surveillance/alerts/{id}         # Update alert
PATCH  /api/v1/ai-surveillance/alerts/{id}/acknowledge  # Acknowledge alert
DELETE /api/v1/ai-surveillance/alerts/{id}         # Delete alert
```

#### Analytics & Dashboard
```
GET    /api/v1/ai-surveillance/analytics           # List analytics
POST   /api/v1/ai-surveillance/analytics           # Create analytics
GET    /api/v1/ai-surveillance/dashboard           # Get dashboard overview
```

## Usage Examples

### 1. Register an AI Model

```python
import requests

# Create a new AI model
model_data = {
    "name": "YOLOv8 Vehicle Detection",
    "ai_type": "vehicle",
    "version": "v8.0.1",
    "description": "Advanced vehicle detection model for traffic monitoring",
    "accuracy": 0.92,
    "confidence_threshold": 0.7,
    "is_enabled": True,
    "config": {
        "input_size": [640, 640],
        "classes": ["car", "truck", "bus", "motorcycle"],
        "preprocessing": "normalize"
    }
}

response = requests.post(
    "http://localhost:8000/api/v1/ai-surveillance/models",
    json=model_data,
    headers={"Authorization": "Bearer YOUR_TOKEN"}
)

model = response.json()
print(f"Created model: {model['id']}")
```

### 2. Record a Detection

```python
# Record a detection result
detection_data = {
    "camera_id": "camera-uuid-here",
    "ai_model_id": "model-uuid-here",
    "detection_type": "vehicle",
    "confidence_score": 0.85,
    "bounding_box": {
        "x": 100,
        "y": 150,
        "width": 200,
        "height": 120
    },
    "detection_metadata": {
        "vehicle_type": "car",
        "color": "blue",
        "license_plate": "ABC123"
    },
    "image_path": "/storage/detections/2025-01-27/detection_001.jpg",
    "frame_timestamp": "2025-01-27T10:30:00Z",
    "location": {
        "latitude": 24.7136,
        "longitude": 46.6753
    }
}

response = requests.post(
    "http://localhost:8000/api/v1/ai-surveillance/detections",
    json=detection_data,
    headers={"Authorization": "Bearer YOUR_TOKEN"}
)

detection = response.json()
print(f"Recorded detection: {detection['id']}")
```

### 3. Create an Alert

```python
# Create an alert from a detection
alert_data = {
    "detection_id": "detection-uuid-here",
    "ai_model_id": "model-uuid-here",
    "camera_id": "camera-uuid-here",
    "alert_type": "vehicle",
    "severity": "medium",
    "title": "Unauthorized Vehicle Detected",
    "description": "Vehicle detected in restricted area during off-hours"
}

response = requests.post(
    "http://localhost:8000/api/v1/ai-surveillance/alerts",
    json=alert_data,
    headers={"Authorization": "Bearer YOUR_TOKEN"}
)

alert = response.json()
print(f"Created alert: {alert['id']}")
```

### 4. Acknowledge an Alert

```python
# Acknowledge an alert
response = requests.patch(
    f"http://localhost:8000/api/v1/ai-surveillance/alerts/{alert_id}/acknowledge",
    params={"action_taken": "Security team dispatched to investigate"},
    headers={"Authorization": "Bearer YOUR_TOKEN"}
)

result = response.json()
print(result["message"])
```

### 5. Get Dashboard Overview

```python
# Get surveillance dashboard
response = requests.get(
    "http://localhost:8000/api/v1/ai-surveillance/dashboard",
    headers={"Authorization": "Bearer YOUR_TOKEN"}
)

dashboard = response.json()
print(f"Active models: {dashboard['total_active_models']}")
print(f"Cameras monitored: {dashboard['total_cameras_monitored']}")
print(f"Detections today: {dashboard['total_detections_today']}")
print(f"Unacknowledged alerts: {dashboard['unacknowledged_alerts']}")
```

## Filtering and Querying

### Filter Detections
```python
# Get detections with filters
params = {
    "camera_id": "camera-uuid",
    "detection_type": "vehicle",
    "min_confidence": 0.8,
    "start_date": "2025-01-27T00:00:00Z",
    "end_date": "2025-01-27T23:59:59Z",
    "limit": 50
}

response = requests.get(
    "http://localhost:8000/api/v1/ai-surveillance/detections",
    params=params,
    headers={"Authorization": "Bearer YOUR_TOKEN"}
)

detections = response.json()
```

### Filter AI Models
```python
# Get AI models with filters
params = {
    "ai_type": "vehicle",
    "status": "active",
    "is_enabled": True,
    "limit": 20
}

response = requests.get(
    "http://localhost:8000/api/v1/ai-surveillance/models",
    params=params,
    headers={"Authorization": "Bearer YOUR_TOKEN"}
)

models = response.json()
```

### Filter Alerts
```python
# Get unacknowledged critical alerts
params = {
    "severity": "critical",
    "is_acknowledged": False,
    "limit": 20
}

response = requests.get(
    "http://localhost:8000/api/v1/ai-surveillance/alerts",
    params=params,
    headers={"Authorization": "Bearer YOUR_TOKEN"}
)

alerts = response.json()
```

## Security and Permissions

### Role-Based Access Control
The AI surveillance system implements role-based access control:

- **Superuser**: Full access to all AI surveillance features
- **Admin**: Full access to all AI surveillance features
- **AI Surveillance**: Dedicated role for AI surveillance operators
- **Other roles**: No access to AI surveillance endpoints

### Permission Check
All endpoints include permission validation:
```python
def check_ai_surveillance_permissions(current_user: CurrentUser) -> None:
    """Check if user has AI surveillance permissions."""
    if not (current_user.is_superuser or 
            current_user.role in [UserRole.admin, UserRole.ai_surveillance]):
        raise HTTPException(status_code=403, detail="Not enough permissions")
```

## Database Migration

To set up the AI surveillance tables, run the migration:

```bash
# Navigate to backend directory
cd backend

# Run the migration
alembic upgrade head
```

The migration creates the following tables:
- `aimodels` - AI model registry
- `aidetections` - Detection results
- `aialerts` - Alert management
- `aianalytics` - Performance analytics

## Integration Points

### Camera System Integration
The AI surveillance system integrates with the existing camera management:
- Links detections to specific cameras
- Tracks camera performance metrics
- Monitors camera coverage areas

### User Management Integration
- Uses existing user authentication system
- Leverages role-based permissions
- Tracks user actions for audit trails

### Alert Integration
- Can integrate with existing notification systems
- Supports workflow management
- Provides audit trails for compliance

## Future Enhancements

### Planned Features
1. **Real-time Processing**: WebSocket support for live detection streaming
2. **Advanced Analytics**: Machine learning insights and trend analysis
3. **Integration APIs**: Webhooks and external system integrations
4. **Mobile Support**: Mobile app APIs for field operations
5. **Reporting**: Automated report generation and scheduling

### Extensibility
The system is designed to be extensible:
- Plugin architecture for custom AI models
- Configurable alert rules and workflows
- Custom metadata schemas for different detection types
- Integration with external AI services

## Troubleshooting

### Common Issues

1. **Permission Denied**: Ensure user has `ai_surveillance` role or admin privileges
2. **Foreign Key Errors**: Verify camera and model IDs exist before creating detections
3. **Migration Issues**: Run `alembic upgrade head` to apply database changes

### Logging
The system provides comprehensive logging for debugging:
- API request/response logging
- Database operation logging
- Error tracking and stack traces

### Performance Monitoring
Monitor system performance using:
- Database query performance
- API response times
- Memory usage for large detection datasets

## Support

For technical support or feature requests related to the AI surveillance system:
1. Check the API documentation at `/docs` endpoint
2. Review the database schema in the migration files
3. Examine the model definitions in `backend/app/models/models.py`
4. Test endpoints using the interactive API documentation 