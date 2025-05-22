import { useQuery } from "@tanstack/react-query";
import { CamerasService } from "@/client";

export const useCameras = () => {

    const { data: cameras, isLoading: isLoadingCameras, error: CamerasError } = useQuery({
        queryKey: ["cameras"],
        queryFn: () => CamerasService.readCameras(),
    });

    return { 
        cameras, 
        isLoadingCameras, 
        CamerasError,
    };
};
export const useCamesDesc = (camId: string) =>{
    const { data: camDescription } = useQuery({
        queryKey: ["camDesc"],
        queryFn: () => CamerasService.readCamera({ id: camId }),
    });

    return { 
        camDescription
    };
};
export const useCameraByCount = (camNumber: number, filter: string) => {
    const { data: cameraByCount, isLoading: isLoadingCameraByCount } = useQuery({
        queryKey: ["cameraByCount"],
        queryFn: () => CamerasService.getCameraByCount({ camNumber, filter }),
    });

    return {
        cameraByCount,
        isLoadingCameraByCount
    }
}