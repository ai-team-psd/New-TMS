import type { RoadsPublic } from "../client"

// Types for analytics data
export interface TrafficDataPoint {
  timestamp: string
  date: Date
  hour: number
  dayOfWeek: number
  carCount: number
  predictedCount?: number
  confidence?: number
}

export interface RoadTrafficData {
  roadId: string
  roadName: string
  roadType: 'highway' | 'city' | 'residential'
  historical: TrafficDataPoint[]
  predictions: TrafficDataPoint[]
  peakHours: { hour: number; averageCount: number }[]
  weeklyPattern: { day: string; averageCount: number }[]
}

export interface AnalyticsOverview {
  totalRoads: number
  averageDailyTraffic: number
  peakTrafficTime: string
  trafficTrend: 'increasing' | 'decreasing' | 'stable'
  predictionAccuracy: number
  busyRoads: Array<{
    roadName: string
    averageTraffic: number
    growth: number
  }>
}

// Generate realistic traffic patterns based on road type and time
const generateTrafficPattern = (
  roadType: 'highway' | 'city' | 'residential',
  hour: number,
  dayOfWeek: number
): number => {
  // Validate inputs
  if (isNaN(hour) || hour < 0 || hour > 23) hour = 12
  if (isNaN(dayOfWeek) || dayOfWeek < 0 || dayOfWeek > 6) dayOfWeek = 1
  
  let baseTraffic: number
  
  // Base traffic levels by road type
  switch (roadType) {
    case 'highway':
      baseTraffic = 800
      break
    case 'city':
      baseTraffic = 400
      break
    case 'residential':
      baseTraffic = 150
      break
    default:
      baseTraffic = 400
  }

  // Rush hour multipliers
  let hourMultiplier = 1
  if (hour >= 7 && hour <= 9) {
    hourMultiplier = roadType === 'residential' ? 2.2 : 2.8 // Morning rush
  } else if (hour >= 17 && hour <= 19) {
    hourMultiplier = roadType === 'residential' ? 2.5 : 3.0 // Evening rush
  } else if (hour >= 12 && hour <= 14) {
    hourMultiplier = roadType === 'city' ? 1.8 : 1.3 // Lunch hour
  } else if (hour >= 22 || hour <= 5) {
    hourMultiplier = 0.2 // Night time
  } else if (hour >= 10 && hour <= 11) {
    hourMultiplier = 1.4 // Mid-morning
  } else if (hour >= 15 && hour <= 16) {
    hourMultiplier = 1.6 // Mid-afternoon
  }

  // Day of week multipliers (0 = Sunday, 6 = Saturday)
  let dayMultiplier = 1
  if (dayOfWeek === 5 || dayOfWeek === 6) { // Friday/Saturday
    dayMultiplier = 0.7
  } else if (dayOfWeek === 1) { // Monday
    dayMultiplier = 1.1
  }

  // Add some randomness
  const randomFactor = 0.8 + Math.random() * 0.4 // ±20% variation
  
  const result = Math.floor(baseTraffic * hourMultiplier * dayMultiplier * randomFactor)
  return Math.max(1, result) // Ensure minimum 1 vehicle
}

// Simple linear regression for trend analysis
const calculateTrend = (data: number[]): number => {
  if (!data || data.length === 0) return 0
  
  const n = data.length
  const x = Array.from({ length: n }, (_, i) => i)
  const xSum = x.reduce((sum, val) => sum + val, 0)
  const ySum = data.reduce((sum, val) => sum + val, 0)
  const xySum = x.reduce((sum, val, i) => sum + val * data[i], 0)
  const xSquareSum = x.reduce((sum, val) => sum + val * val, 0)
  
  const denominator = n * xSquareSum - xSum * xSum
  if (denominator === 0) return 0
  
  const slope = (n * xySum - xSum * ySum) / denominator
  return isNaN(slope) ? 0 : slope
}

// Generate historical traffic data for a road
export const generateRoadHistoricalData = (
  road: RoadsPublic,
  daysBack: number = 30
): TrafficDataPoint[] => {
  const data: TrafficDataPoint[] = []
  const now = new Date()
  
  // Determine road type from road name (simple heuristic)
  let roadType: 'highway' | 'city' | 'residential' = 'city'
  if (road.road_name.includes('طريق سريع') || road.road_name.includes('Highway')) {
    roadType = 'highway'
  } else if (road.road_name.includes('حي') || road.road_name.includes('سكني')) {
    roadType = 'residential'
  }

  for (let day = daysBack; day >= 0; day--) {
    const date = new Date(now)
    date.setDate(date.getDate() - day)
    
    for (let hour = 0; hour < 24; hour++) {
      const timestamp = new Date(date)
      timestamp.setHours(hour, 0, 0, 0)
      
      data.push({
        timestamp: timestamp.toISOString(),
        date: timestamp,
        hour,
        dayOfWeek: timestamp.getDay(),
        carCount: generateTrafficPattern(roadType, hour, timestamp.getDay())
      })
    }
  }
  
  return data
}

