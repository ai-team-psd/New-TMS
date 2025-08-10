import {
  Badge,
  Box,
  Button,
  Card,
  Dialog,
  HStack,
  Portal,
  Text,
  VStack,
} from "@chakra-ui/react"
import {
  AlertTriangle,
  CheckCircle,
  Clock,
  TrendingDown,
  TrendingUp,
  X,
} from "lucide-react"

import { RTLBox } from "@/components/ui/rtl-box"
import { useRTL } from "@/hooks/useRTL"

interface RoadDetailsModalProps {
  isOpen: boolean
  onClose: () => void
  roadId: string
  roadName: string
}

function StatusBadge({ status }: { status: string }) {
  const getStatusProps = (status: string) => {
    switch (status) {
      case "EXCELLENT":
        return { color: "green", text: "ممتازة", icon: <CheckCircle /> }
      case "GOOD":
        return { color: "blue", text: "جيدة", icon: <CheckCircle /> }
      case "MODERATE":
        return { color: "yellow", text: "متوسطة", icon: <Clock /> }
      case "POOR":
        return { color: "orange", text: "ضعيفة", icon: <AlertTriangle /> }
      case "CRITICAL":
        return { color: "red", text: "حرجة", icon: <AlertTriangle /> }
      default:
        return { color: "gray", text: "غير محدد", icon: null }
    }
  }

  const props = getStatusProps(status)

  return (
    <HStack>
      {props.icon && <Box color={`${props.color}.500`}>{props.icon}</Box>}
      <Badge colorScheme={props.color} size="lg">
        {props.text}
      </Badge>
    </HStack>
  )
}

function TrendIndicator({
  direction,
  percentage,
}: { direction: string; percentage: number }) {
  const getTrendProps = (direction: string) => {
    switch (direction) {
      case "IMPROVING":
        return { color: "green.500", icon: <TrendingDown />, text: "تحسن" }
      case "WORSENING":
        return { color: "red.500", icon: <TrendingUp />, text: "تراجع" }
      default:
        return { color: "gray.500", icon: <Clock />, text: "مستقر" }
    }
  }

  const props = getTrendProps(direction)

  return (
    <HStack>
      <Box color={props.color}>{props.icon}</Box>
      <Text color={props.color} fontWeight="semibold">
        {props.text} ({percentage.toFixed(1)}%)
      </Text>
    </HStack>
  )
}

