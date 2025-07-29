import {
  Badge,
  Box,
  Card,
  Grid,
  HStack,
  Heading,
  Icon,
  Progress,
  Stat,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useMemo } from "react"
import {
  FaCar,
  FaCheckCircle,
  FaClock,
  FaExclamationTriangle,
  FaMapMarkerAlt,
  FaSkull,
  FaUserMd,
} from "react-icons/fa"
import { IoTrendingUp } from "react-icons/io5"

import type { AccidentsPublic } from "../../client"
import { useRTL } from "../../hooks/useRTL"

interface AccidentStatsProps {
  accidents?: AccidentsPublic
}

const AccidentStats = ({ accidents }: AccidentStatsProps) => {
  const { getTextAlign } = useRTL()

  const stats = useMemo(() => {
    if (!accidents?.data) {
      return {
        total: 0,
        pending: 0,
        resolved: 0,
        inProgress: 0,
        critical: 0,
        totalVehicles: 0,
        totalInjuries: 0,
        totalDeaths: 0,
        avgResponseTime: 0,
        topCities: [],
        statusDistribution: { pending: 0, resolved: 0, inProgress: 0 },
      }
    }

    const data = accidents.data
    const total = data.length
    const pending = data.filter((acc) => acc.status === "pending").length
    const resolved = data.filter((acc) => acc.status === "resolved").length
    const inProgress = data.filter((acc) => acc.status === "in_progress").length

    // Critical accidents (with deaths or high injuries)
    const critical = data.filter(
      (acc) =>
        (acc.number_death && acc.number_death > 0) ||
        (acc.number_injury && acc.number_injury > 2),
    ).length

    // Totals
    const totalVehicles = data.reduce(
      (sum, acc) => sum + (acc.number_vehicles || 0),
      0,
    )
    const totalInjuries = data.reduce(
      (sum, acc) => sum + (acc.number_injury || 0),
      0,
    )
    const totalDeaths = data.reduce(
      (sum, acc) => sum + (acc.number_death || 0),
      0,
    )

    // Top cities by accident count
    const cityCount: Record<string, number> = {}
    data.forEach((acc) => {
      if (acc.city) {
        cityCount[acc.city] = (cityCount[acc.city] || 0) + 1
      }
    })
    const topCities = Object.entries(cityCount)
      .sort(([, a], [, b]) => b - a)
      .slice(0, 5)
      .map(([city, count]) => ({ city, count }))

    const statusDistribution = {
      pending: total > 0 ? (pending / total) * 100 : 0,
      resolved: total > 0 ? (resolved / total) * 100 : 0,
      inProgress: total > 0 ? (inProgress / total) * 100 : 0,
    }

    return {
      total,
      pending,
      resolved,
      inProgress,
      critical,
      totalVehicles,
      totalInjuries,
      totalDeaths,
      topCities,
      statusDistribution,
    }
  }, [accidents])

  return (
    <VStack align="stretch" gap={6}>
      {/* Main Stats Grid */}
      <Grid templateColumns="repeat(auto-fit, minmax(250px, 1fr))" gap={4}>
        <Card.Root>
          <Card.Body>
            <Stat.Root>
              <HStack justify="space-between">
                <Box>
                  <Stat.Label color="gray.500">إجمالي الحوادث</Stat.Label>
                  <Stat.ValueText fontSize="2xl" fontWeight="bold">
                    {stats.total}
                  </Stat.ValueText>
                </Box>
                <Icon fontSize="2xl" color="blue.500">
                  <FaMapMarkerAlt />
                </Icon>
              </HStack>
            </Stat.Root>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body>
            <Stat.Root>
              <HStack justify="space-between">
                <Box>
                  <Stat.Label color="gray.500">قيد المعالجة</Stat.Label>
                  <Stat.ValueText
                    fontSize="2xl"
                    fontWeight="bold"
                    color="orange.500"
                  >
                    {stats.pending}
                  </Stat.ValueText>
                  {stats.total > 0 && (
                    <Text fontSize="sm" color="gray.500">
                      {((stats.pending / stats.total) * 100).toFixed(1)}% من
                      الإجمالي
                    </Text>
                  )}
                </Box>
                <Icon fontSize="2xl" color="orange.500">
                  <FaClock />
                </Icon>
              </HStack>
            </Stat.Root>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body>
            <Stat.Root>
              <HStack justify="space-between">
                <Box>
                  <Stat.Label color="gray.500">تم الحل</Stat.Label>
                  <Stat.ValueText
                    fontSize="2xl"
                    fontWeight="bold"
                    color="green.500"
                  >
                    {stats.resolved}
                  </Stat.ValueText>
                  {stats.total > 0 && (
                    <Text fontSize="sm" color="gray.500">
                      {((stats.resolved / stats.total) * 100).toFixed(1)}% من
                      الإجمالي
                    </Text>
                  )}
                </Box>
                <Icon fontSize="2xl" color="green.500">
                  <FaCheckCircle />
                </Icon>
              </HStack>
            </Stat.Root>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body>
            <Stat.Root>
              <HStack justify="space-between">
                <Box>
                  <Stat.Label color="gray.500">حوادث حرجة</Stat.Label>
                  <Stat.ValueText
                    fontSize="2xl"
                    fontWeight="bold"
                    color="red.500"
                  >
                    {stats.critical}
                  </Stat.ValueText>
                  {stats.total > 0 && (
                    <Text fontSize="sm" color="gray.500">
                      {((stats.critical / stats.total) * 100).toFixed(1)}% من
                      الإجمالي
                    </Text>
                  )}
                </Box>
                <Icon fontSize="2xl" color="red.500">
                  <FaExclamationTriangle />
                </Icon>
              </HStack>
            </Stat.Root>
          </Card.Body>
        </Card.Root>
      </Grid>

      {/* Secondary Stats */}
      <Grid templateColumns="repeat(auto-fit, minmax(200px, 1fr))" gap={4}>
        <Card.Root>
          <Card.Body>
            <HStack justify="space-between">
              <Box>
                <Text fontSize="sm" color="gray.500">
                  إجمالي المركبات
                </Text>
                <Text fontSize="xl" fontWeight="bold">
                  {stats.totalVehicles}
                </Text>
              </Box>
              <Icon fontSize="lg" color="purple.500">
                <FaCar />
              </Icon>
            </HStack>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body>
            <HStack justify="space-between">
              <Box>
                <Text fontSize="sm" color="gray.500">
                  إجمالي الإصابات
                </Text>
                <Text fontSize="xl" fontWeight="bold" color="orange.500">
                  {stats.totalInjuries}
                </Text>
              </Box>
              <Icon fontSize="lg" color="orange.500">
                <FaUserMd />
              </Icon>
            </HStack>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body>
            <HStack justify="space-between">
              <Box>
                <Text fontSize="sm" color="gray.500">
                  إجمالي الوفيات
                </Text>
                <Text fontSize="xl" fontWeight="bold" color="red.500">
                  {stats.totalDeaths}
                </Text>
              </Box>
              <Icon fontSize="lg" color="red.500">
                <FaSkull />
              </Icon>
            </HStack>
          </Card.Body>
        </Card.Root>
      </Grid>

      {/* Status Distribution */}
      <Card.Root>
        <Card.Body>
          <Heading size="md" mb={4} textAlign={getTextAlign()}>
            توزيع حالات الحوادث
          </Heading>
          <VStack align="stretch" gap={3}>
            <Box>
              <HStack justify="space-between" mb={1}>
                <Text fontSize="sm">قيد المعالجة</Text>
                <Text fontSize="sm" color="orange.500">
                  {stats.statusDistribution.pending.toFixed(1)}%
                </Text>
              </HStack>
              <Progress.Root
                value={stats.statusDistribution.pending}
                colorScheme="orange"
              >
                <Progress.Track>
                  <Progress.Range />
                </Progress.Track>
              </Progress.Root>
            </Box>

            <Box>
              <HStack justify="space-between" mb={1}>
                <Text fontSize="sm">قيد التنفيذ</Text>
                <Text fontSize="sm" color="blue.500">
                  {stats.statusDistribution.inProgress.toFixed(1)}%
                </Text>
              </HStack>
              <Progress.Root
                value={stats.statusDistribution.inProgress}
                colorScheme="blue"
              >
                <Progress.Track>
                  <Progress.Range />
                </Progress.Track>
              </Progress.Root>
            </Box>

            <Box>
              <HStack justify="space-between" mb={1}>
                <Text fontSize="sm">تم الحل</Text>
                <Text fontSize="sm" color="green.500">
                  {stats.statusDistribution.resolved.toFixed(1)}%
                </Text>
              </HStack>
              <Progress.Root
                value={stats.statusDistribution.resolved}
                colorScheme="green"
              >
                <Progress.Track>
                  <Progress.Range />
                </Progress.Track>
              </Progress.Root>
            </Box>
          </VStack>
        </Card.Body>
      </Card.Root>

      {/* Top Cities */}
      {stats.topCities.length > 0 && (
        <Card.Root>
          <Card.Body>
            <Heading size="md" mb={4} textAlign={getTextAlign()}>
              المدن الأكثر حوادث
            </Heading>
            <VStack align="stretch" gap={2}>
              {stats.topCities.map(({ city, count }, index) => (
                <HStack key={city} justify="space-between">
                  <HStack>
                    <Badge colorScheme="blue" variant="solid">
                      {index + 1}
                    </Badge>
                    <Text>{city}</Text>
                  </HStack>
                  <HStack>
                    <Text fontSize="sm" color="gray.500">
                      {count} حادث
                    </Text>
                    {index === 0 && (
                      <Icon color="red.500" fontSize="sm">
                        <IoTrendingUp />
                      </Icon>
                    )}
                  </HStack>
                </HStack>
              ))}
            </VStack>
          </Card.Body>
        </Card.Root>
      )}
    </VStack>
  )
}

export default AccidentStats
