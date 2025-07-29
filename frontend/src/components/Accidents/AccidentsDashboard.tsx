import {
  Box,
  Button,
  Card,
  Container,
  Flex,
  Grid,
  HStack,
  Heading,
  Icon,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useMemo, useState } from "react"
import {
  FaCheckCircle,
  FaClock,
  FaExclamationTriangle,
  FaMapMarkerAlt,
} from "react-icons/fa"
import { IoStatsChart } from "react-icons/io5"
import { MdLocationOn, MdRefresh } from "react-icons/md"

import type { AccidentPublic } from "../../client"
import { useAccidents } from "../../hooks/useAccidents"
import { useRTL } from "../../hooks/useRTL"
import { useRolePermissions } from "../../hooks/useRolePermissions"

import AccidentDetails from "./AccidentDetails"
import AccidentMap from "./AccidentMap"
import AccidentStats from "./AccidentStats"
import AccidentsList from "./AccidentsList"
import AddAccident from "./AddAccident"

interface AccidentsDashboardProps {
  initialView?: "list" | "map" | "analytics"
}

const AccidentsDashboard = ({
  initialView = "list",
}: AccidentsDashboardProps) => {
  const { getTextAlign } = useRTL()
  const { accidents, isLoadingAccidents, refetch } = useAccidents()
  const permissions = useRolePermissions()

  const [currentView, setCurrentView] = useState<"list" | "map" | "analytics">(
    initialView,
  )
  const [selectedAccident, setSelectedAccident] =
    useState<AccidentPublic | null>(null)
  const [selectedPosition, setSelectedPosition] = useState<{
    lat: number
    lng: number
  }>({
    lat: 31.9522,
    lng: 35.9334,
  })

  // Calculate statistics
  const stats = useMemo(() => {
    if (!accidents?.data) {
      return {
        total: 0,
        pending: 0,
        resolved: 0,
        critical: 0,
      }
    }

    const total = accidents.data.length
    const pending = accidents.data.filter(
      (acc) => acc.status === "pending",
    ).length
    const resolved = accidents.data.filter(
      (acc) => acc.status === "resolved",
    ).length
    const critical = accidents.data.filter(
      (acc) =>
        (acc.number_death && acc.number_death > 0) ||
        (acc.number_injury && acc.number_injury > 2),
    ).length

    return { total, pending, resolved, critical }
  }, [accidents])

  if (!permissions.canViewAccidents) {
    return (
      <Container maxW="full" py={8}>
        <Card.Root>
          <Card.Body textAlign="center" py={12}>
            <Icon fontSize="4xl" color="red.500" mb={4}>
              <FaExclamationTriangle />
            </Icon>
            <Heading size="lg" mb={2} color="red.500">
              غير مخول للوصول
            </Heading>
            <Text color="gray.500">
              ليس لديك صلاحية الوصول إلى إدارة الحوادث
            </Text>
          </Card.Body>
        </Card.Root>
      </Container>
    )
  }

  const renderContent = () => {
    switch (currentView) {
      case "map":
        return (
          <AccidentMap
            accidents={accidents}
            selectedPosition={selectedPosition}
            setSelectedPosition={setSelectedPosition}
            selectedAccidentId={selectedAccident?.id}
            onAccidentSelect={setSelectedAccident}
            onClearSelection={() => setSelectedAccident(null)}
          />
        )
      case "analytics":
        return <AccidentStats accidents={accidents} />
      default:
        return (
          <AccidentsList
            accidents={accidents}
            onAccidentSelect={setSelectedAccident}
            isLoading={isLoadingAccidents}
          />
        )
    }
  }

  return (
    <Container maxW="full" py={4}>
      {/* Header */}
      <Flex
        justify="space-between"
        align="center"
        mb={6}
        direction={{ base: "column", md: "row" }}
        gap={4}
      >
        <VStack align="stretch" gap={2}>
          <Heading size="xl" textAlign={getTextAlign()}>
            لوحة تحكم الحوادث المرورية
          </Heading>
          <Text color="gray.500" textAlign={getTextAlign()}>
            إدارة وتتبع الحوادث المرورية في النظام
          </Text>
        </VStack>

        <HStack gap={2}>
          <Button
            onClick={() => refetch()}
            variant="outline"
            size="sm"
            disabled={isLoadingAccidents}
          >
            <MdRefresh />
            تحديث
          </Button>

          {permissions.canCreateAccidents && (
            <AddAccident selectedPosition={selectedPosition} />
          )}
        </HStack>
      </Flex>

      {/* Statistics Cards */}
      <Grid
        templateColumns="repeat(auto-fit, minmax(200px, 1fr))"
        gap={4}
        mb={6}
      >
        <Card.Root>
          <Card.Body>
            <HStack>
              <Icon fontSize="2xl" color="blue.500">
                <FaMapMarkerAlt />
              </Icon>
              <Box>
                <Text fontSize="sm" color="gray.500">
                  إجمالي الحوادث
                </Text>
                <Text fontSize="2xl" fontWeight="bold">
                  {stats.total}
                </Text>
              </Box>
            </HStack>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body>
            <HStack>
              <Icon fontSize="2xl" color="orange.500">
                <FaClock />
              </Icon>
              <Box>
                <Text fontSize="sm" color="gray.500">
                  قيد المعالجة
                </Text>
                <Text fontSize="2xl" fontWeight="bold" color="orange.500">
                  {stats.pending}
                </Text>
              </Box>
            </HStack>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body>
            <HStack>
              <Icon fontSize="2xl" color="green.500">
                <FaCheckCircle />
              </Icon>
              <Box>
                <Text fontSize="sm" color="gray.500">
                  تم الحل
                </Text>
                <Text fontSize="2xl" fontWeight="bold" color="green.500">
                  {stats.resolved}
                </Text>
              </Box>
            </HStack>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body>
            <HStack>
              <Icon fontSize="2xl" color="red.500">
                <FaExclamationTriangle />
              </Icon>
              <Box>
                <Text fontSize="sm" color="gray.500">
                  حوادث حرجة
                </Text>
                <Text fontSize="2xl" fontWeight="bold" color="red.500">
                  {stats.critical}
                </Text>
              </Box>
            </HStack>
          </Card.Body>
        </Card.Root>
      </Grid>

      {/* View Toggle */}
      <Card.Root mb={6}>
        <Card.Body>
          <HStack gap={2}>
            <Button
              variant={currentView === "list" ? "solid" : "outline"}
              onClick={() => setCurrentView("list")}
              size="sm"
            >
              قائمة الحوادث
            </Button>
            <Button
              variant={currentView === "map" ? "solid" : "outline"}
              onClick={() => setCurrentView("map")}
              size="sm"
            >
              <MdLocationOn />
              خريطة الحوادث
            </Button>
            <Button
              variant={currentView === "analytics" ? "solid" : "outline"}
              onClick={() => setCurrentView("analytics")}
              size="sm"
            >
              <IoStatsChart />
              التحليلات
            </Button>
          </HStack>
        </Card.Body>
      </Card.Root>

      {/* Main Content */}
      <Grid
        templateColumns={{
          base: "1fr",
          lg: selectedAccident ? "1fr 400px" : "1fr",
        }}
        gap={6}
      >
        <Box>{renderContent()}</Box>

        {/* Accident Details Sidebar */}
        {selectedAccident && (
          <Box>
            <AccidentDetails
              accident={selectedAccident}
              onClose={() => setSelectedAccident(null)}
              onDelete={() => {
                setSelectedAccident(null)
                refetch()
              }}
            />
          </Box>
        )}
      </Grid>
    </Container>
  )
}

export default AccidentsDashboard
