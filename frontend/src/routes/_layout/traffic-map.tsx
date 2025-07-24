import CamChartForTime from "@/components/Chatrs/CamChartForTime"
import CustomDrawer from "@/components/Map/CustomDrawer"
import { HeaderMenu } from "@/components/Map/HeaderMenu"
import MapComponent from "@/components/Map/MapComponent"
import TrafficStatusCard from "@/components/Map/TrafficStatusCard"
import CriticalTrafficAlerts from "@/components/RoadStatus/CriticalTrafficAlerts"
import RoadDetailsModal from "@/components/RoadStatus/RoadDetailsModal"
import useCustomToast from "@/hooks/useCustomToast"
import { useHistoryRoads } from "@/hooks/useHistoryRoads"
import {
  Accordion,
  Box,
  Button,
  Card,
  Flex,
  HStack,
  Heading,
  IconButton,
  NativeSelect,
  Progress,
  Stack,
  Text,
  VStack,
  useDisclosure,
} from "@chakra-ui/react"
import { useQueryClient } from "@tanstack/react-query"
import { createFileRoute } from "@tanstack/react-router"
import {
  AlertTriangle,
  BarChart2,
  CheckCircle,
  Clock,
  CloudRain,
  Construction,
  RefreshCw,
  Rotate3DIcon,
} from "lucide-react"
import { useEffect, useRef, useState } from "react"
import { SiOpenstreetmap } from "react-icons/si"

export const Route = createFileRoute("/_layout/traffic-map")({
  component: Maps,
})

const STATE = [
  {
    title: "حالة الطرق",
    state: "roads",
    icon: <SiOpenstreetmap size={16} />,
  },
  {
    title: "حركة المرور",
    state: "cameras",
    icon: <Rotate3DIcon size={16} />,
  },
  {
    title: "الحوادث",
    state: "accidents",
    icon: <AlertTriangle size={16} />,
  },
  {
    title: "أعمال الصيانة",
    state: "maintenance",
    icon: <Construction size={16} />,
  },
  {
    title: "الطقس",
    state: "weather",
    icon: <CloudRain size={16} />,
  },
]

const ARABIC_TIME = {
  last_hour: "آخر ساعة",
  evening: "ساعة الذروة المسائية",
  morning: "ساعة الذروة الصباحية",
}