// Generate predictions based on historical patterns
export const generateTrafficPredictions = (
  historicalData: TrafficDataPoint[],
  hoursAhead: number = 168 // 1 week
): TrafficDataPoint[] => {
  if (!historicalData || historicalData.length === 0) return []
  
  const predictions: TrafficDataPoint[] = []
  const now = new Date()
  
  // Calculate hourly patterns from historical data
  const hourlyPatterns: { [key: number]: number[] } = {}
  const weekdayPatterns: { [key: number]: number[] } = {}
  
  historicalData.forEach(point => {
    if (!isNaN(point.carCount) && isFinite(point.carCount)) {
      if (!hourlyPatterns[point.hour]) hourlyPatterns[point.hour] = []
      if (!weekdayPatterns[point.dayOfWeek]) weekdayPatterns[point.dayOfWeek] = []
      
      hourlyPatterns[point.hour].push(point.carCount)
      weekdayPatterns[point.dayOfWeek].push(point.carCount)
    }
  })
  
  // Calculate averages
  const hourlyAverages: { [key: number]: number } = {}
  const weekdayAverages: { [key: number]: number } = {}
  
  Object.keys(hourlyPatterns).forEach(hour => {
    const values = hourlyPatterns[Number(hour)]
    if (values.length > 0) {
      hourlyAverages[Number(hour)] = values.reduce((sum, val) => sum + val, 0) / values.length
    }
  })
  
  Object.keys(weekdayPatterns).forEach(day => {
    const values = weekdayPatterns[Number(day)]
    if (values.length > 0) {
      weekdayAverages[Number(day)] = values.reduce((sum, val) => sum + val, 0) / values.length
    }
  })

  // Calculate overall trend - use only recent data with valid values
  const recentValues = historicalData
    .slice(-168) // Last week
    .map(p => p.carCount)
    .filter(val => !isNaN(val) && isFinite(val))
  
  const trend = recentValues.length > 0 ? calculateTrend(recentValues) : 0
  
  // Generate predictions
  for (let i = 1; i <= hoursAhead; i++) {
    const futureDate = new Date(now.getTime() + i * 60 * 60 * 1000)
    const hour = futureDate.getHours()
    const dayOfWeek = futureDate.getDay()
    
    // Base prediction from patterns
    const hourlyBase = hourlyAverages[hour] || 100
    const weekdayBase = weekdayAverages[dayOfWeek] || 100
    const basePredict = (hourlyBase + weekdayBase) / 2
    
    // Apply trend (small influence)
    const trendAdjustment = trend * i * 0.1
    
    // Add confidence interval (decreases over time)
    const confidence = Math.max(0.95 - (i / hoursAhead) * 0.3, 0.65)
    
    // Add some randomness for realism
    const randomness = (Math.random() - 0.5) * basePredict * 0.1
    
    const predictedValue = Math.max(1, Math.floor(basePredict + trendAdjustment + randomness))
    const basePredictValue = Math.max(1, Math.floor(basePredict + trendAdjustment))
    
    predictions.push({
      timestamp: futureDate.toISOString(),
      date: futureDate,
      hour,
      dayOfWeek,
      carCount: predictedValue,
      predictedCount: basePredictValue,
      confidence: Math.max(0.5, Math.min(1, confidence))
    })
  }
  
  return predictions
}

// Generate peak hours analysis
export const generatePeakHours = (historicalData: TrafficDataPoint[]): 
  { hour: number; averageCount: number }[] => {
  const hourlyData: { [key: number]: number[] } = {}
  
  historicalData.forEach(point => {
    if (!hourlyData[point.hour]) hourlyData[point.hour] = []
    hourlyData[point.hour].push(point.carCount)
  })
  
  const peakHours = Object.keys(hourlyData).map(hour => ({
    hour: Number(hour),
    averageCount: Math.round(
      hourlyData[Number(hour)].reduce((sum, count) => sum + count, 0) / 
      hourlyData[Number(hour)].length
    )
  })).sort((a, b) => a.hour - b.hour)
  
  return peakHours
}

// Generate weekly patterns
export const generateWeeklyPattern = (historicalData: TrafficDataPoint[]): 
  { day: string; averageCount: number }[] => {
  const dayNames = ['الأحد', 'الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت']
  const weeklyData: { [key: number]: number[] } = {}
  
  historicalData.forEach(point => {
    if (!weeklyData[point.dayOfWeek]) weeklyData[point.dayOfWeek] = []
    weeklyData[point.dayOfWeek].push(point.carCount)
  })
  
  const weeklyPattern = Object.keys(weeklyData).map(dayNum => ({
    day: dayNames[Number(dayNum)],
    averageCount: Math.round(
      weeklyData[Number(dayNum)].reduce((sum, count) => sum + count, 0) / 
      weeklyData[Number(dayNum)].length
    )
  }))
  
  // Sort by day of week (Sunday = 0)
  return dayNames.map(dayName => 
    weeklyPattern.find(p => p.day === dayName) || { day: dayName, averageCount: 0 }
  )
}

