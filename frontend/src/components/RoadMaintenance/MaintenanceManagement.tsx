import {
  Badge,
  Box,
  Container,
  Flex,
  Heading,
  Table,
  Tabs,
  Text,
} from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import { format } from "date-fns"
import { ar } from "date-fns/locale"
import { MapPin, Table as TableIcon } from "lucide-react"
import { useState } from "react"

import { RoadsService } from "@/client"
import PendingUsers from "@/components/Pending/PendingUsers"
import {
  PaginationItems,
  PaginationNextTrigger,
  PaginationPrevTrigger,
  PaginationRoot,
} from "@/components/ui/pagination"
import { useMaintenanceFilters } from "@/hooks/useRoadMaintenance"
import { AddMaintenance, MaintenanceByMap } from "./"

const PER_PAGE = 10

interface MaintenanceTableProps {
  page: number
  onPageChange: (page: number) => void
}

function MaintenanceTable({ page, onPageChange }: MaintenanceTableProps) {
  const { statusOptions, priorityOptions } = useMaintenanceFilters()
  const { data, isLoading, isPlaceholderData } = useQuery({
    queryKey: ["roadMaintenance", { page }],
    queryFn: () =>
      RoadsService.readMaintenanceRecords({
        skip: (page - 1) * PER_PAGE,
        limit: PER_PAGE,
      }),
    placeholderData: (prevData) => prevData,
  })

  const maintenance = data?.data?.slice(0, PER_PAGE) ?? []
  const count = data?.count ?? 0

  const getStatusLabel = (status: string) => {
    return (
      statusOptions.find((option) => option.value === status)?.label || status
    )
  }

  const getPriorityLabel = (priority: string) => {
    return (
      priorityOptions.find((option) => option.value === priority)?.label ||
      priority
    )
  }

  const getStatusColor = (status: string) => {
    const statusColors = {
      scheduled: "blue",
      in_progress: "yellow",
      completed: "green",
      cancelled: "red",
      pending_approval: "orange",
      delayed: "red",
    }
    return statusColors[status as keyof typeof statusColors] || "gray"
  }

  const getPriorityColor = (priority: string) => {
    const priorityColors = {
      low: "gray",
      medium: "blue",
      high: "orange",
      urgent: "red",
      emergency: "red",
    }
    return priorityColors[priority as keyof typeof priorityColors] || "gray"
  }

  if (isLoading) {
    return <PendingUsers />
  }

  return (
    <Box>
      <Table.Root size={{ base: "sm", md: "md" }}>
        <Table.Header>
          <Table.Row>
            <Table.ColumnHeader textAlign="right">العنوان</Table.ColumnHeader>
            <Table.ColumnHeader textAlign="right">النوع</Table.ColumnHeader>
            <Table.ColumnHeader textAlign="right">الحالة</Table.ColumnHeader>
            <Table.ColumnHeader textAlign="right">الأولوية</Table.ColumnHeader>
            <Table.ColumnHeader textAlign="right">
              تاريخ البداية المخطط
            </Table.ColumnHeader>
            <Table.ColumnHeader textAlign="right">المسؤول</Table.ColumnHeader>
          </Table.Row>
        </Table.Header>
        <Table.Body>
          {maintenance?.map((item) => (
            <Table.Row key={item.id} opacity={isPlaceholderData ? 0.5 : 1}>
              <Table.Cell maxW="sm" textAlign="right">
                <Text fontWeight="semibold" lineClamp={2}>
                  {item.title}
                </Text>
              </Table.Cell>
              <Table.Cell textAlign="right">
                <Text color="gray.600" fontSize="sm">
                  {item.maintenance_type || "غير محدد"}
                </Text>
              </Table.Cell>
              <Table.Cell textAlign="right">
                <Badge colorScheme={getStatusColor(item.status)}>
                  {getStatusLabel(item.status)}
                </Badge>
              </Table.Cell>
              <Table.Cell textAlign="right">
                <Badge
                  colorScheme={getPriorityColor(item.priority || "low")}
                  variant="outline"
                >
                  {getPriorityLabel(item.priority || "low")}
                </Badge>
              </Table.Cell>
              <Table.Cell textAlign="right">
                <Text fontSize="sm" color="gray.600">
                  {format(new Date(item.planned_start_date), "dd/MM/yyyy", {
                    locale: ar,
                  })}
                </Text>
              </Table.Cell>
              <Table.Cell textAlign="right">
                <Text fontSize="sm" color="gray.600">
                  {item.assigned_to || "غير مخصص"}
                </Text>
              </Table.Cell>
            </Table.Row>
          ))}
        </Table.Body>
      </Table.Root>

      {maintenance.length === 0 && !isLoading && (
        <Box textAlign="center" py={10}>
          <Text color="gray.500" fontSize="lg">
            لا توجد أعمال صيانة مسجلة
          </Text>
        </Box>
      )}

      <Flex justifyContent="flex-end" mt={4}>
        <PaginationRoot
          count={count}
          pageSize={PER_PAGE}
          onPageChange={({ page }) => onPageChange(page)}
        >
          <Flex>
            <PaginationPrevTrigger />
            <PaginationItems />
            <PaginationNextTrigger />
          </Flex>
        </PaginationRoot>
      </Flex>
    </Box>
  )
}