// Road Status Summary Component for Sidebar
function RoadStatusSummary({
  isLoading,
  hasError,
}: { isLoading: boolean; hasError: boolean }) {
  if (isLoading) {
    return (
      <Card.Root variant="outline" bg="gray.500">
        <Card.Body py={3}>
          <Text fontSize="sm" color="gray.100">
            جارٍ تحميل إحصائيات الطرق...
          </Text>
          <Progress.Root value={75} size="sm" mt={2}>
            <Progress.Track bg="gray.600">
              <Progress.Range bg="blue.400" />
            </Progress.Track>
          </Progress.Root>
        </Card.Body>
      </Card.Root>
    )
  }

  if (hasError) {
    return (
      <Card.Root variant="outline" bg="red.500/10" borderColor="red.500/30">
        <Card.Body py={3}>
          <HStack>
            <AlertTriangle size={16} color="red" />
            <Text fontSize="sm" color="red.300">
              خطأ في تحميل بيانات الطرق
            </Text>
          </HStack>
          <Text fontSize="xs" color="gray.400" mt={1}>
            يتطلب صلاحيات إدارية لعرض حالة الطرق
          </Text>
        </Card.Body>
      </Card.Root>
    )
  }

  const mockSummary = {
    total_roads: 150,
    excellent_roads: 45,
    good_roads: 60,
    moderate_roads: 30,
    poor_roads: 10,
    critical_roads: 5,
    overall_network_health: 75.5,
  }

  const statusCards = [
    {
      title: "ممتازة",
      count: mockSummary.excellent_roads,
      color: "green.500",
      icon: <CheckCircle size={14} />,
    },
    {
      title: "جيدة",
      count: mockSummary.good_roads,
      color: "blue.500",
      icon: <CheckCircle size={14} />,
    },
    {
      title: "متوسطة",
      count: mockSummary.moderate_roads,
      color: "yellow.500",
      icon: <Clock size={14} />,
    },
    {
      title: "ضعيفة",
      count: mockSummary.poor_roads,
      color: "orange.500",
      icon: <AlertTriangle size={14} />,
    },
    {
      title: "حرجة",
      count: mockSummary.critical_roads,
      color: "red.500",
      icon: <AlertTriangle size={14} />,
    },
  ]

  return (
    <Card.Root variant="outline" bg="gray.500">
      <Card.Body py={3}>
        <Accordion.Root defaultValue={["road-status"]} multiple>
          <Accordion.Item value="road-status">
            <Accordion.ItemTrigger>
              <Text fontSize="sm" color="gray.100" fontWeight="medium">
                ملخص حالة الطرق
              </Text>
              <Accordion.ItemIndicator />
            </Accordion.ItemTrigger>
            <Accordion.ItemContent>
              <Accordion.ItemBody>
                <VStack gap={3} mt={3}>
                  {/* Network Health */}
                  <Box w="full">
                    <HStack justify="space-between" mb={2}>
                      <Text fontSize="xs" color="gray.200">
                        صحة الشبكة
                      </Text>
                      <Text fontSize="sm" fontWeight="bold" color="white">
                        {mockSummary.overall_network_health}%
                      </Text>
                    </HStack>
                    <Progress.Root
                      value={mockSummary.overall_network_health}
                      size="sm"
                    >
                      <Progress.Track bg="gray.600">
                        <Progress.Range bg="blue.400" />
                      </Progress.Track>
                    </Progress.Root>
                  </Box>

                  {/* Status Distribution */}
                  <VStack gap={2} w="full">
                    {statusCards.map((status) => (
                      <HStack
                        key={status.title}
                        justify="space-between"
                        w="full"
                      >
                        <HStack>
                          <Box color={status.color}>{status.icon}</Box>
                          <Text fontSize="xs" color="gray.200">
                            {status.title}
                          </Text>
                        </HStack>
                        <Text fontSize="sm" fontWeight="bold" color="white">
                          {status.count}
                        </Text>
                      </HStack>
                    ))}
                  </VStack>

                  {/* Total Roads */}
                  <Box w="full" pt={2} borderTop="1px" borderColor="gray.600">
                    <HStack justify="space-between">
                      <Text fontSize="xs" color="gray.300">
                        إجمالي الطرق
                      </Text>
                      <Text fontSize="lg" fontWeight="bold" color="white">
                        {mockSummary.total_roads}
                      </Text>
                    </HStack>
                  </Box>
                </VStack>
              </Accordion.ItemBody>
            </Accordion.ItemContent>
          </Accordion.Item>
        </Accordion.Root>
      </Card.Body>
    </Card.Root>
  )
}

