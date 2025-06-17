import {
  Box,
  Card,
  Container,
  Flex,
  Heading,
  SimpleGrid,
  Tabs,
  Text,
} from "@chakra-ui/react"
import { createFileRoute } from "@tanstack/react-router"
import { BarChart3, Table as TableIcon } from "lucide-react"
import { useState } from "react"
import {
  MaintenanceDashboard,
  MaintenanceManagement,
} from "../../components/RoadMaintenance"

function MaintenancePage() {
  const [currentView, setCurrentView] = useState<"dashboard" | "management">(
    "dashboard",
  )

  return (
    <Container maxW="full" p={6} direction="rtl">
      {/* Header */}
      <Flex justify="space-between" align="center" mb={8}>
        <Heading size="2xl" textAlign="right">
          نظام إدارة صيانة الطرق
        </Heading>
      </Flex>

      {/* Main Navigation Tabs */}
      <Tabs.Root
        value={currentView}
        onValueChange={(details) =>
          setCurrentView(details.value as "dashboard" | "management")
        }
        mb={6}
      >
        <Tabs.List>
          <Tabs.Trigger value="dashboard" gap={2}>
            <BarChart3 size={16} />
            <Text>لوحة التحكم</Text>
          </Tabs.Trigger>
          <Tabs.Trigger value="management" gap={2}>
            <TableIcon size={16} />
            <Text>إدارة الصيانة</Text>
          </Tabs.Trigger>
        </Tabs.List>

        <Tabs.Content value="dashboard">
          <MaintenanceDashboard />
        </Tabs.Content>

        <Tabs.Content value="management">
          <MaintenanceManagement />
        </Tabs.Content>
      </Tabs.Root>

      {/* Quick Stats Summary (Always Visible) */}
      <Box mt={8} p={4} bg="gray.50" borderRadius="md">
        <Heading size="md" mb={4} textAlign="right">
          ملخص سريع
        </Heading>
        <SimpleGrid columns={{ base: 2, md: 4 }} gap={4}>
          <Card.Root size="sm">
            <Card.Body textAlign="center">
              <Text fontSize="lg" fontWeight="bold" color="blue.500">
                المجدولة
              </Text>
              <Text fontSize="sm" color="gray.600">
                أعمال الصيانة المجدولة
              </Text>
            </Card.Body>
          </Card.Root>

          <Card.Root size="sm">
            <Card.Body textAlign="center">
              <Text fontSize="lg" fontWeight="bold" color="yellow.500">
                قيد التنفيذ
              </Text>
              <Text fontSize="sm" color="gray.600">
                أعمال الصيانة الجارية
              </Text>
            </Card.Body>
          </Card.Root>

          <Card.Root size="sm">
            <Card.Body textAlign="center">
              <Text fontSize="lg" fontWeight="bold" color="green.500">
                مكتملة
              </Text>
              <Text fontSize="sm" color="gray.600">
                أعمال الصيانة المكتملة
              </Text>
            </Card.Body>
          </Card.Root>

          <Card.Root size="sm">
            <Card.Body textAlign="center">
              <Text fontSize="lg" fontWeight="bold" color="red.500">
                عاجلة
              </Text>
              <Text fontSize="sm" color="gray.600">
                أعمال الصيانة العاجلة
              </Text>
            </Card.Body>
          </Card.Root>
        </SimpleGrid>
      </Box>
    </Container>
  )
}

export const Route = createFileRoute("/_layout/maintenance")({
  component: MaintenancePage,
})
