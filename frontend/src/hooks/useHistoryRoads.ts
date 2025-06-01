import { HistoryRoadsService } from "@/client"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import { useEffect } from "react"

interface UseHistoryRoadsOptions {
  enabled?: boolean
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
  })
  useEffect(() => {
    // Only set up interval if enabled
    if (options?.enabled !== false) {
      const intervalId = setInterval(() => {
        queryClient.invalidateQueries({ queryKey: ["historyRoads"] })
      }, 600000)

      return () => {
        clearInterval(intervalId)
      }
    }
  }, [queryClient, options?.enabled])
  return {
    historyRoads,
    isLoadingHistoryRoads,
    HistoryRoadsError,
  }
}
