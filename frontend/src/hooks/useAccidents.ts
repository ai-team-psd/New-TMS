import { useQuery } from "@tanstack/react-query";
import { AccidentsService } from "@/client";

export const useAccidents = () => {

    const { data: accidents, isLoading: isLoadingAccidents, error: AccidentsError } = useQuery({
        queryKey: ["accidents"],
        queryFn: () => AccidentsService.readAccidents(),
    });

    return { 
        accidents, 
        isLoadingAccidents, 
        AccidentsError,
    };
};