// Generate complete road traffic data
export const generateRoadTrafficData = (road: RoadsPublic): RoadTrafficData => {
  const historical = generateRoadHistoricalData(road, 30)
  const predictions = generateTrafficPredictions(historical, 168)
  const peakHours = generatePeakHours(historical)
  const weeklyPattern = generateWeeklyPattern(historical)
  
  // Determine road type
  let roadType: 'highway' | 'city' | 'residential' = 'city'
  if (road.road_name.includes('طريق سريع') || road.road_name.includes('Highway')) {
    roadType = 'highway'
  } else if (road.road_name.includes('حي') || road.road_name.includes('سكني')) {
    roadType = 'residential'
  }
  
  return {
    roadId: road.id,
    roadName: road.road_name,
    roadType,
    historical,
    predictions,
    peakHours,
    weeklyPattern
  }
}

// Generate analytics overview
export const generateAnalyticsOverview = (roadsData: RoadTrafficData[]): AnalyticsOverview => {
  const totalRoads = roadsData.length
  
  // Calculate average daily traffic
  const allDailyAverages = roadsData.map(road => {
    const dailyTotals = road.historical
      .reduce((acc, point, index) => {
        const dayIndex = Math.floor(index / 24)
        if (!acc[dayIndex]) acc[dayIndex] = 0
        acc[dayIndex] += point.carCount
        return acc
      }, [] as number[])
    
    return dailyTotals.reduce((sum, total) => sum + total, 0) / dailyTotals.length
  })
  
  const averageDailyTraffic = Math.round(
    allDailyAverages.reduce((sum, avg) => sum + avg, 0) / allDailyAverages.length
  )
  
  // Find peak traffic time across all roads
  const globalPeakHours: { [key: number]: number } = {}
  roadsData.forEach(road => {
    road.peakHours.forEach(peak => {
      if (!globalPeakHours[peak.hour]) globalPeakHours[peak.hour] = 0
      globalPeakHours[peak.hour] += peak.averageCount
    })
  })
  
  const peakHour = Object.keys(globalPeakHours).reduce((a, b) => 
    globalPeakHours[Number(a)] > globalPeakHours[Number(b)] ? a : b
  )
  
  const peakTrafficTime = `${peakHour}:00`
  
  // Calculate traffic trend (simplified)
  const recentWeekAvg = roadsData.reduce((sum, road) => {
    const recentData = road.historical.slice(-168) // Last week
    const avg = recentData.reduce((s, p) => s + p.carCount, 0) / recentData.length
    return sum + avg
  }, 0) / roadsData.length
  
  const previousWeekAvg = roadsData.reduce((sum, road) => {
    const previousData = road.historical.slice(-336, -168) // Week before last
    const avg = previousData.reduce((s, p) => s + p.carCount, 0) / previousData.length
    return sum + avg
  }, 0) / roadsData.length
  
  const trendPercent = ((recentWeekAvg - previousWeekAvg) / previousWeekAvg) * 100
  let trafficTrend: 'increasing' | 'decreasing' | 'stable' = 'stable'
  if (trendPercent > 5) trafficTrend = 'increasing'
  else if (trendPercent < -5) trafficTrend = 'decreasing'
  
  // Mock prediction accuracy (would be calculated from actual vs predicted in real system)
  const predictionAccuracy = 0.85 + Math.random() * 0.1
  
  // Find busiest roads
  const busyRoads = roadsData
    .map(road => {
      const averageTraffic = Math.round(
        road.historical.reduce((sum, p) => sum + p.carCount, 0) / road.historical.length
      )
      
      // Calculate growth from first half vs second half of data
      const halfPoint = Math.floor(road.historical.length / 2)
      const firstHalf = road.historical.slice(0, halfPoint)
      const secondHalf = road.historical.slice(halfPoint)
      
      const firstHalfAvg = firstHalf.reduce((sum, p) => sum + p.carCount, 0) / firstHalf.length
      const secondHalfAvg = secondHalf.reduce((sum, p) => sum + p.carCount, 0) / secondHalf.length
      
      const growth = Math.round(((secondHalfAvg - firstHalfAvg) / firstHalfAvg) * 100)
      
      return {
        roadName: road.roadName,
        averageTraffic,
        growth
      }
    })
    .sort((a, b) => b.averageTraffic - a.averageTraffic)
    .slice(0, 5)
  
  return {
    totalRoads,
    averageDailyTraffic,
    peakTrafficTime,
    trafficTrend,
    predictionAccuracy: Math.round(predictionAccuracy * 100) / 100,
    busyRoads
  }
}
