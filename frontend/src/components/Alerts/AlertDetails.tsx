/**
 * Alert Details Component
 *
 * Displays comprehensive information about a specific alert including:
 * - Full alert details and metadata
 * - Vehicle information integration
 * - Camera location with map visualization
 * - Alert acknowledgment history and actions
 * - RTL layout support
 */

import {
  Badge,
  Box,
  Button,
  Card,
  Flex,
  Grid,
  HStack,
  IconButton,
  Separator,
  Spinner,
  Text,
  Textarea,
  VStack,
} from "@chakra-ui/react"
import {
  AlertTriangle,
  Camera,
  Car,
  CheckCircle,
  Clock,
  Download,
  ExternalLink,
  Eye,
  Info,
  MapPin,
  XCircle,
} from "lucide-react"
import React, { useState } from "react"
import { useAcknowledgeAlert, useAlert } from "../../hooks/useAlerts"

interface AlertDetailsProps {
  alertId: string
  isOpen: boolean
  onClose: () => void
}

export const AlertDetails = ({
  alertId,
  isOpen,
  onClose,
}: AlertDetailsProps) => {
  const [acknowledgmentNote, setAcknowledgmentNote] = useState("")
  const [isAcknowledging, setIsAcknowledging] = useState(false)

  const { alert, isLoadingAlert, alertError } = useAlert(alertId, {
    enabled: isOpen,
  })
  const acknowledgeAlert = useAcknowledgeAlert()

  const handleAcknowledge = async () => {
    if (!alert) return

    setIsAcknowledging(true)
    try {
      await acknowledgeAlert.mutateAsync(alertId)
      setAcknowledgmentNote("")
    } catch (error) {
      console.error("Failed to acknowledge alert:", error)
    } finally {
      setIsAcknowledging(false)
    }
  }

  const getPriorityColor = (priority: string) => {
    const colors = {
      low: "green",
      medium: "blue",
      high: "orange",
      critical: "red",
    }
    return colors[priority as keyof typeof colors] || "gray"
  }

  const getPriorityIcon = (priority: string) => {
    const icons = {
      low: Info,
      medium: Info,
      high: AlertTriangle,
      critical: AlertTriangle,
    }
    const IconComponent = icons[priority as keyof typeof icons] || Info
    return <IconComponent size={20} />
  }

  const getPriorityLabel = (priority: string) => {
    const labels = {
      low: "منخفض",
      medium: "متوسط",
      high: "عالي",
      critical: "حرج",
    }
    return labels[priority as keyof typeof labels] || priority
  }

  const getAlertTypeLabel = (type: string) => {
    const labels = {
      veh_need: "مركبة مطلوبة",
      veh_class: "نوع مركبة محدد",
      stolen: "مركبة مسروقة",
      custom: "قاعدة مخصصة",
    }
    return labels[type as keyof typeof labels] || type
  }

  if (!isOpen) return null

  if (isLoadingAlert) {
    return (
      <Box
        position="fixed"
        top="0"
        left="0"
        right="0"
        bottom="0"
        bg="blackAlpha.600"
        zIndex="modal"
        display="flex"
        alignItems="center"
        justifyContent="center"
      >
        <Card.Root maxW="400px" w="full">
          <Card.Body>
            <Flex justify="center" align="center" p={8}>
              <Spinner size="xl" color="blue.500" />
              <Text ms={4}>جاري تحميل تفاصيل التنبيه...</Text>
            </Flex>
          </Card.Body>
        </Card.Root>
      </Box>
    )
  }

  if (alertError || !alert) {
    return (
      <Box
        position="fixed"
        top="0"
        left="0"
        right="0"
        bottom="0"
        bg="blackAlpha.600"
        zIndex="modal"
        display="flex"
        alignItems="center"
        justifyContent="center"
      >
        <Card.Root maxW="400px" w="full">
          <Card.Body>
            <Box textAlign="center" p={6}>
              <Text color="red.500" mb={4}>
                خطأ في تحميل تفاصيل التنبيه
              </Text>
              <Button onClick={onClose}>إغلاق</Button>
            </Box>
          </Card.Body>
        </Card.Root>
      </Box>
    )
  }

  return (
    <Box
      position="fixed"
      top="0"
      left="0"
      right="0"
      bottom="0"
      bg="blackAlpha.600"
      zIndex="modal"
      display="flex"
      alignItems="center"
      justifyContent="center"
      p={4}
    >
      <Card.Root maxW="800px" w="full" maxH="90vh" overflow="auto">
        <Card.Header>
          <Flex justify="space-between" align="center">
            <HStack gap={3}>
              {getPriorityIcon(alert.alert_priority)}
              <VStack align="start" gap={1}>
                <Text fontSize="lg" fontWeight="bold">
                  تفاصيل التنبيه
                </Text>
                <HStack gap={2}>
                  <Badge colorScheme={getPriorityColor(alert.alert_priority)}>
                    {getPriorityLabel(alert.alert_priority)}
                  </Badge>
                  <Badge variant="outline">
                    {getAlertTypeLabel(alert.alert_type)}
                  </Badge>
                  {alert.is_acknowledged ? (
                    <Badge colorScheme="green">مؤكد</Badge>
                  ) : (
                    <Badge colorScheme="orange">غير مؤكد</Badge>
                  )}
                </HStack>
              </VStack>
            </HStack>
            <IconButton
              aria-label="إغلاق"
              size="sm"
              variant="ghost"
              onClick={onClose}
            >
              <XCircle size={20} />
            </IconButton>
          </Flex>
        </Card.Header>

        <Card.Body>
          <VStack gap={6} align="stretch">
            <Box>
              <Text fontSize="lg" fontWeight="medium" mb={3}>
                رسالة التنبيه
              </Text>
              <Box
                p={4}
                bg="gray.50"
                borderRadius="md"
                borderLeft="4px"
                borderLeftColor={`${getPriorityColor(
                  alert.alert_priority,
                )}.500`}
              >
                <Text fontSize="md">{alert.alert_message}</Text>
              </Box>
            </Box>

            <Grid templateColumns={{ base: "1fr", md: "1fr 1fr" }} gap={6}>
              <Card.Root>
                <Card.Header>
                  <HStack gap={2}>
                    <Camera size={20} />
                    <Text fontWeight="medium">معلومات الكشف</Text>
                  </HStack>
                </Card.Header>
                <Card.Body>
                  <VStack align="stretch" gap={3}>
                    <Flex justify="space-between">
                      <Text fontSize="sm" color="gray.600">
                        رقم الكاميرا:
                      </Text>
                      <Text fontWeight="medium">{alert.camera_number}</Text>
                    </Flex>
                    <Flex justify="space-between">
                      <Text fontSize="sm" color="gray.600">
                        لوحة المركبة:
                      </Text>
                      <Text fontWeight="medium" fontFamily="monospace">
                        {alert.plate_number}
                      </Text>
                    </Flex>
                    <Flex justify="space-between">
                      <Text fontSize="sm" color="gray.600">
                        وقت الكشف:
                      </Text>
                      <Text fontWeight="medium">
                        {new Date(alert.detection_timestamp).toLocaleString(
                          "ar-SA",
                        )}
                      </Text>
                    </Flex>
                    <Flex justify="space-between">
                      <Text fontSize="sm" color="gray.600">
                        وقت الإنشاء:
                      </Text>
                      <Text fontWeight="medium">
                        {new Date(alert.created_at).toLocaleString("ar-SA")}
                      </Text>
                    </Flex>
                  </VStack>
                </Card.Body>
              </Card.Root>

              <Card.Root>
                <Card.Header>
                  <HStack gap={2}>
                    <Car size={20} />
                    <Text fontWeight="medium">معلومات المركبة</Text>
                  </HStack>
                </Card.Header>
                <Card.Body>
                  <VStack align="stretch" gap={3}>
                    {alert.vehicle_metadata &&
                    Object.keys(alert.vehicle_metadata).length > 0 ? (
                      <>
                        {(alert.vehicle_metadata as any).vehicle_class && (
                          <Flex justify="space-between">
                            <Text fontSize="sm" color="gray.600">
                              نوع المركبة:
                            </Text>
                            <Text fontWeight="medium">
                              {(alert.vehicle_metadata as any).vehicle_class}
                            </Text>
                          </Flex>
                        )}
                        {(alert.vehicle_metadata as any).color && (
                          <Flex justify="space-between">
                            <Text fontSize="sm" color="gray.600">
                              اللون:
                            </Text>
                            <Text fontWeight="medium">
                              {(alert.vehicle_metadata as any).color}
                            </Text>
                          </Flex>
                        )}
                        {(alert.vehicle_metadata as any).make && (
                          <Flex justify="space-between">
                            <Text fontSize="sm" color="gray.600">
                              الصانع:
                            </Text>
                            <Text fontWeight="medium">
                              {(alert.vehicle_metadata as any).make}
                            </Text>
                          </Flex>
                        )}
                        {(alert.vehicle_metadata as any).model && (
                          <Flex justify="space-between">
                            <Text fontSize="sm" color="gray.600">
                              الموديل:
                            </Text>
                            <Text fontWeight="medium">
                              {(alert.vehicle_metadata as any).model}
                            </Text>
                          </Flex>
                        )}
                      </>
                    ) : (
                      <Text fontSize="sm" color="gray.500">
                        لا توجد معلومات إضافية متاحة
                      </Text>
                    )}
                  </VStack>
                </Card.Body>
              </Card.Root>
            </Grid>

            {alert.is_acknowledged ? (
              <Card.Root>
                <Card.Header>
                  <HStack gap={2}>
                    <CheckCircle size={20} color="green" />
                    <Text fontWeight="medium">تفاصيل التأكيد</Text>
                  </HStack>
                </Card.Header>
                <Card.Body>
                  <VStack align="stretch" gap={3}>
                    {(alert as any).acknowledged_at && (
                      <Flex justify="space-between">
                        <Text fontSize="sm" color="gray.600">
                          تم التأكيد في:
                        </Text>
                        <Text fontWeight="medium">
                          {new Date(
                            (alert as any).acknowledged_at,
                          ).toLocaleString("ar-SA")}
                        </Text>
                      </Flex>
                    )}
                    {(alert as any).acknowledged_by && (
                      <Flex justify="space-between">
                        <Text fontSize="sm" color="gray.600">
                          تم التأكيد بواسطة:
                        </Text>
                        <Text fontWeight="medium">
                          {(alert as any).acknowledged_by}
                        </Text>
                      </Flex>
                    )}
                  </VStack>
                </Card.Body>
              </Card.Root>
            ) : (
              <Card.Root>
                <Card.Header>
                  <HStack gap={2}>
                    <Clock size={20} color="orange" />
                    <Text fontWeight="medium">تأكيد التنبيه</Text>
                  </HStack>
                </Card.Header>
                <Card.Body>
                  <VStack gap={4} align="stretch">
                    <Text fontSize="sm" color="gray.600">
                      هذا التنبيه لم يتم تأكيده بعد. يمكنك تأكيده وإضافة ملاحظة
                      اختيارية.
                    </Text>
                    <Box>
                      <Text fontSize="sm" mb={2} fontWeight="medium">
                        ملاحظة التأكيد (اختياري):
                      </Text>
                      <Textarea
                        placeholder="أضف ملاحظة حول التنبيه أو الإجراء المتخذ..."
                        value={acknowledgmentNote}
                        onChange={(e) => setAcknowledgmentNote(e.target.value)}
                        rows={3}
                      />
                    </Box>
                    <Flex gap={3} justify="end">
                      <Button variant="outline" onClick={onClose}>
                        إغلاق
                      </Button>
                      <Button
                        colorScheme="green"
                        onClick={handleAcknowledge}
                        loading={isAcknowledging}
                      >
                        <CheckCircle size={16} />
                        تأكيد التنبيه
                      </Button>
                    </Flex>
                  </VStack>
                </Card.Body>
              </Card.Root>
            )}

            <Card.Root>
              <Card.Header>
                <HStack gap={2}>
                  <MapPin size={20} />
                  <Text fontWeight="medium">موقع الكاميرا</Text>
                </HStack>
              </Card.Header>
              <Card.Body>
                <VStack gap={3} align="stretch">
                  <Text fontSize="sm" color="gray.600">
                    الكاميرا رقم {alert.camera_number}
                  </Text>
                  <Box
                    h="200px"
                    bg="gray.100"
                    borderRadius="md"
                    display="flex"
                    alignItems="center"
                    justifyContent="center"
                    border="1px"
                    borderColor="gray.200"
                  >
                    <VStack gap={2}>
                      <MapPin size={32} color="gray" />
                      <Text color="gray.500" fontSize="sm" textAlign="center">
                        خريطة موقع الكاميرا
                        <br />
                        (سيتم دمجها مع نظام الخرائط)
                      </Text>
                    </VStack>
                  </Box>
                  <HStack gap={2} justify="end">
                    <Button size="sm" variant="outline">
                      <Eye size={16} />
                      عرض الكاميرا
                    </Button>
                    <Button size="sm" variant="outline">
                      <ExternalLink size={16} />
                      فتح في الخريطة
                    </Button>
                  </HStack>
                </VStack>
              </Card.Body>
            </Card.Root>

            {alert.is_acknowledged && (
              <Box>
                <Separator />
                <Flex gap={3} justify="end" pt={4}>
                  <Button variant="outline">
                    <Download size={16} />
                    تصدير التقرير
                  </Button>
                  <Button variant="outline">
                    <ExternalLink size={16} />
                    عرض في النظام
                  </Button>
                  <Button onClick={onClose}>إغلاق</Button>
                </Flex>
              </Box>
            )}
          </VStack>
        </Card.Body>
      </Card.Root>
    </Box>
  )
}
