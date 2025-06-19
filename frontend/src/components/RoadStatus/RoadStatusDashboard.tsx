import { RTLBox } from "@/components/ui/rtl-box"
import useCustomToast from "@/hooks/useCustomToast"
import { useRTL } from "@/hooks/useRTL"
import {
  Badge,
  Box,
  Button,
  Card,
  Container,
  Flex,
  Grid,
  HStack,
  Heading,
  Progress,
  Text,
  VStack,
} from "@chakra-ui/react"
import {
  AlertTriangle,
  CheckCircle,
  Clock,
  RefreshCw,
  TrendingDown,
  TrendingUp,
} from "lucide-react"
import { useState } from "react"
import CriticalTrafficAlerts from "./CriticalTrafficAlerts"

interface RoadStatusSummary {
  total_roads: number
  excellent_roads: number
  good_roads: number
  moderate_roads: number
  poor_roads: number
  critical_roads: number
  no_data_roads: number
  overall_network_health: number
  worst_roads: Array<{
    road_id: string
    road_name: string
    avg_delay_percentage: number
    status: string
  }>
  best_roads: Array<{
    road_id: string
    road_name: string
    avg_delay_percentage: number
    status: string
  }>
  last_updated: string
}

interface RoadStatusCardProps {
  title: string
  count: number
  percentage: number
  color: string
  icon: React.ReactNode
}

function RoadStatusCard({
  title,
  count,
  percentage,
  color,
  icon,
}: RoadStatusCardProps) {
  const { getTextAlign } = useRTL()

  return (
    <Card.Root>
      <Card.Body>
        <HStack justify="space-between">
          <VStack align="start" gap={2}>
            <Text fontSize="sm" color="gray.600" textAlign={getTextAlign()}>
              {title}
            </Text>
            <Text fontSize="2xl" fontWeight="bold" textAlign={getTextAlign()}>
              {count}
            </Text>
            <Text fontSize="xs" color="gray.500" textAlign={getTextAlign()}>
              {percentage.toFixed(1)}% من إجمالي الطرق
            </Text>
          </VStack>
          <Box color={color} fontSize="2xl">
            {icon}
          </Box>
        </HStack>
      </Card.Body>
    </Card.Root>
  )
}

interface NetworkHealthGaugeProps {
  health: number
}

function NetworkHealthGauge({ health }: NetworkHealthGaugeProps) {
  const { getTextAlign } = useRTL()

  const getHealthColor = (value: number) => {
    if (value >= 80) return "green.500"
    if (value >= 60) return "yellow.500"
    if (value >= 40) return "orange.500"
    return "red.500"
  }

  const getHealthLabel = (value: number) => {
    if (value >= 80) return "ممتازة"
    if (value >= 60) return "جيدة"
    if (value >= 40) return "متوسطة"
    return "ضعيفة"
  }

  return (
    <Card.Root>
      <Card.Body>
        <Card.Title textAlign={getTextAlign()}>صحة الشبكة المرورية</Card.Title>
        <VStack gap={4}>
          <Box textAlign="center">
            <Text
              fontSize="4xl"
              fontWeight="bold"
              color={getHealthColor(health)}
            >
              {health.toFixed(1)}%
            </Text>
            <Badge colorScheme={getHealthColor(health).split(".")[0]} size="lg">
              {getHealthLabel(health)}
            </Badge>
          </Box>

          <Box w="full">
            <Progress.Root
              value={health}
              colorScheme={getHealthColor(health).split(".")[0]}
              size="lg"
            >
              <Progress.Track borderRadius="md">
                <Progress.Range />
              </Progress.Track>
            </Progress.Root>
          </Box>

          <Text fontSize="sm" color="gray.600" textAlign={getTextAlign()}>
            مؤشر شامل لحالة جميع الطرق في النظام
          </Text>
        </VStack>
      </Card.Body>
    </Card.Root>
  )
}

interface RoadListProps {
  title: string
  roads: Array<{
    road_id: string
    road_name: string
    avg_delay_percentage: number
    status: string
  }>
  type: "worst" | "best"
}

