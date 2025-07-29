import {
  Badge,
  Box,
  Button,
  Card,
  Flex,
  HStack,
  Heading,
  Icon,
  Separator,
  Text,
  VStack,
} from "@chakra-ui/react"
import {
  FaCar,
  FaClock,
  FaExclamationTriangle,
  FaMapMarkerAlt,
  FaPhone,
  FaTimes,
  FaUser,
  FaUserMd,
} from "react-icons/fa"
import { MdDateRange, MdDescription, MdLocationCity } from "react-icons/md"

import type { AccidentPublic } from "../../client"
import { useRTL } from "../../hooks/useRTL"
import { useRolePermissions } from "../../hooks/useRolePermissions"
import DeleteAccident from "./DeleteAccident"
import EditAccident from "./EditAccident"

interface AccidentDetailsProps {
  accident: AccidentPublic
  onClose: () => void
  onDelete?: () => void
}

const AccidentDetails = ({
  accident,
  onClose,
  onDelete,
}: AccidentDetailsProps) => {
  const { getTextAlign } = useRTL()
  const permissions = useRolePermissions()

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
      month: "long",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }).format(date)
  }

  const getSeverityLevel = () => {
    if (accident.number_death && accident.number_death > 0) {
      return { level: "حرج", color: "red", icon: FaExclamationTriangle }
    }
    if (accident.number_injury && accident.number_injury > 2) {
      return { level: "عالي", color: "orange", icon: FaExclamationTriangle }
    }
    if (accident.number_injury && accident.number_injury > 0) {
      return { level: "متوسط", color: "yellow", icon: FaExclamationTriangle }
    }
    return { level: "منخفض", color: "green", icon: FaExclamationTriangle }
  }

  const severity = getSeverityLevel()

  return (
    <Card.Root>
      <Card.Header>
        <Flex justify="space-between" align="center">
          <VStack align="start" gap={1}>
            <Heading size="lg" textAlign={getTextAlign()}>
              حادث رقم #{accident.number_accident}
            </Heading>
            <HStack>
              <Badge
                colorScheme={getStatusColor(accident.status)}
                variant="solid"
              >
                {getStatusText(accident.status)}
              </Badge>
              <Badge colorScheme={severity.color} variant="outline">
                <Icon fontSize="xs" mr={1}>
                  <severity.icon />
                </Icon>
                {severity.level}
              </Badge>
            </HStack>
          </VStack>

          <HStack>
            {permissions.canEditAccidents && (
              <EditAccident accident={accident} />
            )}
            {permissions.canDeleteAccidents && (
              <DeleteAccident id={accident.id} onSuccess={onDelete} />
            )}
            <Button size="sm" variant="ghost" onClick={onClose}>
              <FaTimes />
            </Button>
          </HStack>
        </Flex>
      </Card.Header>

      <Card.Body>
        <VStack align="stretch" gap={6}>
          {/* Location Information */}
          <Box>
            <Heading size="sm" mb={3} textAlign={getTextAlign()}>
              معلومات الموقع
            </Heading>
            <VStack align="stretch" gap={3}>
              <HStack>
                <Icon color="blue.500">
                  <MdLocationCity />
                </Icon>
                <Box>
                  <Text fontSize="sm" color="gray.500">
                    المدينة
                  </Text>
                  <Text fontWeight="medium">{accident.city || "غير محدد"}</Text>
                </Box>
              </HStack>

              <HStack>
                <Icon color="blue.500">
                  <FaMapMarkerAlt />
                </Icon>
                <Box>
                  <Text fontSize="sm" color="gray.500">
                    الطريق
                  </Text>
                  <Text fontWeight="medium">
                    {accident.road_name || "غير محدد"}
                  </Text>
                </Box>
              </HStack>

              <HStack>
                <Icon color="blue.500">
                  <FaMapMarkerAlt />
                </Icon>
                <Box>
                  <Text fontSize="sm" color="gray.500">
                    الإحداثيات
                  </Text>
                  <Text fontWeight="medium" fontSize="sm">
                    {accident.latitude?.toFixed(6)},{" "}
                    {accident.longitude?.toFixed(6)}
                  </Text>
                </Box>
              </HStack>
            </VStack>
          </Box>

          <Separator />

          {/* Incident Details */}
          <Box>
            <Heading size="sm" mb={3} textAlign={getTextAlign()}>
              تفاصيل الحادث
            </Heading>
            <VStack align="stretch" gap={3}>
              <HStack>
                <Icon color="purple.500">
                  <FaCar />
                </Icon>
                <Box>
                  <Text fontSize="sm" color="gray.500">
                    عدد المركبات المتورطة
                  </Text>
                  <Text fontWeight="medium">
                    {accident.number_vehicles || 0} مركبة
                  </Text>
                </Box>
              </HStack>

              <HStack>
                <Icon color="orange.500">
                  <FaUserMd />
                </Icon>
                <Box>
                  <Text fontSize="sm" color="gray.500">
                    الإصابات والوفيات
                  </Text>
                  <HStack gap={3}>
                    {accident.number_injury && accident.number_injury > 0 && (
                      <Badge colorScheme="orange">
                        إصابات: {accident.number_injury}
                      </Badge>
                    )}
                    {accident.number_death && accident.number_death > 0 && (
                      <Badge colorScheme="red">
                        وفيات: {accident.number_death}
                      </Badge>
                    )}
                    {(!accident.number_injury ||
                      accident.number_injury === 0) &&
                      (!accident.number_death ||
                        accident.number_death === 0) && (
                        <Badge colorScheme="green">لا توجد إصابات</Badge>
                      )}
                  </HStack>
                </Box>
              </HStack>

              {accident.description && (
                <HStack align="start">
                  <Icon color="gray.500" mt={1}>
                    <MdDescription />
                  </Icon>
                  <Box>
                    <Text fontSize="sm" color="gray.500">
                      وصف الحادث
                    </Text>
                    <Text fontWeight="medium" lineHeight="tall">
                      {accident.description}
                    </Text>
                  </Box>
                </HStack>
              )}
            </VStack>
          </Box>

          <Separator />

          {/* Reporter Information */}
          <Box>
            <Heading size="sm" mb={3} textAlign={getTextAlign()}>
              معلومات المبلغ
            </Heading>
            <VStack align="stretch" gap={3}>
              {accident.name_caller && (
                <HStack>
                  <Icon color="teal.500">
                    <FaUser />
                  </Icon>
                  <Box>
                    <Text fontSize="sm" color="gray.500">
                      اسم المبلغ
                    </Text>
                    <Text fontWeight="medium">{accident.name_caller}</Text>
                  </Box>
                </HStack>
              )}

              {accident.phone_caller && (
                <HStack>
                  <Icon color="teal.500">
                    <FaPhone />
                  </Icon>
                  <Box>
                    <Text fontSize="sm" color="gray.500">
                      رقم الهاتف
                    </Text>
                    <Text fontWeight="medium">{accident.phone_caller}</Text>
                  </Box>
                </HStack>
              )}
            </VStack>
          </Box>

          <Separator />

          {/* Response Team Information */}
          {(accident.responser_name ||
            accident.responser_phone ||
            accident.cad_number) && (
            <>
              <Box>
                <Heading size="sm" mb={3} textAlign={getTextAlign()}>
                  معلومات فريق الاستجابة
                </Heading>
                <VStack align="stretch" gap={3}>
                  {accident.responser_name && (
                    <HStack>
                      <Icon color="green.500">
                        <FaUser />
                      </Icon>
                      <Box>
                        <Text fontSize="sm" color="gray.500">
                          اسم المستجيب
                        </Text>
                        <Text fontWeight="medium">
                          {accident.responser_name}
                        </Text>
                      </Box>
                    </HStack>
                  )}

                  {accident.responser_phone && (
                    <HStack>
                      <Icon color="green.500">
                        <FaPhone />
                      </Icon>
                      <Box>
                        <Text fontSize="sm" color="gray.500">
                          رقم المستجيب
                        </Text>
                        <Text fontWeight="medium">
                          {accident.responser_phone}
                        </Text>
                      </Box>
                    </HStack>
                  )}

                  {accident.cad_number && (
                    <HStack>
                      <Icon color="green.500">
                        <FaClock />
                      </Icon>
                      <Box>
                        <Text fontSize="sm" color="gray.500">
                          رقم CAD
                        </Text>
                        <Text fontWeight="medium">{accident.cad_number}</Text>
                      </Box>
                    </HStack>
                  )}
                </VStack>
              </Box>
              <Separator />
            </>
          )}

          {/* Timestamps */}
          <Box>
            <Heading size="sm" mb={3} textAlign={getTextAlign()}>
              المواعيد المهمة
            </Heading>
            <VStack align="stretch" gap={3}>
              <HStack>
                <Icon color="gray.500">
                  <MdDateRange />
                </Icon>
                <Box>
                  <Text fontSize="sm" color="gray.500">
                    تاريخ الإبلاغ
                  </Text>
                  <Text fontWeight="medium">
                    {formatDate(accident.created_at)}
                  </Text>
                </Box>
              </HStack>

              <HStack>
                <Icon color="gray.500">
                  <FaClock />
                </Icon>
                <Box>
                  <Text fontSize="sm" color="gray.500">
                    آخر تحديث
                  </Text>
                  <Text fontWeight="medium">
                    {formatDate(accident.updated_at)}
                  </Text>
                </Box>
              </HStack>
            </VStack>
          </Box>
        </VStack>
      </Card.Body>
    </Card.Root>
  )
}

export default AccidentDetails
