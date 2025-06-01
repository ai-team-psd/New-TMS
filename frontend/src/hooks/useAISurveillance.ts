import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import useCustomToast from "./useCustomToast"

// Note: These types will be available once the OpenAPI client is regenerated with the backend running
// For now, I'll define basic types that match our backend models

export interface AIModel {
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

export interface AIDetection {
  id: string
  camera_id: string
  ai_model_id: string
  detection_type: string
  confidence_score: number
  bounding_box?: Record<string, any>
  detection_metadata: Record<string, any>
  image_path?: string
  video_path?: string
  frame_timestamp?: string
  location?: Record<string, any>
  processed_at: string
  created_at: string
}

export interface AIAlert {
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
  auto_resolved: boolean
  resolved_at?: string
  action_taken?: string
  created_at: string
  updated_at: string
}

export interface AIAnalytics {
  id: string
  camera_id: string
  ai_model_id: string
  detection_type: string
  total_detections: number
  high_confidence_detections: number
  alerts_generated: number
  false_positives: number
  accuracy_rate?: number
  period_start: string
  period_end: string
  created_at: string
  updated_at: string
}

export interface AIDashboard {
  total_active_models: number
  total_cameras_monitored: number
  total_detections_today: number
  total_alerts_today: number
  unacknowledged_alerts: number
  critical_alerts: number
  system_health_score: number
  top_detection_types: Array<Record<string, any>>
  recent_alerts: AIAlert[]
  camera_performance: Array<Record<string, any>>
}

export interface AIModelPerformance {
  ai_model_id: string
  ai_model_name: string
  detection_type: string
  total_detections: number
  accuracy_rate: number
  false_positive_rate: number
  processing_time_avg: number
  last_updated: string
}

// API functions (these will use the actual client once regenerated)
const aiSurveillanceApi = {
  // Models
  getModels: async (params?: {
    skip?: number
    limit?: number
    ai_type?: string
    status?: string
    is_enabled?: boolean
  }) => {
    const searchParams = new URLSearchParams()
    if (params?.skip) searchParams.append("skip", params.skip.toString())
    if (params?.limit) searchParams.append("limit", params.limit.toString())
    if (params?.ai_type) searchParams.append("ai_type", params.ai_type)
    if (params?.status) searchParams.append("status", params.status)
    if (params?.is_enabled !== undefined)
      searchParams.append("is_enabled", params.is_enabled.toString())

    const response = await fetch(
      `/api/v1/ai-surveillance/models?${searchParams}`,
      {
        headers: {
          Authorization: `Bearer ${localStorage.getItem("access_token")}`,
          "Content-Type": "application/json",
        },
      },
    )
    if (!response.ok) throw new Error("Failed to fetch AI models")
    return response.json()
  },

  createModel: async (data: Partial<AIModel>) => {
    const response = await fetch("/api/v1/ai-surveillance/models", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${localStorage.getItem("access_token")}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    })
    if (!response.ok) throw new Error("Failed to create AI model")
    return response.json()
  },

