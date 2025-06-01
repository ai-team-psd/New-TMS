# AI Surveillance Frontend Implementation

## Overview

The AI Surveillance frontend provides a comprehensive interface for managing and monitoring AI-powered surveillance systems. It integrates with the backend AI surveillance API to provide real-time monitoring, model management, detection tracking, and alert handling.

## Features

### 1. Dashboard
- **Real-time Metrics**: Active models, monitored cameras, daily detections, and alerts
- **System Health Monitoring**: Overall system health score with performance indicators
- **Recent Alerts**: Live feed of the latest alerts with severity indicators
- **Critical Alert Notifications**: Immediate notifications for critical system alerts

### 2. System Visualization
- **Enhanced Metrics Display**: Advanced metric cards with trend indicators and percentage visualizations
- **Comprehensive System Health**: Detailed health breakdown showing security, performance, stability, and accuracy
- **Detection Type Analysis**: Visual breakdown of different detection types with counts and percentages
- **Performance Metrics**: Real-time performance indicators including processing time, throughput, accuracy, and uptime
- **Visual Status Indicators**: Color-coded health scores and status badges
- **RTL-Optimized Charts**: All visualizations support Arabic RTL layout

### 3. AI Models Management
- **Model Listing**: View all AI models with status, type, and performance metrics
- **Model Creation**: Add new AI models with configuration options
- **Model Editing**: Update model parameters, thresholds, and settings
- **Model Status Control**: Enable/disable models and monitor their operational status
- **Search and Filtering**: Find models by name, type, or status

### 4. Detections Monitoring
- **Detection History**: View all AI detections with confidence scores
- **Real-time Updates**: Live feed of new detections as they occur
- **Filtering Options**: Filter by detection type, confidence level, time range
- **Detection Details**: View bounding boxes, metadata, and associated media

### 5. Alerts Management
- **Alert Dashboard**: Centralized view of all system alerts
- **Severity Classification**: Critical, high, medium, and low severity levels
- **Alert Acknowledgment**: Mark alerts as acknowledged with action notes
- **Alert Filtering**: Filter by severity, status, camera, or time range
- **Auto-resolution**: Support for automatically resolved alerts

## Technical Architecture

### Components Structure

```
frontend/src/
├── components/AISurveillance/
│   ├── AIDashboard.tsx          # Main dashboard component
│   ├── AIModels.tsx             # AI models management
│   ├── AISystemVisualization.tsx # Advanced system visualization
│   └── index.ts                 # Component exports
├── hooks/
│   └── useAISurveillance.ts     # API integration hook
└── routes/_layout/
    └── ai-cctv.tsx              # Main AI-CCTV page
```

### Key Components

#### 1. useAISurveillance Hook
Custom React hook that provides:
- **API Integration**: All AI surveillance API endpoints
- **State Management**: React Query for caching and synchronization
- **Error Handling**: Comprehensive error handling with user feedback
- **Real-time Updates**: Automatic data refreshing for live monitoring

```typescript
const { useDashboard, useModels, useDetections, useAlerts } = useAISurveillance()
```

#### 2. AIDashboard Component
Main dashboard providing:
- Statistics cards with key metrics
- System health visualization
- Recent alerts feed
- Critical alert notifications

#### 3. AIModels Component
Model management interface featuring:
- Grid layout of AI models
- Model creation and editing forms
- Status toggle controls
- Search and filtering capabilities

#### 4. AISystemVisualization Component
Advanced visualization interface providing:
- Enhanced metric cards with trend indicators and circular progress
- Comprehensive system health visualization with breakdown by category
- Detection type analysis with visual progress bars
- Performance metrics dashboard with key indicators
- Color-coded status indicators and health scores
- Full RTL support for Arabic interface

#### 5. Main AI-CCTV Page
Tabbed interface combining:
- Dashboard overview
- Advanced system visualization
- Models management
- Detections monitoring
- Alerts handling

## API Integration

### Endpoints Used

```typescript
// Dashboard data
GET /api/v1/ai-surveillance/dashboard

// Models management
GET /api/v1/ai-surveillance/models
POST /api/v1/ai-surveillance/models
PUT /api/v1/ai-surveillance/models/{id}
DELETE /api/v1/ai-surveillance/models/{id}

// Detections monitoring
GET /api/v1/ai-surveillance/detections

// Alerts management
GET /api/v1/ai-surveillance/alerts
PATCH /api/v1/ai-surveillance/alerts/{id}/acknowledge

// Performance metrics
GET /api/v1/ai-surveillance/models/{id}/performance
```

### Data Types

