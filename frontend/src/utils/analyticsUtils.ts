import type { TrafficDataPoint } from './mockDataGenerators'

// Format numbers in Arabic numerals
export const formatArabicNumber = (num: number): string => {
  // Handle invalid numbers
  if (isNaN(num) || !isFinite(num)) {
    return '٠'
  }
  
  const arabicDigits = ['٠', '١', '٢', '٣', '٤', '٥', '٦', '٧', '٨', '٩']
  return Math.round(num).toString().replace(/\d/g, (digit) => arabicDigits[parseInt(digit)])
}

// Format time in Arabic format
export const formatArabicTime = (hour: number): string => {
  // Handle invalid hours
  if (isNaN(hour) || hour < 0 || hour > 23) {
    return '٠٠:٠٠ ص'
  }
  
  const period = hour >= 12 ? 'م' : 'ص'
  const displayHour = hour === 0 ? 12 : hour > 12 ? hour - 12 : hour
  return `${formatArabicNumber(displayHour)}:٠٠ ${period}`
}

// Format date in Arabic
export const formatArabicDate = (date: Date): string => {
  const arabicMonths = [
    'يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
    'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'
  ]
  
  const day = formatArabicNumber(date.getDate())
  const month = arabicMonths[date.getMonth()]
  const year = formatArabicNumber(date.getFullYear())
  
  return `${day} ${month} ${year}`
}

// Calculate moving average
export const calculateMovingAverage = (data: number[], windowSize: number): number[] => {
  const result: number[] = []
  
  for (let i = 0; i < data.length; i++) {
    const start = Math.max(0, i - Math.floor(windowSize / 2))
    const end = Math.min(data.length, i + Math.ceil(windowSize / 2))
    const window = data.slice(start, end)
    const average = window.reduce((sum, val) => sum + val, 0) / window.length
    result.push(Math.round(average))
  }
  
  return result
}

// Calculate percentage change
export const calculatePercentageChange = (oldValue: number, newValue: number): number => {
  if (oldValue === 0) return 0
  return Math.round(((newValue - oldValue) / oldValue) * 100)
}

// Find anomalies in traffic data
export const detectAnomalies = (data: TrafficDataPoint[]): TrafficDataPoint[] => {
  const values = data.map(point => point.carCount)
  const mean = values.reduce((sum, val) => sum + val, 0) / values.length
  const variance = values.reduce((sum, val) => sum + Math.pow(val - mean, 2), 0) / values.length
  const stdDev = Math.sqrt(variance)
  
  const threshold = 2 // 2 standard deviations
  
  return data.filter(point => 
    Math.abs(point.carCount - mean) > threshold * stdDev
  )
}

// Group data by hour
export const groupByHour = (data: TrafficDataPoint[]): { [hour: number]: TrafficDataPoint[] } => {
  return data.reduce((acc, point) => {
    if (!acc[point.hour]) acc[point.hour] = []
    acc[point.hour].push(point)
    return acc
  }, {} as { [hour: number]: TrafficDataPoint[] })
}

// Group data by day of week
export const groupByDayOfWeek = (data: TrafficDataPoint[]): { [day: number]: TrafficDataPoint[] } => {
  return data.reduce((acc, point) => {
    if (!acc[point.dayOfWeek]) acc[point.dayOfWeek] = []
    acc[point.dayOfWeek].push(point)
    return acc
  }, {} as { [day: number]: TrafficDataPoint[] })
}

// Calculate correlation between two data series
export const calculateCorrelation = (x: number[], y: number[]): number => {
  if (!x.length || !y.length || x.length !== y.length) return 0
  
  const n = Math.min(x.length, y.length)
  const validData = x.slice(0, n).map((val, i) => ({ x: val, y: y[i] }))
    .filter(point => !isNaN(point.x) && !isNaN(point.y) && isFinite(point.x) && isFinite(point.y))
  
  if (validData.length < 2) return 0
  
  const validX = validData.map(d => d.x)
  const validY = validData.map(d => d.y)
  const validN = validData.length
  
  const sumX = validX.reduce((sum, val) => sum + val, 0)
  const sumY = validY.reduce((sum, val) => sum + val, 0)
  const sumXY = validX.reduce((sum, val, i) => sum + val * validY[i], 0)
  const sumX2 = validX.reduce((sum, val) => sum + val * val, 0)
  const sumY2 = validY.reduce((sum, val) => sum + val * val, 0)
  
  const numerator = validN * sumXY - sumX * sumY
  const denominator = Math.sqrt((validN * sumX2 - sumX * sumX) * (validN * sumY2 - sumY * sumY))
  
  if (denominator === 0 || isNaN(denominator)) return 0
  
  const result = numerator / denominator
  return isNaN(result) || !isFinite(result) ? 0 : result
}

