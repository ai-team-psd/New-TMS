import {
  Accordion,
  Badge,
  Box,
  Button,
  Card,
  Flex,
  HStack,
  IconButton,
  Text,
  VStack,
} from "@chakra-ui/react"
import { AlertTriangle, Clock, MapPin, RefreshCw } from "lucide-react"
import { useMemo } from "react"

import { type HistoryRoadsPublic, RoadStatusService } from "@/client"
import { RTLBox } from "@/components/ui/rtl-box"
import useCustomToast from "@/hooks/useCustomToast"
import { useRTL } from "@/hooks/useRTL"
import { useQuery } from "@tanstack/react-query"

interface CriticalAlert {
  road_id: string
  road_name: string
  delay_percentage: number
  traffic_level: string
  detection_time: string
  duration_in_traffic: string
  location: {
    start: string
    end: string
  }
}

interface CriticalAlertsResponse {
  alerts: CriticalAlert[]
  total_count: number
  threshold_used: number
  detection_time: string
}

// Extract delay percentage from traffic_conditions string
const extractDelayPercentage = (trafficConditions: string): number => {
  try {
    if (
      trafficConditions.includes("Delay: ") &&
      trafficConditions.includes("%")
    ) {
      const start = trafficConditions.indexOf("Delay: ") + 7
      const end = trafficConditions.indexOf("%", start)
      const delayStr = trafficConditions.substring(start, end)
      return Number.parseFloat(delayStr)
    }
  } catch (error) {
    console.warn("Error extracting delay percentage:", error)
  }
  return 0.0
}

// Extract traffic level from traffic_conditions string
const extractTrafficLevel = (trafficConditions: string): string => {
  try {
    if (trafficConditions.includes("Traffic Level: ")) {
      const start = trafficConditions.indexOf("Traffic Level: ") + 15
      let end = trafficConditions.indexOf(" ", start)
      if (end === -1) {
        end = trafficConditions.indexOf("(", start)
      }
      if (end === -1) {
        end = trafficConditions.length
      }
      const level = trafficConditions.substring(start, end).trim()
      return level.replace("TrafficLevel.", "")
    }
  } catch (error) {
    console.warn("Error extracting traffic level:", error)
  }
  return "UNKNOWN"
}

const getSeverityColor = (delayPercentage: number) => {
  if (delayPercentage >= 80) return "red"
  if (delayPercentage >= 60) return "orange"
  if (delayPercentage >= 40) return "yellow"
  return "blue"
}

const getSeverityText = (delayPercentage: number) => {
  if (delayPercentage >= 80) return "حرجة"
  if (delayPercentage >= 60) return "عالية"
  if (delayPercentage >= 40) return "متوسطة"
  return "منخفضة"
}