function Maps() {
  const [position, setPosition] = useState({ lat: 31.9522, lng: 35.9334 })
  const [zoom, setZoom] = useState(13)
  const [showChart, setShowChart] = useState(false)
  const [camNumber, setCamNumber] = useState(1)
  const [timeFilter, setTimeFilter] = useState("last_hour")
  const { open, onOpen, onClose } = useDisclosure()
  const [regionFilter, setRegionFilter] = useState("all")
  const [stateFilter, setStateFilter] = useState(STATE[0].state)
  const chartRef = useRef<HTMLDivElement>(null)

  // Road Details Modal
  const [selectedRoadId, setSelectedRoadId] = useState<string>("")
  const [selectedRoadName, setSelectedRoadName] = useState<string>("")
  const {
    open: roadModalOpen,
    onOpen: onRoadModalOpen,
    onClose: onRoadModalClose,
  } = useDisclosure()

  const { showSuccessToast, showErrorToast } = useCustomToast()
  const queryClient = useQueryClient()

  // Get traffic statistics for the sidebar - only when roads state is active and handle permissions
  const { trafficStatistics, isLoadingHistoryRoads, HistoryRoadsError } =
    useHistoryRoads({
      enabled: stateFilter === "roads",
      refetchInterval: stateFilter === "roads" ? 30000 : undefined,
    })

  // Check if the error is due to permissions
  const hasPermissionError =
    HistoryRoadsError?.message?.includes("Not enough permissions") ||
    HistoryRoadsError?.message?.includes("Not Found")

  useEffect(() => {
    if (showChart && chartRef.current) {
      // Use a more gentle scroll that doesn't block access to the header
      chartRef.current.scrollIntoView({ 
        behavior: "smooth", 
        block: "nearest",
        inline: "nearest" 
      })
    }
  }, [showChart])

  useEffect(() => {
    try {
      switch (regionFilter) {
        case "all":
          setPosition({ lat: 31.9522, lng: 35.9334 })
          setZoom(11)
          break
        case "downtown":
          setPosition({ lat: 31.94937811427487, lng: 35.922417795010396 })
          setZoom(13)
          break
        case "north":
          setPosition({ lat: 32.010805042656145, lng: 35.863014250019305 })
          setZoom(13)
          break
        case "south":
          setPosition({ lat: 31.903641777806573, lng: 35.91036086385732 })
          setZoom(13)
          break
        default:
          setPosition({ lat: 31.9522, lng: 35.9334 })
          setZoom(13)
          break
      }
    } catch (error) {
      console.error("Error updating position based on region filter:", error)
    }
  }, [regionFilter])

  const handleRoadClick = (roadId: string, roadName: string) => {
    setSelectedRoadId(roadId)
    setSelectedRoadName(roadName)
    onRoadModalOpen()
  }

  const handleRefreshRoadData = async () => {
    try {
      await queryClient.invalidateQueries({ queryKey: ["historyRoads"] })
      showSuccessToast("تم تحديث بيانات الطرق بنجاح")
    } catch (error) {
      console.error("Failed to refresh road data:", error)
      showErrorToast("فشل في تحديث بيانات الطرق")
    }
  }

  return (
    <Flex w="100%" direction="column" gap={4}>
      {/* Header with RTL support */}
      <Flex justify="space-between" align="center" wrap="wrap" gap={4}>
        <Heading size="lg" color="gray.100">
          خريطة مرور عمان
        </Heading>
        <Heading size="md" color="gray.300">
          النطاق الزمني: {ARABIC_TIME[timeFilter as keyof typeof ARABIC_TIME]}
        </Heading>
        <HStack wrap="wrap">
          <HeaderMenu setTimeFilter={setTimeFilter} />
          {stateFilter === "roads" && (
            <IconButton
              size="sm"
              variant="solid"
              colorScheme="green"
              onClick={handleRefreshRoadData}
              disabled={!!isLoadingHistoryRoads}
            >
              <RefreshCw size={16} />
            </IconButton>
          )}
          <IconButton
            size="sm"
            variant="solid"
            colorScheme="blue"
            onClick={onOpen}
          >
            <BarChart2 size={16} />
          </IconButton>
        </HStack>
      </Flex>

      {/* Critical Traffic Alerts - Show only when roads state is active and no permission errors */}
      {stateFilter === "roads" && !hasPermissionError && (
        <CriticalTrafficAlerts />
      )}

      <CustomDrawer isOpen={open} onClose={onClose} />

      <Flex gap={4} id="map-container">
        {/* Enhanced Sidebar with better RTL support */}
        <Card.Root
          width="64"
          display={{ base: "none", lg: "block" }}
          bg="gray.800"
          borderColor="gray.400"
        >
          <Card.Body>
            <Stack gap={4}>
              {/* Filter Section */}
              <Box>
                <Text fontWeight="medium" mb={2} color="gray.100">
                  التصفية
                </Text>
                <Stack gap={3}>
                  <NativeSelect.Root
                    size="sm"
                    bg="gray.500"
                    borderColor="gray.400"
                  >
                    <NativeSelect.Field
                      value={regionFilter}
                      onChange={(e: React.ChangeEvent<HTMLSelectElement>) =>
                        setRegionFilter(e.target.value)
                      }
                    >
                      <option value="all">جميع المناطق</option>
                      <option value="downtown">وسط البلد</option>
                      <option value="north">شمال عمان</option>
                      <option value="south">جنوب عمان</option>
                    </NativeSelect.Field>
                    <NativeSelect.Indicator color="teal.400" />
                  </NativeSelect.Root>
                </Stack>
              </Box>

              {/* Layers Section with improved styling */}
              <Box>
                <Text fontWeight="medium" mb={2} color="gray.100">
                  الطبقات
                </Text>
                <VStack gap={2} align="stretch">
                  {STATE.map((item) => (
                    <Button
                      key={item.state}
                      variant={stateFilter === item.state ? "solid" : "ghost"}
                      colorScheme={stateFilter === item.state ? "blue" : "gray"}
                      size="sm"
                      justifyContent="flex-start"
                      onClick={() => setStateFilter(item.state)}
                      _hover={{
                        bg:
                          stateFilter === item.state ? "blue.600" : "gray.600",
                      }}
                    >
                      <HStack>
                        <Box
                          color={
                            stateFilter === item.state ? "white" : "gray.400"
                          }
                        >
                          {item.icon}
                        </Box>
                        <Text
                          color={
                            stateFilter === item.state ? "white" : "gray.400"
                          }
                        >
                          {item.title}
                        </Text>
                      </HStack>
                    </Button>
                  ))}
                </VStack>
              </Box>

              {/* Statistics Section */}
              <Box>
                <Text fontWeight="medium" mb={2} color="gray.100">
                  إحصائيات المرور
                </Text>
                {stateFilter === "roads" ? (
                  <VStack gap={3}>
                    <TrafficStatusCard
                      statistics={trafficStatistics}
                      isLoading={isLoadingHistoryRoads}
                    />
                    <RoadStatusSummary
                      isLoading={isLoadingHistoryRoads}
                      hasError={!!hasPermissionError}
                    />
                  </VStack>
                ) : (
                  <VStack gap={3}>
                    <Card.Root variant="outline" bg="gray.500">
                      <Card.Body py={3}>
                        <Text fontSize="sm" color="gray.100">
                          الحوادث النشطة
                        </Text>
                        <Text fontSize="2xl" fontWeight="bold" color="white">
                          12
                        </Text>
                      </Card.Body>
                    </Card.Root>
                    <Card.Root variant="outline" bg="gray.500">
                      <Card.Body py={3}>
                        <Text fontSize="sm" color="gray.100">
                          متوسط السرعة
                        </Text>
                        <Text fontSize="2xl" fontWeight="bold" color="white">
                          42 كم/س
                        </Text>
                      </Card.Body>
                    </Card.Root>
                  </VStack>
                )}
              </Box>
            </Stack>
          </Card.Body>
        </Card.Root>

        {/* Map Container */}
        <Box flex="1" h="600px" borderRadius="md" overflow="hidden">
          <MapComponent
            stateFilter={stateFilter}
            setShowChart={setShowChart}
            setCamNumber={setCamNumber}
            position={position}
            zoom={zoom}
            onRoadClick={handleRoadClick}
          />
        </Box>
      </Flex>

      {/* Chart Section */}
      {showChart && (
        <Box ref={chartRef}>
          <CamChartForTime
            timeType={timeFilter as "last_hour" | "evening" | "morning"}
            camNumber={camNumber}
          />
        </Box>
      )}

      {/* Road Details Modal */}
      <RoadDetailsModal
        isOpen={roadModalOpen}
        onClose={onRoadModalClose}
        roadId={selectedRoadId}
        roadName={selectedRoadName}
      />
    </Flex>
  )
}
