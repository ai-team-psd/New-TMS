import { useQuery, useQueryClient } from "@tanstack/react-query";
import { HistoryRoadsService } from "@/client";
import { useEffect } from "react";

export const useHistoryRoads = () => {

    const queryClient = useQueryClient();
    const { data: historyRoads, isLoading: isLoadingHistoryRoads, error: HistoryRoadsError } = useQuery({
        queryKey: ["historyRoads"],
        queryFn: () => HistoryRoadsService.readHistoryRoads(),
        
    });
    useEffect(() => {
        const intervalId = setInterval(() => {
            queryClient.invalidateQueries({ queryKey: ["historyRoads"] });
        }, 600000);

        return () => {
            clearInterval(intervalId);
        };
    }, [queryClient]);
    return { 
        historyRoads, 
        isLoadingHistoryRoads, 
        HistoryRoadsError,
    };
};