export default function RoadDetailsModal({
  isOpen,
  onClose,
  roadName,
}: RoadDetailsModalProps) {
  const { getTextAlign } = useRTL()

  // Mock data for demonstration
  const mockAnalysis = {
    current_status: "MODERATE",
    avg_delay_percentage: 45.2,
    trend_direction: "WORSENING",
    trend_percentage: 12.5,
    current_delay: 38.7,
    peak_morning_delay: 65.8,
    peak_evening_delay: 72.1,
    off_peak_delay: 22.4,
    current_traffic_level: "متوسط",
    last_update: new Date().toISOString(),
    data_reliability: 87.3,
    monitoring_coverage: 22,
    total_monitoring_sessions: 156,
  }

  return (
    <Dialog.Root open={isOpen} onOpenChange={({ open }) => !open && onClose()}>
      <Portal>
        <Dialog.Backdrop />
        <Dialog.Positioner>
          <Dialog.Content maxW="4xl" w="90vw">
            <Dialog.Header>
              <Dialog.Title textAlign={getTextAlign()}>
                تفاصيل حالة الطريق: {roadName}
              </Dialog.Title>
              <Dialog.CloseTrigger asChild>
                <Button variant="ghost" size="sm">
                  <X />
                </Button>
              </Dialog.CloseTrigger>
            </Dialog.Header>

            <Dialog.Body>
              <RTLBox>
                <VStack gap={6} align="stretch">
                  {/* Current Status Card */}
                  <Card.Root>
                    <Card.Body>
                      <Card.Title mb={4} textAlign={getTextAlign()}>
                        الحالة الحالية
                      </Card.Title>
                      <VStack gap={4} align="stretch">
                        <HStack justify="space-between">
                          <Text fontSize="sm" color="gray.100">
                            حالة الطريق:
                          </Text>
                          <StatusBadge status={mockAnalysis.current_status} />
                        </HStack>

                        <HStack justify="space-between">
                          <Text fontSize="sm" color="gray.100">
                            متوسط التأخير:
                          </Text>
                          <Text fontSize="xl" fontWeight="bold" color="red.500">
                            {mockAnalysis.avg_delay_percentage.toFixed(1)}%
                          </Text>
                        </HStack>

                        <HStack justify="space-between">
                          <Text fontSize="sm" color="gray.100">
                            الاتجاه:
                          </Text>
                          <TrendIndicator
                            direction={mockAnalysis.trend_direction}
                            percentage={mockAnalysis.trend_percentage}
                          />
                        </HStack>

                        <HStack justify="space-between">
                          <Text fontSize="sm" color="gray.100">
                            التأخير الحالي:
                          </Text>
                          <Text fontSize="xl" fontWeight="bold">
                            {mockAnalysis.current_delay.toFixed(1)}%
                          </Text>
                        </HStack>
                      </VStack>
                    </Card.Body>
                  </Card.Root>

                  {/* Peak Hours Analysis */}
                  <Card.Root>
                    <Card.Body>
                      <Card.Title mb={4} textAlign={getTextAlign()}>
                        تحليل أوقات الذروة
                      </Card.Title>
                      <VStack gap={4} align="stretch">
                        <HStack justify="space-between">
                          <Text fontSize="sm" color="gray.100">
                            ذروة الصباح (7-9 ص):
                          </Text>
                          <Text
                            fontSize="lg"
                            fontWeight="bold"
                            color="orange.500"
                          >
                            {mockAnalysis.peak_morning_delay.toFixed(1)}%
                          </Text>
                        </HStack>

                        <HStack justify="space-between">
                          <Text fontSize="sm" color="gray.100">
                            ذروة المساء (5-7 م):
                          </Text>
                          <Text fontSize="lg" fontWeight="bold" color="red.500">
                            {mockAnalysis.peak_evening_delay.toFixed(1)}%
                          </Text>
                        </HStack>

                        <HStack justify="space-between">
                          <Text fontSize="sm" color="gray.100">
                            خارج الذروة:
                          </Text>
                          <Text
                            fontSize="lg"
                            fontWeight="bold"
                            color="green.500"
                          >
                            {mockAnalysis.off_peak_delay.toFixed(1)}%
                          </Text>
                        </HStack>
                      </VStack>
                    </Card.Body>
                  </Card.Root>

                  {/* Additional Info */}
                  <Card.Root>
                    <Card.Body>
                      <Card.Title mb={4} textAlign={getTextAlign()}>
                        معلومات إضافية
                      </Card.Title>
                      <VStack gap={4} align="stretch">
                        <HStack justify="space-between">
                          <Text fontSize="sm" color="gray.100">
                            المستوى الحالي للازدحام:
                          </Text>
                          <Badge colorScheme="blue" size="lg">
                            {mockAnalysis.current_traffic_level}
                          </Badge>
                        </HStack>

                        <HStack justify="space-between">
                          <Text fontSize="sm" color="gray.100">
                            موثوقية البيانات:
                          </Text>
                          <Text
                            fontSize="lg"
                            fontWeight="bold"
                            color="green.500"
                          >
                            {mockAnalysis.data_reliability.toFixed(1)}%
                          </Text>
                        </HStack>

                        <HStack justify="space-between">
                          <Text fontSize="sm" color="gray.100">
                            تغطية الرصد:
                          </Text>
                          <Text fontSize="lg" fontWeight="bold">
                            {mockAnalysis.monitoring_coverage}/24 ساعة
                          </Text>
                        </HStack>

                        <HStack justify="space-between">
                          <Text fontSize="sm" color="gray.100">
                            آخر تحديث:
                          </Text>
                          <Text fontSize="sm">
                            {new Date(mockAnalysis.last_update).toLocaleString(
                              "ar-EG",
                            )}
                          </Text>
                        </HStack>
                      </VStack>
                    </Card.Body>
                  </Card.Root>
                </VStack>
              </RTLBox>
            </Dialog.Body>

            <Dialog.Footer>
              <Button onClick={onClose} variant="outline" w="full">
                إغلاق
              </Button>
            </Dialog.Footer>
          </Dialog.Content>
        </Dialog.Positioner>
      </Portal>
    </Dialog.Root>
  )
}