```typescript
interface AIModel {
  id: string
  name: string
  ai_type: string
  version: string
  description?: string
  accuracy?: number
  confidence_threshold: number
  is_enabled: boolean
  status: string
  config: Record<string, any>
  created_at: string
  updated_at: string
}

interface AIDetection {
  id: string
  camera_id: string
  ai_model_id: string
  detection_type: string
  confidence_score: number
  bounding_box?: Record<string, any>
  detection_metadata: Record<string, any>
  processed_at: string
  created_at: string
}

interface AIAlert {
  id: string
  detection_id: string
  ai_model_id: string
  camera_id: string
  alert_type: string
  severity: string
  title: string
  description?: string
  is_acknowledged: boolean
  acknowledged_by?: string
  acknowledged_at?: string
  created_at: string
  updated_at: string
}
```

## RTL Support

The AI surveillance interface fully supports RTL (Right-to-Left) layout for Arabic users:

- **Text Alignment**: All text properly aligned for Arabic reading
- **Layout Direction**: Components flow from right to left
- **Icon Positioning**: Icons positioned appropriately for RTL layout
- **Form Controls**: Input fields and controls aligned for RTL usage

## Real-time Features

### Auto-refresh
- Dashboard data refreshes every 30 seconds
- Real-time alert notifications
- Live detection feed updates

### Caching Strategy
- React Query for intelligent caching
- Background updates without UI blocking
- Optimistic updates for better UX

## Error Handling

### User-friendly Error Messages
- Arabic error messages for better accessibility
- Contextual error information
- Retry mechanisms for failed requests

### Fallback States
- Loading states with spinners
- Empty states with helpful guidance
- Error states with recovery options

## Performance Optimizations

### Efficient Rendering
- Memoized components to prevent unnecessary re-renders
- Virtualized lists for large datasets
- Lazy loading for heavy components

### Data Management
- Intelligent caching with React Query
- Background data synchronization
- Optimistic updates for immediate feedback

## Security Considerations

### Authentication
- JWT token-based authentication
- Automatic token refresh
- Secure API communication

### Authorization
- Role-based access control
- AI surveillance specific permissions
- Protected routes and components

## Usage Examples

### Basic Dashboard Usage

```typescript
import { AIDashboard } from '@/components/AISurveillance'

function MyDashboard() {
  return <AIDashboard />
}
```

### Model Management

```typescript
import { AIModels } from '@/components/AISurveillance'

function ModelManagement() {
  return <AIModels />
}
```

### System Visualization

```typescript
import { AISystemVisualization } from '@/components/AISurveillance'

function SystemVisualization() {
  return <AISystemVisualization />
}
```

### Custom Hook Usage

```typescript
import { useAISurveillance } from '@/hooks/useAISurveillance'

function CustomComponent() {
  const { useDashboard, useModels } = useAISurveillance()
  const { data: dashboard } = useDashboard()
  const { data: models } = useModels()
  
  // Use the data in your component
}
```

## Future Enhancements

### Planned Features
1. **Real-time Video Streaming**: Live camera feeds with AI overlay
2. **Advanced Analytics**: Detailed performance metrics and trends
3. **Custom Alert Rules**: User-defined alert conditions
4. **Export Functionality**: Data export for reports and analysis
5. **Mobile App**: Dedicated mobile interface for field operations

### Technical Improvements
1. **WebSocket Integration**: Real-time data streaming
2. **Progressive Web App**: Offline capabilities
3. **Advanced Caching**: Service worker implementation
4. **Performance Monitoring**: Real-time performance metrics

## Troubleshooting

### Common Issues

1. **API Connection Errors**
   - Check backend server status
   - Verify authentication tokens
   - Check network connectivity

2. **Data Not Loading**
   - Clear browser cache
   - Check API endpoint availability
   - Verify user permissions

3. **Real-time Updates Not Working**
   - Check auto-refresh settings
   - Verify WebSocket connections
   - Check browser console for errors

### Debug Mode
Enable debug mode by setting `DEBUG=true` in environment variables to see detailed API logs and performance metrics.

## Contributing

When contributing to the AI surveillance frontend:

1. Follow the established component patterns
2. Maintain RTL compatibility
3. Add comprehensive error handling
4. Include loading and empty states
5. Write TypeScript interfaces for all data
6. Add proper documentation for new features
7. Test with both Arabic and English interfaces

## Dependencies

### Core Dependencies
- React 18+ with TypeScript
- Chakra UI v3 for components
- React Query for state management
- React Router for navigation
- Lucide React for icons

### Development Dependencies
- Vite for build tooling
- Biome for linting and formatting
- TypeScript for type safety
- Playwright for E2E testing 