import {
  Badge,
  Box,
  Button,
  Card,
  Collapsible,
  Flex,
  HStack,
  IconButton,
  Text,
  VStack,
} from "@chakra-ui/react"
import {
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  Clock,
  MapPin,
  RefreshCw,
} from "lucide-react"
import { useState } from "react"

import { RTLBox } from "@/components/ui/rtl-box"
import { useRTL } from "@/hooks/useRTL"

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
  const [isExpanded, setIsExpanded] = useState(false)
  const [delayThreshold] = useState(50.0)
  const { getTextAlign } = useRTL()

  // TODO: Implement this API endpoint in the backend
  // const { data: alertsData, isLoading, refetch } = useQuery({
  //   queryKey: ["critical-traffic-alerts", delayThreshold],
  //   queryFn: () => RoadsService.getCriticalRoadAlerts({ delayThreshold }),
  //   refetchInterval: 1 * 60 * 1000, // Check for alerts every minute
  //   refetchIntervalInBackground: true,
  // })

  // Mock data for development - remove when API is implemented
  const mockAlertsData: CriticalAlertsResponse = {
    alerts: [
      {
        road_id: "1",
        road_name: "شارع الملك فهد",
        delay_percentage: 85.2,
        traffic_level: "SEVERE",
        detection_time: new Date().toISOString(),
        duration_in_traffic: "45 دقيقة",
        location: {
          start: "تقاطع العليا",
          end: "تقاطع الأولى",
        },
      },
      {
        road_id: "2",
        road_name: "طريق الأمير محمد بن سلمان",
        delay_percentage: 72.1,
        traffic_level: "HEAVY",
        detection_time: new Date().toISOString(),
        duration_in_traffic: "38 دقيقة",
        location: {
          start: "حي الياسمين",
          end: "حي النرجس",
        },
      },
      {
        road_id: "3",
        road_name: "شارع التحلية",
        delay_percentage: 64.8,
        traffic_level: "HEAVY",
        detection_time: new Date().toISOString(),
        duration_in_traffic: "28 دقيقة",
        location: {
          start: "شارع العليا",
          end: "شارع الأمير سلطان",
        },
      },
    ],
    total_count: 3,
    threshold_used: delayThreshold,
    detection_time: new Date().toISOString(),
  }

  // Use mock data for now
  const isLoading = false
  const alertsData = mockAlertsData
  const alerts = alertsData?.alerts || []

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
            {/* Header */}
            <Button
              variant="ghost"
              size="sm"
              w="full"
              justifyContent="space-between"
              onClick={() => setIsExpanded(!isExpanded)}
              _hover={{ bg: "transparent" }}
              p={0}
            >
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
                    // TODO: Implement refresh when API is available
                    // refetch()
                  }}
                >
                  <RefreshCw size={16} />
                </IconButton>
                {isExpanded ? (
                  <ChevronUp size={16} />
                ) : (
                  <ChevronDown size={16} />
                )}
              </HStack>
            </Button>

            {/* Expanded Content */}
            <Collapsible.Root open={isExpanded}>
              <Collapsible.Content>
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
                      آخر تحديث: {new Date().toLocaleTimeString("ar-EG")}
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
                                    {getSeverityText(alert.delay_percentage)}
                                  </Badge>
                                  <Text fontSize="xs" color="gray.600">
                                    تأخير: {alert.delay_percentage.toFixed(1)}%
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
                                {new Date(alert.detection_time).toLocaleString(
                                  "ar-EG",
                                )}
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
              </Collapsible.Content>
            </Collapsible.Root>
          </VStack>
        </RTLBox>
      </Card.Body>
    </Card.Root>
  )
}
