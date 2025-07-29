import { AccidentsService } from "@/client"
import { useQuery } from "@tanstack/react-query"

interface UseAccidentsOptions {
  enabled?: boolean
}

export const useAccidents = (options?: UseAccidentsOptions) => {
  const {
    data: accidents,
    isLoading: isLoadingAccidents,
    error: AccidentsError,
    refetch,
  } = useQuery({
    queryKey: ["accidents"],
    queryFn: () => AccidentsService.readAccidents(),
    enabled: options?.enabled ?? true,
  })

  return {
    accidents,
    isLoadingAccidents,
    AccidentsError,
    refetch,
  }
}
