/**
 * Alert Dashboard Component
 *
 * Real-time ANPR alert monitoring dashboard with statistics and filtering.
 * Supports RTL layout and provides live updates through long polling.
 */

import type {
  ANPRAlertPublic,
  AlertPriority as AlertPriorityType,
} from "@/client"
import {
  Alert,
  Badge,
  Box,
  Button,
  Card,
  Dialog,
  Field,
  Flex,
  Grid,
  HStack,
  Heading,
  IconButton,
  Input,
  NativeSelect,
  Portal,
  Progress,
  Separator,
  Spinner,
  Stack,
  Stat,
  Text,
  VStack,
} from "@chakra-ui/react"
import {
  AlertCircle,
  AlertTriangle,
  BarChart3,
  Bell,
  Check,
  Clock,
  Download,
  Eye,
  Filter,
  Info,
  RefreshCw,
  Settings,
} from "lucide-react"
import React, { useState, useCallback, useEffect, useMemo } from "react"
import {
  useAcknowledgeAlert,
  useAlertDashboard,
  useBulkAcknowledgeAlerts,
} from "../../hooks/useAlerts"
import { useRTL } from "../../hooks/useRTL"
import { useWantedVehicles } from "../../hooks/useVehicles"

// Enhanced types for better type safety
interface AlertStatistics {
  total_alerts: number
  unacknowledged_alerts: number
  critical_alerts: number
  recent_alerts_last_hour: number
  alerts_by_camera: Array<{
    camera_number: number
    count: number
  }>
  alerts_by_priority: Array<{
    priority: AlertPriorityType
    count: number
  }>
  average_response_time: number
  trend_percentage: number
}

interface AlertDashboardProps {
  className?: string
  autoRefreshInterval?: number
  showExportButton?: boolean
  showAdvancedFilters?: boolean
}

interface AlertDetailsModalProps {
  alert: ANPRAlertPublic | null
  isOpen: boolean
  onClose: () => void
}

// Alert Details Modal Component
const AlertDetailsModal: React.FC<AlertDetailsModalProps> = ({
  alert,
  isOpen,
  onClose,
}) => {
  const { isRTL, getTextAlign } = useRTL()

  if (!alert) return null

  return (
    <Portal>
      <Dialog.Root
        open={isOpen}
        onOpenChange={({ open }) => !open && onClose()}
      >
        <Dialog.Backdrop />
        <Dialog.Positioner>
          <Dialog.Content maxW="2xl" dir={isRTL ? "rtl" : "ltr"}>
            <Dialog.Header>
              <Dialog.Title textAlign={getTextAlign()}>
                تفاصيل التنبيه
              </Dialog.Title>
              <Dialog.CloseTrigger />
            </Dialog.Header>

            <Dialog.Body>
              <Stack gap={4}>
                <Grid templateColumns="repeat(2, 1fr)" gap={4}>
                  <Box>
                    <Text fontSize="sm" color="gray.500" mb={1}>
                      رقم اللوحة
                    </Text>
                    <Text fontWeight="bold" fontSize="lg">
                      {alert.plate_number}
                    </Text>
                  </Box>
                  <Box>
                    <Text fontSize="sm" color="gray.500" mb={1}>
                      رقم الكاميرا
                    </Text>
                    <Text fontWeight="bold">{alert.camera_number}</Text>
                  </Box>
                  <Box>
                    <Text fontSize="sm" color="gray.500" mb={1}>
                      الأولوية
                    </Text>
                    <Badge colorScheme={getPriorityColor(alert.alert_priority)}>
                      {getPriorityText(alert.alert_priority)}
                    </Badge>
                  </Box>
                  <Box>
                    <Text fontSize="sm" color="gray.500" mb={1}>
                      وقت الاكتشاف
                    </Text>
                    <Text>
                      {new Date(alert.detection_timestamp).toLocaleString(
                        "ar-SA",
                      )}
                    </Text>
                  </Box>
                </Grid>

                <Box>
                  <Text fontSize="sm" color="gray.500" mb={2}>
                    رسالة التنبيه
                  </Text>
                  <Alert.Root>
                    <Alert.Indicator>
                      <AlertTriangle />
                    </Alert.Indicator>
                    <Alert.Title>{alert.alert_message}</Alert.Title>
                  </Alert.Root>
                </Box>
              </Stack>
            </Dialog.Body>
          </Dialog.Content>
        </Dialog.Positioner>
      </Dialog.Root>
    </Portal>
  )
}

