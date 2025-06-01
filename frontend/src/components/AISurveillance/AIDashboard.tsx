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
import { useAISurveillance } from "../../hooks/useAISurveillance"
import type {
  AIAlert,
} from "../../hooks/useAISurveillance"
import { useRTL } from "../../hooks/useRTL"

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
  const { data: dashboard, isLoading, error } = useDashboard()
  const acknowledgeAlert = useAcknowledgeAlert()
  const { getTextAlign } = useRTL()

  const handleAcknowledgeAlert = (alertId: string) => {
    acknowledgeAlert.mutate({ id: alertId })
  }

  if (error) {
    return (
      <Card.Root borderColor="red.500" borderWidth="2px">
        <Card.Body>
          <VStack gap={2} align="start">
            <Text fontWeight="bold" color="red.500" textAlign={getTextAlign()}>
              خطأ في تحميل البيانات
            </Text>
            <Text color="red.500" textAlign={getTextAlign()}>
              فشل في تحميل بيانات لوحة التحكم. يرجى المحاولة مرة أخرى.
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
          value={dashboard?.total_active_models || 0}
          icon={Brain}
          color="blue"
          loading={isLoading}
        />
        <StatCard
          title="الكاميرات المراقبة"
          value={dashboard?.total_cameras_monitored || 0}
          icon={Camera}
          color="green"
          loading={isLoading}
        />
        <StatCard
          title="الاكتشافات اليوم"
          value={dashboard?.total_detections_today || 0}
          icon={Eye}
          color="purple"
          loading={isLoading}
        />
        <StatCard
          title="التنبيهات اليوم"
          value={dashboard?.total_alerts_today || 0}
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
