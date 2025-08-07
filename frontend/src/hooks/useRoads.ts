import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import {
  RoadsService,
  type RoadsCreate,
  type RoadsUpdate,
} from "../client"

interface UseRoadsOptions {
  enabled?: boolean
  skip?: number
  limit?: number
}

interface UseRoadOptions {
  enabled?: boolean
}

// Hook for fetching all roads
export const useRoads = (options?: UseRoadsOptions) => {
  const { data, isLoading: isLoadingRoads, error: roadsError } = useQuery({
    queryKey: ["roads", options?.skip, options?.limit],
    queryFn: () => RoadsService.readRoads({
      skip: options?.skip ?? 0,
      limit: options?.limit ?? 100,
    }),
    enabled: options?.enabled ?? true,
  })

  return {
    roads: data?.data ?? [],
    roadsCount: data?.count ?? 0,
    isLoadingRoads,
    roadsError,
  }
}

// Hook for fetching a single road
export const useRoad = (id: string, options?: UseRoadOptions) => {
  const { data: road, isLoading: isLoadingRoad, error: roadError } = useQuery({
    queryKey: ["road", id],
    queryFn: () => RoadsService.readRoad({ id }),
    enabled: (options?.enabled ?? true) && !!id,
  })

  return { road, isLoadingRoad, roadError }
}

// Hook for creating a road
export const useCreateRoad = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: RoadsCreate) => 
      RoadsService.createRoad({ requestBody: data }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["roads"] })
    },
  })
}

// Hook for updating a road
export const useUpdateRoad = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: RoadsUpdate }) =>
      RoadsService.updateRoad({ id, requestBody: data }),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ["roads"] })
      queryClient.invalidateQueries({ queryKey: ["road", data.id] })
    },
  })
}

// Hook for deleting a road
export const useDeleteRoad = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: string) => RoadsService.deleteRoad({ id }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["roads"] })
    },
  })
}
