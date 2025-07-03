import { CamerasService } from "@/client"
import { useQuery } from "@tanstack/react-query"

interface UseCamerasOptions {
  enabled?: boolean
}

export const useCameras = (options?: UseCamerasOptions) => {
  const {
    data: cameras,
    isLoading: isLoadingCameras,
    error: CamerasError,
  } = useQuery({
    queryKey: ["cameras"],
    queryFn: () => CamerasService.readCameras(),
    enabled: options?.enabled ?? true,
  })

  return {
    cameras,
    isLoadingCameras,
    CamerasError,
  }
}
export const useCamesDesc = (camId: string) => {
  const { data: camDescription } = useQuery({
    queryKey: ["camDesc"],
    queryFn: () => CamerasService.readCamera({ id: camId }),
  })

  return {
    camDescription,
  }
}
export const useCameraByCount = (camNumber: number, filter: string) => {
  const { data: cameraByCount, isLoading: isLoadingCameraByCount } = useQuery({
    queryKey: ["cameraByCount", camNumber, filter],
    queryFn: () => CamerasService.getCameraByCount({ camNumber, filter }),
  })

  return {
    cameraByCount,
    isLoadingCameraByCount,
  }
}