function RoadList({ title, roads, type }: RoadListProps) {
  const { getTextAlign } = useRTL()

  const getStatusColor = (status: string) => {
    switch (status) {
      case "EXCELLENT":
        return "green"
      case "GOOD":
        return "blue"
      case "MODERATE":
        return "yellow"
      case "POOR":
        return "orange"
      case "CRITICAL":
        return "red"
      default:
        return "gray"
    }
  }

  const getStatusText = (status: string) => {
    switch (status) {
      case "EXCELLENT":
        return "ممتازة"
      case "GOOD":
        return "جيدة"
      case "MODERATE":
        return "متوسطة"
      case "POOR":
        return "ضعيفة"
      case "CRITICAL":
        return "حرجة"
      default:
        return "غير محدد"
    }
  }

  return (
    <Card.Root>
      <Card.Body>
        <HStack justify="space-between" mb={4}>
          <Card.Title textAlign={getTextAlign()}>{title}</Card.Title>
          {type === "worst" ? (
            <Box color="red.500">
              <TrendingUp />
            </Box>
          ) : (
            <Box color="green.500">
              <TrendingDown />
            </Box>
          )}
        </HStack>
        <VStack gap={3} align="stretch">
          {roads.length === 0 ? (
            <Text color="gray.500" textAlign={getTextAlign()}>
              لا توجد بيانات متاحة
            </Text>
          ) : (
            roads.map((road, index) => (
              <Box key={road.road_id} p={3} bg="gray.50" borderRadius="md">
                <HStack justify="space-between">
                  <VStack align="start" gap={1}>
                    <Text fontWeight="semibold" textAlign={getTextAlign()}>
                      {road.road_name}
                    </Text>
                    <HStack gap={2}>
                      <Badge
                        colorScheme={getStatusColor(road.status)}
                        size="sm"
                      >
                        {getStatusText(road.status)}
                      </Badge>
                      <Text fontSize="sm" color="gray.600">
                        تأخير: {road.avg_delay_percentage.toFixed(1)}%
                      </Text>
                    </HStack>
                  </VStack>
                  <Box>
                    <Text
                      fontSize="lg"
                      fontWeight="bold"
                      color={type === "worst" ? "red.500" : "green.500"}
                    >
                      #{index + 1}
                    </Text>
                  </Box>
                </HStack>
              </Box>
            ))
          )}
        </VStack>
      </Card.Body>
    </Card.Root>
  )
}

