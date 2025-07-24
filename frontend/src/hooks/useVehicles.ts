/**
 * Vehicle Management Hooks
 *
 * Custom React hooks for vehicle CRUD operations and wanted status management.
 * Used in alert management dashboard for vehicle administration.
 *
 * NOTE: Some methods require regenerating the frontend client SDK after backend changes.
 */

import type {
  VehiclesCreate,
  VehiclesPublic,
  VehiclesPublics,
  VehiclesUpdate,
} from "@/client"
import { VehiclesService } from "@/client"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

// Vehicle search and listing hooks
export const useVehicles = (options?: {
  skip?: number
  limit?: number
  enabled?: boolean
}) => {
  const {
    data: vehiclesResponse,
    isLoading: isLoadingVehicles,
    error: vehiclesError,
    refetch: refetchVehicles,
  } = useQuery({
    queryKey: ["vehicles", options?.skip, options?.limit],
    queryFn: () =>
      VehiclesService.readVehicles({
        skip: options?.skip || 0,
        limit: options?.limit || 100,
      }),
    enabled: options?.enabled ?? true,
  })

  return {
    vehicles: vehiclesResponse?.data || [],
    vehiclesCount: vehiclesResponse?.count || 0,
    isLoadingVehicles,
    vehiclesError,
    refetchVehicles,
  }
}

// Vehicle search hook using the proper search endpoint
export const useVehicleSearch = (options?: {
  query?: string
  vehNeed?: boolean | null
  skip?: number
  limit?: number
  enabled?: boolean
}) => {
  const {
    data: searchResponse,
    isLoading: isSearching,
    error: searchError,
    refetch: refetchSearch,
  } = useQuery({
    queryKey: [
      "vehicle-search",
      options?.query,
      options?.vehNeed,
      options?.skip,
      options?.limit,
    ],
    queryFn: () =>
      VehiclesService.searchVehicles({
        q: options?.query || "",
        skip: options?.skip || 0,
        limit: options?.limit || 100,
        vehNeed: options?.vehNeed,
      }),
    enabled:
      (options?.enabled ?? true) &&
      !!options?.query &&
      options.query.length >= 2,
  })

  return {
    searchResults: searchResponse?.data || [],
    searchCount: searchResponse?.count || 0,
    isSearching,
    searchError,
    refetchSearch,
  }
}

// Get wanted vehicles hook using the proper wanted endpoint
export const useWantedVehicles = (options?: {
  skip?: number
  limit?: number
  enabled?: boolean
}) => {
  const {
    data: wantedResponse,
    isLoading: isLoadingWanted,
    error: wantedError,
    refetch: refetchWanted,
  } = useQuery({
    queryKey: ["wanted-vehicles", options?.skip, options?.limit],
    queryFn: () =>
      VehiclesService.getWantedVehicles({
        skip: options?.skip || 0,
        limit: options?.limit || 100,
      }),
    enabled: options?.enabled ?? true,
  })

  return {
    wantedVehicles: wantedResponse?.data || [],
    wantedCount: wantedResponse?.count || 0,
    isLoadingWanted,
    wantedError,
    refetchWanted,
  }
}

// Get vehicle by plate number hook
export const useVehicleByPlate = (
  plateNumber: string,
  options?: { enabled?: boolean },
) => {
  const {
    data: vehicle,
    isLoading: isLoadingVehicle,
    error: vehicleError,
    refetch: refetchVehicle,
  } = useQuery({
    queryKey: ["vehicle-by-plate", plateNumber],
    queryFn: () => VehiclesService.getVehicleByPlate({ plateNumber }),
    enabled: (options?.enabled ?? true) && !!plateNumber,
  })

  return {
    vehicle,
    isLoadingVehicle,
    vehicleError,
    refetchVehicle,
  }
}

// Get single vehicle hook
export const useVehicle = (
  vehicleId: string,
  options?: { enabled?: boolean },
) => {
  const {
    data: vehicle,
    isLoading: isLoadingVehicle,
    error: vehicleError,
  } = useQuery({
    queryKey: ["vehicle", vehicleId],
    queryFn: () => VehiclesService.readVehicle({ id: vehicleId }),
    enabled: (options?.enabled ?? true) && !!vehicleId,
  })

  return {
    vehicle,
    isLoadingVehicle,
    vehicleError,
  }
}

// Create vehicle hook
export const useCreateVehicle = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (vehicleData: VehiclesCreate) =>
      VehiclesService.createVehicle({ requestBody: vehicleData }),
    onSuccess: () => {
      // Invalidate all vehicle-related queries
      queryClient.invalidateQueries({ queryKey: ["vehicles"] })
      queryClient.invalidateQueries({ queryKey: ["wanted-vehicles"] })
      queryClient.invalidateQueries({ queryKey: ["vehicle-search"] })
    },
  })
}

