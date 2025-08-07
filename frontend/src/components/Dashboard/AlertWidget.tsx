/**
 * AlertWidget Component
 *
 * Dashboard widget showing alert summaries and quick actions.
 * Displays recent alerts, counts, and links to full alert management.
 */

import {
  Box,
  Card,
  Flex,
  HStack,
  Heading,
  Icon,
  Spinner,
  Text,
  VStack,
} from "@chakra-ui/react"
import { Link as RouterLink } from "@tanstack/react-router"
import { AlertCircle, AlertTriangle, Clock } from "lucide-react"
import React from "react"
import { AlertBadge } from "../Alerts/AlertBadge"

interface AlertWidgetProps {
  /** Show detailed view or compact view */
  variant?: "compact" | "detailed"
}

// Mock data - will be replaced with real API calls
const mockAlertData = {
  total: 23,
  unacknowledged: 8,
  highPriority: 3,
  recentAlerts: [
    {
      id: "1",
      message: "مركبة مطلوبة - اللوحة: 39-22814",
      priority: "high",
      timestamp: new Date(Date.now() - 10 * 60 * 1000), // 10 minutes ago
      camera: "Camera 5",
    },
    {
      id: "2",
      message: "مركبة مشبوهة - اللوحة: 15-98765",
      priority: "medium",
      timestamp: new Date(Date.now() - 25 * 60 * 1000), // 25 minutes ago
      camera: "Camera 12",
    },
    {
      id: "3",
      message: "تجاوز سرعة - اللوحة: 22-44556",
      priority: "low",
      timestamp: new Date(Date.now() - 45 * 60 * 1000), // 45 minutes ago
      camera: "Camera 8",
    },
  ],
}

export const AlertWidget: React.FC<AlertWidgetProps> = ({
  variant = "detailed",
}) => {
  const [isLoading] = React.useState(false)

  // Format time ago
  const formatTimeAgo = (date: Date) => {
    const minutes = Math.floor((Date.now() - date.getTime()) / 60000)
    if (minutes < 1) return "الآن"
    if (minutes < 60) return `${minutes} دقيقة`
    const hours = Math.floor(minutes / 60)
    return `${hours} ساعة`
  }

  // Get priority color
  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case "high":
      case "critical":
        return "red.500"
      case "medium":
        return "orange.500"
      default:
        return "blue.500"
    }
  }

  // Get priority icon
  const getPriorityIcon = (priority: string) => {
    switch (priority) {
      case "high":
      case "critical":
        return AlertTriangle
      default:
        return AlertCircle
    }
  }

  if (isLoading) {
    return (
      <Card.Root h="300px">
        <Card.Body>
          <Flex justify="center" align="center" h="full">
            <Spinner size="lg" color="blue.500" />
          </Flex>
        </Card.Body>
      </Card.Root>
    )
  }

  if (variant === "compact") {
    return (
      <Card.Root>
        <Card.Body>
          <Flex justify="space-between" align="center">
            <VStack align="start" gap={1}>
              <Text fontSize="sm" color="gray.600">
                التنبيهات النشطة
              </Text>
              <Heading size="xl" color="red.500">
                {mockAlertData.unacknowledged}
              </Heading>
            </VStack>
            <AlertBadge count={mockAlertData.highPriority} highPriorityOnly />
          </Flex>
        </Card.Body>
      </Card.Root>
    )
  }

  return (
    <Card.Root>
      <Card.Header>
        <Flex justify="space-between" align="center">
          <HStack gap={2}>
            <Icon as={AlertCircle} color="red.500" boxSize={5} />
            <Heading size="md">تنبيهات النظام</Heading>
          </HStack>
          <RouterLink to="/anpr">
            <Text
              color="blue.500"
              fontSize="sm"
              _hover={{ textDecoration: "underline" }}
            >
              عرض الكل
            </Text>
          </RouterLink>
        </Flex>
      </Card.Header>

      <Card.Body>
        <VStack align="stretch" gap={4}>
          {/* Statistics */}
          <HStack justify="space-around" py={2}>
            <VStack gap={1}>
              <Text fontSize="sm" color="gray.600">
                المجموع
              </Text>
              <Text fontSize="lg" fontWeight="bold">
                {mockAlertData.total}
              </Text>
            </VStack>

            <VStack gap={1}>
              <Text fontSize="sm" color="gray.600">
                غير مؤكدة
              </Text>
              <Text fontSize="lg" fontWeight="bold" color="red.500">
                {mockAlertData.unacknowledged}
              </Text>
            </VStack>

            <VStack gap={1}>
              <Text fontSize="sm" color="gray.600">
                عالية الأولوية
              </Text>
              <Text fontSize="lg" fontWeight="bold" color="orange.500">
                {mockAlertData.highPriority}
              </Text>
            </VStack>
          </HStack>

          {/* Recent Alerts */}
          <Box>
            <Text fontSize="sm" fontWeight="bold" mb={2} color="gray.700">
              التنبيهات الحديثة
            </Text>
            <VStack align="stretch" gap={2}>
              {mockAlertData.recentAlerts.map((alert) => (
                <Box
                  key={alert.id}
                  p={3}
                  borderRadius="md"
                  bg="gray.50"
                  borderLeft="4px solid"
                  borderLeftColor={getPriorityColor(alert.priority)}
                  transition="all 0.2s"
                  _hover={{ bg: "gray.100", cursor: "pointer" }}
                >
                  <Flex justify="space-between" align="start">
                    <VStack align="start" gap={1} flex="1">
                      <HStack gap={2}>
                        <Icon
                          as={getPriorityIcon(alert.priority)}
                          color={getPriorityColor(alert.priority)}
                          boxSize={4}
                        />
                        <Text fontSize="sm" fontWeight="medium" truncate>
                          {alert.message}
                        </Text>
                      </HStack>
                      <HStack gap={2} fontSize="xs" color="gray.600">
                        <Text>{alert.camera}</Text>
                        <HStack gap={1}>
                          <Icon as={Clock} boxSize={3} />
                          <Text>{formatTimeAgo(alert.timestamp)}</Text>
                        </HStack>
                      </HStack>
                    </VStack>
                  </Flex>
                </Box>
              ))}
            </VStack>
          </Box>

          {/* Quick Actions */}
          <Flex gap={2}>
            <RouterLink
              to="/anpr"
              style={{
                flex: "1",
                textAlign: "center",
                padding: "8px 12px",
                backgroundColor: "#3182CE",
                color: "white",
                borderRadius: "6px",
                fontSize: "14px",
                fontWeight: "500",
                textDecoration: "none"
              }}
            >
              إدارة التنبيهات
            </RouterLink>
            <RouterLink
              to="/anpr"
              style={{
                flex: "1",
                textAlign: "center",
                padding: "8px 12px",
                backgroundColor: "#F7FAFC",
                color: "#4A5568",
                borderRadius: "6px",
                fontSize: "14px",
                fontWeight: "500",
                textDecoration: "none"
              }}
            >
              نظام قراءة اللوحات
            </RouterLink>
          </Flex>
        </VStack>
      </Card.Body>
    </Card.Root>
  )
}

export default AlertWidget
