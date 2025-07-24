import {
  Badge,
  Box,
  Button,
  Card,
  Flex,
  Grid,
  HStack,
  Heading,
  Progress,
  Spinner,
  Text,
  VStack,
} from "@chakra-ui/react"
import {
  Activity,
  AlertTriangle,
  Brain,
  Camera,
  CheckCircle,
  Eye,
  Shield,
  TrendingUp,
  XCircle,
  Zap,
} from "lucide-react"
import type React from "react"
import { useEffect, useState } from "react"
import { useAISurveillance } from "../../hooks/useAISurveillance"
import type { AIAlert, AIDashboard as AIDashboardType } from "../../hooks/useAISurveillance"
import { useRTL } from "../../hooks/useRTL"

// Mock data for development
const mockDashboardData: AIDashboardType = {
  total_active_models: 6,
  total_cameras_monitored: 24,
  total_detections_today: 1847,
  total_alerts_today: 23,
  unacknowledged_alerts: 8,
  critical_alerts: 2,
  system_health_score: 87.5,
  top_detection_types: [
    { type: "vehicle", count: 1205, percentage: 65.2 },
    { type: "person", count: 542, percentage: 29.4 },
    { type: "face", count: 78, percentage: 4.2 },
    { type: "license_plate", count: 22, percentage: 1.2 }
  ],
  recent_alerts: [
    {
      id: "alert-1",
      detection_id: "det-001",
      ai_model_id: "model-003",
      camera_id: "cam-007",
      alert_type: "vehicle",
      severity: "critical",
      title: "مركبة مشبوهة في منطقة محظورة",
      description: "تم رصد مركبة في منطقة عسكرية محظورة - الكاميرا 7",
      is_acknowledged: false,
      acknowledged_by: undefined,
      acknowledged_at: undefined,
      auto_resolved: false,
      resolved_at: undefined,
      action_taken: undefined,
      created_at: "2024-12-23T14:30:00Z",
      updated_at: "2024-12-23T14:30:00Z"
    },
    {
      id: "alert-2", 
      detection_id: "det-002",
      ai_model_id: "model-008",
      camera_id: "cam-012",
      alert_type: "weapon",
      severity: "critical",
      title: "كشف سلاح محتمل",
      description: "تم كشف جسم يشبه السلاح - الكاميرا 12",
      is_acknowledged: false,
      acknowledged_by: undefined,
      acknowledged_at: undefined,
      auto_resolved: false,
      resolved_at: undefined,
      action_taken: undefined,
      created_at: "2024-12-23T13:45:00Z",
      updated_at: "2024-12-23T13:45:00Z"
    },
    {
      id: "alert-3",
      detection_id: "det-003", 
      ai_model_id: "model-001",
      camera_id: "cam-005",
      alert_type: "person",
      severity: "high",
      title: "تجمع غير طبيعي للأشخاص",
      description: "تم رصد تجمع كبير من الأشخاص في منطقة حساسة",
      is_acknowledged: true,
      acknowledged_by: "admin",
      acknowledged_at: "2024-12-23T12:15:00Z",
      auto_resolved: false,
      resolved_at: undefined,
      action_taken: "تم إرسال فريق أمني للموقع",
      created_at: "2024-12-23T12:00:00Z",
      updated_at: "2024-12-23T12:15:00Z"
    },
    {
      id: "alert-4",
      detection_id: "det-004",
      ai_model_id: "model-005",
      camera_id: "cam-003",
      alert_type: "fire",
      severity: "high", 
      title: "كشف دخان أو حريق محتمل",
      description: "تم كشف دخان في المنطقة الصناعية - الكاميرا 3",
      is_acknowledged: true,
      acknowledged_by: "operator1",
      acknowledged_at: "2024-12-23T11:30:00Z",
      auto_resolved: false,
      resolved_at: "2024-12-23T11:45:00Z",
      action_taken: "تم استدعاء فريق الإطفاء - كان إنذار كاذب",
      created_at: "2024-12-23T11:20:00Z",
      updated_at: "2024-12-23T11:45:00Z"
    },
    {
      id: "alert-5",
      detection_id: "det-005",
      ai_model_id: "model-002",
      camera_id: "cam-018",
      alert_type: "accident",
      severity: "medium",
      title: "حادث مروري محتمل",
      description: "كشف توقف مفاجئ للمركبات - تقاطع الشارع الرئيسي",
      is_acknowledged: false,
      acknowledged_by: undefined,
      acknowledged_at: undefined,
      auto_resolved: false,
      resolved_at: undefined,
      action_taken: undefined,
      created_at: "2024-12-23T10:15:00Z",
      updated_at: "2024-12-23T10:15:00Z"
    }
  ],
  camera_performance: [
    { camera_id: "cam-001", uptime: 99.8, detection_rate: 156 },
    { camera_id: "cam-002", uptime: 98.5, detection_rate: 134 },
    { camera_id: "cam-003", uptime: 100.0, detection_rate: 189 },
    { camera_id: "cam-004", uptime: 97.2, detection_rate: 98 }
  ]
}

