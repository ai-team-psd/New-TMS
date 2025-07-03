import polyline from "@mapbox/polyline"
import type { ApiError } from "./client"
import useCustomToast from "./hooks/useCustomToast"

export const emailPattern = {
  value: /^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$/i,
  message: "Invalid email address",
}

export const namePattern = {
  value: /^[A-Za-z\s\u00C0-\u017F]{1,30}$/,
  message: "Invalid name",
}

export const passwordRules = (isRequired = true) => {
  const rules: any = {
    minLength: {
      value: 8,
      message: "Password must be at least 8 characters",
    },
  }

  if (isRequired) {
    rules.required = "Password is required"
  }

  return rules
}

export const confirmPasswordRules = (
  getValues: () => any,
  isRequired = true,
) => {
  const rules: any = {
    validate: (value: string) => {
      const password = getValues().password || getValues().new_password
      return value === password ? true : "The passwords do not match"
    },
  }

  if (isRequired) {
    rules.required = "Password confirmation is required"
  }

  return rules
}

export const handleError = (err: ApiError) => {
  const { showErrorToast } = useCustomToast()
  const errDetail = (err.body as any)?.detail
  let errorMessage = errDetail || "Something went wrong."
  if (Array.isArray(errDetail) && errDetail.length > 0) {
    errorMessage = errDetail[0].msg
  }
  showErrorToast(errorMessage)
}

/**
 * Decodes a Google-encoded polyline into Leaflet-friendly [lat, lng] coordinates.
 * @param encoded - Encoded polyline string
 * @returns Array of [latitude, longitude] tuples
 */
export function decodePolyline(encoded: string): [number, number][] {
  return polyline.decode(encoded).map(([lat, lng]) => [lat, lng])
}

export interface TrafficLevel {
  color: string
  level: "free" | "light" | "moderate" | "heavy" | "very_heavy"
  description: string
  weight: number
}

/**
 * Determines the road color based on the difference between traffic duration and normal duration
 * @param duration_in_traffic - Duration in traffic (string or number)
 * @param duration - Normal duration (string or number)
 * @returns A color string based on traffic conditions
 */
export function getTrafficColor(
  duration_in_traffic: string | number,
  duration: string | number,
): string {
  const trafficLevel = getTrafficLevel(duration_in_traffic, duration)
  return trafficLevel.color
}

/**
 * Gets detailed traffic level information including color, level, and description
 * @param duration_in_traffic - Duration in traffic (string or number)
 * @param duration - Normal duration (string or number)
 * @returns TrafficLevel object with detailed information
 */
export function getTrafficLevel(
  duration_in_traffic: string | number,
  duration: string | number,
): TrafficLevel {
  // Extract numbers from strings if needed
  const extractNumber = (value: string | number): number => {
    if (typeof value === "number") return value
    // Extract the first number found in the string
    const matches = value.match(/\d+(\.\d+)?/)
    return matches ? Number.parseFloat(matches[0]) : 0
  }

  const trafficDuration = extractNumber(duration_in_traffic)
  const normalDuration = extractNumber(duration)

  // Calculate the difference (delay in minutes)
  const delay = trafficDuration - normalDuration

  // Define traffic levels with enhanced granularity
  if (delay <= 0) {
    return {
      color: "#22c55e", // green-500
      level: "free",
      description: "حركة مرور سلسة",
      weight: 2,
    }
  }
  if (delay <= 1) {
    return {
      color: "#84cc16", // lime-500
      level: "light",
      description: "حركة مرور خفيفة",
      weight: 3,
    }
  }
  if (delay <= 2) {
    return {
      color: "#f59e0b", // amber-500
      level: "moderate",
      description: "حركة مرور متوسطة",
      weight: 4,
    }
  }
  if (delay <= 3) {
    return {
      color: "#ef4444", // red-500
      level: "heavy",
      description: "حركة مرور كثيفة",
      weight: 5,
    }
  }
  return {
    color: "#b91c1c", // red-700
    level: "very_heavy",
    description: "حركة مرور كثيفة جداً",
    weight: 6,
  }
}

/**
 * Gets traffic status summary for a collection of roads
 * @param roads - Array of road objects with duration_in_traffic and duration
 * @returns Summary statistics of traffic conditions
 */
export function getTrafficSummary(
  roads: Array<{ duration_in_traffic: string; duration: string }>,
) {
  const levelCounts = {
    free: 0,
    light: 0,
    moderate: 0,
    heavy: 0,
    very_heavy: 0,
  }

  let totalDelay = 0
  for (const road of roads) {
    const level = getTrafficLevel(road.duration_in_traffic, road.duration)
    levelCounts[level.level]++

    const extractNumber = (value: string): number => {
      const matches = value.match(/\d+(\.\d+)?/)
      return matches ? Number.parseFloat(matches[0]) : 0
    }

    const delay =
      extractNumber(road.duration_in_traffic) - extractNumber(road.duration)
    totalDelay += Math.max(0, delay)
  }

  return {
    totalRoads: roads.length,
    levelCounts,
    averageDelay:
      roads.length > 0 ? Math.round((totalDelay / roads.length) * 10) / 10 : 0,
    overallStatus: getOverallTrafficStatus(levelCounts),
  }
}

/**
 * Determines overall traffic status based on level distribution
 */
function getOverallTrafficStatus(levelCounts: Record<string, number>) {
  const total = Object.values(levelCounts).reduce(
    (sum, count) => sum + count,
    0,
  )
  if (total === 0) return "unknown"

  const heavyPercentage =
    ((levelCounts.heavy + levelCounts.very_heavy) / total) * 100
  const freePercentage = ((levelCounts.free + levelCounts.light) / total) * 100

  if (heavyPercentage > 40) return "heavy"
  if (heavyPercentage > 20) return "moderate"
  if (freePercentage > 70) return "free"
  return "light"
}
