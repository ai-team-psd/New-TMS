import {
  Box,
  Button,
  Card,
  Container,
  Flex,
  Grid,
  HStack,
  Heading,
  IconButton,
  Text,
  VStack,
  useBreakpointValue,
} from "@chakra-ui/react"
import { useState } from "react"
import { FaFilter, FaMap, FaPlus, FaTimes } from "react-icons/fa"

import type { AccidentPublic } from "../../client"
import { useAccidents } from "../../hooks/useAccidents"
import { useRTL } from "../../hooks/useRTL"
import { useRolePermissions } from "../../hooks/useRolePermissions"
import AccidentMap from "./AccidentMap"
import AccidentRoleBasedNav from "./AccidentRoleBasedNav"
import AccidentStats from "./AccidentStats"
import AccidentsDashboard from "./AccidentsDashboard"
import AccidentsList from "./AccidentsList"
import AddAccident from "./AddAccident"

interface AccidentManagementPageProps {
  initialView?: "list" | "map" | "analytics"
}

const AccidentManagementPage = ({
  initialView = "list",
}: AccidentManagementPageProps) => {
  const permissions = useRolePermissions()
  const { getTextAlign } = useRTL()
  const { accidents, isLoadingAccidents } = useAccidents()
  const [currentView, setCurrentView] = useState<"list" | "map" | "analytics">(
    initialView,
  )
  const [selectedPosition, setSelectedPosition] = useState<{
    lat: number
    lng: number
  }>({
    lat: 31.9522,
    lng: 35.9334,
  })
  const [isAddMode, setIsAddMode] = useState(false)
  const [showAddDialog, setShowAddDialog] = useState(false)
  const [showQuickStats, setShowQuickStats] = useState(true)
  const [selectedAccident, setSelectedAccident] =
    useState<AccidentPublic | null>(null)

  // Quick stats calculations
  const totalAccidents = accidents?.count || 0
  const pendingAccidents =
    accidents?.data?.filter((acc) => acc.status === "pending").length || 0
  const resolvedAccidents =
    accidents?.data?.filter((acc) => acc.status === "resolved").length || 0
  const totalInjuries =
    accidents?.data?.reduce((sum, acc) => sum + (acc.number_injury || 0), 0) ||
    0
  const totalDeaths =
    accidents?.data?.reduce((sum, acc) => sum + (acc.number_death || 0), 0) || 0

  // Responsive layout
  const showSidebar = useBreakpointValue({ base: false, lg: true })
  const gridTemplate = showSidebar ? "300px 1fr" : "1fr"

  if (!permissions.canViewAccidents) {
    return (
      <Container maxW="full" py={8}>
        <Box textAlign="center" py={12}>
          <Box fontSize="4xl" mb={4}>
            🚫
          </Box>
          <Box fontSize="xl" fontWeight="bold" mb={2}>
            غير مخول للوصول
          </Box>
          <Box color="gray.500">
            ليس لديك صلاحية الوصول إلى إدارة الحوادث المرورية
          </Box>
        </Box>
      </Container>
    )
  }

  const renderMainContent = () => {
    switch (currentView) {
      case "map":
        return (
          <Box>
            {/* Map Header with Add Button */}
            <Flex
              justify="space-between"
              align="center"
              mb={4}
              direction={{ base: "column", md: "row" }}
              gap={4}
            >
              <Heading size="md" textAlign={getTextAlign()}>
                خريطة الحوادث المرورية
              </Heading>

              {permissions.canCreateAccidents && (
                <HStack gap={2}>
                  {!isAddMode ? (
                    <Button
                      colorScheme="green"
                      onClick={() => setIsAddMode(true)}
                    >
                      <FaPlus style={{ marginLeft: "8px" }} />
                      إضافة حادث جديد
                    </Button>
                  ) : (
                    <Button
                      colorScheme="red"
                      variant="outline"
                      onClick={() => {
                        setIsAddMode(false)
                        setShowAddDialog(false)
                      }}
                    >
                      <FaTimes style={{ marginLeft: "8px" }} />
                      إلغاء الإضافة
                    </Button>
                  )}
                  <Button
                    variant="ghost"
                    onClick={() => window.location.reload()}
                  >
                    <FaFilter style={{ marginLeft: "8px" }} />
                    تحديث
                  </Button>
                </HStack>
              )}
            </Flex>

            {isAddMode && (
              <Card.Root
                mb={4}
                borderColor="green.500"
                bg="green.50"
                _dark={{ bg: "green.900" }}
              >
                <Card.Body>
                  <Flex align="center" gap={3}>
                    <Box color="green.500">
                      <FaPlus />
                    </Box>
                    <Box>
                      <Heading
                        size="sm"
                        color="green.700"
                        _dark={{ color: "green.300" }}
                      >
                        وضع إضافة الحوادث مفعل
                      </Heading>
                      <Box
                        fontSize="sm"
                        color="green.600"
                        _dark={{ color: "green.400" }}
                      >
                        انقر على أي نقطة في الخريطة لإضافة حادث جديد في ذلك
                        الموقع
                      </Box>
                    </Box>
                  </Flex>
                </Card.Body>
              </Card.Root>
            )}

            <AccidentMap
              accidents={accidents}
              selectedPosition={selectedPosition}
              setSelectedPosition={setSelectedPosition}
              isAddMode={isAddMode}
              selectedAccidentId={selectedAccident?.id}
              onMapClick={(position: { lat: number; lng: number }) => {
                if (isAddMode) {
                  setSelectedPosition(position)
                  setShowAddDialog(true)
                }
              }}
              onAccidentSelect={(accident) => {
                setSelectedPosition({
                  lat: accident.latitude,
                  lng: accident.longitude,
                })
                setSelectedAccident(accident)
              }}
              onClearSelection={() => setSelectedAccident(null)}
            />

            {/* Add Accident Dialog */}
            {showAddDialog && (
              <AddAccident
                selectedPosition={selectedPosition}
                isOpen={showAddDialog}
                onClose={() => {
                  setShowAddDialog(false)
                  setIsAddMode(false)
                }}
              />
            )}
          </Box>
        )
      case "analytics":
        return (
          <Box>
            {/* Analytics Header with Actions */}
            <Flex
              justify="space-between"
              align="center"
              mb={4}
              direction={{ base: "column", md: "row" }}
              gap={4}
            >
              <Heading size="md" textAlign={getTextAlign()}>
                إحصائيات وتحليلات الحوادث
              </Heading>

              {permissions.canCreateAccidents && (
                <HStack gap={2}>
                  <Button
                    colorScheme="blue"
                    variant="outline"
                    onClick={() => setCurrentView("map")}
                  >
                    عرض على الخريطة
                  </Button>
                  <Button
                    variant="ghost"
                    onClick={() => window.location.reload()}
                  >
                    <FaFilter style={{ marginLeft: "8px" }} />
                    تحديث البيانات
                  </Button>
                </HStack>
              )}
            </Flex>

            <AccidentStats accidents={accidents} />
          </Box>
        )
      default:
        return (
          <Box>
            {/* List Header with Actions */}
            <Flex
              justify="space-between"
              align="center"
              mb={4}
              direction={{ base: "column", md: "row" }}
              gap={4}
            >
              <Heading size="md" textAlign={getTextAlign()}>
                قائمة الحوادث المرورية
              </Heading>

              {permissions.canCreateAccidents && (
                <HStack gap={2}>
                  <Button
                    variant="ghost"
                    onClick={() => window.location.reload()}
                  >
                    <FaFilter style={{ marginLeft: "8px" }} />
                    تحديث البيانات
                  </Button>
                </HStack>
              )}
            </Flex>

            <AccidentsList
              accidents={accidents}
              onAccidentSelect={(accident) => {
                // Handle accident selection - could open details modal or navigate
                setSelectedPosition({
                  lat: accident.latitude,
                  lng: accident.longitude,
                })
                setCurrentView("map")
              }}
              isLoading={isLoadingAccidents}
            />
          </Box>
        )
    }
  }

  // Mobile view - use the dashboard component
  if (!showSidebar) {
    return (
      <Box minH="100vh" bg="gray.800">
        {/* Mobile Quick Stats */}
        {showQuickStats && (
          <Card.Root m={4} bg="gray.700" borderColor="gray.600">
            <Card.Body>
              <Flex justify="space-between" align="center" mb={3}>
                <Text
                  fontSize="md"
                  fontWeight="bold"
                  textAlign={getTextAlign()}
                >
                  إحصائيات سريعة
                </Text>
                <IconButton
                  variant="ghost"
                  size="sm"
                  onClick={() => setShowQuickStats(false)}
                >
                  <FaTimes />
                </IconButton>
              </Flex>

              <Grid templateColumns="repeat(2, 1fr)" gap={2}>
                <Box
                  textAlign="center"
                  p={2}
                  bg="blue.50"
                  _dark={{ bg: "blue.900" }}
                  borderRadius="md"
                >
                  <Text
                    fontSize="lg"
                    fontWeight="bold"
                    color="blue.600"
                    _dark={{ color: "blue.300" }}
                  >
                    {totalAccidents}
                  </Text>
                  <Text fontSize="xs" color="blue.500">
                    المجموع
                  </Text>
                </Box>
                <Box
                  textAlign="center"
                  p={2}
                  bg="orange.50"
                  _dark={{ bg: "orange.900" }}
                  borderRadius="md"
                >
                  <Text
                    fontSize="lg"
                    fontWeight="bold"
                    color="orange.600"
                    _dark={{ color: "orange.300" }}
                  >
                    {pendingAccidents}
                  </Text>
                  <Text fontSize="xs" color="orange.500">
                    قيد المعالجة
                  </Text>
                </Box>
              </Grid>
            </Card.Body>
          </Card.Root>
        )}

        <AccidentsDashboard initialView={currentView} />
      </Box>
    )
  }

  // Desktop view with sidebar
  return (
    <Box minH="100vh" bg="gray.800">
      <Container maxW="full" py={4}>
        {/* Quick Stats Header */}
        {showQuickStats && (
          <Card.Root mb={4} bg="gray.700" borderColor="gray.600">
            <Card.Body>
              <Flex justify="space-between" align="center" mb={4}>
                <Heading size="md" textAlign={getTextAlign()}>
                  لوحة إدارة الحوادث المرورية
                </Heading>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setShowQuickStats(false)}
                >
                  <FaTimes />
                </Button>
              </Flex>

              <Grid
                templateColumns={{ base: "1fr", md: "repeat(5, 1fr)" }}
                gap={4}
              >
                <Box
                  textAlign="center"
                  p={3}
                  bg="blue.50"
                  _dark={{ bg: "blue.900" }}
                  borderRadius="md"
                >
                  <Text
                    fontSize="2xl"
                    fontWeight="bold"
                    color="blue.600"
                    _dark={{ color: "blue.300" }}
                  >
                    {totalAccidents}
                  </Text>
                  <Text fontSize="sm" color="blue.500">
                    إجمالي الحوادث
                  </Text>
                </Box>

                <Box
                  textAlign="center"
                  p={3}
                  bg="orange.50"
                  _dark={{ bg: "orange.900" }}
                  borderRadius="md"
                >
                  <Text
                    fontSize="2xl"
                    fontWeight="bold"
                    color="orange.600"
                    _dark={{ color: "orange.300" }}
                  >
                    {pendingAccidents}
                  </Text>
                  <Text fontSize="sm" color="orange.500">
                    قيد المعالجة
                  </Text>
                </Box>

                <Box
                  textAlign="center"
                  p={3}
                  bg="green.50"
                  _dark={{ bg: "green.900" }}
                  borderRadius="md"
                >
                  <Text
                    fontSize="2xl"
                    fontWeight="bold"
                    color="green.600"
                    _dark={{ color: "green.300" }}
                  >
                    {resolvedAccidents}
                  </Text>
                  <Text fontSize="sm" color="green.500">
                    تم الحل
                  </Text>
                </Box>

                <Box
                  textAlign="center"
                  p={3}
                  bg="yellow.50"
                  _dark={{ bg: "yellow.900" }}
                  borderRadius="md"
                >
                  <Text
                    fontSize="2xl"
                    fontWeight="bold"
                    color="yellow.600"
                    _dark={{ color: "yellow.300" }}
                  >
                    {totalInjuries}
                  </Text>
                  <Text fontSize="sm" color="yellow.500">
                    إجمالي الإصابات
                  </Text>
                </Box>

                <Box
                  textAlign="center"
                  p={3}
                  bg="red.50"
                  _dark={{ bg: "red.900" }}
                  borderRadius="md"
                >
                  <Text
                    fontSize="2xl"
                    fontWeight="bold"
                    color="red.600"
                    _dark={{ color: "red.300" }}
                  >
                    {totalDeaths}
                  </Text>
                  <Text fontSize="sm" color="red.500">
                    إجمالي الوفيات
                  </Text>
                </Box>
              </Grid>
            </Card.Body>
          </Card.Root>
        )}

        <Grid templateColumns={gridTemplate} gap={6} minH="calc(100vh - 200px)">
          {/* Sidebar Navigation */}
          <Box>
            <Card.Root bg="gray.700" borderColor="gray.600" mb={4}>
              <Card.Body p={0}>
                <AccidentRoleBasedNav
                  currentView={currentView}
                  onViewChange={setCurrentView}
                />
              </Card.Body>
            </Card.Root>

            {/* Quick Actions Panel */}
            {permissions.canCreateAccidents && (
              <Card.Root bg="gray.700" borderColor="gray.600">
                <Card.Body>
                  <Heading size="sm" mb={4} textAlign={getTextAlign()}>
                    إجراءات سريعة
                  </Heading>
                  <VStack gap={3} align="stretch">
                    <Button
                      variant="outline"
                      onClick={() => {
                        setCurrentView("map")
                        setIsAddMode(true)
                      }}
                      width="full"
                    >
                      <FaMap style={{ marginLeft: "8px" }} />
                      إضافة عبر الخريطة
                    </Button>
                  </VStack>
                </Card.Body>
              </Card.Root>
            )}
          </Box>

          {/* Main Content Area */}
          <Box>
            <Card.Root bg="gray.700" borderColor="gray.600" minH="600px">
              <Card.Body>{renderMainContent()}</Card.Body>
            </Card.Root>
          </Box>
        </Grid>
      </Container>
    </Box>
  )
}

export default AccidentManagementPage
