import {
  Badge,
  Box,
  Card,
  Flex,
  Grid,
  HStack,
  Heading,
  Progress,
  SimpleGrid,
  Spinner,
  Text,
  VStack,
} from "@chakra-ui/react"
import {
  Activity,
  AlertTriangle,
  BarChart3,
  CheckCircle,
  Clock,
  PieChart,
  Shield,
  Target,
  XCircle,
  Zap,
} from "lucide-react"

import { useAISurveillance } from "../../hooks/useAISurveillance"
import { useRTL } from "../../hooks/useRTL"



interface SystemHealthVisualizationProps {
  score: number
  loading?: boolean
  breakdown?: {
    security: number
    performance: number
    stability: number
    accuracy: number
  }
}

const SystemHealthVisualization = ({
  score,
  loading,
  breakdown,
}: SystemHealthVisualizationProps) => {
  const { getTextAlign } = useRTL()

  const getHealthColor = (score: number) => {
    if (score >= 90) return "green"
    if (score >= 70) return "yellow"
    if (score >= 50) return "orange"
    return "red"
  }

  const getHealthStatus = (score: number) => {
    if (score >= 90) return "ممتاز"
    if (score >= 70) return "جيد"
    if (score >= 50) return "متوسط"
    return "ضعيف"
  }

  const defaultBreakdown = {
    security: 95,
    performance: 88,
    stability: 92,
    accuracy: 87,
  }

  const healthBreakdown = breakdown || defaultBreakdown

  return (
    <Card.Root>
      <Card.Header>
        <Flex justify="space-between" align="center">
          <Heading size="md" textAlign={getTextAlign()}>
            صحة النظام الشاملة
          </Heading>
          <Badge colorScheme={getHealthColor(score)} size="lg">
            {getHealthStatus(score)}
          </Badge>
        </Flex>
      </Card.Header>
      <Card.Body>
        <VStack gap={6}>
          {/* Overall Health Score */}
          <Box textAlign="center" w="full">
            {loading ? (
              <Spinner size="xl" />
            ) : (
              <VStack gap={2}>
                <Box
                  w="120px"
                  h="120px"
                  borderRadius="full"
                  bg={`${getHealthColor(score)}.100`}
                  display="flex"
                  alignItems="center"
                  justifyContent="center"
                  mx="auto"
                  border={`4px solid var(--chakra-colors-${getHealthColor(
                    score,
                  )}-500)`}
                >
                  <VStack gap={0}>
                    <Text
                      fontSize="2xl"
                      fontWeight="bold"
                      color={`${getHealthColor(score)}.500`}
                    >
                      {score.toFixed(1)}%
                    </Text>
                    <Text fontSize="xs" color="gray.500">
                      الصحة العامة
                    </Text>
                  </VStack>
                </Box>
              </VStack>
            )}
          </Box>

          {/* Health Breakdown */}
          <Grid templateColumns="1fr 1fr" gap={4} w="full">
            <VStack gap={3}>
              <HStack justify="space-between" w="full">
                <HStack gap={2}>
                  <Shield size={16} color="var(--chakra-colors-green-500)" />
                  <Text fontSize="sm" textAlign={getTextAlign()}>
                    الأمان
                  </Text>
                </HStack>
                <Text fontSize="sm" fontWeight="medium">
                  {healthBreakdown.security}%
                </Text>
              </HStack>
              <Progress.Root
                value={healthBreakdown.security}
                w="full"
                colorScheme="green"
                size="sm"
              >
                <Progress.Track>
                  <Progress.Range />
                </Progress.Track>
              </Progress.Root>
            </VStack>

            <VStack gap={3}>
              <HStack justify="space-between" w="full">
                <HStack gap={2}>
                  <Zap size={16} color="var(--chakra-colors-blue-500)" />
                  <Text fontSize="sm" textAlign={getTextAlign()}>
                    الأداء
                  </Text>
                </HStack>
                <Text fontSize="sm" fontWeight="medium">
                  {healthBreakdown.performance}%
                </Text>
              </HStack>
              <Progress.Root
                value={healthBreakdown.performance}
                w="full"
                colorScheme="blue"
                size="sm"
              >
                <Progress.Track>
                  <Progress.Range />
                </Progress.Track>
              </Progress.Root>
            </VStack>

            <VStack gap={3}>
              <HStack justify="space-between" w="full">
                <HStack gap={2}>
                  <Activity size={16} color="var(--chakra-colors-purple-500)" />
                  <Text fontSize="sm" textAlign={getTextAlign()}>
                    الاستقرار
                  </Text>
                </HStack>
                <Text fontSize="sm" fontWeight="medium">
                  {healthBreakdown.stability}%
                </Text>
              </HStack>
              <Progress.Root
                value={healthBreakdown.stability}
                w="full"
                colorScheme="purple"
                size="sm"
              >
                <Progress.Track>
                  <Progress.Range />
                </Progress.Track>
              </Progress.Root>
            </VStack>

            <VStack gap={3}>
              <HStack justify="space-between" w="full">
                <HStack gap={2}>
                  <Target size={16} color="var(--chakra-colors-orange-500)" />
                  <Text fontSize="sm" textAlign={getTextAlign()}>
                    الدقة
                  </Text>
                </HStack>
                <Text fontSize="sm" fontWeight="medium">
                  {healthBreakdown.accuracy}%
                </Text>
              </HStack>
              <Progress.Root
                value={healthBreakdown.accuracy}
                w="full"
                colorScheme="orange"
                size="sm"
              >
                <Progress.Track>
                  <Progress.Range />
                </Progress.Track>
              </Progress.Root>
            </VStack>
          </Grid>
        </VStack>
      </Card.Body>
    </Card.Root>
  )
}