// Get traffic status based on current vs average
export const getTrafficStatus = (current: number, average: number): {
  status: 'light' | 'moderate' | 'heavy' | 'critical'
  statusArabic: string
  color: string
} => {
  const ratio = current / average
  
  if (ratio < 0.5) {
    return {
      status: 'light',
      statusArabic: 'حركة مرور خفيفة',
      color: 'green.500'
    }
  } else if (ratio < 0.8) {
    return {
      status: 'moderate',
      statusArabic: 'حركة مرور متوسطة',
      color: 'yellow.500'
    }
  } else if (ratio < 1.2) {
    return {
      status: 'heavy',
      statusArabic: 'حركة مرور كثيفة',
      color: 'orange.500'
    }
  } else {
    return {
      status: 'critical',
      statusArabic: 'حركة مرور مختنقة',
      color: 'red.500'
    }
  }
}

// Calculate prediction confidence based on historical accuracy
export const calculateConfidence = (
  lookAheadHours: number
): number => {
  // Simple confidence calculation - decreases with time
  const baseConfidence = 0.95
  const decayRate = 0.005
  return Math.max(baseConfidence - (lookAheadHours * decayRate), 0.6)
}

// Convert timestamp to Arabic format for charts
export const formatChartTime = (timestamp: string): string => {
  const date = new Date(timestamp)
  
  // Handle invalid dates
  if (isNaN(date.getTime())) {
    return '٠٠:٠٠'
  }
  
  const hours = date.getHours()
  const minutes = date.getMinutes()
  
  const arabicHours = formatArabicNumber(hours)
  const arabicMinutes = formatArabicNumber(minutes)
  
  return `${arabicHours}:${arabicMinutes.padStart(2, '٠')}`
}

// Format chart date for Arabic display
export const formatChartDate = (timestamp: string): string => {
  const date = new Date(timestamp)
  const day = formatArabicNumber(date.getDate())
  const month = formatArabicNumber(date.getMonth() + 1)
  
  return `${day}/${month}`
}

// Calculate traffic efficiency score
export const calculateEfficiencyScore = (
  actualTraffic: number[],
  optimalTraffic: number[]
): number => {
  const efficiency = actualTraffic.reduce((acc, actual, index) => {
    const optimal = optimalTraffic[index] || actual
    const ratio = optimal / Math.max(actual, 1)
    return acc + Math.min(ratio, 1)
  }, 0) / actualTraffic.length
  
  return Math.round(efficiency * 100)
}

// Get trend arrow and color
export const getTrendIndicator = (trend: number): {
  arrow: string
  color: string
  description: string
} => {
  if (trend > 5) {
    return {
      arrow: '↗️',
      color: 'red.500',
      description: 'اتجاه متزايد'
    }
  } else if (trend < -5) {
    return {
      arrow: '↘️',
      color: 'green.500',
      description: 'اتجاه متناقص'
    }
  } else {
    return {
      arrow: '→',
      color: 'blue.500',
      description: 'اتجاه مستقر'
    }
  }
}

// Generate color palette for charts (RTL-friendly)
export const getChartColors = (count: number): string[] => {
  const colors = [
    '#3B82F6', // Blue
    '#10B981', // Emerald
    '#F59E0B', // Amber
    '#EF4444', // Red
    '#8B5CF6', // Violet
    '#F97316', // Orange
    '#06B6D4', // Cyan
    '#84CC16', // Lime
    '#EC4899', // Pink
    '#6B7280', // Gray
  ]
  
  return Array.from({ length: count }, (_, i) => colors[i % colors.length])
}

// Prepare data for time series charts
export const prepareTimeSeriesData = (
  data: TrafficDataPoint[],
  predictions?: TrafficDataPoint[]
): Array<{
  name: string
  actual?: number
  predicted?: number
  confidence?: number
}> => {
  const result: Array<{
    name: string
    actual?: number
    predicted?: number
    confidence?: number
  }> = data.map(point => ({
    name: formatChartTime(point.timestamp),
    actual: point.carCount
  }))
  
  if (predictions) {
    const startIndex = data.length
    predictions.forEach((point, index) => {
      const resultIndex = startIndex + index
      if (resultIndex < result.length + predictions.length) {
        if (result[resultIndex]) {
          result[resultIndex] = {
            ...result[resultIndex],
            predicted: point.predictedCount,
            confidence: point.confidence
          }
        } else {
          result.push({
            name: formatChartTime(point.timestamp),
            predicted: point.predictedCount,
            confidence: point.confidence
          })
        }
      }
    })
  }
  
  return result
}