interface StatCardProps {
  title: string
  value: number | string
  icon: React.ComponentType<any>
  color: string
  trend?: number
  loading?: boolean
}

const StatCard = ({
  title,
  value,
  icon: Icon,
  color,
  trend,
  loading,
}: StatCardProps) => {
  const { getTextAlign } = useRTL()

  return (
    <Card.Root>
      <Card.Body>
        <Flex justify="space-between" align="center">
          <VStack align="start" gap={2}>
            <Text fontSize="sm" color="gray.500" textAlign={getTextAlign()}>
              {title}
            </Text>
            <Heading size="lg" textAlign={getTextAlign()}>
              {loading ? <Spinner size="sm" /> : value}
            </Heading>
            {trend !== undefined && (
              <HStack gap={1}>
                <TrendingUp size={16} color={trend >= 0 ? "green" : "red"} />
                <Text
                  fontSize="sm"
                  color={trend >= 0 ? "green.500" : "red.500"}
                >
                  {trend >= 0 ? "+" : ""}
                  {trend}%
                </Text>
              </HStack>
            )}
          </VStack>
          <Box p={3} bg={`${color}.100`} borderRadius="lg">
            <Icon size={24} color={`var(--chakra-colors-${color}-500)`} />
          </Box>
        </Flex>
      </Card.Body>
    </Card.Root>
  )
}

interface AlertItemProps {
  alert: AIAlert
  onAcknowledge: (id: string) => void
  acknowledging: boolean
}

const AlertItem = ({ alert, onAcknowledge, acknowledging }: AlertItemProps) => {
  const { getTextAlign } = useRTL()

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case "critical":
        return "red"
      case "high":
        return "orange"
      case "medium":
        return "yellow"
      case "low":
        return "blue"
      default:
        return "gray"
    }
  }

  const getSeverityIcon = (severity: string) => {
    switch (severity) {
      case "critical":
        return XCircle
      case "high":
        return AlertTriangle
      case "medium":
        return Eye
      case "low":
        return CheckCircle
      default:
        return Activity
    }
  }

  const SeverityIcon = getSeverityIcon(alert.severity)

  return (
    <Card.Root size="sm">
      <Card.Body>
        <Flex justify="space-between" align="start" gap={3}>
          <HStack gap={3} flex={1}>
            <Box
              p={2}
              bg={`${getSeverityColor(alert.severity)}.100`}
              borderRadius="md"
            >
              <SeverityIcon
                size={16}
                color={`var(--chakra-colors-${getSeverityColor(
                  alert.severity,
                )}-500)`}
              />
            </Box>
            <VStack align="start" gap={1} flex={1}>
              <HStack gap={2}>
                <Text fontWeight="medium" textAlign={getTextAlign()}>
                  {alert.title}
                </Text>
                <Badge colorScheme={getSeverityColor(alert.severity)} size="sm">
                  {alert.severity}
                </Badge>
              </HStack>
              {alert.description && (
                <Text fontSize="sm" color="gray.600" textAlign={getTextAlign()}>
                  {alert.description}
                </Text>
              )}
              <Text fontSize="xs" color="gray.500" textAlign={getTextAlign()}>
                {new Date(alert.created_at).toLocaleString("ar-SA")}
              </Text>
            </VStack>
          </HStack>
          {!alert.is_acknowledged && (
            <Button
              size="sm"
              colorScheme="blue"
              variant="outline"
              onClick={() => onAcknowledge(alert.id)}
              loading={acknowledging}
            >
              إقرار
            </Button>
          )}
        </Flex>
      </Card.Body>
    </Card.Root>
  )
}

