import { Box, Container, Heading, Tabs } from "@chakra-ui/react"
import { createFileRoute } from "@tanstack/react-router"
import { AlertDashboard } from "../../components/Alerts/AlertDashboard"
import { AlertRulesManager } from "../../components/Alerts/AlertRulesManager"

export const Route = createFileRoute("/_layout/anpr")({
  component: AnprComponent,
})

function AnprComponent() {
  return (
    <Container maxW="full" p={4}>
      <Box>
        <Heading size="lg" mb={6} textAlign="right">
          إدارة أنظمة ANPR والتنبيهات
        </Heading>

        <Tabs.Root defaultValue="alerts" variant="enclosed">
          <Tabs.List>
            <Tabs.Trigger value="alerts" textAlign="right">
              تنبيهات ANPR
            </Tabs.Trigger>
            <Tabs.Trigger value="rules" textAlign="right">
              قواعد التنبيه
            </Tabs.Trigger>
            <Tabs.Trigger value="timeline" textAlign="right">
              الخط الزمني للمركبات
            </Tabs.Trigger>
            <Tabs.Trigger value="analytics" textAlign="right">
              تحليلات وإحصائيات
            </Tabs.Trigger>
          </Tabs.List>

          <Tabs.Content value="alerts">
            <Box mt={4}>
              <AlertDashboard />
            </Box>
          </Tabs.Content>

          <Tabs.Content value="rules">
            <Box mt={4}>
              <AlertRulesManager />
            </Box>
          </Tabs.Content>

          <Tabs.Content value="timeline">
            <Box mt={4} p={6} bg="gray.50" borderRadius="lg" textAlign="center">
              <Heading size="md" color="gray.500" mb={2}>
                الخط الزمني للمركبات
              </Heading>
              <Box color="gray.400">
                قريباً - سيتم عرض الخط الزمني لحركة المركبات عبر كاميرات ANPR
              </Box>
            </Box>
          </Tabs.Content>

          <Tabs.Content value="analytics">
            <Box mt={4} p={6} bg="gray.50" borderRadius="lg" textAlign="center">
              <Heading size="md" color="gray.500" mb={2}>
                تحليلات وإحصائيات ANPR
              </Heading>
              <Box color="gray.400">
                قريباً - سيتم عرض التحليلات والإحصائيات التفصيلية لأنظمة ANPR
              </Box>
            </Box>
          </Tabs.Content>
        </Tabs.Root>
      </Box>
    </Container>
  )
}
