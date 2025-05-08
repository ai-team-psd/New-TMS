import { useQuery } from "@tanstack/react-query";
import { AnprService } from "@/client";
import { useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";

export const useANPRMinutely = () => {
    const [averageChange, setAverageChange] = useState(0);
    const [countArray, setCountArray] = useState<number[]>([]);

    const queryClient = useQueryClient();
    const { data: anprMinutely, isLoading: anprMinutelyLoading, error: anprMinutelyError } = useQuery({
        queryKey: ["anpr-minutely"],
        queryFn: () => AnprService.readAnprMinutely(),
    });

    useEffect(() => {
        const intervalId = setInterval(() => {
            queryClient.invalidateQueries({ queryKey: ["anpr-minutely"] });
            
            if (anprMinutely?.count !== undefined) {
                // Add new count and keep only last 10 values
                const newCountArray = [...countArray, anprMinutely.count].slice(-10);
                setCountArray(newCountArray);

                // Calculate average change if we have at least 2 values
                if (newCountArray.length >= 2) {
                    let totalChange = 0;
                    for (let i = 1; i < newCountArray.length; i++) {
                        totalChange += newCountArray[i] - newCountArray[i - 1];
                    }
                    const avgChange = Number((totalChange / (newCountArray.length - 1)).toFixed(1));
                    setAverageChange(avgChange);
                }
            }
        }, 60000);

        return () => {
            clearInterval(intervalId);
        };
    }, [anprMinutely?.count, countArray, queryClient]);

    console.log(anprMinutely?.count, "anprMinutely number of vehicles")
    return { 
        anprMinutely, 
        anprMinutelyLoading, 
        anprMinutelyError,
        averageChange, 
    };
};

export const useANPRMinutelyByCamNumber = (camNumber: number) => {
    return useQuery({
        queryKey: ["anpr-minutely-by-cam-number", camNumber],
        queryFn: () => AnprService.readAnprMinutelyByCamNumber({ camNumber }),
    });
};

export const useANPRHourly = () => {
    const [averageChange, setAverageChange] = useState(0);
    const [countArray, setCountArray] = useState<number[]>([]);

    const queryClient = useQueryClient();
    const { data: anprHourly, isLoading: anprHourlyLoading, error: anprHourlyError } = useQuery({
        queryKey: ["anpr-hourly"],
        queryFn: () => AnprService.readAnprHourly(),
    });

    useEffect(() => {
        const intervalId = setInterval(() => {
            queryClient.invalidateQueries({ queryKey: ["anpr-hourly"] });
            
            if (anprHourly?.count !== undefined) {
                // Add new count and keep only last 2 values
                const newCountArray = [...countArray, anprHourly.count].slice(-2);
                setCountArray(newCountArray);

                // Calculate average change if we have at least 2 values
                if (newCountArray.length >= 1) {
                    let totalChange = 0;
                    for (let i = 1; i < newCountArray.length; i++) {
                        totalChange += newCountArray[i] - newCountArray[i - 1];
                    }
                    const avgChange = Number((totalChange / (newCountArray.length - 1)).toFixed(1));
                    setAverageChange(avgChange);
                }
            }
        }, 120000);

        return () => {
            clearInterval(intervalId);
        };
    }, [anprHourly?.count, countArray, queryClient]);

    console.log(anprHourly?.count, "anprHourly number of vehicles")
    return { 
        anprHourly, 
        anprHourlyLoading, 
        anprHourlyError,
        averageChange, 
    };
};

export const useANPRDaily = () => {
    const [averageChange, setAverageChange] = useState(0);
    const [countArray, setCountArray] = useState<number[]>([]);

    const queryClient = useQueryClient();
    const { data: anprDaily, isLoading: anprDailyLoading, error: anprDailyError } = useQuery({
        queryKey: ["anpr-daily"],
        queryFn: () => AnprService.readAnprDaily(),
    });

    useEffect(() => {
        const intervalId = setInterval(() => {
            queryClient.invalidateQueries({ queryKey: ["anpr-daily"] });
            
            if (anprDaily?.count !== undefined) {
                // Add new count and keep only last 2 values
                const newCountArray = [...countArray, anprDaily.count].slice(-2);
                setCountArray(newCountArray);

                // Calculate average change if we have at least 2 values
                if (newCountArray.length >= 1) {
                    let totalChange = 0;
                    for (let i = 1; i < newCountArray.length; i++) {
                        totalChange += newCountArray[i] - newCountArray[i - 1];
                    }
                    const avgChange = Number((totalChange / (newCountArray.length - 1)).toFixed(1));
                    setAverageChange(avgChange);
                }
            }
        }, 120000);

        return () => {
            clearInterval(intervalId);
        };
    }, [anprDaily?.count, countArray, queryClient]);

    console.log(anprDaily?.count, "anprDaily number of vehicles")
    return { 
        anprDaily, 
        anprDailyLoading, 
        anprDailyError,
        averageChange, 
    };
};