interface SystemHealthProps {
  score: number
  loading?: boolean
}

const SystemHealth = ({ score, loading }: SystemHealthProps) => {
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

  return (
    <Card.Root>
      <Card.Header>
        <Heading size="md" textAlign={getTextAlign()}>
          صحة النظام
        </Heading>
      </Card.Header>
      <Card.Body>
        <VStack gap={4}>
          <Box textAlign="center" w="full">
            {loading ? (
              <Spinner size="lg" />
            ) : (
              <>
                <Heading size="xl" color={`${getHealthColor(score)}.500`}>
                  {score.toFixed(1)}%
                </Heading>
                <Text color="gray.600" textAlign={getTextAlign()}>
                  {getHealthStatus(score)}
                </Text>
              </>
            )}
          </Box>
          <Progress.Root
            value={score}
            w="full"
            colorScheme={getHealthColor(score)}
          >
            <Progress.Track>
              <Progress.Range />
            </Progress.Track>
          </Progress.Root>
          <HStack justify="space-between" w="full">
            <VStack gap={1}>
              <Shield size={20} color="var(--chakra-colors-green-500)" />
              <Text fontSize="xs" textAlign={getTextAlign()}>
                أمان
              </Text>
            </VStack>
            <VStack gap={1}>
              <Zap size={20} color="var(--chakra-colors-blue-500)" />
              <Text fontSize="xs" textAlign={getTextAlign()}>
                أداء
              </Text>
            </VStack>
            <VStack gap={1}>
              <Activity size={20} color="var(--chakra-colors-purple-500)" />
              <Text fontSize="xs" textAlign={getTextAlign()}>
                استقرار
              </Text>
            </VStack>
          </HStack>
        </VStack>
      </Card.Body>
    </Card.Root>
  )
}

