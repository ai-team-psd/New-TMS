import CamChartForTime from "@/components/Chatrs/CamChartForTime"
import CustomDrawer from "@/components/Map/CustomDrawer"
import { HeaderMenu } from "@/components/Map/HeaderMenu"
import MapComponent from "@/components/Map/MapComponent"
import TrafficStatusCard from "@/components/Map/TrafficStatusCard"
import { useHistoryRoads } from "@/hooks/useHistoryRoads"
import {
  Box,
  Button,
  Card,
  Flex,
  HStack,
  Heading,
  IconButton,
  NativeSelect,
  Stack,
  Text,
  useDisclosure,
} from "@chakra-ui/react"
import { createFileRoute } from "@tanstack/react-router"
import {
  AlertTriangle,
  BarChart2,
  CloudRain,
  Construction,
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

  // Get traffic statistics for the sidebar
  const { trafficStatistics, isLoadingHistoryRoads } = useHistoryRoads({
    enabled: stateFilter === "roads",
    refetchInterval: stateFilter === "roads" ? 30000 : undefined,
  })

  useEffect(() => {
    if (showChart && chartRef.current) {
      chartRef.current.scrollIntoView({ behavior: "smooth" })
    }
  }, [camNumber, showChart])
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
      console.log(error)
    }
  }, [regionFilter])
  return (
    <Flex w="100%" flexDirection="column" gap={4}>
      <Flex justify="space-between">
        <Heading size="lg">خريطة مرور عمان</Heading>
        <Heading size="md">
          النطاق الزمني: {ARABIC_TIME[timeFilter as keyof typeof ARABIC_TIME]}
        </Heading>
        <HStack wrap="wrap">
          <HeaderMenu setTimeFilter={setTimeFilter} />
          <IconButton size="sm" colorScheme="blue" onClick={onOpen}>
            <BarChart2 size={16} />
          </IconButton>
        </HStack>
      </Flex>
      <CustomDrawer isOpen={open} onClose={onClose} />
      <Flex gap={4} id="map-container">
        <Card.Root
          w="64"
          display={{ base: "none", lg: "block" }}
          bg="gray.800"
          borderColor="gray.400"
        >
          <Card.Body>
            <Stack gap={4}>
              <Box>
                <Text fontWeight="medium" mb={2}>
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

              <Box>
                <Text fontWeight="medium" mb={2}>
                  الطبقات
                </Text>
                <Stack gap={2}>
                  {STATE.map((item) => (
                    <Button
                      _hover={{ background: "gray.600" }}
                      size="sm"
                      justifyContent="flex-start"
                      variant="ghost"
                      key={item.state}
                      onClick={() => setStateFilter(item.state)}
                    >
                      <HStack>
                        {item.icon}
                        <Text
                          color={
                            stateFilter === item.state
                              ? "brand.400"
                              : "gray.400"
                          }
                        >
                          {item.title}
                        </Text>
                      </HStack>
                    </Button>
                  ))}
                </Stack>
              </Box>
              <Box>
                <Text fontWeight="medium" mb={2}>
                  إحصائيات المرور
                </Text>
                {stateFilter === "roads" ? (
                  <TrafficStatusCard
                    statistics={trafficStatistics}
                    isLoading={isLoadingHistoryRoads}
                  />
                ) : (
                  <Stack gap={3}>
                    <Card.Root variant="outline" bg="gray.500">
                      <Card.Body py={3}>
                        <Text fontSize="sm" colorPalette="gray.100">
                          الحوادث النشطة
                        </Text>
                        <Text fontSize="2xl" fontWeight="bold">
                          12
                        </Text>
                      </Card.Body>
                    </Card.Root>
                    <Card.Root variant="outline" bg="gray.500">
                      <Card.Body py={3}>
                        <Text fontSize="sm" colorPalette="gray.100">
                          متوسط السرعة
                        </Text>
                        <Text fontSize="2xl" fontWeight="bold">
                          42 كم/س
                        </Text>
                      </Card.Body>
                    </Card.Root>
                  </Stack>
                )}
              </Box>
            </Stack>
          </Card.Body>
        </Card.Root>
        <Flex h="600px" w="80%">
          <MapComponent
            stateFilter={stateFilter}
            setShowChart={setShowChart}
            setCamNumber={setCamNumber}
            position={position}
            zoom={zoom}
          />
        </Flex>
      </Flex>
      {showChart && (
        // needs to add Ref
        <Box>
          <CamChartForTime
            timeType={timeFilter as "last_hour" | "evening" | "morning"}
            camNumber={camNumber}
          />
        </Box>
      )}
    </Flex>
  )
}
