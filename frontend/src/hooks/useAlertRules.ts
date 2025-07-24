/**
 * Alert Rules Management Hooks
 *
 * Provides hooks for managing alert rules configuration (admin functionality).
 * Includes CRUD operations, rule testing, and effectiveness statistics.
 */

import { AlertRulesService } from "@/client"
import type {
  AlertRuleCreate,
  AlertRulePublic,
  AlertRuleUpdate,
  AlertRulesReadAlertRulesData,
} from "@/client"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import React from "react"

// Types for hook options
interface UseAlertRulesOptions {
  enabled?: boolean
  skip?: number
  limit?: number
}

// Main alert rules hook
export const useAlertRules = (options?: UseAlertRulesOptions) => {
  const {
    data: alertRulesResponse,
    isLoading: isLoadingAlertRules,
    error: alertRulesError,
    refetch: refetchAlertRules,
  } = useQuery({
    queryKey: ["alert-rules", options],
    queryFn: () =>
      AlertRulesService.readAlertRules({
        skip: options?.skip || 0,
        limit: options?.limit || 100,
      }),
    enabled: options?.enabled ?? true,
  })

  return {
    alertRules: alertRulesResponse?.data || [],
    alertRulesCount: alertRulesResponse?.count || 0,
    isLoadingAlertRules,
    alertRulesError,
    refetchAlertRules,
  }
}

// Individual alert rule hook
export const useAlertRule = (
  ruleId: string,
  options?: { enabled?: boolean },
) => {
  const {
    data: alertRule,
    isLoading: isLoadingAlertRule,
    error: alertRuleError,
  } = useQuery({
    queryKey: ["alert-rule", ruleId],
    queryFn: () => AlertRulesService.readAlertRule({ id: ruleId }),
    enabled: (options?.enabled ?? true) && !!ruleId,
  })

  return {
    alertRule,
    isLoadingAlertRule,
    alertRuleError,
  }
}

// Create alert rule hook
export const useCreateAlertRule = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (ruleData: AlertRuleCreate) =>
      AlertRulesService.createAlertRule({ requestBody: ruleData }),
    onSuccess: () => {
      // Invalidate and refetch alert rules list
      queryClient.invalidateQueries({ queryKey: ["alert-rules"] })
      queryClient.invalidateQueries({ queryKey: ["alert-rule-statistics"] })
    },
  })
}

// Update alert rule hook
export const useUpdateAlertRule = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: AlertRuleUpdate }) =>
      AlertRulesService.updateAlertRule({ id, requestBody: data }),
    onSuccess: (data, variables) => {
      // Update the rule in the cache
      queryClient.setQueryData(["alert-rule", variables.id], data)

      // Invalidate and refetch rules list
      queryClient.invalidateQueries({ queryKey: ["alert-rules"] })
      queryClient.invalidateQueries({ queryKey: ["alert-rule-statistics"] })
    },
  })
}

// Delete alert rule hook
export const useDeleteAlertRule = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (ruleId: string) =>
      AlertRulesService.deleteAlertRule({ id: ruleId }),
    onSuccess: () => {
      // Invalidate and refetch alert rules list
      queryClient.invalidateQueries({ queryKey: ["alert-rules"] })
      queryClient.invalidateQueries({ queryKey: ["alert-rule-statistics"] })
    },
  })
}

// Toggle alert rule hook
export const useToggleAlertRule = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (ruleId: string) =>
      AlertRulesService.toggleAlertRule({ id: ruleId }),
    onSuccess: (data, ruleId) => {
      // Update the rule in the cache
      queryClient.setQueryData(["alert-rule", ruleId], data)

      // Invalidate and refetch rules list
      queryClient.invalidateQueries({ queryKey: ["alert-rules"] })
      queryClient.invalidateQueries({ queryKey: ["alert-rule-statistics"] })
    },
  })
}

// Vehicle classes hook
export const useVehicleClasses = (options?: { enabled?: boolean }) => {
  const {
    data: vehicleClassesResponse,
    isLoading: isLoadingVehicleClasses,
    error: vehicleClassesError,
  } = useQuery({
    queryKey: ["vehicle-classes"],
    queryFn: () => AlertRulesService.getVehicleClasses(),
    enabled: options?.enabled ?? true,
    staleTime: 1000 * 60 * 60, // Cache for 1 hour since vehicle classes don't change often
  })

  return {
    vehicleClasses:
      vehicleClassesResponse &&
      typeof vehicleClassesResponse === "object" &&
      "vehicle_classes" in vehicleClassesResponse
        ? (vehicleClassesResponse.vehicle_classes as string[])
        : [],
    vehicleClassesCount:
      vehicleClassesResponse &&
      typeof vehicleClassesResponse === "object" &&
      "total_count" in vehicleClassesResponse
        ? (vehicleClassesResponse.total_count as number)
        : 0,
    isLoadingVehicleClasses,
    vehicleClassesError,
  }
}

// Alert rule statistics hook
export const useAlertRuleStatistics = (options?: { enabled?: boolean }) => {
  const {
    data: statistics,
    isLoading: isLoadingStatistics,
    error: statisticsError,
    refetch: refetchStatistics,
  } = useQuery({
    queryKey: ["alert-rule-statistics"],
    queryFn: () => AlertRulesService.getAlertRuleStatistics(),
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

// Combined alert rules manager hook
export const useAlertRulesManager = () => {
  const alertRules = useAlertRules()
  const statistics = useAlertRuleStatistics()
  const vehicleClasses = useVehicleClasses()
  const createRule = useCreateAlertRule()
  const updateRule = useUpdateAlertRule()
  const deleteRule = useDeleteAlertRule()
  const toggleRule = useToggleAlertRule()

  const isLoading =
    alertRules.isLoadingAlertRules ||
    statistics.isLoadingStatistics ||
    vehicleClasses.isLoadingVehicleClasses

  const hasError =
    alertRules.alertRulesError ||
    statistics.statisticsError ||
    vehicleClasses.vehicleClassesError

  return {
    // Data
    alertRules: alertRules.alertRules,
    alertRulesCount: alertRules.alertRulesCount,
    statistics: statistics.statistics,
    vehicleClasses: vehicleClasses.vehicleClasses,

    // Loading states
    isLoading,
    hasError,

    // Individual loading states
    isLoadingAlertRules: alertRules.isLoadingAlertRules,
    isLoadingStatistics: statistics.isLoadingStatistics,
    isLoadingVehicleClasses: vehicleClasses.isLoadingVehicleClasses,

    // Actions
    createRule: createRule.mutate,
    updateRule: updateRule.mutate,
    deleteRule: deleteRule.mutate,
    toggleRule: toggleRule.mutate,

    // Action loading states
    isCreating: createRule.isPending,
    isUpdating: updateRule.isPending,
    isDeleting: deleteRule.isPending,
    isToggling: toggleRule.isPending,

    // Action errors
    createError: createRule.error,
    updateError: updateRule.error,
    deleteError: deleteRule.error,
    toggleError: toggleRule.error,

    // Refetch functions
    refetchAlertRules: alertRules.refetchAlertRules,
    refetchStatistics: statistics.refetchStatistics,
  }
}
