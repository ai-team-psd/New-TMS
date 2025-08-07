import {
  Badge,
  Box,
  Button,
  Card,
  Flex,
  Grid,
  GridItem,
  HStack,
  Heading,
  IconButton,
  Input,
  NativeSelect,
  Separator,
  Text,
  Textarea,
  VStack,
} from "@chakra-ui/react"
import {
  AlertTriangle,
  Calendar,
  CheckCircle,
  Clock,
  MapPin,
  Plus,
  RefreshCw,
  Settings,
} from "lucide-react"
import { useState, useCallback } from "react"
import { type SubmitHandler, useForm } from "react-hook-form"
import {
  MapContainer,
  Marker,
  Popup,
  TileLayer,
  useMapEvents,
} from "react-leaflet"
import type {
  MaintenancePriority,
  MaintenanceStatus,
  MaintenanceType,
} from "../../client"
import useAuth from "../../hooks/useAuth"
import useCustomToast from "../../hooks/useCustomToast"
import {
  useCreateRoadMaintenance,
  useMaintenanceDashboard,
  useMaintenanceFilters,
  useRoadMaintenance,
  useUpdateMaintenanceStatus,
} from "../../hooks/useRoadMaintenance"
import { getMaintenanceIcon, maintenanceIcon } from "./MaintenanceMarker"

interface MapClickEvent {
  latlng: {
    lat: number
    lng: number
  }
}

interface MaintenanceFormData {
  title: string
  description: string
  maintenance_type: MaintenanceType
  priority: MaintenancePriority
  planned_start_date: string
  estimated_cost?: number
  contractor_name?: string
  affected_lanes?: string
  traffic_impact?: string
}

// Component to handle map clicks
function MapClickHandler({
  onMapClick,
}: { onMapClick: (e: MapClickEvent) => void }) {
  useMapEvents({
    click: onMapClick,
  })
  return null
}