function MaintenanceMapView() {
  const [selectedPosition, setSelectedPosition] = useState({
    lat: 24.7136,
    lng: 46.6753,
  })

  const { data } = useQuery({
    queryKey: ["roadMaintenance"],
    queryFn: () =>
      RoadsService.readMaintenanceRecords({
        skip: 0,
        limit: 100,
      }),
  })

  const maintenance = data?.data ?? []

  return (
    <Box>
      <Flex gap={4} mb={4} justify="space-between" align="center">
        <Text fontSize="md" color="gray.600">
          انقر على الخريطة لتحديد موقع الصيانة الجديدة
        </Text>
        <AddMaintenance selectedPosition={selectedPosition} />
      </Flex>

      <MaintenanceByMap
        position={{ lat: 24.7136, lng: 46.6753 }}
        zoom={13}
        setSelectedPosition={setSelectedPosition}
        selectedPosition={selectedPosition}
        maintenance={maintenance}
      />
    </Box>
  )
}

export const MaintenanceManagement = () => {
  const [currentView, setCurrentView] = useState<"table" | "map">("table")
  const [currentPage, setCurrentPage] = useState(1)
  const [selectedPosition] = useState({
    lat: 24.7136,
    lng: 46.6753,
  })

  return (
    <Container maxW="full" p={6} direction="rtl">
      {/* Header */}
      <Flex justify="space-between" align="center" mb={8}>
        <Heading size="xl" textAlign="right">
          إدارة صيانة الطرق
        </Heading>
        <AddMaintenance selectedPosition={selectedPosition} />
      </Flex>

      {/* View Tabs */}
      <Tabs.Root
        value={currentView}
        onValueChange={(details) =>
          setCurrentView(details.value as "table" | "map")
        }
        mb={6}
      >
        <Tabs.List>
          <Tabs.Trigger value="table" gap={2}>
            <TableIcon size={16} />
            <Text>عرض الجدول</Text>
          </Tabs.Trigger>
          <Tabs.Trigger value="map" gap={2}>
            <MapPin size={16} />
            <Text>عرض الخريطة</Text>
          </Tabs.Trigger>
        </Tabs.List>

        <Tabs.Content value="table">
          <MaintenanceTable page={currentPage} onPageChange={setCurrentPage} />
        </Tabs.Content>

        <Tabs.Content value="map">
          <MaintenanceMapView />
        </Tabs.Content>
      </Tabs.Root>
    </Container>
  )
}
