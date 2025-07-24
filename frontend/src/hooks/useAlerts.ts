/**
 * Alert Management Hooks
 *
 * Provides hooks for managing ANPR alerts including real-time polling,
 * acknowledgment, filtering, and statistics.
 */

import { AlertsService } from "@/client"
import type {
  ANPRAlertPublic,
  AlertPriority,
  AlertsAcknowledgeAlertData,
  AlertsBulkAcknowledgeAlertsData,
  AlertsGetAlertStatisticsData,
  AlertsPollForNewAlertsData,
  AlertsReadAlertsData,
  AlertsUnacknowledgeAlertData,
} from "@/client"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import React from "react"

// Types
interface AlertsFilters {
  skip?: number
  limit?: number
  priority?: AlertPriority
  camera_number?: number
  is_acknowledged?: boolean
  hours_back?: number
}

interface UseAlertsOptions {
  enabled?: boolean
  filters?: AlertsFilters
}

// Main alerts hook
export const useAlerts = (options?: UseAlertsOptions) => {
  const {
    data: alertsResponse,
    isLoading: isLoadingAlerts,
    error: alertsError,
    refetch: refetchAlerts,
  } = useQuery({
    queryKey: ["alerts", options?.filters],
    queryFn: () =>
      AlertsService.readAlerts({
        skip: options?.filters?.skip || 0,
        limit: options?.filters?.limit || 100,
        priority: options?.filters?.priority,
        cameraNumber: options?.filters?.camera_number,
        isAcknowledged: options?.filters?.is_acknowledged,
        hoursBack: options?.filters?.hours_back || 24,
      }),
    enabled: options?.enabled ?? true,
    refetchInterval: 30000, // Refetch every 30 seconds for near real-time updates
  })

  return {
    alerts: alertsResponse?.data || [],
    alertsCount: alertsResponse?.count || 0,
    isLoadingAlerts,
    alertsError,
    refetchAlerts,
  }
}

// Individual alert hook
export const useAlert = (alertId: string, options?: { enabled?: boolean }) => {
  const {
    data: alert,
    isLoading: isLoadingAlert,
    error: alertError,
  } = useQuery({
    queryKey: ["alert", alertId],
    queryFn: () => AlertsService.readAlert({ id: alertId }),
    enabled: (options?.enabled ?? true) && !!alertId,
  })

  return {
    alert,
    isLoadingAlert,
    alertError,
  }
}

// Alert acknowledgment hook
export const useAcknowledgeAlert = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (alertId: string) =>
      AlertsService.acknowledgeAlert({
        id: alertId,
      }),
    onSuccess: (data, alertId) => {
      // Update the alert in the cache
      queryClient.setQueryData(["alert", alertId], (oldData: any) => ({
        ...oldData,
        is_acknowledged: true,
        acknowledged_at: new Date().toISOString(),
      }))

      // Invalidate and refetch alerts list
      queryClient.invalidateQueries({ queryKey: ["alerts"] })
      queryClient.invalidateQueries({ queryKey: ["alert-statistics"] })
    },
  })
}

// Alert unacknowledgment hook
export const useUnacknowledgeAlert = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (alertId: string) =>
      AlertsService.unacknowledgeAlert({
        id: alertId,
      }),
    onSuccess: (data, alertId) => {
      // Update the alert in the cache
      queryClient.setQueryData(["alert", alertId], (oldData: any) => ({
        ...oldData,
        is_acknowledged: false,
        acknowledged_at: undefined,
        acknowledged_by: undefined,
      }))

      // Invalidate and refetch alerts list
      queryClient.invalidateQueries({ queryKey: ["alerts"] })
      queryClient.invalidateQueries({ queryKey: ["alert-statistics"] })
    },
  })
}

// Bulk acknowledgment hook
export const useBulkAcknowledgeAlerts = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (alertIds: string[]) =>
      AlertsService.bulkAcknowledgeAlerts({
        requestBody: alertIds,
      }),
    onSuccess: () => {
      // Invalidate and refetch all related queries
      queryClient.invalidateQueries({ queryKey: ["alerts"] })
      queryClient.invalidateQueries({ queryKey: ["alert-statistics"] })
    },
  })
}