const MaintenanceMapDashboard = () => {
  const { user } = useAuth()
  const { showSuccessToast, showErrorToast } = useCustomToast()
  const [selectedPosition, setSelectedPosition] = useState<
    [number, number] | null
  >(null)
  const [selectedRoadId, setSelectedRoadId] = useState<string | null>(null)
  const [isFormOpen, setIsFormOpen] = useState(false)
  const [filterStatus, setFilterStatus] = useState<MaintenanceStatus | "">("")
  const [filterPriority, setFilterPriority] = useState<
    MaintenancePriority | ""
  >("")
  const [searchTerm, setSearchTerm] = useState("")
  const [mapCenter, setMapCenter] = useState<[number, number]>([
    24.7136, 46.6753,
  ]) // Riyadh center

  // API hooks
  const { maintenance, isLoading: maintenanceLoading } = useRoadMaintenance({
    status: filterStatus || undefined,
    priority: filterPriority || undefined,
    assignedTo: user?.role === "maintenance" ? user.id : undefined,
  })

  const { dashboard } = useMaintenanceDashboard()
  const { mutate: createMaintenance, isPending: isCreating } =
    useCreateRoadMaintenance()
  const { mutate: updateStatus } = useUpdateMaintenanceStatus()
  const { statusOptions, priorityOptions, typeOptions } =
    useMaintenanceFilters()

  // Form management
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<MaintenanceFormData>()

  // Filter maintenance data based on search
  const filteredMaintenance =
    maintenance?.filter(
      (maintenance) =>
        maintenance.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
        maintenance.description
          ?.toLowerCase()
          .includes(searchTerm.toLowerCase()),
    ) || []

  // Handle map click to select location
  const handleMapClick = useCallback((e: MapClickEvent) => {
    const { lat, lng } = e.latlng
    setSelectedPosition([lat, lng])
    setSelectedRoadId("demo-road-id") // For demo purposes
  }, [])

  // Handle form submission
  const onSubmit: SubmitHandler<MaintenanceFormData> = (data) => {
    if (!selectedRoadId || !selectedPosition) {
      showErrorToast("يرجى تحديد موقع على الخريطة أولاً")
      return
    }

    const maintenanceData = {
      road_id: selectedRoadId,
      title: data.title,
      description: data.description,
      maintenance_type: data.maintenance_type,
      priority: data.priority,
      planned_start_date: new Date(data.planned_start_date).toISOString(),
      estimated_cost: data.estimated_cost,
      contractor_name: data.contractor_name,
      affected_lanes: data.affected_lanes,
      traffic_impact: data.traffic_impact,
      safety_measures: [],
      equipment_used: [],
      location_coordinates: {
        latitude: selectedPosition[0],
        longitude: selectedPosition[1],
      },
      assigned_to: user?.id,
    }

    createMaintenance(maintenanceData, {
      onSuccess: () => {
        showSuccessToast("تم إنشاء طلب الصيانة بنجاح")
        reset()
        setIsFormOpen(false)
        setSelectedPosition(null)
        setSelectedRoadId(null)
      },
      onError: () => {
        showErrorToast("فشل في إنشاء طلب الصيانة")
      },
    })
  }

  // Handle status update
  const handleStatusUpdate = (
    maintenanceId: string,
    newStatus: MaintenanceStatus,
  ) => {
    updateStatus(
      { id: maintenanceId, status: newStatus },
      {
        onSuccess: () => {
          showSuccessToast("تم تحديث حالة الصيانة بنجاح")
        },
        onError: () => {
          showErrorToast("فشل في تحديث الحالة")
        },
      },
    )
  }

  // Get status color
  const getStatusColor = (status: string) => {
    switch (status) {
      case "completed":
        return "green"
      case "in_progress":
        return "blue"
      case "scheduled":
        return "yellow"
      case "cancelled":
        return "red"
      case "delayed":
        return "orange"
      default:
        return "gray"
    }
  }

  // Get priority color
  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case "emergency":
        return "red"
      case "urgent":
        return "orange"
      case "high":
        return "yellow"
      case "medium":
        return "blue"
      case "low":
        return "gray"
      default:
        return "gray"
    }
  }

  return (
    <Box p={6} h="100vh" overflow="hidden">
      <VStack gap={6} h="100%" align="stretch">
        {/* Header */}
        <Flex justify="space-between" align="center" flexWrap="wrap" gap={4}>
          <VStack align="start" gap={1}>
            <Heading size="xl" color="fg.emphasized">
              لوحة تحكم صيانة الطرق
            </Heading>
            <Text color="fg.muted">
              إدارة ومتابعة أعمال صيانة الطرق على الخريطة
            </Text>
          </VStack>

          <HStack gap={3}>
            <Button
              variant="outline"
              size="sm"
              onClick={() => window.location.reload()}
            >
              <RefreshCw size={16} />
              تحديث
            </Button>
            <Button
              colorScheme="blue"
              onClick={() => setIsFormOpen(true)}
              disabled={!selectedPosition}
            >
              <Plus size={16} />
              إضافة صيانة جديدة
            </Button>
          </HStack>
        </Flex>

        {/* Dashboard Stats */}
        {dashboard && (
          <Grid templateColumns="repeat(auto-fit, minmax(200px, 1fr))" gap={4}>
            <Card.Root>
              <Card.Body>
                <HStack justify="space-between">
                  <VStack align="start" gap={1}>
                    <Text fontSize="sm" color="fg.muted">
                      المجدولة
                    </Text>
                    <Text fontSize="2xl" fontWeight="bold">
                      {dashboard.total_scheduled}
                    </Text>
                  </VStack>
                  <Box color="blue.500">
                    <Calendar size={24} />
                  </Box>
                </HStack>
              </Card.Body>
            </Card.Root>

            <Card.Root>
              <Card.Body>
                <HStack justify="space-between">
                  <VStack align="start" gap={1}>
                    <Text fontSize="sm" color="fg.muted">
                      قيد التنفيذ
                    </Text>
                    <Text fontSize="2xl" fontWeight="bold">
                      {dashboard.total_in_progress}
                    </Text>
                  </VStack>
                  <Box color="orange.500">
                    <Clock size={24} />
                  </Box>
                </HStack>
              </Card.Body>
            </Card.Root>

            <Card.Root>
              <Card.Body>
                <HStack justify="space-between">
                  <VStack align="start" gap={1}>
                    <Text fontSize="sm" color="fg.muted">
                      مكتملة
                    </Text>
                    <Text fontSize="2xl" fontWeight="bold">
                      {dashboard.total_completed_this_month}
                    </Text>
                  </VStack>
                  <Box color="green.500">
                    <CheckCircle size={24} />
                  </Box>
                </HStack>
              </Card.Body>
            </Card.Root>

            <Card.Root>
              <Card.Body>
                <HStack justify="space-between">
                  <VStack align="start" gap={1}>
                    <Text fontSize="sm" color="fg.muted">
                      عاجلة
                    </Text>
                    <Text fontSize="2xl" fontWeight="bold">
                      {dashboard.urgent_maintenance}
                    </Text>
                  </VStack>
                  <Box color="red.500">
                    <AlertTriangle size={24} />
                  </Box>
                </HStack>
              </Card.Body>
            </Card.Root>
          </Grid>
        )}

        {/* Main Content */}
        <Grid templateColumns="1fr 400px" gap={6} h="100%" overflow="hidden">
          {/* Map Section */}
          <GridItem>
            <Card.Root h="100%">
              <Card.Header>
                <HStack justify="space-between">
                  <Heading size="md">خريطة مواقع الصيانة</Heading>
                  <HStack gap={2}>
                    <IconButton size="sm" variant="ghost">
                      <Settings size={16} />
                    </IconButton>
                  </HStack>
                </HStack>
              </Card.Header>
              <Card.Body p={0}>
                <Box h="100%" borderRadius="md" overflow="hidden">
                  <MapContainer
                    center={mapCenter}
                    zoom={12}
                    style={{ height: "100%", width: "100%" }}
                  >
                    <TileLayer
                      url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                      attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                    />

                    <MapClickHandler onMapClick={handleMapClick} />

                    {/* Existing maintenance markers */}
                    {filteredMaintenance.map((maintenance) => {
                      const coords = maintenance.location_coordinates as {
                        latitude: number
                        longitude: number
                      }
                      if (!coords?.latitude || !coords?.longitude) return null

                      return (
                        <Marker
                          key={maintenance.id}
                          position={[coords.latitude, coords.longitude]}
                          icon={getMaintenanceIcon(
                            maintenance.status,
                            maintenance.priority || 'low',
                          )}
                        >
                          <Popup>
                            <VStack align="start" gap={2} minW="250px">
                              <Heading size="sm">{maintenance.title}</Heading>
                              <Text fontSize="sm">
                                {maintenance.description}
                              </Text>
                              <HStack gap={2}>
                                <Badge
                                  colorScheme={getStatusColor(
                                    maintenance.status,
                                  )}
                                >
                                  {
                                    statusOptions.find(
                                      (opt) => opt.value === maintenance.status,
                                    )?.label
                                  }
                                </Badge>
                                <Badge
                                  colorScheme={getPriorityColor(
                                    maintenance.priority || 'low',
                                  )}
                                >
                                  {
                                    priorityOptions.find(
                                      (opt) =>
                                        opt.value === maintenance.priority,
                                    )?.label
                                  }
                                </Badge>
                              </HStack>
                              <HStack gap={2}>
                                <Button
                                  size="xs"
                                  colorScheme="blue"
                                  onClick={() =>
                                    handleStatusUpdate(
                                      maintenance.id,
                                      "in_progress",
                                    )
                                  }
                                  disabled={maintenance.status === "completed"}
                                >
                                  بدء العمل
                                </Button>
                                <Button
                                  size="xs"
                                  colorScheme="green"
                                  onClick={() =>
                                    handleStatusUpdate(
                                      maintenance.id,
                                      "completed",
                                    )
                                  }
                                  disabled={maintenance.status === "completed"}
                                >
                                  إكمال
                                </Button>
                              </HStack>
                            </VStack>
                          </Popup>
                        </Marker>
                      )
                    })}

                    {/* Selected position marker */}
                    {selectedPosition && (
                      <Marker
                        position={selectedPosition}
                        icon={maintenanceIcon}
                      >
                        <Popup>
                          <VStack align="start" gap={2}>
                            <Text fontWeight="bold">موقع جديد للصيانة</Text>
                            <Text fontSize="sm">
                              خط العرض: {selectedPosition[0].toFixed(6)}
                            </Text>
                            <Text fontSize="sm">
                              خط الطول: {selectedPosition[1].toFixed(6)}
                            </Text>
                            <Button
                              size="xs"
                              colorScheme="blue"
                              onClick={() => setIsFormOpen(true)}
                            >
                              إنشاء طلب صيانة
                            </Button>
                          </VStack>
                        </Popup>
                      </Marker>
                    )}
                  </MapContainer>
                </Box>
              </Card.Body>
            </Card.Root>
          </GridItem>

          {/* Sidebar */}
          <GridItem>
            <VStack gap={4} h="100%" overflow="hidden">
              {/* Filters */}
              <Card.Root w="100%">
                <Card.Header>
                  <Heading size="sm">البحث والتصفية</Heading>
                </Card.Header>
                <Card.Body>
                  <VStack gap={3} align="stretch">
                    <Box>
                      <Input
                        placeholder="البحث في طلبات الصيانة..."
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                      />
                    </Box>

                    <HStack gap={2}>
                      <NativeSelect.Root size="sm">
                        <NativeSelect.Field
                          value={filterStatus}
                          onChange={(e) =>
                            setFilterStatus(e.target.value as MaintenanceStatus)
                          }
                        >
                          <option value="">جميع الحالات</option>
                          {statusOptions.map((option) => (
                            <option key={option.value} value={option.value}>
                              {option.label}
                            </option>
                          ))}
                        </NativeSelect.Field>
                        <NativeSelect.Indicator />
                      </NativeSelect.Root>

                      <NativeSelect.Root size="sm">
                        <NativeSelect.Field
                          value={filterPriority}
                          onChange={(e) =>
                            setFilterPriority(
                              e.target.value as MaintenancePriority,
                            )
                          }
                        >
                          <option value="">جميع الأولويات</option>
                          {priorityOptions.map((option) => (
                            <option key={option.value} value={option.value}>
                              {option.label}
                            </option>
                          ))}
                        </NativeSelect.Field>
                        <NativeSelect.Indicator />
                      </NativeSelect.Root>
                    </HStack>
                  </VStack>
                </Card.Body>
              </Card.Root>

              {/* Maintenance List */}
              <Card.Root w="100%" flex="1" overflow="hidden">
                <Card.Header>
                  <Heading size="sm">
                    طلبات الصيانة ({filteredMaintenance.length})
                  </Heading>
                </Card.Header>
                <Card.Body p={0} overflow="auto">
                  <VStack gap={2} p={4}>
                    {maintenanceLoading ? (
                      <Text>جاري التحميل...</Text>
                    ) : filteredMaintenance.length === 0 ? (
                      <Text color="fg.muted">لا توجد طلبات صيانة</Text>
                    ) : (
                      filteredMaintenance.map((maintenance) => (
                        <Card.Root key={maintenance.id} w="100%" size="sm">
                          <Card.Body>
                            <VStack align="start" gap={2}>
                              <HStack justify="space-between" w="100%">
                                <Text fontWeight="bold" fontSize="sm">
                                  {maintenance.title}
                                </Text>
                                <IconButton
                                  size="xs"
                                  variant="ghost"
                                  onClick={() => {
                                    const coords =
                                      maintenance.location_coordinates as {
                                        latitude: number
                                        longitude: number
                                      }
                                    if (coords?.latitude && coords?.longitude) {
                                      setMapCenter([
                                        coords.latitude,
                                        coords.longitude,
                                      ])
                                    }
                                  }}
                                >
                                  <MapPin size={12} />
                                </IconButton>
                              </HStack>

                              <Text fontSize="xs" color="fg.muted">
                                {maintenance.description}
                              </Text>

                              <HStack gap={1} flexWrap="wrap">
                                <Badge
                                  size="xs"
                                  colorScheme={getStatusColor(
                                    maintenance.status,
                                  )}
                                >
                                  {
                                    statusOptions.find(
                                      (opt) => opt.value === maintenance.status,
                                    )?.label
                                  }
                                </Badge>
                                <Badge
                                  size="xs"
                                  colorScheme={getPriorityColor(
                                    maintenance.priority || 'low',
                                  )}
                                >
                                  {
                                    priorityOptions.find(
                                      (opt) =>
                                        opt.value === maintenance.priority,
                                    )?.label
                                  }
                                </Badge>
                              </HStack>

                              <Text fontSize="xs" color="fg.muted">
                                {new Date(
                                  maintenance.planned_start_date,
                                ).toLocaleDateString("ar-SA")}
                              </Text>
                            </VStack>
                          </Card.Body>
                        </Card.Root>
                      ))
                    )}
                  </VStack>
                </Card.Body>
              </Card.Root>
            </VStack>
          </GridItem>
        </Grid>

        {/* Add Maintenance Form Modal */}
        {isFormOpen && (
          <Box
            position="fixed"
            top={0}
            left={0}
            right={0}
            bottom={0}
            bg="blackAlpha.600"
            zIndex={1000}
            display="flex"
            alignItems="center"
            justifyContent="center"
            p={4}
          >
            <Card.Root maxW="600px" w="100%" maxH="90vh" overflow="auto">
              <Card.Header>
                <HStack justify="space-between">
                  <Heading size="md">إضافة طلب صيانة جديد</Heading>
                  <IconButton
                    size="sm"
                    variant="ghost"
                    onClick={() => setIsFormOpen(false)}
                  >
                    ×
                  </IconButton>
                </HStack>
              </Card.Header>
              <Card.Body>
                <form onSubmit={handleSubmit(onSubmit)}>
                  <VStack gap={4} align="stretch">
                    <Box>
                      <Text fontSize="sm" mb={1}>
                        العنوان *
                      </Text>
                      <Input
                        {...register("title", { required: "العنوان مطلوب" })}
                        placeholder="عنوان طلب الصيانة"
                      />
                      {errors.title && (
                        <Text color="red.500" fontSize="xs">
                          {errors.title.message}
                        </Text>
                      )}
                    </Box>

                    <Box>
                      <Text fontSize="sm" mb={1}>
                        الوصف
                      </Text>
                      <Textarea
                        {...register("description")}
                        placeholder="وصف تفصيلي لأعمال الصيانة المطلوبة"
                        rows={3}
                      />
                    </Box>

                    <HStack gap={2}>
                      <Box flex={1}>
                        <Text fontSize="sm" mb={1}>
                          نوع الصيانة *
                        </Text>
                        <NativeSelect.Root>
                          <NativeSelect.Field
                            {...register("maintenance_type", {
                              required: true,
                            })}
                          >
                            <option value="">اختر النوع</option>
                            {typeOptions.map((option) => (
                              <option key={option.value} value={option.value}>
                                {option.label}
                              </option>
                            ))}
                          </NativeSelect.Field>
                          <NativeSelect.Indicator />
                        </NativeSelect.Root>
                      </Box>

                      <Box flex={1}>
                        <Text fontSize="sm" mb={1}>
                          الأولوية *
                        </Text>
                        <NativeSelect.Root>
                          <NativeSelect.Field
                            {...register("priority", { required: true })}
                          >
                            <option value="">اختر الأولوية</option>
                            {priorityOptions.map((option) => (
                              <option key={option.value} value={option.value}>
                                {option.label}
                              </option>
                            ))}
                          </NativeSelect.Field>
                          <NativeSelect.Indicator />
                        </NativeSelect.Root>
                      </Box>
                    </HStack>

                    <HStack gap={2}>
                      <Box flex={1}>
                        <Text fontSize="sm" mb={1}>
                          تاريخ البدء المخطط *
                        </Text>
                        <Input
                          type="datetime-local"
                          {...register("planned_start_date", {
                            required: true,
                          })}
                        />
                      </Box>

                      <Box flex={1}>
                        <Text fontSize="sm" mb={1}>
                          التكلفة المقدرة
                        </Text>
                        <Input
                          type="number"
                          step="0.01"
                          {...register("estimated_cost", {
                            valueAsNumber: true,
                          })}
                          placeholder="التكلفة بالريال"
                        />
                      </Box>
                    </HStack>

                    <Separator />

                    <HStack gap={2}>
                      <Box flex={1}>
                        <Text fontSize="sm" mb={1}>
                          اسم المقاول
                        </Text>
                        <Input
                          {...register("contractor_name")}
                          placeholder="اسم شركة المقاولات"
                        />
                      </Box>

                      <Box flex={1}>
                        <Text fontSize="sm" mb={1}>
                          المسارات المتأثرة
                        </Text>
                        <Input
                          {...register("affected_lanes")}
                          placeholder="مثل: المسار الأيمن"
                        />
                      </Box>
                    </HStack>

                    <Box>
                      <Text fontSize="sm" mb={1}>
                        تأثير على المرور
                      </Text>
                      <Textarea
                        {...register("traffic_impact")}
                        placeholder="وصف تأثير أعمال الصيانة على حركة المرور"
                        rows={2}
                      />
                    </Box>

                    <HStack justify="end" gap={3}>
                      <Button
                        variant="outline"
                        onClick={() => setIsFormOpen(false)}
                      >
                        إلغاء
                      </Button>
                      <Button
                        type="submit"
                        colorScheme="blue"
                        loading={isCreating}
                      >
                        إنشاء طلب الصيانة
                      </Button>
                    </HStack>
                  </VStack>
                </form>
              </Card.Body>
            </Card.Root>
          </Box>
        )}
      </VStack>
    </Box>
  )
}

export default MaintenanceMapDashboard