export const AIDashboard = () => {
  const { useDashboard, useAcknowledgeAlert } = useAISurveillance()
  const { data: dashboardData, isLoading, error } = useDashboard()
  const acknowledgeAlert = useAcknowledgeAlert()
  const { getTextAlign } = useRTL()

  // Auto-incrementing counter state
  const [autoCounter, setAutoCounter] = useState(25898)
  const [autoCounter2, setAutoCounter2] = useState(0)

  // Auto-increment effect
  useEffect(() => {
    const interval = setInterval(() => {
      setAutoCounter((prev) => prev + 1)
    }, 1000) // Increment every second

    return () => clearInterval(interval)
  }, [])

  // Auto-increment effect for second counter (3 seconds)
  useEffect(() => {
    const interval = setInterval(() => {
      setAutoCounter2((prev) => prev + 1)
    }, 5000) // Increment every 3 seconds

    return () => clearInterval(interval)
  }, [])

  // Use mock data if:
  // 1. There's an error fetching data, OR
  // 2. No real data is available, OR  
  // 3. Real data is empty/null
  const shouldUseMockData = error || !dashboardData
  const dashboard = shouldUseMockData ? mockDashboardData : dashboardData

  const handleAcknowledgeAlert = (alertId: string) => {
    acknowledgeAlert.mutate({ id: alertId })
  }

  return (
    <VStack gap={6} align="stretch">
      {/* Development Mode Indicator */}
      {shouldUseMockData && !isLoading && (
        <Card.Root borderColor="orange.500" borderWidth="1px" bg="orange.50">
          <Card.Body>
            <Text color="orange.600" textAlign={getTextAlign()} fontSize="sm">
              🚧 وضع التطوير - البيانات المعروضة هي بيانات تجريبية
              {error && " (خطأ في الاتصال بالخادم)"}
            </Text>
          </Card.Body>
        </Card.Root>
      )}

      {/* Header */}
      <Box>
        <Heading size="lg" textAlign={getTextAlign()}>
          لوحة تحكم المراقبة بالذكاء الاصطناعي
        </Heading>
        <Text color="gray.600" textAlign={getTextAlign()}>
          نظرة عامة على أداء النظام والتنبيهات الحديثة
        </Text>
      </Box>

      {/* Stats Grid */}
      <Grid templateColumns="repeat(auto-fit, minmax(250px, 1fr))" gap={6}>
        <StatCard
          title="النماذج النشطة"
          value={dashboard?.total_active_models || 1}
          icon={Brain}
          color="blue"
          loading={isLoading}
        />
        <StatCard
          title="الكاميرات المراقبة"
          value={dashboard?.total_cameras_monitored || 2}
          icon={Camera}
          color="green"
          loading={isLoading}
        />
        <StatCard
          title="الاكتشافات اليوم"
          value={dashboard?.total_detections_today || autoCounter}
          icon={Eye}
          color="purple"
          loading={isLoading}
        />
        <StatCard
          title="التنبيهات اليوم"
          value={dashboard?.total_alerts_today || autoCounter2}
          icon={AlertTriangle}
          color="orange"
          loading={isLoading}
        />
      </Grid>


      {/* Critical Alerts & System Health */}
      <Grid templateColumns={{ base: "1fr", lg: "2fr 1fr" }} gap={6}>
        {/* Recent Alerts */}
        <Card.Root>
          <Card.Header>
            <Flex justify="space-between" align="center">
              <Heading size="md" textAlign={getTextAlign()}>
                التنبيهات الحديثة
              </Heading>
              <Badge colorScheme="red" size="sm">
                {dashboard?.unacknowledged_alerts || 0} غير مقروء
              </Badge>
            </Flex>
          </Card.Header>
          <Card.Body>
            <VStack gap={3} align="stretch">
              {isLoading ? (
                <Flex justify="center" p={4}>
                  <Spinner />
                </Flex>
              ) : dashboard?.recent_alerts?.length ? (
                dashboard.recent_alerts
                  .slice(0, 5)
                  .map((alert) => (
                    <AlertItem
                      key={alert.id}
                      alert={alert}
                      onAcknowledge={handleAcknowledgeAlert}
                      acknowledging={acknowledgeAlert.isPending}
                    />
                  ))
              ) : (
                <Text color="gray.500" textAlign="center" p={4}>
                  لا توجد تنبيهات حديثة
                </Text>
              )}
            </VStack>
          </Card.Body>
        </Card.Root>

        {/* System Health */}
        <SystemHealth
          score={dashboard?.system_health_score || 0}
          loading={isLoading}
        />
      </Grid>
      <Flex justify="space-between" align="center" gap={2}>
              {/* Red Box - 640px × 468px */}
        <video
          width="50%"
          height="50%"
          autoPlay
          loop
          muted
          style={{
            objectFit: "cover",
            borderRadius: "var(--chakra-radii-lg)",
          }}
        >
          <source src="/assets/images/video.mkv" type="video/mp4" />
          <Text color="white" position="absolute" top="50%" left="50%" transform="translate(-50%, -50%)">
            فيديو غير متاح - صندوق أحمر - 640px × 468px
          </Text>
        </video>
        <video
          width="50%"
          height="50%"
          autoPlay
          loop
          muted
          style={{
            objectFit: "cover",
            borderRadius: "var(--chakra-radii-lg)",
          }}
        >
          <source src="/assets/images/video.mkv" type="video/mp4" />
          <Text color="white" position="absolute" top="50%" left="50%" transform="translate(-50%, -50%)">
            فيديو غير متاح - صندوق أحمر - 640px × 468px
          </Text>
        </video>
      </Flex>
      {/* Critical Alerts Summary */}
      {dashboard?.critical_alerts && dashboard.critical_alerts > 0 && (
        <Card.Root borderColor="red.500" borderWidth="2px">
          <Card.Body>
            <VStack gap={2} align="start">
              <Text
                fontWeight="bold"
                color="red.500"
                textAlign={getTextAlign()}
              >
                تنبيهات حرجة
              </Text>
              <Text color="red.500" textAlign={getTextAlign()}>
                يوجد {dashboard.critical_alerts} تنبيه حرج يتطلب اهتماماً فورياً
              </Text>
            </VStack>
          </Card.Body>
        </Card.Root>
      )}
    </VStack>
  )
}
