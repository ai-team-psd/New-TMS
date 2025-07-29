import {
  Badge,
  Box,
  Button,
  Card,
  Flex,
  HStack,
  Heading,
  Icon,
  Input,
  Table,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useState } from "react"
import { FaFilter, FaMapMarkerAlt, FaSearch } from "react-icons/fa"
import { MdDateRange, MdLocationCity } from "react-icons/md"

import type { AccidentPublic, AccidentsPublic } from "../../client"
import { useRTL } from "../../hooks/useRTL"
import { useRolePermissions } from "../../hooks/useRolePermissions"
import PendingUsers from "../Pending/PendingUsers"
import { AccidentActionsMenu } from "./AccidentActionMenu"

interface AccidentsListProps {
  accidents?: AccidentsPublic
  onAccidentSelect: (accident: AccidentPublic) => void
  isLoading: boolean
}

const AccidentsList = ({
  accidents,
  onAccidentSelect,
  isLoading,
}: AccidentsListProps) => {
  const { getTextAlign } = useRTL()
  const permissions = useRolePermissions()
  const [searchTerm, setSearchTerm] = useState("")
  const [statusFilter, setStatusFilter] = useState<string>("all")

  if (isLoading) {
    return <PendingUsers />
  }

  const filteredAccidents =
    accidents?.data?.filter((accident) => {
      const matchesSearch =
        !searchTerm ||
        accident.city?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        accident.road_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        accident.number_accident.toString().includes(searchTerm)

      const matchesStatus =
        statusFilter === "all" || accident.status === statusFilter

      return matchesSearch && matchesStatus
    }) || []

  const getStatusColor = (status: string) => {
    switch (status?.toLowerCase()) {
      case "pending":
        return "orange"
      case "resolved":
        return "green"
      case "in_progress":
        return "blue"
      default:
        return "gray"
    }
  }

  const getStatusText = (status: string) => {
    switch (status?.toLowerCase()) {
      case "pending":
        return "قيد المعالجة"
      case "resolved":
        return "تم الحل"
      case "in_progress":
        return "قيد التنفيذ"
      default:
        return status
    }
  }

  const formatDate = (dateString: string) => {
    const date = new Date(dateString)
    return new Intl.DateTimeFormat("ar-SA", {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    }).format(date)
  }

  return (
    <Box>
      {/* Search and Filter */}
      <Card.Root mb={6}>
        <Card.Body>
          <VStack gap={4} align="stretch">
            <Heading size="md" textAlign={getTextAlign()}>
              قائمة الحوادث المرورية
            </Heading>

            <Flex
              direction={{ base: "column", md: "row" }}
              gap={4}
              align={{ base: "stretch", md: "center" }}
            >
              <Box flex={1}>
                <Input
                  placeholder="البحث عن حادث (رقم الحادث، المدينة، الطريق...)"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  dir="rtl"
                />
              </Box>

              <HStack gap={2}>
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  style={{
                    padding: "8px 12px",
                    borderRadius: "6px",
                    border: "1px solid #4b5563",
                    backgroundColor: "#374151",
                    color: "#f3f4f6",
                    minWidth: "150px",
                    direction: "rtl",
                    textAlign: "right",
                  }}
                >
                  <option value="all">جميع الحالات</option>
                  <option value="pending">قيد المعالجة</option>
                  <option value="in_progress">قيد التنفيذ</option>
                  <option value="resolved">تم الحل</option>
                </select>

                <Button variant="outline" size="sm">
                  <FaFilter />
                  فلترة
                </Button>
              </HStack>
            </Flex>
          </VStack>
        </Card.Body>
      </Card.Root>

      {/* Results Summary */}
      <Flex justify="space-between" align="center" mb={4}>
        <Text color="gray.600" textAlign={getTextAlign()}>
          عرض {filteredAccidents.length} من أصل {accidents?.count || 0} حادث
        </Text>
        <Text fontSize="sm" color="gray.500">
          آخر تحديث: {new Date().toLocaleTimeString("ar-SA")}
        </Text>
      </Flex>

      {/* Accidents Table */}
      <Card.Root>
        <Card.Body p={0}>
          <Table.Root size="md">
            <Table.Header>
              <Table.Row>
                <Table.ColumnHeader textAlign="center">
                  رقم الحادث
                </Table.ColumnHeader>
                <Table.ColumnHeader>المدينة</Table.ColumnHeader>
                <Table.ColumnHeader>الطريق</Table.ColumnHeader>
                <Table.ColumnHeader>الحالة</Table.ColumnHeader>
                <Table.ColumnHeader>عدد المركبات</Table.ColumnHeader>
                <Table.ColumnHeader>الإصابات</Table.ColumnHeader>
                <Table.ColumnHeader>تاريخ الإبلاغ</Table.ColumnHeader>
                <Table.ColumnHeader textAlign="center">
                  الإجراءات
                </Table.ColumnHeader>
              </Table.Row>
            </Table.Header>
            <Table.Body>
              {filteredAccidents.map((accident) => (
                <Table.Row
                  key={accident.id}
                  cursor="pointer"
                  _hover={{
                    bg: "gray.600",
                    color: "gray.100",
                  }}
                  onClick={() => onAccidentSelect(accident)}
                >
                  <Table.Cell textAlign="center">
                    <Badge colorScheme="blue" variant="solid">
                      #{accident.number_accident}
                    </Badge>
                  </Table.Cell>

                  <Table.Cell>
                    <HStack>
                      <Icon color="gray.500">
                        <MdLocationCity />
                      </Icon>
                      <Text>{accident.city || "غير محدد"}</Text>
                    </HStack>
                  </Table.Cell>

                  <Table.Cell>
                    <HStack>
                      <Icon color="gray.500">
                        <FaMapMarkerAlt />
                      </Icon>
                      <Text>{accident.road_name || "غير محدد"}</Text>
                    </HStack>
                  </Table.Cell>

                  <Table.Cell>
                    <Badge
                      colorScheme={getStatusColor(accident.status)}
                      variant="subtle"
                    >
                      {getStatusText(accident.status)}
                    </Badge>
                  </Table.Cell>

                  <Table.Cell textAlign="center">
                    {accident.number_vehicles || 0}
                  </Table.Cell>

                  <Table.Cell>
                    <VStack align="start" gap={1}>
                      {accident.number_injury && accident.number_injury > 0 && (
                        <Badge colorScheme="orange" size="sm">
                          إصابات: {accident.number_injury}
                        </Badge>
                      )}
                      {accident.number_death && accident.number_death > 0 && (
                        <Badge colorScheme="red" size="sm">
                          وفيات: {accident.number_death}
                        </Badge>
                      )}
                      {(!accident.number_injury ||
                        accident.number_injury === 0) &&
                        (!accident.number_death ||
                          accident.number_death === 0) && (
                          <Badge colorScheme="green" size="sm">
                            لا توجد إصابات
                          </Badge>
                        )}
                    </VStack>
                  </Table.Cell>

                  <Table.Cell>
                    <VStack align="start" gap={1}>
                      <HStack>
                        <Icon color="gray.500" fontSize="sm">
                          <MdDateRange />
                        </Icon>
                        <Text fontSize="sm">
                          {formatDate(accident.created_at)}
                        </Text>
                      </HStack>
                    </VStack>
                  </Table.Cell>

                  <Table.Cell
                    textAlign="center"
                    onClick={(e) => e.stopPropagation()}
                  >
                    {permissions.canEditAccidents && (
                      <AccidentActionsMenu accident={accident} />
                    )}
                  </Table.Cell>
                </Table.Row>
              ))}
            </Table.Body>
          </Table.Root>

          {filteredAccidents.length === 0 && (
            <Box textAlign="center" py={12}>
              <Icon fontSize="4xl" color="gray.400" mb={4}>
                <FaSearch />
              </Icon>
              <Heading size="md" color="gray.500" mb={2}>
                لا توجد حوادث
              </Heading>
              <Text color="gray.400">
                {searchTerm || statusFilter !== "all"
                  ? "لم يتم العثور على حوادث تطابق معايير البحث المحددة"
                  : "لم يتم تسجيل أي حوادث بعد"}
              </Text>
            </Box>
          )}
        </Card.Body>
      </Card.Root>
    </Box>
  )
}

export default AccidentsList