  updateModel: async (id: string, data: Partial<AIModel>) => {
    const response = await fetch(`/api/v1/ai-surveillance/models/${id}`, {
      method: "PUT",
      headers: {
        Authorization: `Bearer ${localStorage.getItem("access_token")}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    })
    if (!response.ok) throw new Error("Failed to update AI model")
    return response.json()
  },

  deleteModel: async (id: string) => {
    const response = await fetch(`/api/v1/ai-surveillance/models/${id}`, {
      method: "DELETE",
      headers: {
        Authorization: `Bearer ${localStorage.getItem("access_token")}`,
      },
    })
    if (!response.ok) throw new Error("Failed to delete AI model")
    return response.json()
  },

  // Detections
  getDetections: async (params?: {
    skip?: number
    limit?: number
    camera_id?: string
    ai_model_id?: string
    detection_type?: string
    min_confidence?: number
    start_date?: string
    end_date?: string
  }) => {
    const searchParams = new URLSearchParams()
    if (params?.skip) searchParams.append("skip", params.skip.toString())
    if (params?.limit) searchParams.append("limit", params.limit.toString())
    if (params?.camera_id) searchParams.append("camera_id", params.camera_id)
    if (params?.ai_model_id)
      searchParams.append("ai_model_id", params.ai_model_id)
    if (params?.detection_type)
      searchParams.append("detection_type", params.detection_type)
    if (params?.min_confidence)
      searchParams.append("min_confidence", params.min_confidence.toString())
    if (params?.start_date) searchParams.append("start_date", params.start_date)
    if (params?.end_date) searchParams.append("end_date", params.end_date)

    const response = await fetch(
      `/api/v1/ai-surveillance/detections?${searchParams}`,
      {
        headers: {
          Authorization: `Bearer ${localStorage.getItem("access_token")}`,
          "Content-Type": "application/json",
        },
      },
    )
    if (!response.ok) throw new Error("Failed to fetch detections")
    return response.json()
  },

  // Alerts
  getAlerts: async (params?: {
    skip?: number
    limit?: number
    severity?: string
    is_acknowledged?: boolean
    camera_id?: string
    alert_type?: string
    start_date?: string
    end_date?: string
  }) => {
    const searchParams = new URLSearchParams()
    if (params?.skip) searchParams.append("skip", params.skip.toString())
    if (params?.limit) searchParams.append("limit", params.limit.toString())
    if (params?.severity) searchParams.append("severity", params.severity)
    if (params?.is_acknowledged !== undefined)
      searchParams.append("is_acknowledged", params.is_acknowledged.toString())
    if (params?.camera_id) searchParams.append("camera_id", params.camera_id)
    if (params?.alert_type) searchParams.append("alert_type", params.alert_type)
    if (params?.start_date) searchParams.append("start_date", params.start_date)
    if (params?.end_date) searchParams.append("end_date", params.end_date)

    const response = await fetch(
      `/api/v1/ai-surveillance/alerts?${searchParams}`,
      {
        headers: {
          Authorization: `Bearer ${localStorage.getItem("access_token")}`,
          "Content-Type": "application/json",
        },
      },
    )
    if (!response.ok) throw new Error("Failed to fetch alerts")
    return response.json()
  },

  acknowledgeAlert: async (id: string, actionTaken?: string) => {
    const searchParams = new URLSearchParams()
    if (actionTaken) searchParams.append("action_taken", actionTaken)

    const response = await fetch(
      `/api/v1/ai-surveillance/alerts/${id}/acknowledge?${searchParams}`,
      {
        method: "PATCH",
        headers: {
          Authorization: `Bearer ${localStorage.getItem("access_token")}`,
        },
      },
    )
    if (!response.ok) throw new Error("Failed to acknowledge alert")
    return response.json()
  },

  // Dashboard
  getDashboard: async (): Promise<AIDashboard> => {
    const response = await fetch("/api/v1/ai-surveillance/dashboard", {
      headers: {
        Authorization: `Bearer ${localStorage.getItem("access_token")}`,
        "Content-Type": "application/json",
      },
    })
    if (!response.ok) throw new Error("Failed to fetch dashboard")
    return response.json()
  },

  // Model Performance
  getModelPerformance: async (
    id: string,
    days = 7,
  ): Promise<AIModelPerformance> => {
    const response = await fetch(
      `/api/v1/ai-surveillance/models/${id}/performance?days=${days}`,
      {
        headers: {
          Authorization: `Bearer ${localStorage.getItem("access_token")}`,
          "Content-Type": "application/json",
        },
      },
    )
    if (!response.ok) throw new Error("Failed to fetch model performance")
    return response.json()
  },
}

export const useAISurveillance = () => {
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  // Dashboard
  const useDashboard = () => {
    return useQuery({
      queryKey: ["ai-surveillance", "dashboard"],
      queryFn: aiSurveillanceApi.getDashboard,
      refetchInterval: 30000, // Refresh every 30 seconds
    })
  }

  // Models
  const useModels = (
    params?: Parameters<typeof aiSurveillanceApi.getModels>[0],
  ) => {
    return useQuery({
      queryKey: ["ai-surveillance", "models", params],
      queryFn: () => aiSurveillanceApi.getModels(params),
    })
  }

  const useCreateModel = () => {
    return useMutation({
      mutationFn: aiSurveillanceApi.createModel,
      onSuccess: () => {
        queryClient.invalidateQueries({
          queryKey: ["ai-surveillance", "models"],
        })
        queryClient.invalidateQueries({
          queryKey: ["ai-surveillance", "dashboard"],
        })
        showSuccessToast("تم إنشاء النموذج بنجاح")
      },
      onError: () => {
        showErrorToast("فشل في إنشاء النموذج")
      },
    })
  }

  const useUpdateModel = () => {
    return useMutation({
      mutationFn: ({ id, data }: { id: string; data: Partial<AIModel> }) =>
        aiSurveillanceApi.updateModel(id, data),
      onSuccess: () => {
        queryClient.invalidateQueries({
          queryKey: ["ai-surveillance", "models"],
        })
        queryClient.invalidateQueries({
          queryKey: ["ai-surveillance", "dashboard"],
        })
        showSuccessToast("تم تحديث النموذج بنجاح")
      },
      onError: () => {
        showErrorToast("فشل في تحديث النموذج")
      },
    })
  }

  const useDeleteModel = () => {
    return useMutation({
      mutationFn: aiSurveillanceApi.deleteModel,
      onSuccess: () => {
        queryClient.invalidateQueries({
          queryKey: ["ai-surveillance", "models"],
        })
        queryClient.invalidateQueries({
          queryKey: ["ai-surveillance", "dashboard"],
        })
        showSuccessToast("تم حذف النموذج بنجاح")
      },
      onError: () => {
        showErrorToast("فشل في حذف النموذج")
      },
    })
  }

  // Detections
  const useDetections = (
    params?: Parameters<typeof aiSurveillanceApi.getDetections>[0],
  ) => {
    return useQuery({
      queryKey: ["ai-surveillance", "detections", params],
      queryFn: () => aiSurveillanceApi.getDetections(params),
    })
  }

  // Alerts
  const useAlerts = (
    params?: Parameters<typeof aiSurveillanceApi.getAlerts>[0],
  ) => {
    return useQuery({
      queryKey: ["ai-surveillance", "alerts", params],
      queryFn: () => aiSurveillanceApi.getAlerts(params),
    })
  }

  const useAcknowledgeAlert = () => {
    return useMutation({
      mutationFn: ({ id, actionTaken }: { id: string; actionTaken?: string }) =>
        aiSurveillanceApi.acknowledgeAlert(id, actionTaken),
      onSuccess: () => {
        queryClient.invalidateQueries({
          queryKey: ["ai-surveillance", "alerts"],
        })
        queryClient.invalidateQueries({
          queryKey: ["ai-surveillance", "dashboard"],
        })
        showSuccessToast("تم الإقرار بالتنبيه بنجاح")
      },
      onError: () => {
        showErrorToast("فشل في الإقرار بالتنبيه")
      },
    })
  }

  // Model Performance
  const useModelPerformance = (id: string, days = 7) => {
    return useQuery({
      queryKey: ["ai-surveillance", "model-performance", id, days],
      queryFn: () => aiSurveillanceApi.getModelPerformance(id, days),
      enabled: !!id,
    })
  }

  return {
    // Dashboard
    useDashboard,

    // Models
    useModels,
    useCreateModel,
    useUpdateModel,
    useDeleteModel,

    // Detections
    useDetections,

    // Alerts
    useAlerts,
    useAcknowledgeAlert,

    // Performance
    useModelPerformance,
  }
}
