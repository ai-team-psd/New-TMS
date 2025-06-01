import {

  type MaintenancePriority,
  type MaintenanceStatus,
  type MaintenanceType,
  type MaintenanceUpdateCreate,

  type RoadMaintenanceCreate,

  type RoadMaintenanceUpdate,
  RoadsService,
} from "@/client"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import useCustomToast from "./useCustomToast"

interface UseRoadMaintenanceOptions {
  enabled?: boolean
  skip?: number
  limit?: number
  status?: MaintenanceStatus
  priority?: MaintenancePriority
  maintenanceType?: MaintenanceType
  roadId?: string
  assignedTo?: string
}

interface UseMaintenanceUpdatesOptions {
  maintenanceId: string
  enabled?: boolean
  skip?: number
  limit?: number
}

export const useRoadMaintenance = (options?: UseRoadMaintenanceOptions) => {
  const { data, isLoading, error, refetch, isFetching } = useQuery({
    queryKey: ["roadMaintenance", options],
    queryFn: () =>
      RoadsService.readMaintenanceRecords({
        skip: options?.skip || 0,
        limit: options?.limit || 100,
        status: options?.status,
        priority: options?.priority,
        maintenanceType: options?.maintenanceType,
        roadId: options?.roadId,
        assignedTo: options?.assignedTo,
      }),
    enabled: options?.enabled ?? true,
  })

  return {
    maintenance: data?.data || [],
    count: data?.count || 0,
    isLoading,
    error,
    refetch,
    isFetching,
  }
}

export const useRoadMaintenanceById = (id: string, enabled = true) => {
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["roadMaintenance", id],
    queryFn: () => RoadsService.readMaintenanceRecord({ id }),
    enabled: enabled && !!id,
  })

  return {
    maintenance: data,
    isLoading,
    error,
    refetch,
  }
}

export const useCreateRoadMaintenance = () => {
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  return useMutation({
    mutationFn: (data: RoadMaintenanceCreate) =>
      RoadsService.createMaintenanceRecord({ requestBody: data }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["roadMaintenance"] })
      showSuccessToast("Road maintenance created successfully.")
    },
    onError: (error: any) => {
      const detail = error.body?.detail || "Something went wrong."
      showErrorToast(detail)
    },
  })
}

export const useUpdateRoadMaintenance = () => {
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  return useMutation({
    mutationFn: ({ id, ...data }: RoadMaintenanceUpdate & { id: string }) =>
      RoadsService.updateMaintenanceRecord({
        id,
        requestBody: data,
      }),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ["roadMaintenance"] })
      queryClient.invalidateQueries({
        queryKey: ["roadMaintenance", variables.id],
      })
      showSuccessToast("Road maintenance updated successfully.")
    },
    onError: (error: any) => {
      const detail = error.body?.detail || "Something went wrong."
      showErrorToast(detail)
    },
  })
}

export const useUpdateMaintenanceStatus = () => {
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  return useMutation({
    mutationFn: ({ id, status }: { id: string; status: MaintenanceStatus }) =>
      RoadsService.updateMaintenanceStatus({ id, status }),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ["roadMaintenance"] })
      queryClient.invalidateQueries({
        queryKey: ["roadMaintenance", variables.id],
      })
      showSuccessToast("Maintenance status updated successfully.")
    },
    onError: (error: any) => {
      const detail = error.body?.detail || "Something went wrong."
      showErrorToast(detail)
    },
  })
}

export const useDeleteRoadMaintenance = () => {
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  return useMutation({
    mutationFn: (id: string) => RoadsService.deleteMaintenanceRecord({ id }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["roadMaintenance"] })
      showSuccessToast("Road maintenance deleted successfully.")
    },
    onError: (error: any) => {
      const detail = error.body?.detail || "Something went wrong."
      showErrorToast(detail)
    },
  })
}

// Maintenance Updates hooks
export const useMaintenanceUpdates = (
  options: UseMaintenanceUpdatesOptions,
) => {
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["maintenanceUpdates", options.maintenanceId, options],
    queryFn: () =>
      RoadsService.readMaintenanceUpdates({
        maintenanceId: options.maintenanceId,
        skip: options.skip || 0,
        limit: options.limit || 100,
      }),
    enabled: options.enabled ?? true,
  })

  return {
    updates: data?.data || [],
    count: data?.count || 0,
    isLoading,
    error,
    refetch,
  }
}

export const useCreateMaintenanceUpdate = () => {
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  return useMutation({
    mutationFn: (data: MaintenanceUpdateCreate) =>
      RoadsService.createMaintenanceUpdate({
        maintenanceId: data.maintenance_id,
        requestBody: data,
      }),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({
        queryKey: ["maintenanceUpdates", variables.maintenance_id],
      })
      queryClient.invalidateQueries({ queryKey: ["roadMaintenance"] })
      showSuccessToast("Maintenance update added successfully.")
    },
    onError: (error: any) => {
      const detail = error.body?.detail || "Something went wrong."
      showErrorToast(detail)
    },
  })
}

// Dashboard and Statistics hooks
export const useMaintenanceDashboard = () => {
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["maintenanceDashboard"],
    queryFn: () => RoadsService.getMaintenanceDashboard(),
  })

  return {
    dashboard: data,
    isLoading,
    error,
    refetch,
  }
}

// Utility hooks for filters and constants
export const useMaintenanceFilters = () => {
  const statusOptions = [
    { value: "scheduled", label: "مجدولة" },
    { value: "in_progress", label: "قيد التنفيذ" },
    { value: "completed", label: "مكتملة" },
    { value: "cancelled", label: "ملغاة" },
    { value: "pending_approval", label: "في انتظار الموافقة" },
    { value: "delayed", label: "متأخرة" },
  ]

  const priorityOptions = [
    { value: "low", label: "منخفضة" },
    { value: "medium", label: "متوسطة" },
    { value: "high", label: "عالية" },
    { value: "urgent", label: "عاجلة" },
    { value: "emergency", label: "طوارئ" },
  ]

  const typeOptions = [
    { value: "routine", label: "روتينية" },
    { value: "preventive", label: "وقائية" },
    { value: "corrective", label: "تصحيحية" },
    { value: "emergency", label: "طوارئ" },
    { value: "resurfacing", label: "إعادة تعبيد" },
    { value: "pothole_repair", label: "إصلاح حفر" },
    { value: "line_marking", label: "رسم خطوط" },
    { value: "sign_maintenance", label: "صيانة علامات" },
    { value: "drainage", label: "تصريف" },
    { value: "bridge_repair", label: "إصلاح جسور" },
  ]

  return {
    statusOptions,
    priorityOptions,
    typeOptions,
  }
}
