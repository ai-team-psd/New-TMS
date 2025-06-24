import {
  type HistoryRoadsPublic,
  HistoryRoadsService,
  RoadStatusService,
  type RoadStatusSummary,
} from "@/client"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import { useEffect, useMemo } from "react"

interface UseHistoryRoadsOptions {
  enabled?: boolean
  refetchInterval?: number
}

export interface TrafficStatistics {
  totalRoads: number
  heavyTraffic: number
  moderateTraffic: number
  freeFlow: number
  averageDelay: number
  worstRoads: Array<{
    road_name: string
    delay: number
    traffic_level: string
  }>
}

// Enhanced interface for proper road status data
export interface RoadStatusStatistics {
  totalRoads: number
  excellentRoads: number
  goodRoads: number
  moderateRoads: number
  poorRoads: number
  criticalRoads: number
  noDataRoads: number
  overallNetworkHealth: number
  worstRoads: Array<{
    road_id: string
    road_name: string
    avg_delay_percentage: number
    status: string
  }>
  bestRoads: Array<{
    road_id: string
    road_name: string
    avg_delay_percentage: number
    status: string
  }>
  lastUpdated: string
}

// Traffic level enum for consistent mapping
enum TrafficLevel {
  SMOOTH = "SMOOTH",
  LIGHT = "LIGHT",
  MODERATE = "MODERATE",
  HEAVY = "HEAVY",
  SEVERE = "SEVERE",
}

/**
 * Extract delay percentage from traffic_conditions string
 * Format: "Traffic Level: TrafficLevel.SEVERE (Delay: 205.2%)"
 */
const extractDelayPercentage = (trafficConditions: string): number => {
  try {
    if (
      trafficConditions.includes("Delay: ") &&
      trafficConditions.includes("%")
    ) {
      const start = trafficConditions.indexOf("Delay: ") + 7
      const end = trafficConditions.indexOf("%", start)
      const delayStr = trafficConditions.substring(start, end)
      return Number.parseFloat(delayStr)
    }
  } catch (error) {
    console.warn("Error extracting delay percentage:", error)
  }
  return 0.0
}

/**
 * Extract traffic level from traffic_conditions string
 * Format: "Traffic Level: TrafficLevel.SEVERE (Delay: 205.2%)"
 */
const extractTrafficLevel = (trafficConditions: string): string => {
  try {
    if (trafficConditions.includes("Traffic Level: ")) {
      const start = trafficConditions.indexOf("Traffic Level: ") + 15
      let end = trafficConditions.indexOf(" ", start)
      if (end === -1) {
        end = trafficConditions.indexOf("(", start)
      }
      if (end === -1) {
        end = trafficConditions.length
      }
      const level = trafficConditions.substring(start, end).trim()
      // Remove "TrafficLevel." prefix if present
      return level.replace("TrafficLevel.", "")
    }
  } catch (error) {
    console.warn("Error extracting traffic level:", error)
  }
  return "UNKNOWN"
}

/**
 * Convert delay percentage to traffic category for legacy compatibility
 */
const categorizeTrafficByDelay = (delayPercentage: number): string => {
  if (delayPercentage <= 5) return "free"
  if (delayPercentage <= 30) return "moderate"
  return "heavy"
}

