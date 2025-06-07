# Google Maps Routes API Technical Guide

## Overview

The Google Maps Routes API is the next-generation routing service that replaces the legacy Directions API and Distance Matrix API (both moved to Legacy status on March 1, 2025). This API provides enhanced routing capabilities with improved performance, accuracy, and advanced features for high-volume traffic management systems.

## Table of Contents

- [API Limits and Quotas](#api-limits-and-quotas)
- [Pricing Structure](#pricing-structure)
- [Traffic Analysis Capabilities](#traffic-analysis-capabilities)
- [Optimization Strategies](#optimization-strategies)
- [Implementation Best Practices](#implementation-best-practices)
- [Migration from Legacy APIs](#migration-from-legacy-apis)
- [Cost Optimization](#cost-optimization)

## API Limits and Quotas

### Compute Routes Limits

| Limit Type | Value | Description |
|------------|-------|-------------|
| **Rate Limit** | 3,000 QPM | Queries per minute |
| **Max Waypoints** | 25 | Maximum intermediate waypoints per request |
| **Request Timeout** | 30 seconds | Maximum request processing time |

### Compute Route Matrix Limits

| Limit Type | Value | Description |
|------------|-------|-------------|
| **Rate Limit** | 3,000 EPM | Elements per minute (origins × destinations) |
| **Max Origins/Destinations** | 50 each | When using place IDs or addresses |
| **Max Elements (TRAFFIC_AWARE_OPTIMAL)** | 100 | Total elements per request |
| **Max Elements (TRANSIT)** | 100 | Total elements per request |
| **Max Elements (Standard)** | **625** | **Maximum elements per request** |

### Key Calculation

```
Elements = Origins × Destinations
Example: 25 origins × 25 destinations = 625 elements (maximum)
```

## Pricing Structure

### SKU Categories

The Routes API uses three pricing tiers based on features used:

#### Essentials ($5.00 per 1,000 requests)
- **Free Tier**: 10,000 requests/month
- **Features**: Basic routing, up to 10 waypoints
- **Use Case**: Simple route calculations without advanced features

#### Pro ($10.00 per 1,000 requests)
- **Free Tier**: 5,000 requests/month
- **Features**: Traffic-aware routing, advanced waypoint optimization
- **Triggers**: `TRAFFIC_AWARE`, `TRAFFIC_AWARE_OPTIMAL`, 11+ waypoints

#### Enterprise ($15.00 per 1,000 requests)
- **Free Tier**: 1,000 requests/month
- **Features**: Two-wheeler routing, premium optimizations
- **Triggers**: Two-wheel vehicle mode, enterprise-level features

### Volume Discounts

| Monthly Volume | Discount Rate |
|----------------|---------------|
| 0 - 100,000 | Base rate |
| 100,001 - 500,000 | 20% discount |
| 500,001 - 1,000,000 | 40% discount |
| 1,000,001 - 5,000,000 | 70% discount |
| 5,000,000+ | 85% discount |

### 2025 Pricing Changes

- **Legacy Credit Removal**: $200 monthly credit discontinued
- **New Free Tiers**: Category-specific free monthly calls
- **Enhanced Discounts**: Up to 80% savings for high-volume users
- **Automatic Discounts**: Volume discounts applied automatically

## Traffic Analysis Capabilities

### Traffic Awareness Levels

#### TRAFFIC_UNAWARE (Default)
```json
{
  "routingPreference": "TRAFFIC_UNAWARE"
}
```
- **Latency**: Lowest (fastest response)
- **Accuracy**: Based on historical averages
- **Use Case**: When speed > accuracy
- **Billing**: Essentials tier

#### TRAFFIC_AWARE
```json
{
  "routingPreference": "TRAFFIC_AWARE",
  "departureTime": "2024-12-20T15:00:00Z"
}
```
- **Latency**: Moderate
- **Accuracy**: Real-time traffic with optimizations
- **Use Case**: Balanced accuracy and performance
- **Billing**: Pro tier

#### TRAFFIC_AWARE_OPTIMAL
```json
{
  "routingPreference": "TRAFFIC_AWARE_OPTIMAL",
  "departureTime": "2024-12-20T15:00:00Z"
}
```
- **Latency**: Highest (most thorough)
- **Accuracy**: Maximum (equivalent to Google Maps app)
- **Use Case**: When accuracy is critical
- **Billing**: Pro tier
- **Matrix Limit**: 100 elements maximum

### Traffic Data Response

```json
{
  "duration": "1800s",
  "staticDuration": "1500s",
  "travelAdvisory": {
    "speedReadingIntervals": [
      {
        "startPolylinePointIndex": 0,
        "endPolylinePointIndex": 24,
        "speed": "NORMAL"
      },
      {
        "startPolylinePointIndex": 24,
        "endPolylinePointIndex": 25,
        "speed": "SLOW"
      }
    ]
  }
}
```

### Traffic Conditions Classification

| Speed Level | Description | Visual Indicator |
|-------------|-------------|------------------|
| **NORMAL** | No congestion, normal flow | Green |
| **SLOW** | Light to moderate congestion | Yellow |
| **TRAFFIC_JAM** | Heavy congestion | Red |

## Optimization Strategies

### 1. Request Optimization

#### Field Masking
```http
X-Goog-FieldMask: routes.duration,routes.distanceMeters,routes.polyline.encodedPolyline
```

**Benefits**:
- Reduced response size
- Faster processing
- Lower bandwidth usage

#### Batch Processing
```json
{
  "origins": [
    {"waypoint": {"location": {"latLng": {"latitude": 37.7749, "longitude": -122.4194}}}},
    {"waypoint": {"location": {"latLng": {"latitude": 37.7849, "longitude": -122.4094}}}}
  ],
  "destinations": [
    {"waypoint": {"location": {"latLng": {"latitude": 37.7949, "longitude": -122.3994}}}},
    {"waypoint": {"location": {"latLng": {"latitude": 37.8049, "longitude": -122.3894}}}}
  ]
}
```

### 2. Caching Strategies

#### Route Caching
- **Cache Duration**: 15-30 minutes for traffic-aware routes
- **Cache Key**: Origin + Destination + Travel Mode + Departure Time
- **Invalidation**: Time-based or traffic condition changes

#### Matrix Caching
- **Strategy**: Cache common origin-destination pairs
- **Update Frequency**: Every 10-15 minutes during peak hours
- **Storage**: Redis or similar in-memory cache

### 3. Rate Limit Management

```javascript
// Rate limiting implementation
class RouteAPIManager {
  constructor() {
    this.requestQueue = [];
    this.rateLimiter = new RateLimiter(3000, 60000); // 3000 requests per minute
  }
  
  async makeRequest(requestData) {
    await this.rateLimiter.waitForToken();
    return this.executeRequest(requestData);
  }
}
```

## Implementation Best Practices

### 1. High-Volume Traffic Systems

#### Request Batching
```json
{
  "origins": [/* up to 50 origins */],
  "destinations": [/* up to 50 destinations */],
  "travelMode": "DRIVE",
  "routingPreference": "TRAFFIC_AWARE"
}
```

#### Parallel Processing
```javascript
// Process multiple route matrices in parallel
const routePromises = originBatches.map(batch => 
  computeRouteMatrix(batch, destinations)
);
const results = await Promise.all(routePromises);
```

### 2. Error Handling

```javascript
async function robustRouteRequest(requestData, maxRetries = 3) {
  for (let attempt = 1; attempt <= maxRetries; attempt++) {
    try {
      return await routesAPI.computeRoutes(requestData);
    } catch (error) {
      if (error.status === 429) { // Rate limit
        await delay(Math.pow(2, attempt) * 1000); // Exponential backoff
      } else if (error.status >= 500) { // Server error
        await delay(1000 * attempt);
      } else {
        throw error; // Client error, don't retry
      }
    }
  }
  throw new Error(`Failed after ${maxRetries} attempts`);
}
```

### 3. Performance Monitoring

```javascript
// Monitor API performance
class RouteAPIMonitor {
  trackRequest(requestType, responseTime, elementCount) {
    this.metrics.push({
      type: requestType,
      responseTime,
      elementCount,
      timestamp: Date.now(),
      costTier: this.determineCostTier(requestType)
    });
  }
  
  getPerformanceReport() {
    return {
      averageResponseTime: this.calculateAverage('responseTime'),
      requestsPerMinute: this.calculateRPM(),
      costBreakdown: this.calculateCostBreakdown()
    };
  }
}
```

## Migration from Legacy APIs

### Directions API → Compute Routes

#### Legacy Request
```http
GET https://maps.googleapis.com/maps/api/directions/json?
origin=37.7749,-122.4194&
destination=37.7849,-122.4094&
key=YOUR_API_KEY
```

#### New Routes API Request
```http
POST https://routes.googleapis.com/directions/v2:computeRoutes
Content-Type: application/json
X-Goog-Api-Key: YOUR_API_KEY
X-Goog-FieldMask: routes.duration,routes.distanceMeters,routes.polyline

{
  "origin": {
    "location": {
      "latLng": {
        "latitude": 37.7749,
        "longitude": -122.4194
      }
    }
  },
  "destination": {
    "location": {
      "latLng": {
        "latitude": 37.7849,
        "longitude": -122.4094
      }
    }
  },
  "travelMode": "DRIVE"
}
```

### Distance Matrix API → Compute Route Matrix

#### Legacy Request
```http
GET https://maps.googleapis.com/maps/api/distancematrix/json?
origins=37.7749,-122.4194|37.7849,-122.4094&
destinations=37.7949,-122.3994|37.8049,-122.3894&
key=YOUR_API_KEY
```

#### New Routes API Request
```http
POST https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix
Content-Type: application/json
X-Goog-Api-Key: YOUR_API_KEY
X-Goog-FieldMask: originIndex,destinationIndex,duration,distanceMeters

{
  "origins": [
    {"waypoint": {"location": {"latLng": {"latitude": 37.7749, "longitude": -122.4194}}}},
    {"waypoint": {"location": {"latLng": {"latitude": 37.7849, "longitude": -122.4094}}}}
  ],
  "destinations": [
    {"waypoint": {"location": {"latLng": {"latitude": 37.7949, "longitude": -122.3994}}}},
    {"waypoint": {"location": {"latLng": {"latitude": 37.8049, "longitude": -122.3894}}}}
  ],
  "travelMode": "DRIVE"
}
```

### Migration Checklist

- [ ] **Update API endpoints** to Routes API v2
- [ ] **Implement field masking** for optimal performance
- [ ] **Update request/response parsing** logic
- [ ] **Test traffic-aware features** if needed
- [ ] **Monitor billing changes** with new pricing tiers
- [ ] **Update rate limiting** to new quotas
- [ ] **Implement error handling** for new response format

## Cost Optimization

### 1. Smart Field Selection

```javascript
// Minimal field mask for basic routing
const basicFields = "routes.duration,routes.distanceMeters";

// Extended field mask for detailed analysis
const detailedFields = "routes.duration,routes.distanceMeters,routes.polyline,routes.legs,routes.travelAdvisory";

// Choose based on use case
const fieldMask = needsTrafficData ? detailedFields : basicFields;
```

### 2. Intelligent Caching

```javascript
class IntelligentRouteCache {
  shouldCache(request, response) {
    // Cache longer for non-traffic routes
    if (request.routingPreference === 'TRAFFIC_UNAWARE') {
      return { ttl: 3600 }; // 1 hour
    }
    
    // Shorter cache for traffic-aware routes
    if (request.routingPreference === 'TRAFFIC_AWARE') {
      return { ttl: 900 }; // 15 minutes
    }
    
    // Very short cache for optimal routes
    return { ttl: 300 }; // 5 minutes
  }
}
```

### 3. Request Optimization

```javascript
// Optimize matrix requests to stay within limits
function optimizeMatrixRequest(origins, destinations) {
  const maxElements = 625;
  const currentElements = origins.length * destinations.length;
  
  if (currentElements > maxElements) {
    // Split into multiple requests
    return splitMatrixRequest(origins, destinations, maxElements);
  }
  
  return [{ origins, destinations }];
}

function splitMatrixRequest(origins, destinations, maxElements) {
  const batches = [];
  const maxOrigins = Math.floor(Math.sqrt(maxElements));
  
  for (let i = 0; i < origins.length; i += maxOrigins) {
    const originBatch = origins.slice(i, i + maxOrigins);
    const maxDestinations = Math.floor(maxElements / originBatch.length);
    
    for (let j = 0; j < destinations.length; j += maxDestinations) {
      const destinationBatch = destinations.slice(j, j + maxDestinations);
      batches.push({
        origins: originBatch,
        destinations: destinationBatch
      });
    }
  }
  
  return batches;
}
```

### 4. Cost Monitoring

```javascript
class CostTracker {
  constructor() {
    this.dailyCosts = new Map();
    this.monthlyBudget = 10000; // $10,000 monthly budget
  }
  
  trackRequest(requestType, elementCount = 1) {
    const cost = this.calculateCost(requestType, elementCount);
    const today = new Date().toISOString().split('T')[0];
    
    this.dailyCosts.set(today, 
      (this.dailyCosts.get(today) || 0) + cost
    );
    
    this.checkBudgetAlert();
  }
  
  calculateCost(requestType, elementCount) {
    const pricing = {
      'ESSENTIALS': 0.005,
      'PRO': 0.010,
      'ENTERPRISE': 0.015
    };
    
    return pricing[requestType] * elementCount;
  }
  
  checkBudgetAlert() {
    const monthlySpend = this.getMonthlySpend();
    if (monthlySpend > this.monthlyBudget * 0.8) {
      this.sendBudgetAlert(monthlySpend);
    }
  }
}
```

## Advanced Features

### 1. Two-Wheeler Routing

```json
{
  "origin": {"location": {"latLng": {"latitude": 37.7749, "longitude": -122.4194}}},
  "destination": {"location": {"latLng": {"latitude": 37.7849, "longitude": -122.4094}}},
  "travelMode": "TWO_WHEELER",
  "routingPreference": "TRAFFIC_AWARE"
}
```

**Benefits for Traffic Systems**:
- Motorcycle and scooter routing
- Lane filtering considerations
- Parking accessibility
- Emergency vehicle routing

### 2. Traffic-Aware Polylines

```json
{
  "polylineEncoding": "ENCODED_POLYLINE",
  "polylineQuality": "HIGH_QUALITY",
  "includeSpeedReadingIntervals": true
}
```

**Use Cases**:
- Real-time traffic visualization
- Congestion analysis
- Route optimization
- Driver guidance systems

### 3. Toll Information

```json
{
  "tollInfo": {
    "estimatedPrice": [
      {
        "currencyCode": "USD",
        "units": "5",
        "nanos": 500000000
      }
    ]
  }
}
```

## Security and Authentication

### API Key Management

```javascript
// Secure API key handling
class SecureAPIManager {
  constructor() {
    this.apiKey = process.env.GOOGLE_MAPS_API_KEY;
    this.keyRotationSchedule = 90; // days
  }
  
  getHeaders() {
    return {
      'X-Goog-Api-Key': this.apiKey,
      'Content-Type': 'application/json',
      'X-Goog-User-Project': process.env.GOOGLE_CLOUD_PROJECT_ID
    };
  }
  
  // Implement key rotation logic
  rotateAPIKey() {
    // Implementation for automatic key rotation
  }
}
```

### Rate Limiting and Quotas

```javascript
// Implement quota management
class QuotaManager {
  constructor() {
    this.dailyQuota = 100000; // requests per day
    this.currentUsage = 0;
    this.resetTime = this.getNextMidnight();
  }
  
  async checkQuota() {
    if (Date.now() > this.resetTime) {
      this.resetDailyQuota();
    }
    
    if (this.currentUsage >= this.dailyQuota) {
      throw new Error('Daily quota exceeded');
    }
    
    this.currentUsage++;
  }
}
```

## Monitoring and Analytics

### Performance Metrics

```javascript
// Track key performance indicators
const metrics = {
  responseTime: [], // API response times
  successRate: 0,   // Request success percentage
  errorRate: 0,     // Request error percentage
  costPerRequest: 0, // Average cost per request
  trafficAccuracy: 0 // Traffic prediction accuracy
};

// Monitor API health
function monitorAPIHealth() {
  setInterval(() => {
    const healthCheck = {
      avgResponseTime: calculateAverage(metrics.responseTime),
      successRate: metrics.successRate,
      dailyCost: calculateDailyCost(),
      quotaUsage: getQuotaUsage()
    };
    
    logMetrics(healthCheck);
    
    if (healthCheck.avgResponseTime > 5000) { // 5 seconds
      alertSlowResponse();
    }
  }, 60000); // Check every minute
}
```

## Troubleshooting Guide

### Common Issues and Solutions

#### 1. Rate Limit Exceeded (429 Error)
```javascript
// Implement exponential backoff
async function handleRateLimit(error, attempt = 1) {
  if (error.status === 429 && attempt <= 3) {
    const delay = Math.pow(2, attempt) * 1000;
    await new Promise(resolve => setTimeout(resolve, delay));
    return retryRequest(attempt + 1);
  }
  throw error;
}
```

#### 2. Matrix Size Exceeded
```javascript
// Automatically split large matrices
function validateMatrixSize(origins, destinations) {
  const elements = origins.length * destinations.length;
  if (elements > 625) {
    return splitIntoSmallerMatrices(origins, destinations);
  }
  return [{ origins, destinations }];
}
```

#### 3. Traffic Data Unavailable
```javascript
// Fallback to non-traffic routing
async function requestWithFallback(requestData) {
  try {
    return await routesAPI.computeRoutes(requestData);
  } catch (error) {
    if (error.message.includes('traffic data unavailable')) {
      // Fallback to TRAFFIC_UNAWARE
      const fallbackRequest = {
        ...requestData,
        routingPreference: 'TRAFFIC_UNAWARE'
      };
      return await routesAPI.computeRoutes(fallbackRequest);
    }
    throw error;
  }
}
```

## Conclusion

The Google Maps Routes API provides powerful capabilities for high-volume traffic management systems with its enhanced performance, detailed traffic analysis, and flexible pricing structure. Key takeaways:

- **Maximum 625 elements** per Route Matrix request
- **3,000 QPM/EPM** rate limits for optimal performance
- **Three-tier pricing** with automatic volume discounts
- **Advanced traffic analysis** with real-time data
- **Migration required** from legacy APIs by March 2025

For traffic management systems, focus on:
1. Implementing intelligent caching strategies
2. Using appropriate traffic awareness levels
3. Optimizing field selection for cost efficiency
4. Monitoring performance and costs continuously
5. Planning migration from legacy APIs

This comprehensive approach ensures optimal performance, cost-effectiveness, and reliability for mission-critical traffic management applications.