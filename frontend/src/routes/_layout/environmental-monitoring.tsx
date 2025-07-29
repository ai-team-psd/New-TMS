import { useColorModeValue } from "@/components/ui/color-mode"
import {
  Badge,
  Box,
  Container,
  Flex,
  Grid,
  HStack,
  Heading,
  Icon,
  SimpleGrid,
  Spinner,
  Text,
  VStack,
} from "@chakra-ui/react"
import { createFileRoute } from "@tanstack/react-router"
import {
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LineElement,
  LinearScale,
  PointElement,
  Title,
  Tooltip,
} from "chart.js"
import L from "leaflet"
import "leaflet/dist/leaflet.css"
import {
  Activity,
  Droplets,
  MapPin,
  RefreshCw,
  Thermometer,
  Volume2,
} from "lucide-react"
import { useEffect, useState } from "react"
import { Line } from "react-chartjs-2"
import { MapContainer, Marker, Popup, TileLayer } from "react-leaflet"

// Register Chart.js components
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
)

export const Route = createFileRoute("/_layout/environmental-monitoring")({
  component: EnvironmentalMonitoring,
})

// Types
interface SensorData {
  id: string
  name: string
  location: string
  coordinates: [number, number]
  aqi: number
  temperature: number
  humidity: number
  noiseLevel: number
  status: "active" | "inactive" | "maintenance"
  lastUpdated: string
}

// Mock data for demonstration
const generateMockData = (): SensorData[] => {
  const sensorLocations = [
    {
      name: "وسط عمان",
      location: "شارع الملك حسين",
      coordinates: [31.9566, 35.9457] as [number, number],
    },
    {
      name: "الزرقاء",
      location: "شارع الملك عبدالله",
      coordinates: [32.0728, 36.0882] as [number, number],
    },
    {
      name: "إربد",
      location: "جامعة اليرموك",
      coordinates: [32.5556, 35.8517] as [number, number],
    },
    {
      name: "العقبة",
      location: "الكورنيش",
      coordinates: [29.5267, 35.0067] as [number, number],
    },
    {
      name: "السلط",
      location: "وسط المدينة",
      coordinates: [32.0392, 35.7273] as [number, number],
    },
    {
      name: "مادبا",
      location: "الشارع الرئيسي",
      coordinates: [31.7167, 35.7925] as [number, number],
    },
  ]

  return sensorLocations.map((location, index) => ({
    id: `sensor_${index + 1}`,
    name: location.name,
    location: location.location,
    coordinates: location.coordinates,
    aqi: Math.floor(Math.random() * 200) + 50,
    temperature: Math.floor(Math.random() * 25) + 15,
    humidity: Math.floor(Math.random() * 50) + 30,
    noiseLevel: Math.floor(Math.random() * 30) + 40,
    status:
      Math.random() > 0.1
        ? "active"
        : Math.random() > 0.5
          ? "maintenance"
          : "inactive",
    lastUpdated: new Date().toISOString(),
  }))
}

// Custom sensor icons
const createSensorIcon = (status: string, aqi: number) => {
  const getColor = () => {
    if (status !== "active") return "#6b7280"
    if (aqi <= 50) return "#10b981"
    if (aqi <= 100) return "#f59e0b"
    if (aqi <= 150) return "#ef4444"
    return "#7c2d12"
  }

  return new L.DivIcon({
    html: `
      <div style="
        background-color: ${getColor()};
        width: 24px;
        height: 24px;
        border-radius: 50%;
        border: 3px solid white;
        box-shadow: 0 2px 4px rgba(0,0,0,0.3);
        display: flex;
        align-items: center;
        justify-content: center;
      ">
        <div style="
          width: 8px;
          height: 8px;
          background-color: white;
          border-radius: 50%;
        "></div>
      </div>
    `,
    className: "custom-sensor-icon",
    iconSize: [30, 30],
    iconAnchor: [15, 15],
    popupAnchor: [0, -15],
  })
}