// Alert statistics hook
export const useAlertStatistics = (options?: {
  enabled?: boolean
  hours_back?: number
}) => {
  const {
    data: statistics,
    isLoading: isLoadingStatistics,
    error: statisticsError,
    refetch: refetchStatistics,
  } = useQuery({
    queryKey: ["alert-statistics", options?.hours_back],
    queryFn: () =>
      AlertsService.getAlertStatistics({
        hoursBack: options?.hours_back || 24,
      }),
    enabled: options?.enabled ?? true,
    refetchInterval: 60000, // Refetch every minute
  })

  return {
    statistics,
    isLoadingStatistics,
    statisticsError,
    refetchStatistics,
  }
}

// Real-time alert polling hook
export const useAlertPolling = (options?: {
  enabled?: boolean
  pollInterval?: number
  timeout?: number
}) => {
  const [lastPollTimestamp, setLastPollTimestamp] = React.useState<string>(
    new Date().toISOString(),
  )

  const {
    data: pollData,
    isLoading: isPolling,
    error: pollError,
    refetch: pollAgain,
  } = useQuery({
    queryKey: ["alert-polling", lastPollTimestamp],
    queryFn: () =>
      AlertsService.pollForNewAlerts({
        since: lastPollTimestamp,
        timeout: options?.timeout || 30,
      }),
    enabled: options?.enabled ?? true,
    refetchInterval: (options?.pollInterval || 30) * 1000, // Convert to milliseconds
    refetchOnWindowFocus: false,
  })

  // Handle poll data updates
  React.useEffect(() => {
    if (pollData && typeof pollData === "object" && "next_since" in pollData) {
      setLastPollTimestamp(pollData.next_since as string)
    }
  }, [pollData])

  const newAlerts =
    pollData && typeof pollData === "object" && "new_alerts" in pollData
      ? (pollData.new_alerts as any[])
      : []
  const hasNewAlerts =
    pollData && typeof pollData === "object" && "count" in pollData
      ? (pollData.count as number) > 0
      : false

  return {
    newAlerts,
    hasNewAlerts,
    alertCount:
      pollData && typeof pollData === "object" && "count" in pollData
        ? (pollData.count as number)
        : 0,
    isPolling,
    pollError,
    pollAgain,
    lastPollTimestamp,
    setLastPollTimestamp,
  }
}

// Live alert status hook
export const useLiveAlertStatus = (options?: { enabled?: boolean }) => {
  const {
    data: liveStatus,
    isLoading: isLoadingLiveStatus,
    error: liveStatusError,
    refetch: refetchLiveStatus,
  } = useQuery({
    queryKey: ["live-alert-status"],
    queryFn: () => AlertsService.getLiveAlertStatus(),
    enabled: options?.enabled ?? true,
    refetchInterval: 15000, // Refetch every 15 seconds for live status
  })

  return {
    liveStatus,
    isLoadingLiveStatus,
    liveStatusError,
    refetchLiveStatus,
  }
}

// Combined dashboard hook for convenience
export const useAlertDashboard = (filters?: AlertsFilters) => {
  const alerts = useAlerts({ filters })
  const statistics = useAlertStatistics()
  const liveStatus = useLiveAlertStatus()
  const polling = useAlertPolling({ enabled: true })

  const isLoading =
    alerts.isLoadingAlerts ||
    statistics.isLoadingStatistics ||
    liveStatus.isLoadingLiveStatus
  const hasError =
    alerts.alertsError ||
    statistics.statisticsError ||
    liveStatus.liveStatusError

  return {
    // Alerts data
    alerts: alerts.alerts,
    alertsCount: alerts.alertsCount,

    // Statistics
    statistics: statistics.statistics,

    // Live status
    liveStatus: liveStatus.liveStatus,

    // Real-time updates
    newAlerts: polling.newAlerts,
    hasNewAlerts: polling.hasNewAlerts,

    // Loading states
    isLoading,
    hasError,

    // Refetch functions
    refetchAlerts: alerts.refetchAlerts,
    refetchStatistics: statistics.refetchStatistics,
    refetchLiveStatus: liveStatus.refetchLiveStatus,
  }
}

// Hook for alert deletion (admin only)
export const useDeleteAlert = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (alertId: string) => AlertsService.deleteAlert({ id: alertId }),
    onSuccess: () => {
      // Invalidate and refetch all related queries
      queryClient.invalidateQueries({ queryKey: ["alerts"] })
      queryClient.invalidateQueries({ queryKey: ["alert-statistics"] })
      queryClient.invalidateQueries({ queryKey: ["live-alert-status"] })
    },
  })
}