export const useHistoryRoads = (options?: UseHistoryRoadsOptions) => {
  const queryClient = useQueryClient()

  // Primary query - use the new road status API for comprehensive analysis
  const {
    data: roadStatusSummary,
    isLoading: isLoadingRoadStatus,
    error: roadStatusError,
  } = useQuery({
    queryKey: ["roadStatus", "summary"],
    queryFn: () => RoadStatusService.getRoadsStatusSummary(),
    enabled: options?.enabled ?? true,
    refetchInterval: options?.refetchInterval ?? 30000,
    refetchIntervalInBackground: true,
    staleTime: 15000,
    // Use select to transform data at query level for better performance
    select: (data: RoadStatusSummary): RoadStatusStatistics => ({
      totalRoads: data.total_roads,
      excellentRoads: data.excellent_roads,
      goodRoads: data.good_roads,
      moderateRoads: data.moderate_roads,
      poorRoads: data.poor_roads,
      criticalRoads: data.critical_roads,
      noDataRoads: data.no_data_roads,
      overallNetworkHealth: data.overall_network_health,
      worstRoads: data.worst_roads.map((road: any) => ({
        road_id: road.road_id,
        road_name: road.road_name,
        avg_delay_percentage: road.avg_delay_percentage,
        status: road.status,
      })),
      bestRoads: data.best_roads.map((road: any) => ({
        road_id: road.road_id,
        road_name: road.road_name,
        avg_delay_percentage: road.avg_delay_percentage,
        status: road.status,
      })),
      lastUpdated: data.last_updated,
    }),
    retry: (failureCount, error) => {
      // Don't retry on permission errors (401, 403) or not found (404)
      if (
        error?.message?.includes("Not enough permissions") ||
        error?.message?.includes("Not Found") ||
        error?.message?.includes("Unauthorized") ||
        error?.message?.includes("Forbidden")
      ) {
        return false
      }
      // Retry up to 3 times for other errors
      return failureCount < 3
    },
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
  })

  // Fallback query - legacy history roads for backwards compatibility
  const {
    data: historyRoads,
    isLoading: isLoadingHistoryRoads,
    error: historyRoadsError,
  } = useQuery({
    queryKey: ["historyRoads"],
    queryFn: () => HistoryRoadsService.readHistoryRoads(),
    enabled: (options?.enabled ?? true) && !roadStatusSummary, // Only fetch if road status failed
    refetchInterval: options?.refetchInterval ?? 30000,
    refetchIntervalInBackground: true,
    staleTime: 15000,
    retry: (failureCount, error) => {
      if (
        error?.message?.includes("Not enough permissions") ||
        error?.message?.includes("Not Found") ||
        error?.message?.includes("Unauthorized") ||
        error?.message?.includes("Forbidden")
      ) {
        return false
      }
      return failureCount < 3
    },
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
  })

  // Legacy traffic statistics calculation from history roads (for backwards compatibility)
  const trafficStatistics = useMemo((): TrafficStatistics => {
    // Use road status summary if available (preferred)
    if (roadStatusSummary) {
      return {
        totalRoads: roadStatusSummary.totalRoads,
        heavyTraffic:
          roadStatusSummary.poorRoads + roadStatusSummary.criticalRoads,
        moderateTraffic: roadStatusSummary.moderateRoads,
        freeFlow:
          roadStatusSummary.excellentRoads + roadStatusSummary.goodRoads,
        averageDelay:
          roadStatusSummary.worstRoads.reduce(
            (sum, road) => sum + road.avg_delay_percentage,
            0,
          ) / (roadStatusSummary.worstRoads.length || 1),
        worstRoads: roadStatusSummary.worstRoads
          .map((road) => ({
            road_name: road.road_name,
            delay: road.avg_delay_percentage,
            traffic_level: categorizeTrafficByDelay(road.avg_delay_percentage),
          }))
          .slice(0, 5),
      }
    }

    // Fallback to legacy processing of history roads
    if (!historyRoads?.data) {
      return {
        totalRoads: 0,
        heavyTraffic: 0,
        moderateTraffic: 0,
        freeFlow: 0,
        averageDelay: 0,
        worstRoads: [],
      }
    }

    const roads = historyRoads.data
    let totalDelay = 0
    const worstRoads: Array<{
      road_name: string
      delay: number
      traffic_level: string
    }> = []

    const trafficCounts = {
      heavy: 0,
      moderate: 0,
      free: 0,
    }

    roads.forEach((road: HistoryRoadsPublic) => {
      // Use proper traffic conditions parsing instead of naive duration calculation
      let delay: number
      let trafficLevel: string

      if (road.traffic_conditions && road.traffic_conditions !== "Real-time") {
        // Extract delay from structured traffic conditions
        delay = extractDelayPercentage(road.traffic_conditions)
        const extractedLevel = extractTrafficLevel(road.traffic_conditions)
        trafficLevel = categorizeTrafficByDelay(delay)

        // Map traffic levels properly
        switch (extractedLevel) {
          case TrafficLevel.SMOOTH:
          case TrafficLevel.LIGHT:
            trafficCounts.free++
            trafficLevel = "free"
            break
          case TrafficLevel.MODERATE:
            trafficCounts.moderate++
            trafficLevel = "moderate"
            break
          case TrafficLevel.HEAVY:
          case TrafficLevel.SEVERE:
            trafficCounts.heavy++
            trafficLevel = "heavy"
            break
          default:
            // Fallback to delay-based categorization
            if (delay > 30) {
              trafficCounts.heavy++
              trafficLevel = "heavy"
            } else if (delay > 5) {
              trafficCounts.moderate++
              trafficLevel = "moderate"
            } else {
              trafficCounts.free++
              trafficLevel = "free"
            }
        }
      } else {
        // Fallback to legacy duration-based calculation
        const extractNumber = (value: string): number => {
          const matches = value.match(/\d+(\.\d+)?/)
          return matches ? Number.parseFloat(matches[0]) : 0
        }

        const trafficDuration = extractNumber(road.duration_in_traffic || "0")
        const normalDuration = extractNumber(road.duration || "0")
        delay = trafficDuration - normalDuration

        // Categorize traffic level based on absolute delay
        if (delay > 3) {
          trafficLevel = "heavy"
          trafficCounts.heavy++
        } else if (delay > 1) {
          trafficLevel = "moderate"
          trafficCounts.moderate++
        } else {
          trafficLevel = "free"
          trafficCounts.free++
        }
      }

      totalDelay += delay

      // Add to worst roads if significant delay
      if (delay > 1) {
        worstRoads.push({
          road_name: road.road_name,
          delay: Math.round(delay * 10) / 10,
          traffic_level: trafficLevel,
        })
      }
    })

    // Sort worst roads by delay and take top 5
    worstRoads.sort((a, b) => b.delay - a.delay)

    return {
      totalRoads: roads.length,
      heavyTraffic: trafficCounts.heavy,
      moderateTraffic: trafficCounts.moderate,
      freeFlow: trafficCounts.free,
      averageDelay:
        roads.length > 0
          ? Math.round((totalDelay / roads.length) * 10) / 10
          : 0,
      worstRoads: worstRoads.slice(0, 5),
    }
  }, [roadStatusSummary, historyRoads?.data])

  useEffect(() => {
    // Legacy interval support (can be removed if not needed)
    if (options?.enabled !== false && !options?.refetchInterval) {
      const intervalId = setInterval(() => {
        queryClient.invalidateQueries({ queryKey: ["roadStatus"] })
        queryClient.invalidateQueries({ queryKey: ["historyRoads"] })
      }, 600000)

      return () => {
        clearInterval(intervalId)
      }
    }
  }, [queryClient, options?.enabled, options?.refetchInterval])

  return {
    // Primary data from road status API
    roadStatusSummary,
    isLoadingRoadStatus,
    roadStatusError,

    // Legacy data (for backwards compatibility)
    historyRoads,
    isLoadingHistoryRoads,
    HistoryRoadsError: historyRoadsError,

    // Computed statistics (combines both sources)
    trafficStatistics,

    // Overall loading state
    isLoading: isLoadingRoadStatus || isLoadingHistoryRoads,

    // Combined error state
    error: roadStatusError || historyRoadsError,
  }
}