// AQI Status component
const AQIStatus = ({ aqi }: { aqi: number }) => {
  const getAQIStatus = (aqi: number) => {
    if (aqi <= 50) return { label: "جيد", color: "green" }
    if (aqi <= 100) return { label: "متوسط", color: "yellow" }
    if (aqi <= 150) return { label: "غير صحي للحساسين", color: "orange" }
    return { label: "غير صحي", color: "red" }
  }

  const status = getAQIStatus(aqi)

  return (
    <Badge colorScheme={status.color} size="lg">
      {status.label}
    </Badge>
  )
}

// Gauge component using simple progress bar
const Gauge = ({
  value,
  max,
  label,
  unit,
  color,
}: {
  value: number
  max: number
  label: string
  unit: string
  color: string
}) => {
  const percentage = (value / max) * 100
  const textColor = useColorModeValue("gray.600", "gray.300")
  const borderColor = useColorModeValue("gray.200", "gray.600")
  const secondaryTextColor = useColorModeValue("gray.500", "gray.400")
  const progressBg = useColorModeValue("gray.200", "gray.600")

  return (
    <VStack gap={2}>
      <Text fontSize="sm" fontWeight="medium" color={textColor}>
        {label}
      </Text>
      <Box width="80px" textAlign="center">
        <Box
          width="60px"
          height="60px"
          borderRadius="full"
          border="4px solid"
          borderColor={borderColor}
          position="relative"
          mx="auto"
          mb={2}
        >
          <Box
            position="absolute"
            top="50%"
            left="50%"
            transform="translate(-50%, -50%)"
            textAlign="center"
          >
            <Text fontSize="lg" fontWeight="bold">
              {value}
            </Text>
            <Text fontSize="xs" color={secondaryTextColor}>
              {unit}
            </Text>
          </Box>
        </Box>
        <Box
          width="100%"
          height="4px"
          bg={progressBg}
          borderRadius="full"
          overflow="hidden"
        >
          <Box
            width={`${Math.min(percentage, 100)}%`}
            height="100%"
            bg={`${color}.500`}
            borderRadius="full"
            transition="width 0.3s"
          />
        </Box>
      </Box>
    </VStack>
  )
}

// Sensor card component
const SensorCard = ({
  sensor,
  onClick,
}: {
  sensor: SensorData
  onClick: () => void
}) => {
  const bgColor = useColorModeValue("white", "gray.800")
  const borderColor = useColorModeValue("gray.200", "gray.600")
  const textColor = useColorModeValue("gray.600", "gray.300")
  const secondaryTextColor = useColorModeValue("gray.500", "gray.400")

  const getStatusColor = (status: string) => {
    switch (status) {
      case "active":
        return "green"
      case "maintenance":
        return "yellow"
      case "inactive":
        return "red"
      default:
        return "gray"
    }
  }

  return (
    <Box
      p={4}
      bg={bgColor}
      borderColor={borderColor}
      borderWidth="1px"
      borderRadius="md"
      cursor="pointer"
      onClick={onClick}
      _hover={{ transform: "translateY(-2px)", shadow: "lg" }}
      transition="all 0.2s"
    >
      <VStack gap={3} align="stretch">
        <HStack justify="space-between">
          <VStack align="start" gap={1}>
            <Text fontWeight="bold" fontSize="lg">
              {sensor.name}
            </Text>
            <Text fontSize="sm" color={textColor}>
              {sensor.location}
            </Text>
          </VStack>
          <Badge colorScheme={getStatusColor(sensor.status)}>
            {sensor.status === "active"
              ? "نشط"
              : sensor.status === "maintenance"
                ? "صيانة"
                : "غير نشط"}
          </Badge>
        </HStack>

        <SimpleGrid columns={2} gap={4}>
          <VStack gap={1}>
            <HStack>
              <Icon as={Activity} color="purple.500" />
              <Text fontSize="sm">AQI</Text>
            </HStack>
            <Text fontWeight="bold" fontSize="xl">
              {sensor.aqi}
            </Text>
            <AQIStatus aqi={sensor.aqi} />
          </VStack>

          <VStack gap={1}>
            <HStack>
              <Icon as={Thermometer} color="red.500" />
              <Text fontSize="sm">الحرارة</Text>
            </HStack>
            <Text fontWeight="bold" fontSize="xl">
              {sensor.temperature}°C
            </Text>
          </VStack>
        </SimpleGrid>

        <SimpleGrid columns={2} gap={4}>
          <VStack gap={1}>
            <HStack>
              <Icon as={Droplets} color="blue.500" />
              <Text fontSize="sm">الرطوبة</Text>
            </HStack>
            <Text fontWeight="bold" fontSize="lg">
              {sensor.humidity}%
            </Text>
          </VStack>

          <VStack gap={1}>
            <HStack>
              <Icon as={Volume2} color="orange.500" />
              <Text fontSize="sm">الضوضاء</Text>
            </HStack>
            <Text fontWeight="bold" fontSize="lg">
              {sensor.noiseLevel} dB
            </Text>
          </VStack>
        </SimpleGrid>

        <Text fontSize="xs" color={secondaryTextColor} textAlign="center">
          آخر تحديث: {new Date(sensor.lastUpdated).toLocaleTimeString("ar-JO")}
        </Text>
      </VStack>
    </Box>
  )
}