// Update vehicle hook
export const useUpdateVehicle = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: VehiclesUpdate }) =>
      VehiclesService.updateVehicle({ id, requestBody: data }),
    onSuccess: (data, variables) => {
      // Update the vehicle in the cache
      queryClient.setQueryData(["vehicle", variables.id], data)

      // Invalidate vehicle lists
      queryClient.invalidateQueries({ queryKey: ["vehicles"] })
      queryClient.invalidateQueries({ queryKey: ["wanted-vehicles"] })
      queryClient.invalidateQueries({ queryKey: ["vehicle-search"] })
    },
  })
}

// Delete vehicle hook
export const useDeleteVehicle = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (vehicleId: string) =>
      VehiclesService.deleteVehicle({ id: vehicleId }),
    onSuccess: () => {
      // Invalidate vehicle lists
      queryClient.invalidateQueries({ queryKey: ["vehicles"] })
      queryClient.invalidateQueries({ queryKey: ["wanted-vehicles"] })
      queryClient.invalidateQueries({ queryKey: ["vehicle-search"] })
    },
  })
}

// Toggle vehicle wanted status hook (using proper endpoint)
export const useToggleVehicleWanted = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (vehicleId: string) =>
      VehiclesService.toggleVehicleWantedStatus({ id: vehicleId }),
    onSuccess: (data, vehicleId) => {
      // Update the vehicle in the cache
      queryClient.setQueryData(["vehicle", vehicleId], data)

      // Invalidate vehicle lists to reflect status change
      queryClient.invalidateQueries({ queryKey: ["vehicles"] })
      queryClient.invalidateQueries({ queryKey: ["wanted-vehicles"] })
      queryClient.invalidateQueries({ queryKey: ["vehicle-search"] })
    },
  })
}

// Set vehicle wanted status hook (using proper endpoint)
export const useSetVehicleWanted = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({
      vehicleId,
      wanted,
    }: { vehicleId: string; wanted: boolean }) =>
      VehiclesService.setVehicleWantedStatus({ id: vehicleId, wanted }),
    onSuccess: (data, variables) => {
      // Update the vehicle in the cache
      queryClient.setQueryData(["vehicle", variables.vehicleId], data)

      // Invalidate vehicle lists to reflect status change
      queryClient.invalidateQueries({ queryKey: ["vehicles"] })
      queryClient.invalidateQueries({ queryKey: ["wanted-vehicles"] })
      queryClient.invalidateQueries({ queryKey: ["vehicle-search"] })
    },
  })
}

// Combined vehicle management hook
export const useVehicleManager = () => {
  const vehicles = useVehicles()
  const wantedVehicles = useWantedVehicles()
  const createVehicle = useCreateVehicle()
  const updateVehicle = useUpdateVehicle()
  const deleteVehicle = useDeleteVehicle()
  const toggleWanted = useToggleVehicleWanted()
  const setWanted = useSetVehicleWanted()

  const isLoading = vehicles.isLoadingVehicles || wantedVehicles.isLoadingWanted

  const hasError = vehicles.vehiclesError || wantedVehicles.wantedError

  return {
    // Data
    vehicles: vehicles.vehicles,
    vehiclesCount: vehicles.vehiclesCount,
    wantedVehicles: wantedVehicles.wantedVehicles,
    wantedCount: wantedVehicles.wantedCount,

    // Loading states
    isLoading,
    hasError,

    // Individual loading states
    isLoadingVehicles: vehicles.isLoadingVehicles,
    isLoadingWanted: wantedVehicles.isLoadingWanted,

    // Actions
    createVehicle: createVehicle.mutate,
    updateVehicle: updateVehicle.mutate,
    deleteVehicle: deleteVehicle.mutate,
    toggleWanted: toggleWanted.mutate,
    setWanted: setWanted.mutate,

    // Action loading states
    isCreating: createVehicle.isPending,
    isUpdating: updateVehicle.isPending,
    isDeleting: deleteVehicle.isPending,
    isToggling: toggleWanted.isPending,
    isSetting: setWanted.isPending,

    // Action errors
    createError: createVehicle.error,
    updateError: updateVehicle.error,
    deleteError: deleteVehicle.error,
    toggleError: toggleWanted.error,
    setError: setWanted.error,

    // Refetch functions
    refetchVehicles: vehicles.refetchVehicles,
    refetchWanted: wantedVehicles.refetchWanted,
  }
}
