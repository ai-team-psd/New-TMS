import { RTLBox } from "@/components/ui/rtl-box"
import { useRTL } from "@/hooks/useRTL"
import { Box, Card, HStack, Text, VStack } from "@chakra-ui/react"

interface LegendItem {
  color: string
  label: string
  description: string
}

const TrafficLegend = () => {
  const { getTextAlign } = useRTL()

  const legendItems: LegendItem[] = [
    {
      color: "#22c55e", // green-500
      label: "حركة سلسة",
      description: "لا توجد تأخيرات",
    },
    {
      color: "#84cc16", // lime-500
      label: "حركة خفيفة",
      description: "تأخير أقل من دقيقة",
    },
    {
      color: "#f59e0b", // amber-500
      label: "حركة متوسطة",
      description: "تأخير 1-2 دقيقة",
    },
    {
      color: "#ef4444", // red-500
      label: "حركة كثيفة",
      description: "تأخير 2-3 دقائق",
    },
    {
      color: "#b91c1c", // red-700
      label: "حركة كثيفة جداً",
      description: "تأخير أكثر من 3 دقائق",
    },
  ]

  return (
    <Card.Root
      position="absolute"
      bottom={4}
      right={4}
      zIndex={1000}
      bg="white"
      shadow="lg"
      borderRadius="md"
      border="1px solid"
      borderColor="gray.200"
      minW="200px"
    >
      <Card.Body p={3}>
        <RTLBox>
          <Text
            fontSize="sm"
            fontWeight="bold"
            mb={3}
            textAlign={getTextAlign()}
            color="gray.800"
          >
            مؤشر حركة المرور
          </Text>
          <VStack gap={2} align="stretch">
            {legendItems.map((item, index) => (
              <HStack key={index} gap={3} justify="flex-start">
                <Box
                  w={4}
                  h={1.5}
                  bg={item.color}
                  borderRadius="sm"
                  flexShrink={0}
                />
                <Box flex={1}>
                  <Text
                    fontSize="xs"
                    fontWeight="medium"
                    color="gray.800"
                    textAlign={getTextAlign()}
                  >
                    {item.label}
                  </Text>
                  <Text
                    fontSize="10px"
                    color="gray.600"
                    textAlign={getTextAlign()}
                  >
                    {item.description}
                  </Text>
                </Box>
              </HStack>
            ))}
          </VStack>

          {/* Real-time indicator */}
          <HStack
            justify="center"
            mt={3}
            pt={2}
            borderTop="1px solid"
            borderColor="gray.200"
          >
            <Box
              w={2}
              h={2}
              bg="green.400"
              borderRadius="full"
              animation="pulse 2s infinite"
            />
            <Text fontSize="9px" color="gray.600" textAlign={getTextAlign()}>
              تحديث مباشر
            </Text>
          </HStack>
        </RTLBox>
      </Card.Body>
    </Card.Root>
  )
}

export default TrafficLegend
