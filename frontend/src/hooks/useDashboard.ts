import { useState, useEffect } from 'react';

interface DashboardStats {
  activeVehicles: number;
  averageSpeed: number;
  congestionPoints: number;
  activeIncidents: number;
}

export const useDashboardData = () => {
  const [stats, setStats] = useState<DashboardStats>({
    activeVehicles: 1284,
    averageSpeed: 42,
    congestionPoints: 3,
    activeIncidents: 2,
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // In a real application, this would fetch data from an API
    // For now, we're using mock data
    setLoading(true);
    try {
      // Simulated API call
      setTimeout(() => {
        setStats({
          activeVehicles: 1284,
          averageSpeed: 42,
          congestionPoints: 3,
          activeIncidents: 2,
        });
        setLoading(false);
      }, 1000);
    } catch (err) {
      setError('Failed to load dashboard data');
      setLoading(false);
    }
  }, []);

  return { stats, loading, error };
};