interface DetectionTypeData {
  type: string
  count: number
  percentage: number
  label: string
  color: string
}

interface DetectionTypeVisualizationProps {
  detectionTypes?: DetectionTypeData[]
  loading?: boolean
}

const DetectionTypeVisualization = ({
  detectionTypes,
  loading,
}: DetectionTypeVisualizationProps) => {
  const { getTextAlign } = useRTL()

  const defaultTypes: DetectionTypeData[] = [
    {
      type: "person",
      count: 1250,
      percentage: 35,
      label: "أشخاص",
      color: "blue",
    },
    {
      type: "vehicle",
      count: 890,
      percentage: 25,
      label: "مركبات",
      color: "green",
    },
    {
      type: "object",
      count: 650,
      percentage: 18,
      label: "كائنات",
      color: "purple",
    },
    {
      type: "face",
      count: 420,
      percentage: 12,
      label: "وجوه",
      color: "orange",
    },
    {
      type: "license_plate",
      count: 360,
      percentage: 10,
      label: "لوحات",
      color: "red",
    },
  ]

  const types = detectionTypes || defaultTypes

  return (
    <Card.Root>
      <Card.Header>
        <Flex justify="space-between" align="center">
          <Heading size="md" textAlign={getTextAlign()}>
            أنواع الاكتشافات
          </Heading>
          <PieChart size={20} color="var(--chakra-colors-gray-500)" />
        </Flex>
      </Card.Header>
      <Card.Body>
        {loading ? (
          <Flex justify="center" p={4}>
            <Spinner />
          </Flex>
        ) : (
          <VStack gap={4} align="stretch">
            {types.map((type, index) => (
              <Box key={type.type || index}>
                <Flex justify="space-between" align="center" mb={2}>
                  <HStack gap={2}>
                    <Box
                      w={3}
                      h={3}
                      bg={`${type.color}.500`}
                      borderRadius="full"
                    />
                    <Text fontSize="sm" textAlign={getTextAlign()}>
                      {type.label}
                    </Text>
                  </HStack>
                  <HStack gap={2}>
                    <Text fontSize="sm" fontWeight="medium">
                      {type.count.toLocaleString()}
                    </Text>
                    <Text fontSize="xs" color="gray.500">
                      ({type.percentage}%)
                    </Text>
                  </HStack>
                </Flex>
                <Progress.Root
                  value={type.percentage}
                  w="full"
                  colorScheme={type.color}
                  size="sm"
                >
                  <Progress.Track>
                    <Progress.Range />
                  </Progress.Track>
                </Progress.Root>
              </Box>
            ))}
          </VStack>
        )}
      </Card.Body>
    </Card.Root>
  )
}

interface PerformanceMetricsProps {
  metrics?: {
    avgProcessingTime: number
    throughput: number
    accuracy: number
    uptime: number
  }
  loading?: boolean
}