// Enhanced Statistics Card Component
const StatCard: React.FC<{
  title: string
  value: number | string
  icon: React.ComponentType<any>
  colorScheme: string
  trend?: number
  subtitle?: string
}> = ({ title, value, icon: Icon, colorScheme, trend, subtitle }) => (
  <Card.Root>
    <Card.Body>
      <Stat.Root>
        <Flex justify="space-between" align="center">
          <Box flex={1}>
            <Stat.Label fontSize="sm" color="gray.500">
              {title}
            </Stat.Label>
            <Stat.ValueText fontSize="2xl" fontWeight="bold">
              {value}
            </Stat.ValueText>
            {subtitle && (
              <Text fontSize="xs" color="gray.400">
                {subtitle}
              </Text>
            )}
            {trend !== undefined && (
              <Stat.HelpText>
                <Stat.UpIndicator />
                {trend > 0 ? "+" : ""}
                {trend}% عن الأسبوع الماضي
              </Stat.HelpText>
            )}
          </Box>
          <Box
            p={3}
            borderRadius="lg"
            bg={`${colorScheme}.100`}
            color={`${colorScheme}.600`}
            _dark={{
              bg: `${colorScheme}.800`,
              color: `${colorScheme}.200`,
            }}
          >
            <Icon size={24} />
          </Box>
        </Flex>
      </Stat.Root>
    </Card.Body>
  </Card.Root>
)

// Alert priority helper functions
const getPriorityColor = (priority: string): string => {
  const colors: Record<string, string> = {
    low: "blue",
    medium: "yellow",
    high: "orange",
    critical: "red",
  }
  return colors[priority] || "gray"
}

const getPriorityIcon = (priority: string) => {
  const icons: Record<string, React.ComponentType<any>> = {
    low: Info,
    medium: Bell,
    high: AlertTriangle,
    critical: AlertCircle,
  }
  return icons[priority] || Info
}

const getPriorityText = (priority: string): string => {
  const texts: Record<string, string> = {
    low: "منخفض",
    medium: "متوسط",
    high: "عالي",
    critical: "حرج",
  }
  return texts[priority] || priority
}