export default function CriticalTrafficAlerts() {
  const delayThreshold = 40.0 // Critical threshold for alerts
  const { getTextAlign } = useRTL()
  const { showErrorToast } = useCustomToast()

  // Fetch road status summary for critical alerts
  const {
    data: roadStatusData,
    isLoading: isLoadingRoadStatus,
    error: roadStatusError,
    refetch: refetchRoadStatus,
  } = useQuery({
    queryKey: ["roadStatus", "summary"],
    queryFn: () => RoadStatusService.getRoadsStatusSummary(),
    refetchInterval: 60000, // Check for alerts every minute
    refetchIntervalInBackground: true,
    retry: (failureCount, error) => {
      if (
        error?.message?.includes("Not enough permissions") ||
        error?.message?.includes("Not Found") ||
        error?.message?.includes("Unauthorized") ||
        error?.message?.includes("Forbidden")
      ) {
        return false
      }
      return failureCount < 3
    },
  })

  // Fallback to history roads if road status fails
  const {
    data: historyRoadsData,
    isLoading: isLoadingHistoryRoads,
    error: historyRoadsError,
    refetch: refetchHistoryRoads,
  } = useQuery({
    queryKey: ["historyRoads", "critical-alerts"],
    queryFn: () =>
      import("@/client").then(({ HistoryRoadsService }) =>
        HistoryRoadsService.readHistoryRoads({ limit: 100 }),
      ),
    enabled: !roadStatusData && !!roadStatusError,
    refetchInterval: 60000,
    refetchIntervalInBackground: true,
    retry: (failureCount, error) => {
      if (
        error?.message?.includes("Not enough permissions") ||
        error?.message?.includes("Not Found") ||
        error?.message?.includes("Unauthorized") ||
        error?.message?.includes("Forbidden")
      ) {
        return false
      }
      return failureCount < 3
    },
  })

  // Process real data to generate critical alerts
  const alertsData = useMemo((): CriticalAlertsResponse => {
    let alerts: CriticalAlert[] = []

    // Use road status summary if available (preferred)
    if (roadStatusData?.worst_roads) {
      alerts = roadStatusData.worst_roads
        .filter((road: any) => road.avg_delay_percentage >= delayThreshold)
        .map((road: any, index: number) => ({
          road_id: road.road_id || `road-${index}`,
          road_name: road.road_name,
          delay_percentage: road.avg_delay_percentage,
          traffic_level:
            road.avg_delay_percentage >= 80
              ? "SEVERE"
              : road.avg_delay_percentage >= 60
                ? "HEAVY"
                : "MODERATE",
          detection_time:
            roadStatusData.last_updated || new Date().toISOString(),
          duration_in_traffic: `${Math.round(
            road.avg_delay_percentage * 0.5,
          )} دقيقة`, // Estimate
          location: {
            start: road.start_location || "بداية الطريق",
            end: road.end_location || "نهاية الطريق",
          },
        }))
    }
    // Fallback to history roads data
    else if (historyRoadsData?.data) {
      alerts = historyRoadsData.data
        .map((road: HistoryRoadsPublic, index: number) => {
          const delayPercentage = extractDelayPercentage(
            road.traffic_conditions || "",
          )
          const trafficLevel = extractTrafficLevel(
            road.traffic_conditions || "",
          )

          return {
            road_id: `history-road-${index}`,
            road_name: road.road_name,
            delay_percentage: delayPercentage,
            traffic_level: trafficLevel,
            detection_time: new Date().toISOString(),
            duration_in_traffic: road.duration_in_traffic || "غير محدد",
            location: {
              start: road.start_location,
              end: road.end_location,
            },
          }
        })
        .filter((alert) => alert.delay_percentage >= delayThreshold)
        .sort((a, b) => b.delay_percentage - a.delay_percentage)
        .slice(0, 10) // Limit to top 10 most critical
    }

    return {
      alerts,
      total_count: alerts.length,
      threshold_used: delayThreshold,
      detection_time: new Date().toISOString(),
    }
  }, [roadStatusData, historyRoadsData])

  const alerts = alertsData.alerts
  const isLoading = isLoadingRoadStatus || isLoadingHistoryRoads
  const hasError = !!(roadStatusError && historyRoadsError)

  const handleRefresh = async () => {
    try {
      if (roadStatusData) {
        await refetchRoadStatus()
      } else {
        await refetchHistoryRoads()
      }
    } catch (error) {
      showErrorToast("فشل في تحديث بيانات التنبيهات")
    }
  }

  const criticalCount = alerts.filter((a) => a.delay_percentage >= 80).length
  const highCount = alerts.filter(
    (a) => a.delay_percentage >= 60 && a.delay_percentage < 80,
  ).length
  const moderateCount = alerts.filter(
    (a) => a.delay_percentage >= 40 && a.delay_percentage < 60,
  ).length

  if (isLoading) {
    return (
      <Card.Root borderColor="orange.300" bg="orange.50">
        <Card.Body>
          <RTLBox>
            <HStack justify="space-between">
              <HStack>
                <Box color="orange.600">
                  <AlertTriangle size={20} />
                </Box>
                <VStack align="start" gap={1}>
                  <Text
                    fontWeight="semibold"
                    color="orange.800"
                    textAlign={getTextAlign()}
                  >
                    التنبيهات المرورية الحرجة
                  </Text>
                  <Text
                    fontSize="sm"
                    color="orange.600"
                    textAlign={getTextAlign()}
                  >
                    جارٍ البحث عن التنبيهات...
                  </Text>
                </VStack>
              </HStack>
            </HStack>
          </RTLBox>
        </Card.Body>
      </Card.Root>
    )
  }

  if (hasError) {
    return (
      <Card.Root borderColor="red.300" bg="red.50">
        <Card.Body>
          <RTLBox>
            <HStack justify="space-between">
              <HStack>
                <Box color="red.600">
                  <AlertTriangle size={20} />
                </Box>
                <VStack align="start" gap={1}>
                  <Text
                    fontWeight="semibold"
                    color="red.800"
                    textAlign={getTextAlign()}
                  >
                    التنبيهات المرورية الحرجة
                  </Text>
                  <Text
                    fontSize="sm"
                    color="red.600"
                    textAlign={getTextAlign()}
                  >
                    خطأ في تحميل بيانات التنبيهات - يتطلب صلاحيات إدارية
                  </Text>
                </VStack>
              </HStack>
              <IconButton
                variant="ghost"
                size="sm"
                onClick={handleRefresh}
                color="red.600"
              >
                <RefreshCw size={16} />
              </IconButton>
            </HStack>
          </RTLBox>
        </Card.Body>
      </Card.Root>
    )
  }

  if (!alerts.length) {
    return (
      <Card.Root borderColor="green.300" bg="green.50">
        <Card.Body>
          <RTLBox>
            <HStack justify="space-between">
              <HStack>
                <Box color="green.600">
                  <AlertTriangle size={20} />
                </Box>
                <VStack align="start" gap={1}>
                  <Text
                    fontWeight="semibold"
                    color="green.800"
                    textAlign={getTextAlign()}
                  >
                    التنبيهات المرورية الحرجة
                  </Text>
                  <Text
                    fontSize="sm"
                    color="green.600"
                    textAlign={getTextAlign()}
                  >
                    لا توجد تنبيهات حرجة حالياً - حركة المرور مستقرة
                  </Text>
                </VStack>
              </HStack>
            </HStack>
          </RTLBox>
        </Card.Body>
      </Card.Root>
    )
  }

  return (
    <Card.Root
      borderColor={
        criticalCount > 0
          ? "red.300"
          : highCount > 0
            ? "orange.300"
            : "yellow.300"
      }
      bg={
        criticalCount > 0 ? "red.50" : highCount > 0 ? "orange.50" : "yellow.50"
      }
    >
      <Card.Body>
        <RTLBox>
          <VStack gap={3} align="stretch">
            <Accordion.Root defaultValue={["critical-alerts"]} multiple>
              <Accordion.Item value="critical-alerts">
                <Accordion.ItemTrigger>
                  <HStack>
                    <Box
                      color={
                        criticalCount > 0
                          ? "red.600"
                          : highCount > 0
                            ? "orange.600"
                            : "yellow.600"
                      }
                    >
                      <AlertTriangle size={20} />
                    </Box>
                    <VStack align="start" gap={1}>
                      <Text
                        fontWeight="semibold"
                        color={
                          criticalCount > 0
                            ? "red.800"
                            : highCount > 0
                              ? "orange.800"
                              : "yellow.800"
                        }
                        textAlign={getTextAlign()}
                      >
                        التنبيهات المرورية الحرجة
                      </Text>
                      <HStack gap={2}>
                        {criticalCount > 0 && (
                          <Badge colorScheme="red" size="sm">
                            {criticalCount} حرج
                          </Badge>
                        )}
                        {highCount > 0 && (
                          <Badge colorScheme="orange" size="sm">
                            {highCount} عالي
                          </Badge>
                        )}
                        {moderateCount > 0 && (
                          <Badge colorScheme="yellow" size="sm">
                            {moderateCount} متوسط
                          </Badge>
                        )}
                      </HStack>
                    </VStack>
                  </HStack>
                  <HStack>
                    <IconButton
                      variant="ghost"
                      size="sm"
                      onClick={(e) => {
                        e.stopPropagation()
                        handleRefresh()
                      }}
                    >
                      <RefreshCw size={16} />
                    </IconButton>
                    <Accordion.ItemIndicator />
                  </HStack>
                </Accordion.ItemTrigger>
                <Accordion.ItemContent>
                  <Accordion.ItemBody>
                    <VStack gap={3} align="stretch">
                      {/* Summary Stats */}
                      <Flex justify="space-between" wrap="wrap" gap={2}>
                        <Text
                          fontSize="xs"
                          color="gray.600"
                          textAlign={getTextAlign()}
                        >
                          إجمالي التنبيهات: {alerts.length}
                        </Text>
                        <Text
                          fontSize="xs"
                          color="gray.600"
                          textAlign={getTextAlign()}
                        >
                          عتبة التأخير: {delayThreshold}%
                        </Text>
                        <Text
                          fontSize="xs"
                          color="gray.600"
                          textAlign={getTextAlign()}
                        >
                          آخر تحديث:{" "}
                          {new Date(
                            alertsData.detection_time,
                          ).toLocaleTimeString("ar-EG")}
                        </Text>
                      </Flex>

                      {/* Alerts List */}
                      <VStack gap={2} align="stretch">
                        {alerts.map((alert) => (
                          <Card.Root
                            key={alert.road_id}
                            variant="outline"
                            size="sm"
                          >
                            <Card.Body py={3}>
                              <VStack gap={2} align="stretch">
                                {/* Alert Header */}
                                <HStack justify="space-between">
                                  <VStack align="start" gap={1}>
                                    <Text
                                      fontWeight="semibold"
                                      fontSize="sm"
                                      textAlign={getTextAlign()}
                                    >
                                      {alert.road_name}
                                    </Text>
                                    <HStack gap={2}>
                                      <Badge
                                        colorScheme={getSeverityColor(
                                          alert.delay_percentage,
                                        )}
                                        size="sm"
                                      >
                                        {getSeverityText(
                                          alert.delay_percentage,
                                        )}
                                      </Badge>
                                      <Text fontSize="xs" color="gray.600">
                                        تأخير:{" "}
                                        {alert.delay_percentage.toFixed(1)}%
                                      </Text>
                                    </HStack>
                                  </VStack>

                                  <VStack align="end" gap={1}>
                                    <Text
                                      fontSize="lg"
                                      fontWeight="bold"
                                      color={`${getSeverityColor(
                                        alert.delay_percentage,
                                      )}.600`}
                                    >
                                      {alert.duration_in_traffic}
                                    </Text>
                                    <Text fontSize="xs" color="gray.500">
                                      مدة الرحلة
                                    </Text>
                                  </VStack>
                                </HStack>

                                {/* Location Info */}
                                <HStack gap={2}>
                                  <Box color="gray.500">
                                    <MapPin size={14} />
                                  </Box>
                                  <Text
                                    fontSize="xs"
                                    color="gray.600"
                                    textAlign={getTextAlign()}
                                  >
                                    من {alert.location.start} إلى{" "}
                                    {alert.location.end}
                                  </Text>
                                </HStack>

                                {/* Timestamp */}
                                <HStack gap={2}>
                                  <Box color="gray.500">
                                    <Clock size={14} />
                                  </Box>
                                  <Text
                                    fontSize="xs"
                                    color="gray.500"
                                    textAlign={getTextAlign()}
                                  >
                                    اكتُشف في:{" "}
                                    {new Date(
                                      alert.detection_time,
                                    ).toLocaleString("ar-EG")}
                                  </Text>
                                </HStack>
                              </VStack>
                            </Card.Body>
                          </Card.Root>
                        ))}
                      </VStack>

                      {/* Action Footer */}
                      <Flex
                        justify="space-between"
                        align="center"
                        pt={2}
                        borderTop="1px"
                        borderColor="gray.200"
                      >
                        <Text
                          fontSize="xs"
                          color="gray.500"
                          textAlign={getTextAlign()}
                        >
                          تحديث تلقائي كل دقيقة
                        </Text>
                        <Button size="xs" variant="outline">
                          عرض الكل في الخريطة
                        </Button>
                      </Flex>
                    </VStack>
                  </Accordion.ItemBody>
                </Accordion.ItemContent>
              </Accordion.Item>
            </Accordion.Root>
          </VStack>
        </RTLBox>
      </Card.Body>
    </Card.Root>
  )
}
