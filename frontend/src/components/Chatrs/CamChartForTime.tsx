import { Box, Spinner, Text } from "@chakra-ui/react"
import { useQueryClient } from "@tanstack/react-query"
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Title,
  Tooltip,
} from "chart.js"
import type React from "react"
import { useEffect } from "react"
import { Bar } from "react-chartjs-2"
import { useCameraByCount } from "../../hooks/useCamers"

// Register ChartJS components
ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend)

interface CamChartForTimeProps {
  timeType: "last_hour" | "evening" | "morning"
  camNumber: number
}

const CamChartForTime: React.FC<CamChartForTimeProps> = ({
  timeType = "last_hour",
  camNumber,
}) => {
  const queryClient = useQueryClient()
  const { cameraByCount, isLoadingCameraByCount } = useCameraByCount(
    camNumber,
    timeType,
  )

  useEffect(() => {
    // Invalidate and refetch when camNumber changes
    queryClient.invalidateQueries({
      queryKey: ["cameraByCount", camNumber, timeType],
    })
  }, [queryClient, camNumber, timeType])

  // Get labels based on timeType
  const getLabels = () => {
    switch (timeType) {
      case "last_hour":
        return ["1", "2", "3", "4", "5", "6", "7", "8"]
      case "evening":
        return ["4:00 PM", "5:00 PM", "6:00 PM", "7:00 PM", "8:00 PM"]
      case "morning":
        return ["7:00 AM", "8:00 AM", "9:00 AM"]
      default:
        return []
    }
  }

  const labels = getLabels()

  // Prepare chart data - always show chart even with no data
  const chartData = cameraByCount?.data || []
  const hasData = chartData.length > 0

  // Mock data generator based on timeType
  const getMockData = () => {
    switch (timeType) {
      case "last_hour":
        return [12, 15, 8, 20, 18, 25, 14, 10] // 8 data points for last hour
      case "evening":
        return [45, 62, 78, 85, 67] // 5 data points for evening rush
      case "morning":
        return [52, 68, 74] // 3 data points for morning rush
      default:
        return []
    }
  }

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: "top" as const,
      },
      title: {
        display: true,
        text: `Camera ${camNumber} Activity - ${timeType
          .split("_")
          .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
          .join(" ")} View${!hasData ? " (No Data Available)" : ""}`,
      },
    },
    scales: {
      y: {
        beginAtZero: true,
        title: {
          display: true,
          text: "Activity Count",
        },
      },
      x: {
        title: {
          display: true,
          text: "Time",
        },
      },
    },
  }

  if (isLoadingCameraByCount) {
    return (
      <Box w="100%" h="250px" p={4}>
        <div style={{ width: "100%", height: "100%", position: "relative" }}>
          <Box
            w="100%"
            h="100%"
            display="flex"
            alignItems="center"
            justifyContent="center"
            bg="gray.50"
            borderRadius="md"
          >
            <Spinner size="xl" />
          </Box>
        </div>
      </Box>
    )
  }

  const data = {
    labels,
    datasets: [
      {
        label: "Camera Activity",
        data: hasData
          ? chartData.map((item) => item.count || 0)
          : getMockData(), // Use mock data instead of zeros
        backgroundColor: hasData 
          ? "rgba(53, 162, 235, 0.5)" 
          : "rgba(255, 159, 64, 0.5)", // Orange color for mock data
        borderColor: hasData 
          ? "rgb(53, 162, 235)" 
          : "rgb(255, 159, 64)", // Orange border for mock data
        borderWidth: 1,
      },
    ],
  }

  return (
    <Box w="100%" h="250px" p={4}>
      <div style={{ width: "100%", height: "100%", position: "relative" }}>
        <Bar options={options} data={data} />
      </div>
    </Box>
  )
}

export default CamChartForTime