export default function RoadStatusDashboard() {
  const [, setRefreshTime] = useState(new Date())
  const { getTextAlign } = useRTL()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  // TODO: Implement this API endpoint in the backend
  // const { data: statusSummary, isLoading, error, refetch } = useQuery({
  //   queryKey: ["road-status-summary", refreshTime],
  //   queryFn: () => RoadsService.getRoadsStatusSummary({}),
  //   refetchInterval: 2 * 60 * 1000, // Refresh every 2 minutes (aligned with scheduler)
  //   refetchIntervalInBackground: true, // Continue refreshing when window not focused
  //   refetchOnWindowFocus: true, // Refresh when user returns to window
  // })

  // Mock data for development - remove when API is implemented
  const mockStatusSummary: RoadStatusSummary = {
    total_roads: 150,
    excellent_roads: 45,
    good_roads: 60,
    moderate_roads: 30,
    poor_roads: 10,
    critical_roads: 5,
    no_data_roads: 0,
    overall_network_health: 75.5,
    worst_roads: [
      {
        road_id: "1",
        road_name: "شارع الملك فهد",
        avg_delay_percentage: 85.2,
        status: "CRITICAL",
      },
      {
        road_id: "2",
        road_name: "طريق الأمير محمد بن سلمان",
        avg_delay_percentage: 72.1,
        status: "POOR",
      },
    ],
    best_roads: [
      {
        road_id: "3",
        road_name: "شارع العليا",
        avg_delay_percentage: 5.1,
        status: "EXCELLENT",
      },
      {
        road_id: "4",
        road_name: "طريق الملك عبدالله",
        avg_delay_percentage: 8.3,
        status: "EXCELLENT",
      },
    ],
    last_updated: new Date().toISOString(),
  }

  const isLoading = false
  const error = null
  const statusSummary = mockStatusSummary

  const handleRefresh = async () => {
    try {
      setRefreshTime(new Date())
      // await refetch()
      showSuccessToast("تم تحديث بيانات حالة الطرق بنجاح")
    } catch (err) {
      showErrorToast("فشل في تحديث بيانات حالة الطرق")
    }
  }

  if (isLoading) {
    return (
      <Container maxW="7xl" py={8}>
        <RTLBox>
          <VStack gap={6}>
            <Text textAlign={getTextAlign()}>
              جارٍ تحميل بيانات حالة الطرق...
            </Text>
            <Progress.Root size="lg">
              <Progress.Track>
                <Progress.Range />
              </Progress.Track>
            </Progress.Root>
          </VStack>
        </RTLBox>
      </Container>
    )
  }

  if (error || !statusSummary) {
    return (
      <Container maxW="7xl" py={8}>
        <RTLBox>
          <VStack gap={4}>
            <Box color="red.500" fontSize="3xl">
              <AlertTriangle />
            </Box>
            <Text color="red.600" textAlign={getTextAlign()}>
              فشل في تحميل بيانات حالة الطرق
            </Text>
            <Button onClick={handleRefresh}>
              <RefreshCw />
              إعادة المحاولة
            </Button>
          </VStack>
        </RTLBox>
      </Container>
    )
  }

  const summary = statusSummary as RoadStatusSummary

  const statusCards = [
    {
      title: "طرق ممتازة",
      count: summary.excellent_roads,
      percentage: (summary.excellent_roads / summary.total_roads) * 100,
      color: "green.500",
      icon: <CheckCircle />,
    },
    {
      title: "طرق جيدة",
      count: summary.good_roads,
      percentage: (summary.good_roads / summary.total_roads) * 100,
      color: "blue.500",
      icon: <CheckCircle />,
    },
    {
      title: "طرق متوسطة",
      count: summary.moderate_roads,
      percentage: (summary.moderate_roads / summary.total_roads) * 100,
      color: "yellow.500",
      icon: <Clock />,
    },
    {
      title: "طرق ضعيفة",
      count: summary.poor_roads,
      percentage: (summary.poor_roads / summary.total_roads) * 100,
      color: "orange.500",
      icon: <AlertTriangle />,
    },
    {
      title: "طرق حرجة",
      count: summary.critical_roads,
      percentage: (summary.critical_roads / summary.total_roads) * 100,
      color: "red.500",
      icon: <AlertTriangle />,
    },
  ]

  return (
    <Container maxW="7xl" py={8}>
      <RTLBox>
        <VStack gap={6} align="stretch">
          {/* Header */}
          <Flex justify="space-between" align="center">
            <Heading size="lg" textAlign={getTextAlign()}>
              لوحة تحكم حالة الطرق
            </Heading>
            <HStack gap={3}>
              <Text fontSize="sm" color="gray.600">
                آخر تحديث:{" "}
                {new Date(summary.last_updated).toLocaleString("ar-EG")}
              </Text>
              <Button size="sm" onClick={handleRefresh} variant="outline">
                <RefreshCw />
                تحديث
              </Button>
            </HStack>
          </Flex>

          {/* Critical Traffic Alerts */}
          <CriticalTrafficAlerts />

          {/* Summary Stats */}
          <Grid
            templateColumns={{
              base: "repeat(2, 1fr)",
              md: "repeat(3, 1fr)",
              lg: "repeat(5, 1fr)",
            }}
            gap={4}
          >
            {statusCards.map((card, index) => (
              <RoadStatusCard key={index} {...card} />
            ))}
          </Grid>

          {/* Network Health and Lists */}
          <Grid
            templateColumns={{
              base: "1fr",
              md: "1fr 1fr",
              lg: "1fr 1fr 1fr",
            }}
            gap={6}
          >
            {/* Network Health Gauge */}
            <NetworkHealthGauge health={summary.overall_network_health} />

            {/* Worst Roads */}
            <RoadList
              title="أسوأ الطرق (أعلى تأخير)"
              roads={summary.worst_roads}
              type="worst"
            />

            {/* Best Roads */}
            <RoadList
              title="أفضل الطرق (أقل تأخير)"
              roads={summary.best_roads}
              type="best"
            />
          </Grid>

          {/* Overall Statistics */}
          <Card.Root>
            <Card.Body>
              <Card.Title textAlign={getTextAlign()} mb={4}>
                إحصائيات عامة
              </Card.Title>
              <Grid
                templateColumns={{
                  base: "repeat(2, 1fr)",
                  md: "repeat(4, 1fr)",
                }}
                gap={6}
              >
                <VStack>
                  <Text fontSize="2xl" fontWeight="bold" color="blue.600">
                    {summary.total_roads}
                  </Text>
                  <Text
                    fontSize="sm"
                    color="gray.600"
                    textAlign={getTextAlign()}
                  >
                    إجمالي الطرق
                  </Text>
                </VStack>

                <VStack>
                  <Text fontSize="2xl" fontWeight="bold" color="green.600">
                    {summary.excellent_roads + summary.good_roads}
                  </Text>
                  <Text
                    fontSize="sm"
                    color="gray.600"
                    textAlign={getTextAlign()}
                  >
                    طرق بحالة جيدة
                  </Text>
                </VStack>

                <VStack>
                  <Text fontSize="2xl" fontWeight="bold" color="red.600">
                    {summary.critical_roads + summary.poor_roads}
                  </Text>
                  <Text
                    fontSize="sm"
                    color="gray.600"
                    textAlign={getTextAlign()}
                  >
                    طرق تحتاج تدخل
                  </Text>
                </VStack>

                <VStack>
                  <Text fontSize="2xl" fontWeight="bold" color="gray.600">
                    {summary.no_data_roads}
                  </Text>
                  <Text
                    fontSize="sm"
                    color="gray.600"
                    textAlign={getTextAlign()}
                  >
                    بدون بيانات
                  </Text>
                </VStack>
              </Grid>
            </Card.Body>
          </Card.Root>
        </VStack>
      </RTLBox>
    </Container>
  )
}
