import {
  AIAlerts,
  AIDashboard,
  AIDetections,
  AIModels,
  AISystemVisualization,
} from "@/components/AISurveillance"
import { HeaderMenu } from "@/components/Cctv/HeaderMenu"
import { useRTL } from "@/hooks/useRTL"
import {
  Box,
  Button,
  Container,
  Flex,
  HStack,
  Heading,
  Text,
  VStack,
} from "@chakra-ui/react"
import { createFileRoute } from "@tanstack/react-router"
import { useState } from "react"

export const Route = createFileRoute("/_layout/ai-cctv")({
  component: AICctv,
})

// Dashboard Tab Component
const DashboardTab = () => {
  return <AIDashboard />
}

function AICctv() {
  const [, setPositionFilter] = useState("last_hour")
  const [activeTab, setActiveTab] = useState("dashboard")
  const { getTextAlign } = useRTL()

  return (
    <Container maxW="full">
      <Flex justify="space-between" align="center" mb={6}>
        <Box>
          <Heading textAlign={getTextAlign()}>
            مراقبة الكاميرات بالذكاء الاصطناعي
          </Heading>
          <Text color="gray.600" textAlign={getTextAlign()}>
            نظام المراقبة والكشف الذكي المتقدم
          </Text>
        </Box>
        <Box>
          <HeaderMenu setPositionFilter={setPositionFilter} />
        </Box>
      </Flex>

      {/* Simple Tab Navigation */}
      <VStack gap={6} align="stretch">
        <HStack gap={4} mb={4}>
          <Button
            variant={activeTab === "dashboard" ? "solid" : "outline"}
            colorScheme="blue"
            onClick={() => setActiveTab("dashboard")}
          >
            لوحة التحكم
          </Button>
          <Button
            variant={activeTab === "visualization" ? "solid" : "outline"}
            colorScheme="blue"
            onClick={() => setActiveTab("visualization")}
          >
            التصور المرئي
          </Button>
          <Button
            variant={activeTab === "models" ? "solid" : "outline"}
            colorScheme="blue"
            onClick={() => setActiveTab("models")}
          >
            النماذج
          </Button>
          <Button
            variant={activeTab === "detections" ? "solid" : "outline"}
            colorScheme="blue"
            onClick={() => setActiveTab("detections")}
          >
            الاكتشافات
          </Button>
          <Button
            variant={activeTab === "alerts" ? "solid" : "outline"}
            colorScheme="blue"
            onClick={() => setActiveTab("alerts")}
          >
            التنبيهات
          </Button>
        </HStack>

        {/* Tab Content */}
        {activeTab === "dashboard" && <DashboardTab />}
        {activeTab === "visualization" && <AISystemVisualization />}
        {activeTab === "models" && <AIModels />}
        {activeTab === "detections" && <AIDetections />}
        {activeTab === "alerts" && <AIAlerts />}
      </VStack>
    </Container>
  )
}
