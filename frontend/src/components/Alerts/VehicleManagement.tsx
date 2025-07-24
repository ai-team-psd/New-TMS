/**
 * Vehicle Management Component for Alert Dashboard
 *
 * Allows administrators to search for vehicles, view their status,
 * and toggle the veh_need (wanted) status directly from the alert management interface.
 */

import type { VehiclesPublic } from "@/client"
import { InputGroup } from "@/components/ui/input-group"
import {
  useSetVehicleWanted,
  useToggleVehicleWanted,
  useVehicleSearch,
  useWantedVehicles,
} from "@/hooks/useVehicles"
import {
  Badge,
  Box,
  Button,
  Card,
  Flex,
  Grid,
  HStack,
  Heading,
  IconButton,
  Input,
  Separator,
  Spinner,
  Table,
  Text,
  Tooltip,
  VStack,
} from "@chakra-ui/react"
import {
  AlertTriangle,
  Car,
  CheckCircle,
  Eye,
  Search,
  Shield,
  ShieldAlert,
  ToggleLeft,
  ToggleRight,
  XCircle,
} from "lucide-react"
import type React from "react"
import { useCallback, useState } from "react"

interface VehicleManagementProps {
  isOpen?: boolean
  onClose?: () => void
}

export const VehicleManagement: React.FC<VehicleManagementProps> = ({
  isOpen = true,
  onClose,
}) => {
  const [searchQuery, setSearchQuery] = useState("")
  const [selectedTab, setSelectedTab] = useState<"search" | "wanted">("search")

  // Hooks
  const { searchResults, searchCount, isSearching } = useVehicleSearch({
    query: searchQuery,
    enabled: !!searchQuery && searchQuery.length >= 2,
  })

  const { wantedVehicles, wantedCount, isLoadingWanted, refetchWanted } =
    useWantedVehicles()

  const { mutate: toggleWanted, isPending: isToggling } =
    useToggleVehicleWanted()
  const { mutate: setWanted, isPending: isSetting } = useSetVehicleWanted()

  // Event handlers
  const handleSearchChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      setSearchQuery(e.target.value)
    },
    [],
  )

  const handleToggleWanted = useCallback(
    (vehicleId: string, currentStatus: boolean) => {
      toggleWanted(vehicleId, {
        onSuccess: () => {
          refetchWanted()
        },
      })
    },
    [toggleWanted, refetchWanted],
  )

  const handleSetWanted = useCallback(
    (vehicleId: string, wanted: boolean) => {
      setWanted(
        { vehicleId, wanted },
        {
          onSuccess: () => {
            refetchWanted()
          },
        },
      )
    },
    [setWanted, refetchWanted],
  )

  // Helper functions
  const formatPlateNumber = (vehicle: VehiclesPublic) => {
    return `${vehicle.plat_num_extid}${vehicle.plat_num}`
  }

  const getStatusBadge = (vehicle: VehiclesPublic) => {
    if (vehicle.veh_need) {
      return (
        <Badge colorScheme="red" variant="solid">
          <HStack gap={1}>
            <ShieldAlert size={12} />
            <Text>مطلوب</Text>
          </HStack>
        </Badge>
      )
    }
    return (
      <Badge colorScheme="green" variant="outline">
        <HStack gap={1}>
          <Shield size={12} />
          <Text>عادي</Text>
        </HStack>
      </Badge>
    )
  }

  const VehicleRow: React.FC<{ vehicle: VehiclesPublic }> = ({ vehicle }) => (
    <Table.Row key={vehicle.id}>
      <Table.Cell>
        <Text fontWeight="bold" fontSize="lg">
          {formatPlateNumber(vehicle)}
        </Text>
      </Table.Cell>
      <Table.Cell>
        <Text>{vehicle.veh_class}</Text>
      </Table.Cell>
      <Table.Cell>
        <Text>{vehicle.veh_city}</Text>
      </Table.Cell>
      <Table.Cell>{getStatusBadge(vehicle)}</Table.Cell>
      <Table.Cell>
        <HStack gap={2}>
          {/* Toggle Status Button */}
          <Tooltip.Root>
            <Tooltip.Trigger asChild>
              <IconButton
                size="sm"
                variant={vehicle.veh_need ? "solid" : "outline"}
                colorScheme={vehicle.veh_need ? "red" : "green"}
                onClick={() =>
                  handleToggleWanted(vehicle.id, vehicle.veh_need || false)
                }
                loading={isToggling || isSetting}
              >
                {vehicle.veh_need ? <ToggleRight /> : <ToggleLeft />}
              </IconButton>
            </Tooltip.Trigger>
            <Tooltip.Content>
              {vehicle.veh_need
                ? "إزالة من قائمة المطلوبين"
                : "إضافة لقائمة المطلوبين"}
            </Tooltip.Content>
          </Tooltip.Root>

          {/* Set Wanted Button */}
          {!vehicle.veh_need && (
            <Tooltip.Root>
              <Tooltip.Trigger asChild>
                <IconButton
                  size="sm"
                  variant="outline"
                  colorScheme="red"
                  onClick={() => handleSetWanted(vehicle.id, true)}
                  loading={isToggling || isSetting}
                >
                  <AlertTriangle />
                </IconButton>
              </Tooltip.Trigger>
              <Tooltip.Content>تعيين كمطلوب</Tooltip.Content>
            </Tooltip.Root>
          )}

          {/* Set Normal Button */}
          {vehicle.veh_need && (
            <Tooltip.Root>
              <Tooltip.Trigger asChild>
                <IconButton
                  size="sm"
                  variant="outline"
                  colorScheme="green"
                  onClick={() => handleSetWanted(vehicle.id, false)}
                  loading={isToggling || isSetting}
                >
                  <CheckCircle />
                </IconButton>
              </Tooltip.Trigger>
              <Tooltip.Content>تعيين كعادي</Tooltip.Content>
            </Tooltip.Root>
          )}
        </HStack>
      </Table.Cell>
    </Table.Row>
  )

  if (!isOpen) return null

  return (
    <Card.Root shadow="lg">
      <Card.Body p={6}>
        <VStack gap={6} align="stretch">
          {/* Header */}
          <Flex justify="space-between" align="center">
            <HStack gap={3}>
              <Car size={24} />
              <Heading size="lg">إدارة المركبات</Heading>
            </HStack>
            {onClose && (
              <IconButton size="sm" variant="ghost" onClick={onClose}>
                <XCircle />
              </IconButton>
            )}
          </Flex>

          {/* Tab Navigation */}
          <HStack gap={2}>
            <Button
              variant={selectedTab === "search" ? "solid" : "outline"}
              onClick={() => setSelectedTab("search")}
            >
              <HStack gap={2}>
                <Search size={16} />
                <Text>البحث في المركبات</Text>
              </HStack>
            </Button>
            <Button
              variant={selectedTab === "wanted" ? "solid" : "outline"}
              onClick={() => setSelectedTab("wanted")}
            >
              <HStack gap={2}>
                <AlertTriangle size={16} />
                <Text>المركبات المطلوبة ({wantedCount})</Text>
              </HStack>
            </Button>
          </HStack>

          <Separator />

          {/* Search Tab */}
          {selectedTab === "search" && (
            <VStack gap={4} align="stretch">
              {/* Search Input */}
              <Box>
                <InputGroup endElement={<Search size={16} />}>
                  <Input
                    placeholder="ابحث برقم اللوحة، نوع المركبة، أو المدينة..."
                    value={searchQuery}
                    onChange={handleSearchChange}
                    size="lg"
                  />
                </InputGroup>
                {searchQuery && (
                  <Text fontSize="sm" color="gray.500" mt={2}>
                    البحث عن: "{searchQuery}" -{" "}
                    {isSearching ? "جاري البحث..." : `${searchCount} نتيجة`}
                  </Text>
                )}
              </Box>

              {/* Search Results */}
              {searchQuery && searchQuery.length >= 2 && (
                <Box>
                  {isSearching ? (
                    <Flex justify="center" p={8}>
                      <Spinner size="lg" />
                    </Flex>
                  ) : searchResults.length > 0 ? (
                    <Table.Root variant="outline">
                      <Table.Header>
                        <Table.Row>
                          <Table.ColumnHeader>رقم اللوحة</Table.ColumnHeader>
                          <Table.ColumnHeader>نوع المركبة</Table.ColumnHeader>
                          <Table.ColumnHeader>المدينة</Table.ColumnHeader>
                          <Table.ColumnHeader>الحالة</Table.ColumnHeader>
                          <Table.ColumnHeader>الإجراءات</Table.ColumnHeader>
                        </Table.Row>
                      </Table.Header>
                      <Table.Body>
                        {searchResults.map((vehicle) => (
                          <VehicleRow key={vehicle.id} vehicle={vehicle} />
                        ))}
                      </Table.Body>
                    </Table.Root>
                  ) : (
                    <Card.Root>
                      <Card.Body p={6}>
                        <VStack gap={3}>
                          <Eye size={48} color="gray" />
                          <Text textAlign="center" color="gray.500">
                            لم يتم العثور على مركبات تطابق البحث
                          </Text>
                          <Text
                            fontSize="sm"
                            textAlign="center"
                            color="gray.400"
                          >
                            تأكد من كتابة رقم اللوحة أو نوع المركبة بشكل صحيح
                          </Text>
                        </VStack>
                      </Card.Body>
                    </Card.Root>
                  )}
                </Box>
              )}

              {/* Search Instructions */}
              {!searchQuery && (
                <Card.Root bg="blue.50">
                  <Card.Body p={6}>
                    <VStack gap={3}>
                      <Search size={32} color="blue" />
                      <Text fontWeight="bold" textAlign="center">
                        البحث في قاعدة بيانات المركبات
                      </Text>
                      <Text fontSize="sm" textAlign="center" color="gray.600">
                        يمكنك البحث برقم اللوحة، نوع المركبة، أو المدينة. اكتب
                        على الأقل حرفين لبدء البحث.
                      </Text>
                    </VStack>
                  </Card.Body>
                </Card.Root>
              )}
            </VStack>
          )}

          {/* Wanted Vehicles Tab */}
          {selectedTab === "wanted" && (
            <VStack gap={4} align="stretch">
              {/* Stats */}
              <Grid
                templateColumns="repeat(auto-fit, minmax(200px, 1fr))"
                gap={4}
              >
                <Card.Root>
                  <Card.Body p={4}>
                    <HStack justify="space-between">
                      <Box>
                        <Text fontSize="sm" color="gray.500">
                          المركبات المطلوبة
                        </Text>
                        <Text fontSize="2xl" fontWeight="bold" color="red.500">
                          {wantedCount}
                        </Text>
                      </Box>
                      <AlertTriangle size={32} color="red" />
                    </HStack>
                  </Card.Body>
                </Card.Root>
              </Grid>

              {/* Wanted Vehicles List */}
              {isLoadingWanted ? (
                <Flex justify="center" p={8}>
                  <Spinner size="lg" />
                </Flex>
              ) : wantedVehicles.length > 0 ? (
                <Table.Root variant="outline">
                  <Table.Header>
                    <Table.Row>
                      <Table.ColumnHeader>رقم اللوحة</Table.ColumnHeader>
                      <Table.ColumnHeader>نوع المركبة</Table.ColumnHeader>
                      <Table.ColumnHeader>المدينة</Table.ColumnHeader>
                      <Table.ColumnHeader>الحالة</Table.ColumnHeader>
                      <Table.ColumnHeader>الإجراءات</Table.ColumnHeader>
                    </Table.Row>
                  </Table.Header>
                  <Table.Body>
                    {wantedVehicles.map((vehicle) => (
                      <VehicleRow key={vehicle.id} vehicle={vehicle} />
                    ))}
                  </Table.Body>
                </Table.Root>
              ) : (
                <Card.Root>
                  <Card.Body p={6}>
                    <VStack gap={3}>
                      <CheckCircle size={48} color="green" />
                      <Text textAlign="center" color="gray.500">
                        لا توجد مركبات مطلوبة حالياً
                      </Text>
                      <Text fontSize="sm" textAlign="center" color="gray.400">
                        جميع المركبات في قاعدة البيانات لها حالة عادية
                      </Text>
                    </VStack>
                  </Card.Body>
                </Card.Root>
              )}
            </VStack>
          )}
        </VStack>
      </Card.Body>
    </Card.Root>
  )
}

export default VehicleManagement
