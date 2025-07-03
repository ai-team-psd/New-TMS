import type { MaintenancePriority, MaintenanceStatus } from "@/client"
import {
  useMaintenanceDashboard,
  useMaintenanceFilters,
} from "@/hooks/useRoadMaintenance"
import {
  Badge,
  Box,
  Button,
  Card,
  Flex,
  Heading,
  Link,
  Separator,
  SimpleGrid,
  Stack,
  Text,
} from "@chakra-ui/react"
import { Link as RouterLink } from "@tanstack/react-router"
import { format, formatDistanceToNow } from "date-fns"
import { ar } from "date-fns/locale"
import { BarChart3, Map as MapIcon, Plus, Settings } from "lucide-react"
import { useMemo } from "react"

// Status color mapping for Arabic labels

const getPriorityColor = (priority: MaintenancePriority) => {
  const priorityColors = {
    low: "gray",
    medium: "blue",
    high: "orange",
    urgent: "red",
    emergency: "red",
  }
  return priorityColors[priority] || "gray"
}

export const MaintenanceDashboard = () => {
  const { dashboard, isLoading } = useMaintenanceDashboard()
  const { statusOptions, priorityOptions } = useMaintenanceFilters()

  const statusLabels = useMemo(() => {
    return statusOptions.reduce(
      (acc, option) => {
        acc[option.value as MaintenanceStatus] = option.label
        return acc
      },
      {} as Record<MaintenanceStatus, string>,
    )
  }, [statusOptions])

  const priorityLabels = useMemo(() => {
    return priorityOptions.reduce(
      (acc, option) => {
        acc[option.value as MaintenancePriority] = option.label
        return acc
      },
      {} as Record<MaintenancePriority, string>,
    )
  }, [priorityOptions])

  if (isLoading) {
    return (
      <Box p={6}>
        <Text>جاري التحميل...</Text>
      </Box>
    )
  }

  if (!dashboard) {
    return (
      <Box p={6}>
        <Text>لا توجد بيانات متاحة</Text>
      </Box>
    )
  }

  return (
    <Box p={6} direction="rtl">
      {/* Header */}
      <Flex justify="space-between" align="center" mb={8}>
        <Heading size="xl" textAlign="right">
          لوحة تحكم صيانة الطرق
        </Heading>
        <Flex gap={3}>
          <Link asChild>
            <RouterLink to="/roads/maintenance/new">
              <Button colorScheme="blue" size="lg">
                <Plus size={20} />
                إضافة صيانة جديدة
              </Button>
            </RouterLink>
          </Link>
          <Link asChild>
            <RouterLink to="/roads/maintenance">
              <Button variant="outline" size="lg">
                <BarChart3 size={20} />
                إدارة الصيانة
              </Button>
            </RouterLink>
          </Link>
        </Flex>
      </Flex>

      {/* Statistics Cards */}
      <SimpleGrid columns={{ base: 1, md: 2, lg: 4 }} gap={6} mb={8}>
        <Card.Root>
          <Card.Body textAlign="center">
            <Text fontSize="3xl" fontWeight="bold" color="blue.500">
              {dashboard.total_scheduled}
            </Text>
            <Text color="gray.600">المجدولة</Text>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body textAlign="center">
            <Text fontSize="3xl" fontWeight="bold" color="yellow.500">
              {dashboard.total_in_progress}
            </Text>
            <Text color="gray.600">قيد التنفيذ</Text>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body textAlign="center">
            <Text fontSize="3xl" fontWeight="bold" color="green.500">
              {dashboard.total_completed_this_month}
            </Text>
            <Text color="gray.600">المكتملة هذا الشهر</Text>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body textAlign="center">
            <Text fontSize="3xl" fontWeight="bold" color="red.500">
              {dashboard.total_overdue}
            </Text>
            <Text color="gray.600">المتأخرة</Text>
          </Card.Body>
        </Card.Root>
      </SimpleGrid>

      {/* Key Metrics */}
      <SimpleGrid columns={{ base: 1, lg: 3 }} gap={6} mb={8}>
        <Card.Root>
          <Card.Body>
            <Text fontSize="lg" fontWeight="semibold" mb={2}>
              الصيانة العاجلة
            </Text>
            <Text fontSize="2xl" color="red.500" fontWeight="bold">
              {dashboard.urgent_maintenance}
            </Text>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body>
            <Text fontSize="lg" fontWeight="semibold" mb={2}>
              متوسط وقت الإنجاز
            </Text>
            <Text fontSize="2xl" color="blue.500" fontWeight="bold">
              {dashboard.average_completion_time.toFixed(1)} يوم
            </Text>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body>
            <Text fontSize="lg" fontWeight="semibold" mb={2}>
              التكلفة الشهرية
            </Text>
            <Text fontSize="2xl" color="green.500" fontWeight="bold">
              {dashboard.total_cost_this_month.toLocaleString()} ريال
            </Text>
          </Card.Body>
        </Card.Root>
      </SimpleGrid>

      {/* Recent Activities */}
      <SimpleGrid columns={{ base: 1, lg: 2 }} gap={6} mb={8}>
        {/* Upcoming Maintenance */}
        <Card.Root>
          <Card.Header>
            <Heading size="md" textAlign="right">
              الصيانة القادمة
            </Heading>
          </Card.Header>
          <Card.Body>
            <Stack gap={4}>
              {dashboard.upcoming_maintenance.slice(0, 5).map((maintenance) => (
                <Box key={maintenance.id}>
                  <Flex justify="space-between" align="center" mb={2}>
                    <Badge
                      colorScheme={getPriorityColor(
                        maintenance.priority || "low",
                      )}
                    >
                      {priorityLabels[maintenance.priority || "low"]}
                    </Badge>
                    <Text fontSize="sm" color="gray.600">
                      {format(
                        new Date(maintenance.planned_start_date),
                        "dd/MM/yyyy",
                        { locale: ar },
                      )}
                    </Text>
                  </Flex>
                  <Text fontWeight="semibold" mb={1}>
                    {maintenance.title}
                  </Text>
                  <Text fontSize="sm" color="gray.600" lineClamp={2}>
                    {maintenance.description}
                  </Text>
                  <Separator mt={3} />
                </Box>
              ))}
              {dashboard.upcoming_maintenance.length === 0 && (
                <Text color="gray.500" textAlign="center">
                  لا توجد صيانة قادمة
                </Text>
              )}
            </Stack>
          </Card.Body>
        </Card.Root>

        {/* Recent Completions */}
        <Card.Root>
          <Card.Header>
            <Heading size="md" textAlign="right">
              الصيانة المكتملة حديثاً
            </Heading>
          </Card.Header>
          <Card.Body>
            <Stack gap={4}>
              {dashboard.recent_completions.slice(0, 5).map((maintenance) => (
                <Box key={maintenance.id}>
                  <Flex justify="space-between" align="center" mb={2}>
                    <Badge colorScheme="green">
                      {statusLabels[maintenance.status]}
                    </Badge>
                    <Text fontSize="sm" color="gray.600">
                      {maintenance.actual_end_date &&
                        formatDistanceToNow(
                          new Date(maintenance.actual_end_date),
                          {
                            addSuffix: true,
                            locale: ar,
                          },
                        )}
                    </Text>
                  </Flex>
                  <Text fontWeight="semibold" mb={1}>
                    {maintenance.title}
                  </Text>
                  <Text fontSize="sm" color="gray.600" lineClamp={2}>
                    {maintenance.completion_notes || maintenance.description}
                  </Text>
                  {maintenance.quality_rating && (
                    <Text fontSize="sm" color="yellow.600" mt={1}>
                      تقييم الجودة: {maintenance.quality_rating}/5 ⭐
                    </Text>
                  )}
                  <Separator mt={3} />
                </Box>
              ))}
              {dashboard.recent_completions.length === 0 && (
                <Text color="gray.500" textAlign="center">
                  لا توجد صيانة مكتملة حديثاً
                </Text>
              )}
            </Stack>
          </Card.Body>
        </Card.Root>
      </SimpleGrid>

      {/* Quick Actions */}
      <Card.Root>
        <Card.Header>
          <Heading size="md" textAlign="right">
            إجراءات سريعة
          </Heading>
        </Card.Header>
        <Card.Body>
          <Flex gap={4} justify="center" wrap="wrap">
            <Link asChild>
              <RouterLink to="/roads/maintenance">
                <Button variant="outline" colorScheme="blue">
                  <BarChart3 size={16} />
                  عرض جميع الصيانة
                </Button>
              </RouterLink>
            </Link>
            <Link asChild>
              <RouterLink to="/roads/maintenance?status=in_progress">
                <Button variant="outline" colorScheme="yellow">
                  الصيانة الجارية
                </Button>
              </RouterLink>
            </Link>
            <Link asChild>
              <RouterLink to="/roads/maintenance?priority=urgent">
                <Button variant="outline" colorScheme="red">
                  الصيانة العاجلة
                </Button>
              </RouterLink>
            </Link>
            <Link asChild>
              <RouterLink to="/roads/maintenance/map">
                <Button variant="outline" colorScheme="green">
                  <MapIcon size={16} />
                  عرض الخريطة
                </Button>
              </RouterLink>
            </Link>
            <Link asChild>
              <RouterLink to="/roads">
                <Button variant="outline" colorScheme="gray">
                  <Settings size={16} />
                  إدارة الطرق
                </Button>
              </RouterLink>
            </Link>
          </Flex>
        </Card.Body>
      </Card.Root>
    </Box>
  )
}