// Statistics overview component
const StatsOverview = ({ sensors }: { sensors: SensorData[] }) => {
  const textColor = useColorModeValue("gray.600", "gray.300")
  const secondaryTextColor = useColorModeValue("gray.500", "gray.400")
  const purpleBg = useColorModeValue("purple.50", "purple.900")
  const redBg = useColorModeValue("red.50", "red.900")
  const blueBg = useColorModeValue("blue.50", "blue.900")
  const orangeBg = useColorModeValue("orange.50", "orange.900")

  const activeSensors = sensors.filter((s) => s.status === "active")
  const avgAQI =
    activeSensors.length > 0
      ? Math.round(
          activeSensors.reduce((sum, s) => sum + s.aqi, 0) /
            activeSensors.length,
        )
      : 0
  const avgTemp =
    activeSensors.length > 0
      ? Math.round(
          activeSensors.reduce((sum, s) => sum + s.temperature, 0) /
            activeSensors.length,
        )
      : 0
  const avgHumidity =
    activeSensors.length > 0
      ? Math.round(
          activeSensors.reduce((sum, s) => sum + s.humidity, 0) /
            activeSensors.length,
        )
      : 0
  const avgNoise =
    activeSensors.length > 0
      ? Math.round(
          activeSensors.reduce((sum, s) => sum + s.noiseLevel, 0) /
            activeSensors.length,
        )
      : 0

  return (
    <SimpleGrid columns={{ base: 2, md: 4 }} gap={6}>
      <Box textAlign="center" p={4} bg={purpleBg} borderRadius="md">
        <Text fontSize="sm" color={textColor} mb={2}>
          متوسط مؤشر جودة الهواء
        </Text>
        <Text fontSize="3xl" fontWeight="bold" color="purple.500">
          {avgAQI}
        </Text>
        <Box mt={2}>
          <AQIStatus aqi={avgAQI} />
        </Box>
      </Box>

      <Box textAlign="center" p={4} bg={redBg} borderRadius="md">
        <Text fontSize="sm" color={textColor} mb={2}>
          متوسط درجة الحرارة
        </Text>
        <Text fontSize="3xl" fontWeight="bold" color="red.500">
          {avgTemp}°C
        </Text>
        <Text fontSize="sm" color={secondaryTextColor} mt={2}>
          الأجواء العامة
        </Text>
      </Box>

      <Box textAlign="center" p={4} bg={blueBg} borderRadius="md">
        <Text fontSize="sm" color={textColor} mb={2}>
          متوسط الرطوبة
        </Text>
        <Text fontSize="3xl" fontWeight="bold" color="blue.500">
          {avgHumidity}%
        </Text>
        <Text fontSize="sm" color={secondaryTextColor} mt={2}>
          الرطوبة النسبية
        </Text>
      </Box>

      <Box textAlign="center" p={4} bg={orangeBg} borderRadius="md">
        <Text fontSize="sm" color={textColor} mb={2}>
          متوسط مستوى الضوضاء
        </Text>
        <Text fontSize="3xl" fontWeight="bold" color="orange.500">
          {avgNoise} dB
        </Text>
        <Text fontSize="sm" color={secondaryTextColor} mt={2}>
          الضوضاء المحيطة
        </Text>
      </Box>
    </SimpleGrid>
  )
}