const PerformanceMetrics = ({ metrics, loading }: PerformanceMetricsProps) => {
  const { getTextAlign } = useRTL()

  const defaultMetrics = {
    avgProcessingTime: 125, // ms
    throughput: 450, // detections per minute
    accuracy: 94.2, // percentage
    uptime: 99.8, // percentage
  }

  const performanceData = metrics || defaultMetrics

  return (
    <Card.Root>
      <Card.Header>
        <Flex justify="space-between" align="center">
          <Heading size="md" textAlign={getTextAlign()}>
            مقاييس الأداء
          </Heading>
          <BarChart3 size={20} color="var(--chakra-colors-gray-500)" />
        </Flex>
      </Card.Header>
      <Card.Body>
        {loading ? (
          <Flex justify="center" p={4}>
            <Spinner />
          </Flex>
        ) : (
          <SimpleGrid columns={2} gap={4}>
            <VStack gap={2}>
              <Clock size={24} color="var(--chakra-colors-blue-500)" />
              <Text fontSize="xs" color="gray.500" textAlign={getTextAlign()}>
                متوسط وقت المعالجة
              </Text>
              <Text fontSize="lg" fontWeight="bold" color="blue.500">
                {performanceData.avgProcessingTime}ms
              </Text>
            </VStack>

            <VStack gap={2}>
              <Activity size={24} color="var(--chakra-colors-green-500)" />
              <Text fontSize="xs" color="gray.500" textAlign={getTextAlign()}>
                الإنتاجية
              </Text>
              <Text fontSize="lg" fontWeight="bold" color="green.500">
                {performanceData.throughput}/دقيقة
              </Text>
            </VStack>

            <VStack gap={2}>
              <Target size={24} color="var(--chakra-colors-purple-500)" />
              <Text fontSize="xs" color="gray.500" textAlign={getTextAlign()}>
                الدقة الإجمالية
              </Text>
              <Text fontSize="lg" fontWeight="bold" color="purple.500">
                {performanceData.accuracy}%
              </Text>
            </VStack>

            <VStack gap={2}>
              <CheckCircle size={24} color="var(--chakra-colors-orange-500)" />
              <Text fontSize="xs" color="gray.500" textAlign={getTextAlign()}>
                وقت التشغيل
              </Text>
              <Text fontSize="lg" fontWeight="bold" color="orange.500">
                {performanceData.uptime}%
              </Text>
            </VStack>
          </SimpleGrid>
        )}
      </Card.Body>
    </Card.Root>
  )
}

export const AISystemVisualization = () => {
  const { useDashboard } = useAISurveillance()
  const { data: dashboard, isLoading, error } = useDashboard()
  const { getTextAlign } = useRTL()

  if (error) {
    return (
      <Card.Root>
        <Card.Body>
          <VStack gap={4} py={8}>
            <XCircle size={48} color="var(--chakra-colors-red-500)" />
            <Text color="red.500" textAlign={getTextAlign()}>
              خطأ في تحميل بيانات النظام
            </Text>
            <Text fontSize="sm" color="gray.500" textAlign={getTextAlign()}>
              فشل في تحميل بيانات المراقبة. يرجى المحاولة مرة أخرى.
            </Text>
          </VStack>
        </Card.Body>
      </Card.Root>
    )
  }

  return (
    <VStack gap={6} align="stretch">
      {/* Header */}
      <Box>
        <Heading size="lg" textAlign={getTextAlign()}>
          مراقبة النظام المرئية
        </Heading>
        <Text color="gray.600" textAlign={getTextAlign()}>
          تصور شامل لحالة وأداء نظام المراقبة بالذكاء الاصطناعي
        </Text>
      </Box>

      {/* Detailed Visualizations */}
      <Grid templateColumns={{ base: "1fr", lg: "1fr 1fr" }} gap={6}>
        <SystemHealthVisualization
          score={dashboard?.system_health_score || 0}
          loading={isLoading}
        />
        <DetectionTypeVisualization loading={isLoading} />
      </Grid>

      {/* Performance Metrics */}
      <PerformanceMetrics loading={isLoading} />

      {/* Critical Status Indicators */}
      {dashboard?.critical_alerts && dashboard.critical_alerts > 0 && (
        <Card.Root borderColor="red.500" borderWidth="2px">
          <Card.Body>
            <Flex align="center" gap={3}>
              <AlertTriangle size={24} color="var(--chakra-colors-red-500)" />
              <VStack align="start" gap={1}>
                <Text
                  fontWeight="bold"
                  color="red.500"
                  textAlign={getTextAlign()}
                >
                  تنبيهات حرجة نشطة
                </Text>
                <Text fontSize="sm" color="gray.600" textAlign={getTextAlign()}>
                  يوجد {dashboard.critical_alerts} تنبيه حرج يتطلب اهتماماً فورياً
                </Text>
              </VStack>
            </Flex>
          </Card.Body>
        </Card.Root>
      )}
    </VStack>
  )
}
