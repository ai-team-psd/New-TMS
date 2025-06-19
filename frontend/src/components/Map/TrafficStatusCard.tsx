import { RTLBox } from "@/components/ui/rtl-box"
import type { TrafficStatistics } from "@/hooks/useHistoryRoads"
import { useRTL } from "@/hooks/useRTL"
import { Badge, Box, Card, HStack, Stack, Text } from "@chakra-ui/react"

interface TrafficStatusCardProps {
  statistics: TrafficStatistics
  isLoading?: boolean
}

const TrafficStatusCard = ({
  statistics,
  isLoading,
}: TrafficStatusCardProps) => {
  const { getTextAlign } = useRTL()

  if (isLoading) {
    return (
      <Card.Root variant="outline" bg="gray.500">
        <Card.Body py={3}>
          <RTLBox>
            <Text fontSize="sm" color="gray.100" textAlign={getTextAlign()}>
              جارٍ التحميل...
            </Text>
          </RTLBox>
        </Card.Body>
      </Card.Root>
    )
  }

  const getTrafficLevelColor = (level: string) => {
    switch (level) {
      case "free":
        return "green"
      case "light":
        return "yellow"
      case "moderate":
        return "orange"
      case "heavy":
        return "red"
      case "very_heavy":
        return "red"
      default:
        return "gray"
    }
  }

  return (
    <RTLBox>
      <Stack gap={3}>
        {/* Overall Status */}
        <Card.Root variant="outline" bg="gray.500">
          <Card.Body py={3}>
            <Text
              fontSize="sm"
              color="gray.100"
              textAlign={getTextAlign()}
              mb={2}
            >
              حالة المرور العامة
            </Text>
            <HStack justify="space-between">
              <Text fontSize="lg" fontWeight="bold" color="white">
                {statistics.totalRoads} طريق
              </Text>
              <Badge colorScheme="blue" variant="surface">
                متوسط التأخير: {statistics.averageDelay} دق
              </Badge>
            </HStack>
          </Card.Body>
        </Card.Root>

        {/* Traffic Distribution */}
        <Card.Root variant="outline" bg="gray.500">
          <Card.Body py={3}>
            <Text
              fontSize="sm"
              color="gray.100"
              textAlign={getTextAlign()}
              mb={3}
            >
              توزيع حركة المرور
            </Text>
            <Stack gap={2}>
              <HStack justify="space-between">
                <HStack>
                  <Box w={3} h={3} bg="green.500" borderRadius="full" />
                  <Text fontSize="xs" color="gray.200">
                    حركة سلسة
                  </Text>
                </HStack>
                <Text fontSize="sm" fontWeight="bold" color="white">
                  {statistics.freeFlow}
                </Text>
              </HStack>

              <HStack justify="space-between">
                <HStack>
                  <Box w={3} h={3} bg="orange.500" borderRadius="full" />
                  <Text fontSize="xs" color="gray.200">
                    حركة متوسطة
                  </Text>
                </HStack>
                <Text fontSize="sm" fontWeight="bold" color="white">
                  {statistics.moderateTraffic}
                </Text>
              </HStack>

              <HStack justify="space-between">
                <HStack>
                  <Box w={3} h={3} bg="red.500" borderRadius="full" />
                  <Text fontSize="xs" color="gray.200">
                    حركة كثيفة
                  </Text>
                </HStack>
                <Text fontSize="sm" fontWeight="bold" color="white">
                  {statistics.heavyTraffic}
                </Text>
              </HStack>
            </Stack>
          </Card.Body>
        </Card.Root>

        {/* Worst Roads */}
        {statistics.worstRoads.length > 0 && (
          <Card.Root variant="outline" bg="gray.500">
            <Card.Body py={3}>
              <Text
                fontSize="sm"
                color="gray.100"
                textAlign={getTextAlign()}
                mb={3}
              >
                أكثر الطرق ازدحاماً
              </Text>
              <Stack gap={2}>
                {statistics.worstRoads.slice(0, 3).map((road, index) => (
                  <HStack key={index} justify="space-between">
                    <Box flex={1}>
                      <Text fontSize="xs" color="gray.200" lineClamp={1}>
                        {road.road_name}
                      </Text>
                    </Box>
                    <Badge
                      colorScheme={getTrafficLevelColor(road.traffic_level)}
                      variant="surface"
                      fontSize="9px"
                    >
                      +{road.delay} دق
                    </Badge>
                  </HStack>
                ))}
              </Stack>
            </Card.Body>
          </Card.Root>
        )}

        {/* Real-time Indicator */}
        <Card.Root variant="outline" bg="gray.600" borderColor="blue.400">
          <Card.Body py={2}>
            <HStack justify="center">
              <Box
                w={2}
                h={2}
                bg="green.400"
                borderRadius="full"
                css={{
                  animation: "pulse 2s infinite",
                }}
              />
              <Text fontSize="xs" color="blue.300" textAlign={getTextAlign()}>
                تحديث تلقائي كل 30 ثانية
              </Text>
            </HStack>
          </Card.Body>
        </Card.Root>
      </Stack>
    </RTLBox>
  )
}

export default TrafficStatusCard
