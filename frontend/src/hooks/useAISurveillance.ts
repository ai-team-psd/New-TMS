import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { AiSurveillanceService } from "@/client"
import type {
  AiSurveillanceReadAiModelsData,
  AiSurveillanceReadAiDetectionsData,
  AiSurveillanceReadAiAlertsData,
  AIModelsPublic,
  AIModelsCreate,
  AIDetectionsPublic,
  AIAlertsPublic,
  AISurveillanceDashboard,
  AIModelPerformance
} from "@/client"
import useCustomToast from "./useCustomToast"

// Export types for convenience
export type AIModel = AIModelsPublic
export type AIDetection = AIDetectionsPublic  
export type AIAlert = AIAlertsPublic
export type AIDashboard = AISurveillanceDashboard
export type { AIModelPerformance } from "@/client"

export const useAISurveillance = () => {
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  // Dashboard
  const useDashboard = () => {
    return useQuery({
      queryKey: ["ai-surveillance", "dashboard"],
      queryFn: () => AiSurveillanceService.getAiSurveillanceDashboard(),
      refetchInterval: 30000, // Refresh every 30 seconds
      retry: false, // Don't retry on failure to allow fallback to mock data
      refetchOnWindowFocus: false, // Don't refetch on window focus
    })
  }

  // Models
  const useModels = (params?: AiSurveillanceReadAiModelsData) => {
    return useQuery({
      queryKey: ["ai-surveillance", "models", params],
      queryFn: () => AiSurveillanceService.readAiModels(params || {}),
      retry: false, // Don't retry on failure to allow fallback to mock data
      refetchOnWindowFocus: false, // Don't refetch on window focus
    })
  }

  const useCreateModel = () => {
    return useMutation({
      mutationFn: (data: AIModelsCreate) =>
        AiSurveillanceService.createAiModel({ requestBody: data }),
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
      mutationFn: ({ id, data }: { id: string; data: AIModelsCreate }) =>
        AiSurveillanceService.updateAiModel({ id, requestBody: data }),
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
      mutationFn: (id: string) =>
        AiSurveillanceService.deleteAiModel({ id }),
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
  const useDetections = (params?: AiSurveillanceReadAiDetectionsData) => {
    return useQuery({
      queryKey: ["ai-surveillance", "detections", params],
      queryFn: () => AiSurveillanceService.readAiDetections(params || {}),
      retry: false,
      refetchOnWindowFocus: false,
    })
  }

  // Alerts
  const useAlerts = (params?: AiSurveillanceReadAiAlertsData) => {
    return useQuery({
      queryKey: ["ai-surveillance", "alerts", params],
      queryFn: () => AiSurveillanceService.readAiAlerts(params || {}),
      retry: false,
      refetchOnWindowFocus: false,
    })
  }

  const useAcknowledgeAlert = () => {
    return useMutation({
      mutationFn: ({ id, actionTaken }: { id: string; actionTaken?: string }) =>
        AiSurveillanceService.acknowledgeAiAlert({ id, actionTaken }),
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
      queryFn: () => AiSurveillanceService.getAiModelPerformance({ id, days }),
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
