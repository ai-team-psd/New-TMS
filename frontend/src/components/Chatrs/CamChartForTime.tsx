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
  timeType,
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
      queryKey: ["cameraByCount", camNumber, timeType] 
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

  // Prepare chart data - show empty chart if no data
  const chartData = cameraByCount?.data || []
  const hasData = chartData.length > 0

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
      <Box
        w="100%"
        h="400px"
        display="flex"
        alignItems="center"
        justifyContent="center"
      >
        <Spinner size="xl" />
      </Box>
    )
  }
  
  const data = {
    labels,
    datasets: [
      {
        label: "Camera Activity",
        data: hasData ? chartData.map((item) => item.count || 0) : new Array(labels.length).fill(0),
        backgroundColor: "rgba(53, 162, 235, 0.5)",
        borderColor: "rgb(53, 162, 235)",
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