export const AlertDashboard: React.FC<AlertDashboardProps> = ({
  className,
  autoRefreshInterval = 30000,
  showExportButton = true,
}) => {
  const { isRTL, getTextAlign, getFlexDirection } = useRTL()

  // Filter state management
  const [selectedPriority, setSelectedPriority] = useState<string>("")
  const [selectedCamera, setSelectedCamera] = useState<string>("")
  const [searchQuery, setSearchQuery] = useState("")
  const [autoRefresh, setAutoRefresh] = useState(true)
  const [selectedAlert, setSelectedAlert] = useState<ANPRAlertPublic | null>(
    null,
  )
  const [showAlertDetails, setShowAlertDetails] = useState(false)
  const [timeRange, setTimeRange] = useState<string>("24")

  // API hooks
  const {
    alerts,
    statistics,
    hasNewAlerts,
    isLoading,
    refetchAlerts,
    refetchStatistics,
  } = useAlertDashboard({
    priority: (selectedPriority as AlertPriorityType) || undefined,
    camera_number: selectedCamera ? Number.parseInt(selectedCamera) : undefined,
    hours_back: Number.parseInt(timeRange) || 24,
  })

  const { refetchWanted } = useWantedVehicles({ enabled: true })

  const acknowledgeAlert = useAcknowledgeAlert()
  const bulkAcknowledge = useBulkAcknowledgeAlerts()

  // Auto-refresh functionality
  useEffect(() => {
    if (!autoRefresh) return

    const interval = setInterval(() => {
      refetchAlerts()
      refetchStatistics()
    }, autoRefreshInterval)

    return () => clearInterval(interval)
  }, [autoRefresh, autoRefreshInterval, refetchAlerts, refetchStatistics])

  // Enhanced event handlers
  const handleRefresh = useCallback(() => {
    refetchAlerts()
    refetchStatistics()
    refetchWanted()
  }, [refetchAlerts, refetchStatistics, refetchWanted])

  const handleAcknowledgeAlert = useCallback(
    (alertId: string) => {
      acknowledgeAlert.mutate(alertId)
    },
    [acknowledgeAlert],
  )

  const handleBulkAcknowledge = useCallback(() => {
    const unacknowledgedIds = alerts
      .filter((alert) => !alert.is_acknowledged)
      .map((alert) => alert.id)

    if (unacknowledgedIds.length > 0) {
      bulkAcknowledge.mutate(unacknowledgedIds)
    }
  }, [alerts, bulkAcknowledge])

  const handleViewAlert = useCallback((alert: ANPRAlertPublic) => {
    setSelectedAlert(alert)
    setShowAlertDetails(true)
  }, [])

  const handleExportData = useCallback(() => {
    const csvData = alerts.map((alert) => ({
      plate_number: alert.plate_number,
      camera_number: alert.camera_number,
      priority: alert.alert_priority,
      message: alert.alert_message,
      timestamp: alert.detection_timestamp,
      acknowledged: alert.is_acknowledged ? "نعم" : "لا",
    }))

    const csvContent = `data:text/csv;charset=utf-8,${Object.keys(
      csvData[0] || {},
    ).join(",")}\n${csvData
      .map((row) => Object.values(row).join(","))
      .join("\n")}`

    const encodedUri = encodeURI(csvContent)
    const link = document.createElement("a")
    link.setAttribute("href", encodedUri)
    link.setAttribute(
      "download",
      `alerts_${new Date().toISOString().split("T")[0]}.csv`,
    )
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
  }, [alerts])

  // Enhanced filtering with memoization
  const filteredAlerts = useMemo(() => {
    return alerts.filter((alert) => {
      if (selectedPriority && alert.alert_priority !== selectedPriority)
        return false
      if (selectedCamera && alert.camera_number.toString() !== selectedCamera)
        return false
      if (
        searchQuery &&
        !alert.plate_number.toLowerCase().includes(searchQuery.toLowerCase())
      )
        return false
      return true
    })
  }, [alerts, selectedPriority, selectedCamera, searchQuery])

  const alertStats = useMemo(
    () => statistics as unknown as AlertStatistics,
    [statistics],
  )

  // Enhanced camera options
  const cameraOptions = useMemo(() => {
    if (!alertStats?.alerts_by_camera) return []
    return alertStats.alerts_by_camera.map((camera) => ({
      value: camera.camera_number.toString(),
      label: `كاميرا ${camera.camera_number} (${camera.count})`,
    }))
  }, [alertStats?.alerts_by_camera])

  return (
    <Box className={className} dir={isRTL ? "rtl" : "ltr"}>
      {/* Enhanced Header */}
      <Flex
        direction={getFlexDirection("row")}
        justify="space-between"
        align="center"
        mb={6}
        bg="white"
        _dark={{ bg: "gray.800" }}
        p={4}
        borderRadius="xl"
        shadow="sm"
      >
        <VStack align={isRTL ? "end" : "start"} gap={1}>
          <Heading size="lg" textAlign={getTextAlign()}>
            لوحة تحكم التنبيهات
          </Heading>
          <HStack>
            <Text fontSize="sm" color="gray.500">
              مراقبة التنبيهات في الوقت الفعلي من أنظمة ANPR
            </Text>
            {hasNewAlerts && (
              <Badge colorScheme="red" variant="solid">
                تنبيهات جديدة
              </Badge>
            )}
          </HStack>
        </VStack>

        <HStack gap={2}>
          <Button
            size="sm"
            variant={autoRefresh ? "solid" : "outline"}
            colorScheme="blue"
            onClick={() => setAutoRefresh(!autoRefresh)}
          >
            <RefreshCw size={16} />
            <Text ms={2}>التحديث التلقائي</Text>
          </Button>

          {showExportButton && (
            <Button
              size="sm"
              variant="outline"
              colorScheme="green"
              onClick={handleExportData}
              disabled={filteredAlerts.length === 0}
            >
              <Download size={16} />
              <Text ms={2}>تصدير البيانات</Text>
            </Button>
          )}

          <IconButton
            aria-label="إعدادات التنبيهات"
            size="sm"
            variant="outline"
            onClick={() => {
              /* TODO: Open settings modal */
            }}
          >
            <Settings size={16} />
          </IconButton>

          <IconButton
            aria-label="تحديث البيانات"
            size="sm"
            variant="outline"
            loading={isLoading}
            onClick={handleRefresh}
          >
            <RefreshCw size={16} />
          </IconButton>
        </HStack>
      </Flex>

      {/* Enhanced Statistics Cards */}
      {alertStats && (
        <Grid
          templateColumns={{
            base: "1fr",
            md: "repeat(2, 1fr)",
            lg: "repeat(4, 1fr)",
          }}
          gap={4}
          mb={6}
        >
          <StatCard
            title="إجمالي التنبيهات"
            value={alertStats.total_alerts}
            icon={Bell}
            colorScheme="blue"
            trend={alertStats.trend_percentage}
            subtitle={`آخر ${timeRange} ساعة`}
          />

          <StatCard
            title="غير مؤكدة"
            value={alertStats.unacknowledged_alerts}
            icon={AlertTriangle}
            colorScheme="orange"
            subtitle="تحتاج إلى تأكيد"
          />

          <StatCard
            title="حرجة"
            value={alertStats.critical_alerts}
            icon={AlertCircle}
            colorScheme="red"
            subtitle="أولوية عالية"
          />

          <StatCard
            title="آخر ساعة"
            value={alertStats.recent_alerts_last_hour}
            icon={Clock}
            colorScheme="green"
            subtitle="تنبيهات جديدة"
          />
        </Grid>
      )}

      {/* Enhanced Filters */}
      <Card.Root mb={4}>
        <Card.Body>
          <Stack gap={4}>
            <Flex
              direction={getFlexDirection("row")}
              gap={4}
              align="center"
              wrap="wrap"
            >
              <HStack>
                <Filter size={16} />
                <Text fontWeight="medium">الفلاتر:</Text>
              </HStack>

              <Field.Root>
                <Input
                  placeholder="البحث برقم اللوحة..."
                  maxW="200px"
                  size="sm"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
              </Field.Root>

              <Field.Root>
                <NativeSelect.Root size="sm" maxW="150px">
                  <NativeSelect.Field
                    placeholder="الأولوية"
                    value={selectedPriority}
                    onChange={(e) => setSelectedPriority(e.target.value)}
                  >
                    <option value="">جميع الأولويات</option>
                    <option value="critical">حرج</option>
                    <option value="high">عالي</option>
                    <option value="medium">متوسط</option>
                    <option value="low">منخفض</option>
                  </NativeSelect.Field>
                  <NativeSelect.Indicator />
                </NativeSelect.Root>
              </Field.Root>

              <Field.Root>
                <NativeSelect.Root size="sm" maxW="150px">
                  <NativeSelect.Field
                    placeholder="الكاميرا"
                    value={selectedCamera}
                    onChange={(e) => setSelectedCamera(e.target.value)}
                  >
                    <option value="">جميع الكاميرات</option>
                    {cameraOptions.map((camera) => (
                      <option key={camera.value} value={camera.value}>
                        {camera.label}
                      </option>
                    ))}
                  </NativeSelect.Field>
                  <NativeSelect.Indicator />
                </NativeSelect.Root>
              </Field.Root>

              <Field.Root>
                <NativeSelect.Root size="sm" maxW="130px">
                  <NativeSelect.Field
                    placeholder="الفترة الزمنية"
                    value={timeRange}
                    onChange={(e) => setTimeRange(e.target.value)}
                  >
                    <option value="1">آخر ساعة</option>
                    <option value="6">آخر 6 ساعات</option>
                    <option value="24">آخر 24 ساعة</option>
                    <option value="168">آخر أسبوع</option>
                  </NativeSelect.Field>
                  <NativeSelect.Indicator />
                </NativeSelect.Root>
              </Field.Root>
            </Flex>

            {/* Bulk Actions */}
            {filteredAlerts.some((alert) => !alert.is_acknowledged) && (
              <Flex justify="space-between" align="center" pt={2}>
                <Text fontSize="sm" color="gray.500">
                  {filteredAlerts.filter((a) => !a.is_acknowledged).length}{" "}
                  تنبيه غير مؤكد
                </Text>
                <Button
                  size="sm"
                  colorScheme="green"
                  onClick={handleBulkAcknowledge}
                  loading={bulkAcknowledge.isPending}
                >
                  <Check size={16} />
                  <Text ms={2}>تأكيد الكل</Text>
                </Button>
              </Flex>
            )}
          </Stack>
        </Card.Body>
      </Card.Root>

      {/* Enhanced Alerts List */}
      <Card.Root>
        <Card.Header>
          <Flex justify="space-between" align="center">
            <Text fontWeight="medium" textAlign={getTextAlign()}>
              التنبيهات الحديثة ({filteredAlerts.length})
            </Text>
            <HStack>
              <Button size="sm" variant="outline">
                <BarChart3 size={16} />
                عرض الإحصائيات
              </Button>
            </HStack>
          </Flex>
        </Card.Header>

        <Card.Body p={0}>
          <VStack gap={0} maxH="600px" overflowY="auto">
            {isLoading ? (
              <Flex justify="center" align="center" p={8}>
                <VStack gap={3}>
                  <Spinner size="lg" color="blue.500" />
                  <Text color="gray.500">جار تحميل التنبيهات...</Text>
                </VStack>
              </Flex>
            ) : filteredAlerts.length === 0 ? (
              <Box p={8} textAlign="center">
                <VStack gap={3}>
                  <AlertTriangle size={48} color="gray.400" />
                  <Text color="gray.500" fontSize="lg">
                    لا توجد تنبيهات
                  </Text>
                  <Text color="gray.400" fontSize="sm">
                    لم يتم العثور على تنبيهات تطابق الفلاتر المحددة
                  </Text>
                </VStack>
              </Box>
            ) : (
              filteredAlerts.map((alert, index) => (
                <Box key={alert.id} w="full">
                  <Box
                    p={4}
                    bg={alert.is_acknowledged ? "gray.50" : "white"}
                    _dark={{
                      bg: alert.is_acknowledged ? "gray.700" : "gray.800",
                    }}
                    _hover={{
                      bg: alert.is_acknowledged ? "gray.100" : "gray.50",
                      _dark: {
                        bg: alert.is_acknowledged ? "gray.600" : "gray.700",
                      },
                    }}
                    transition="background-color 0.2s"
                  >
                    <Flex
                      direction={getFlexDirection("row")}
                      justify="space-between"
                      align="start"
                    >
                      <VStack align={isRTL ? "end" : "start"} gap={2} flex={1}>
                        <HStack wrap="wrap" gap={2}>
                          <Badge
                            colorScheme={getPriorityColor(alert.alert_priority)}
                            variant="solid"
                            display="flex"
                            alignItems="center"
                            gap={1}
                          >
                            {React.createElement(
                              getPriorityIcon(alert.alert_priority),
                              { size: 12 },
                            )}
                            <Text>{getPriorityText(alert.alert_priority)}</Text>
                          </Badge>
                          <Badge variant="outline" colorScheme="blue">
                            كاميرا {alert.camera_number}
                          </Badge>
                          <Text fontSize="sm" color="gray.500">
                            {new Date(alert.detection_timestamp).toLocaleString(
                              "ar-SA",
                            )}
                          </Text>
                        </HStack>

                        <Text fontWeight="medium" textAlign={getTextAlign()}>
                          {alert.alert_message}
                        </Text>

                        <HStack gap={3} wrap="wrap">
                          <Text fontSize="sm" color="gray.600">
                            رقم اللوحة:{" "}
                            <Text as="span" fontWeight="bold" color="blue.600">
                              {alert.plate_number}
                            </Text>
                          </Text>
                          {alert.is_acknowledged && (
                            <Badge
                              colorScheme="green"
                              variant="outline"
                              display="flex"
                              alignItems="center"
                              gap={1}
                            >
                              <Check size={12} />
                              <Text>مؤكد</Text>
                            </Badge>
                          )}
                        </HStack>
                      </VStack>

                      <HStack gap={1}>
                        <IconButton
                          aria-label="عرض التفاصيل"
                          size="sm"
                          variant="outline"
                          onClick={() => handleViewAlert(alert)}
                        >
                          <Eye size={16} />
                        </IconButton>
                        {!alert.is_acknowledged && (
                          <IconButton
                            aria-label="تأكيد التنبيه"
                            size="sm"
                            colorScheme="green"
                            variant="outline"
                            onClick={() => handleAcknowledgeAlert(alert.id)}
                            loading={acknowledgeAlert.isPending}
                          >
                            <Check size={16} />
                          </IconButton>
                        )}
                      </HStack>
                    </Flex>
                  </Box>
                  {index < filteredAlerts.length - 1 && <Separator />}
                </Box>
              ))
            )}
          </VStack>
        </Card.Body>
      </Card.Root>

      {/* Alert Details Modal */}
      <AlertDetailsModal
        alert={selectedAlert}
        isOpen={showAlertDetails}
        onClose={() => {
          setShowAlertDetails(false)
          setSelectedAlert(null)
        }}
      />
    </Box>
  )
}