// Historical data chart
const HistoricalChart = () => {
  const [chartData, setChartData] = useState<any>(null)
  const gridColor = useColorModeValue(
    "rgba(0,0,0,0.1)",
    "rgba(255,255,255,0.1)",
  )
  const textColor = useColorModeValue("#374151", "#D1D5DB")

  useEffect(() => {
    // Generate mock historical data
    const hours = Array.from(
      { length: 24 },
      (_, i) => `${i.toString().padStart(2, "0")}:00`,
    )

    const data = {
      labels: hours,
      datasets: [
        {
          label: "مؤشر جودة الهواء",
          data: hours.map(() => Math.floor(Math.random() * 100) + 50),
          borderColor: "rgb(147, 51, 234)",
          backgroundColor: "rgba(147, 51, 234, 0.1)",
          tension: 0.4,
        },
        {
          label: "درجة الحرارة (°C)",
          data: hours.map(() => Math.floor(Math.random() * 15) + 20),
          borderColor: "rgb(239, 68, 68)",
          backgroundColor: "rgba(239, 68, 68, 0.1)",
          tension: 0.4,
        },
        {
          label: "الرطوبة (%)",
          data: hours.map(() => Math.floor(Math.random() * 40) + 40),
          borderColor: "rgb(59, 130, 246)",
          backgroundColor: "rgba(59, 130, 246, 0.1)",
          tension: 0.4,
        },
      ],
    }
    setChartData(data)
  }, [])

  const options = {
    responsive: true,
    plugins: {
      legend: {
        position: "top" as const,
        labels: {
          color: textColor,
        },
      },
      title: {
        display: true,
        text: "البيانات التاريخية (آخر 24 ساعة)",
        color: textColor,
      },
    },
    scales: {
      x: {
        grid: {
          color: gridColor,
        },
        ticks: {
          color: textColor,
        },
      },
      y: {
        beginAtZero: true,
        grid: {
          color: gridColor,
        },
        ticks: {
          color: textColor,
        },
      },
    },
  }

  if (!chartData) return <Spinner />

  return <Line data={chartData} options={options} />
}

