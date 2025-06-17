import { type HistoryRoadsPublic, HistoryRoadsService } from "@/client"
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

export const useHistoryRoads = (options?: UseHistoryRoadsOptions) => {
  const queryClient = useQueryClient()
  const {
    data: historyRoads,
    isLoading: isLoadingHistoryRoads,
    error: HistoryRoadsError,
  } = useQuery({
    queryKey: ["historyRoads"],
    queryFn: () => HistoryRoadsService.readHistoryRoads(),
    enabled: options?.enabled ?? true,
    refetchInterval: options?.refetchInterval ?? 30000, // 30 seconds for real-time monitoring
    refetchIntervalInBackground: true,
    staleTime: 15000, // Consider data stale after 15 seconds
  })

  // Calculate traffic statistics from history roads data
  const trafficStatistics = useMemo((): TrafficStatistics => {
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
      // Extract numbers from duration strings
      const extractNumber = (value: string): number => {
        const matches = value.match(/\d+(\.\d+)?/)
        return matches ? Number.parseFloat(matches[0]) : 0
      }

      const trafficDuration = extractNumber(road.duration_in_traffic)
      const normalDuration = extractNumber(road.duration)
      const delay = trafficDuration - normalDuration

      totalDelay += delay

      // Categorize traffic level
      let trafficLevel = "free"
      if (delay > 3) {
        trafficLevel = "heavy"
        trafficCounts.heavy++
      } else if (delay > 1) {
        trafficLevel = "moderate"
        trafficCounts.moderate++
      } else {
        trafficCounts.free++
      }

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
  }, [historyRoads?.data])

  useEffect(() => {
    // Legacy interval support (can be removed if not needed)
    if (options?.enabled !== false && !options?.refetchInterval) {
      const intervalId = setInterval(() => {
        queryClient.invalidateQueries({ queryKey: ["historyRoads"] })
      }, 600000)

      return () => {
        clearInterval(intervalId)
      }
    }
  }, [queryClient, options?.enabled, options?.refetchInterval])

  return {
    historyRoads,
    isLoadingHistoryRoads,
    HistoryRoadsError,
    trafficStatistics,
  }
}