// Main component
function EnvironmentalMonitoring() {
  const [sensors, setSensors] = useState<SensorData[]>([])
  const [selectedSensor, setSelectedSensor] = useState<SensorData | null>(null)
  const [loading, setLoading] = useState(true)
  const [lastRefresh, setLastRefresh] = useState(new Date())

  // Dark mode colors
  const bgColor = useColorModeValue("white", "gray.800")
  const borderColor = useColorModeValue("gray.200", "gray.600")
  const textColor = useColorModeValue("gray.600", "gray.300")
  const secondaryTextColor = useColorModeValue("gray.500", "gray.400")
  const headingColor = useColorModeValue("purple.600", "purple.400")
  const buttonBg = useColorModeValue("purple.500", "purple.600")
  const buttonHoverBg = useColorModeValue("purple.600", "purple.700")
  const loadingBg = useColorModeValue("white", "gray.900")

  // Initialize data
  useEffect(() => {
    const loadData = () => {
      setLoading(true)
      // Simulate API call delay
      setTimeout(() => {
        setSensors(generateMockData())
        setLoading(false)
        setLastRefresh(new Date())
      }, 1000)
    }

    loadData()
  }, [])

  // Auto-refresh every 5 minutes
  useEffect(() => {
    const interval = setInterval(
      () => {
        setSensors(generateMockData())
        setLastRefresh(new Date())
      },
      5 * 60 * 1000,
    ) // 5 minutes

    return () => clearInterval(interval)
  }, [])

  const handleRefresh = () => {
    setSensors(generateMockData())
    setLastRefresh(new Date())
  }

  if (loading) {
    return (
      <Container maxW="container.xl" bg={loadingBg} borderRadius="md">
        <Flex justify="center" align="center" h="50vh">
          <VStack gap={4}>
            <Spinner size="xl" color="purple.500" />
            <Text>جاري تحميل البيانات البيئية...</Text>
          </VStack>
        </Flex>
      </Container>
    )
  }

  return (
    <Container maxW="container.xl" py={6}>
      <VStack gap={8} align="stretch">
        {/* Header */}
        <Flex justify="space-between" align="center" wrap="wrap">
          <VStack align="start" gap={1}>
            <Heading size="xl" color={headingColor}>
              مراقبة البيئة
            </Heading>
            <Text color={textColor}>
              نظام مراقبة البيانات البيئية في الوقت الفعلي
            </Text>
          </VStack>

          <HStack gap={4}>
            <VStack gap={1}>
              <Text fontSize="sm" color={secondaryTextColor}>
                آخر تحديث
              </Text>
              <Text fontSize="sm" fontWeight="medium">
                {lastRefresh.toLocaleTimeString("ar-JO")}
              </Text>
            </VStack>
            <Box
              as="button"
              onClick={handleRefresh}
              p={2}
              borderRadius="md"
              bg={buttonBg}
              color="white"
              _hover={{ bg: buttonHoverBg }}
            >
              <Icon as={RefreshCw} />
            </Box>
          </HStack>
        </Flex>

        {/* Statistics Overview */}
        <Box
          p={6}
          bg={bgColor}
          borderRadius="md"
          borderWidth="1px"
          borderColor={borderColor}
        >
          <VStack gap={6}>
            <Heading size="md" textAlign="center">
              الإحصائيات العامة
            </Heading>
            <StatsOverview sensors={sensors} />
          </VStack>
        </Box>

        {/* Map and Sensor Details */}
        <Grid templateColumns={{ base: "1fr", lg: "1fr 1fr" }} gap={8}>
          {/* Map */}
          <Box
            p={4}
            bg={bgColor}
            borderRadius="md"
            borderWidth="1px"
            borderColor={borderColor}
          >
            <VStack gap={4} align="stretch">
              <HStack justify="space-between">
                <Heading size="md">خريطة المستشعرات</Heading>
                <Badge colorScheme="purple">
                  {sensors.filter((s) => s.status === "active").length} نشط
                </Badge>
              </HStack>

              <Box height="400px" borderRadius="md" overflow="hidden">
                <MapContainer
                  center={[31.9566, 35.9457]}
                  zoom={8}
                  style={{ height: "100%", width: "100%" }}
                >
                  <TileLayer
                    attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                    url={useColorModeValue(
                      "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
                      "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
                    )}
                  />
                  {sensors.map((sensor) => (
                    <Marker
                      key={sensor.id}
                      position={sensor.coordinates}
                      icon={createSensorIcon(sensor.status, sensor.aqi)}
                      eventHandlers={{
                        click: () => setSelectedSensor(sensor),
                      }}
                    >
                      <Popup>
                        <VStack gap={2} align="start" minW="200px">
                          <Text fontWeight="bold">{sensor.name}</Text>
                          <Text fontSize="sm" color="gray.600">
                            {sensor.location}
                          </Text>
                          <SimpleGrid columns={2} gap={2} w="full">
                            <Text fontSize="sm">
                              AQI: <strong>{sensor.aqi}</strong>
                            </Text>
                            <Text fontSize="sm">
                              الحرارة: <strong>{sensor.temperature}°C</strong>
                            </Text>
                            <Text fontSize="sm">
                              الرطوبة: <strong>{sensor.humidity}%</strong>
                            </Text>
                            <Text fontSize="sm">
                              الضوضاء: <strong>{sensor.noiseLevel} dB</strong>
                            </Text>
                          </SimpleGrid>
                        </VStack>
                      </Popup>
                    </Marker>
                  ))}
                </MapContainer>
              </Box>
            </VStack>
          </Box>

          {/* Selected Sensor Details */}
          <Box
            p={4}
            bg={bgColor}
            borderRadius="md"
            borderWidth="1px"
            borderColor={borderColor}
          >
            <VStack gap={4} align="stretch">
              <Heading size="md">تفاصيل المستشعر</Heading>

              {selectedSensor ? (
                <VStack gap={6} align="stretch">
                  <VStack align="start" gap={2}>
                    <Text fontSize="xl" fontWeight="bold">
                      {selectedSensor.name}
                    </Text>
                    <HStack>
                      <Icon as={MapPin} color={secondaryTextColor} />
                      <Text color={textColor}>{selectedSensor.location}</Text>
                    </HStack>
                    <Badge
                      colorScheme={
                        selectedSensor.status === "active"
                          ? "green"
                          : selectedSensor.status === "maintenance"
                            ? "yellow"
                            : "red"
                      }
                    >
                      {selectedSensor.status === "active"
                        ? "نشط"
                        : selectedSensor.status === "maintenance"
                          ? "صيانة"
                          : "غير نشط"}
                    </Badge>
                  </VStack>

                  <SimpleGrid columns={2} gap={6}>
                    <Gauge
                      value={selectedSensor.aqi}
                      max={200}
                      label="مؤشر جودة الهواء"
                      unit="AQI"
                      color="purple"
                    />
                    <Gauge
                      value={selectedSensor.temperature}
                      max={50}
                      label="درجة الحرارة"
                      unit="°C"
                      color="red"
                    />
                    <Gauge
                      value={selectedSensor.humidity}
                      max={100}
                      label="الرطوبة"
                      unit="%"
                      color="blue"
                    />
                    <Gauge
                      value={selectedSensor.noiseLevel}
                      max={100}
                      label="مستوى الضوضاء"
                      unit="dB"
                      color="orange"
                    />
                  </SimpleGrid>

                  <Text
                    fontSize="sm"
                    color={secondaryTextColor}
                    textAlign="center"
                  >
                    آخر تحديث:{" "}
                    {new Date(selectedSensor.lastUpdated).toLocaleString(
                      "ar-JO",
                    )}
                  </Text>
                </VStack>
              ) : (
                <Box textAlign="center" py={8}>
                  <Icon as={MapPin} boxSize="48px" color={secondaryTextColor} />
                  <Text color={secondaryTextColor} mt={2}>
                    اختر مستشعراً من الخريطة لعرض التفاصيل
                  </Text>
                </Box>
              )}
            </VStack>
          </Box>
        </Grid>

        {/* Sensor Cards Grid */}
        <Box
          p={6}
          bg={bgColor}
          borderRadius="md"
          borderWidth="1px"
          borderColor={borderColor}
        >
          <VStack gap={6} align="stretch">
            <Heading size="md">جميع المستشعرات</Heading>
            <SimpleGrid columns={{ base: 1, md: 2, lg: 3 }} gap={6}>
              {sensors.map((sensor) => (
                <SensorCard
                  key={sensor.id}
                  sensor={sensor}
                  onClick={() => setSelectedSensor(sensor)}
                />
              ))}
            </SimpleGrid>
          </VStack>
        </Box>

        {/* Historical Data Chart */}
        <Box
          p={6}
          bg={bgColor}
          borderRadius="md"
          borderWidth="1px"
          borderColor={borderColor}
        >
          <VStack gap={6} align="stretch">
            <Heading size="md">الرسم البياني التاريخي</Heading>
            <Box height="400px">
              <HistoricalChart />
            </Box>
          </VStack>
        </Box>
      </VStack>
    </Container>
  )
}

export default EnvironmentalMonitoring
