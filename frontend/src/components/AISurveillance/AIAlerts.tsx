import {
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
  DialogHeader,
  DialogRoot,
  DialogTitle,
} from "@/components/ui/dialog"
import { InputGroup } from "@/components/ui/input-group"
import { toaster } from "@/components/ui/toaster"
import { useAISurveillance } from "@/hooks/useAISurveillance"
import { useRTL } from "@/hooks/useRTL"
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
  NativeSelect,
  Spinner,
  Text,
  Textarea,
  VStack,
} from "@chakra-ui/react"
import {
  AlertTriangle,
  Bell,
  BellOff,
  Check,
  Clock,
  Download,
  Eye,
  Search,
  Shield,
  User,
  Zap,
} from "lucide-react"
import type React from "react"
import { useState } from "react"

interface AlertFilters {
  severity?: string
  acknowledged?: boolean
  detection_type?: string
  start_date?: string
  end_date?: string
  search?: string
}

export const AIAlerts = () => {
  const { useAlerts, useAcknowledgeAlert } = useAISurveillance()
  const { getTextAlign } = useRTL()
  const [filters, setFilters] = useState<AlertFilters>({})
  const [selectedAlert, setSelectedAlert] = useState<any>(null)
  const [isOpen, setIsOpen] = useState(false)
  const [acknowledgmentNote, setAcknowledgmentNote] = useState("")

  const {
    data: alertsData,
    isLoading,
    error,
    refetch,
  } = useAlerts(filters as any)
  const acknowledgeAlertMutation = useAcknowledgeAlert()

  const handleFilterChange = (
    key: keyof AlertFilters,
    value: string | boolean,
  ) => {
    setFilters((prev) => ({
      ...prev,
      [key]: value === "" ? undefined : value,
    }))
  }

  const clearFilters = () => {
    setFilters({})
  }

  const openAlertModal = (alert: any) => {
    setSelectedAlert(alert)
    setAcknowledgmentNote("")
    setIsOpen(true)
  }

  const closeAlertModal = () => {
    setIsOpen(false)
    setSelectedAlert(null)
  }

  const handleAcknowledgeAlert = async (alertId: string, note?: string) => {
    try {
      await acknowledgeAlertMutation.mutateAsync({
        id: alertId,
        actionTaken: note || acknowledgmentNote,
      })

      toaster.create({
        title: "تم الإقرار بالتنبيه",
        description: "تم إقرار التنبيه بنجاح",
        type: "success",
      })

      refetch()
      closeAlertModal()
    } catch (error) {
      toaster.create({
        title: "خطأ",
        description: "فشل في إقرار التنبيه",
        type: "error",
      })
    }
  }

  const getSeverityColor = (severity: string) => {
    const colors: Record<string, string> = {
      low: "blue",
      medium: "yellow",
      high: "orange",
      critical: "red",
    }
    return colors[severity] || "gray"
  }

  const getSeverityLabel = (severity: string) => {
    const labels: Record<string, string> = {
      low: "منخفض",
      medium: "متوسط",
      high: "عالي",
      critical: "حرج",
    }
    return labels[severity] || severity
  }

  const getSeverityIcon = (severity: string) => {
    switch (severity) {
      case "critical":
        return <Shield size={16} />
      case "high":
        return <AlertTriangle size={16} />
      case "medium":
        return <Bell size={16} />
      case "low":
        return <BellOff size={16} />
      default:
        return <Bell size={16} />
    }
  }

  const getDetectionTypeLabel = (type: string) => {
    const labels: Record<string, string> = {
      person: "شخص",
      vehicle: "مركبة",
      object: "كائن",
      face: "وجه",
      license_plate: "لوحة مرور",
      anomaly: "شذوذ",
      crowd: "حشد",
      fire: "حريق",
      weapon: "سلاح",
      accident: "حادث",
    }
    return labels[type] || type
  }

  if (error) {
    return (
      <Card.Root>
        <Card.Body>
          <Text color="red.500" textAlign={getTextAlign()}>
            خطأ في تحميل البيانات. فشل في تحميل التنبيهات.
          </Text>
        </Card.Body>
      </Card.Root>
    )
  }

  const criticalAlerts =
    alertsData?.data?.filter(
      (alert: any) => alert.severity === "critical" && !alert.acknowledged_at,
    ) || []

  return (
    <VStack gap={6} align="stretch">
      {/* Critical Alerts Banner */}
      {criticalAlerts.length > 0 && (
        <Card.Root borderColor="red.500" borderWidth="2px">
          <Card.Body>
            <Flex align="center" gap={3}>
              <AlertTriangle size={24} color="var(--chakra-colors-red-500)" />
              <VStack align="start" gap={1}>
                <Text
                  fontWeight="bold"
                  color="red.500"
                  textAlign={getTextAlign()}
                >
                  تنبيهات حرجة!
                </Text>
                <Text fontSize="sm" color="gray.600" textAlign={getTextAlign()}>
                  يوجد {criticalAlerts.length} تنبيه حرج يتطلب اهتماماً فورياً
                </Text>
              </VStack>
            </Flex>
          </Card.Body>
        </Card.Root>
      )}

      {/* Header & Controls */}
      <Flex justify="space-between" align="center" wrap="wrap" gap={4}>
        <Box>
          <Heading size="lg" textAlign={getTextAlign()}>
            تنبيهات الذكاء الاصطناعي
          </Heading>
          <Text color="gray.600" textAlign={getTextAlign()}>
            إدارة التنبيهات والإشعارات الأمنية
          </Text>
        </Box>
        <HStack gap={3}>
          <Button colorScheme="green" size="sm">
            <Download size={16} />
            تصدير
          </Button>
          <Button colorScheme="blue" size="sm" onClick={() => refetch()}>
            <Zap size={16} />
            تحديث
          </Button>
        </HStack>
      </Flex>

      {/* Filters */}
      <Card.Root>
        <Card.Body>
          <Grid
            templateColumns={{
              base: "1fr",
              md: "repeat(2, 1fr)",
              lg: "repeat(4, 1fr)",
            }}
            gap={4}
          >
            <Box>
              <Text fontSize="sm" mb={2} textAlign={getTextAlign()}>
                البحث
              </Text>
              <InputGroup startElement={<Search size={16} />}>
                <Input
                  placeholder="البحث في التنبيهات..."
                  value={filters.search || ""}
                  onChange={(e) => handleFilterChange("search", e.target.value)}
                />
              </InputGroup>
            </Box>
            <Box>
              <Text fontSize="sm" mb={2} textAlign={getTextAlign()}>
                مستوى الخطورة
              </Text>
              <NativeSelect.Root>
                <NativeSelect.Field
                  placeholder="جميع المستويات"
                  value={filters.severity || ""}
                  onChange={(e: React.ChangeEvent<HTMLSelectElement>) =>
                    handleFilterChange("severity", e.target.value)
                  }
                >
                  <option value="">جميع المستويات</option>
                  <option value="critical">حرج</option>
                  <option value="high">عالي</option>
                  <option value="medium">متوسط</option>
                  <option value="low">منخفض</option>
                </NativeSelect.Field>
                <NativeSelect.Indicator />
              </NativeSelect.Root>
            </Box>
            <Box>
              <Text fontSize="sm" mb={2} textAlign={getTextAlign()}>
                حالة الإقرار
              </Text>
              <NativeSelect.Root>
                <NativeSelect.Field
                  placeholder="جميع الحالات"
                  value={filters.acknowledged?.toString() || ""}
                  onChange={(e: React.ChangeEvent<HTMLSelectElement>) =>
                    handleFilterChange(
                      "acknowledged",
                      e.target.value === "true",
                    )
                  }
                >
                  <option value="">جميع الحالات</option>
                  <option value="false">غير مقروء</option>
                  <option value="true">مقروء</option>
                </NativeSelect.Field>
                <NativeSelect.Indicator />
              </NativeSelect.Root>
            </Box>
            <Box>
              <Text fontSize="sm" mb={2} textAlign={getTextAlign()}>
                نوع الاكتشاف
              </Text>
              <NativeSelect.Root>
                <NativeSelect.Field
                  placeholder="جميع الأنواع"
                  value={filters.detection_type || ""}
                  onChange={(e: React.ChangeEvent<HTMLSelectElement>) =>
                    handleFilterChange("detection_type", e.target.value)
                  }
                >
                  <option value="">جميع الأنواع</option>
                  <option value="person">شخص</option>
                  <option value="vehicle">مركبة</option>
                  <option value="object">كائن</option>
                  <option value="face">وجه</option>
                  <option value="license_plate">لوحة مرور</option>
                  <option value="anomaly">شذوذ</option>
                  <option value="crowd">حشد</option>
                  <option value="fire">حريق</option>
                  <option value="weapon">سلاح</option>
                  <option value="accident">حادث</option>
                </NativeSelect.Field>
                <NativeSelect.Indicator />
              </NativeSelect.Root>
            </Box>
          </Grid>
          <HStack gap={3} mt={4}>
            <Button size="sm" onClick={clearFilters}>
              مسح المرشحات
            </Button>
            <Text fontSize="sm" color="gray.600">
              {(alertsData as any)?.total || 0} تنبيه
            </Text>
            <Text fontSize="sm" color="red.500">
              {alertsData?.data?.filter((alert: any) => !alert.acknowledged_at)
                .length || 0}{" "}
              غير مقروء
            </Text>
          </HStack>
        </Card.Body>
      </Card.Root>

      {/* Alerts List */}
      {isLoading ? (
        <Flex justify="center" p={8}>
          <Spinner size="lg" />
        </Flex>
      ) : alertsData?.data && alertsData.data.length > 0 ? (
        <VStack gap={4} align="stretch">
          {alertsData.data.map((alert: any) => (
            <Card.Root
              key={alert.id}
              cursor="pointer"
              onClick={() => openAlertModal(alert)}
              bg={alert.acknowledged_at ? "gray.50" : "white"}
              borderLeft={`4px solid var(--chakra-colors-${getSeverityColor(
                alert.severity,
              )}-500)`}
            >
              <Card.Body>
                <Flex justify="space-between" align="start" gap={4}>
                  <HStack gap={3} flex="1">
                    <Box color={`${getSeverityColor(alert.severity)}.500`}>
                      {getSeverityIcon(alert.severity)}
                    </Box>
                    <VStack align="start" gap={1} flex="1">
                      <HStack gap={2} wrap="wrap">
                        <Text fontWeight="medium" textAlign={getTextAlign()}>
                          {alert.title}
                        </Text>
                        <Badge
                          colorScheme={getSeverityColor(alert.severity)}
                          size="sm"
                        >
                          {getSeverityLabel(alert.severity)}
                        </Badge>
                        {alert.detection && (
                          <Badge variant="outline" size="sm">
                            {getDetectionTypeLabel(
                              alert.detection.detection_type,
                            )}
                          </Badge>
                        )}
                      </HStack>
                      <Text
                        fontSize="sm"
                        color="gray.600"
                        textAlign={getTextAlign()}
                      >
                        {alert.description}
                      </Text>
                      <HStack gap={4} fontSize="xs" color="gray.500">
                        <HStack gap={1}>
                          <Clock size={12} />
                          <Text>
                            {new Date(alert.created_at).toLocaleString("ar-SA")}
                          </Text>
                        </HStack>
                        {alert.acknowledged_at && (
                          <HStack gap={1}>
                            <Check size={12} />
                            <Text>
                              تم الإقرار في{" "}
                              {new Date(alert.acknowledged_at).toLocaleString(
                                "ar-SA",
                              )}
                            </Text>
                          </HStack>
                        )}
                        {alert.acknowledged_by && (
                          <HStack gap={1}>
                            <User size={12} />
                            <Text>بواسطة {alert.acknowledged_by}</Text>
                          </HStack>
                        )}
                      </HStack>
                    </VStack>
                  </HStack>
                  <VStack gap={2}>
                    {!alert.acknowledged_at && (
                      <IconButton
                        size="sm"
                        colorScheme="green"
                        variant="outline"
                        onClick={(e) => {
                          e.stopPropagation()
                          handleAcknowledgeAlert(alert.id, "إقرار سريع")
                        }}
                        aria-label="إقرار التنبيه"
                      >
                        <Check size={16} />
                      </IconButton>
                    )}
                    <IconButton
                      size="sm"
                      variant="ghost"
                      onClick={(e) => {
                        e.stopPropagation()
                        openAlertModal(alert)
                      }}
                      aria-label="عرض التفاصيل"
                    >
                      <Eye size={16} />
                    </IconButton>
                  </VStack>
                </Flex>
              </Card.Body>
            </Card.Root>
          ))}
        </VStack>
      ) : (
        <Card.Root>
          <Card.Body>
            <VStack gap={4} py={8}>
              <AlertTriangle size={48} color="var(--chakra-colors-gray-400)" />
              <VStack gap={2}>
                <Text
                  fontSize="lg"
                  fontWeight="medium"
                  textAlign={getTextAlign()}
                >
                  لا توجد تنبيهات
                </Text>
                <Text color="gray.600" textAlign={getTextAlign()}>
                  لم يتم العثور على تنبيهات تطابق المعايير المحددة
                </Text>
              </VStack>
            </VStack>
          </Card.Body>
        </Card.Root>
      )}

      {/* Alert Detail Dialog */}
      <DialogRoot open={isOpen} onOpenChange={({ open }) => setIsOpen(open)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle textAlign={getTextAlign()}>تفاصيل التنبيه</DialogTitle>
          </DialogHeader>
          <DialogCloseTrigger />
          <DialogBody pb={6}>
            {selectedAlert && (
              <VStack gap={4} align="stretch">
                {/* Alert Header */}
                <Flex justify="space-between" align="start" gap={4}>
                  <VStack align="start" gap={2} flex="1">
                    <HStack gap={2}>
                      <Box
                        color={`${getSeverityColor(
                          selectedAlert.severity,
                        )}.500`}
                      >
                        {getSeverityIcon(selectedAlert.severity)}
                      </Box>
                      <Text
                        fontSize="lg"
                        fontWeight="bold"
                        textAlign={getTextAlign()}
                      >
                        {selectedAlert.title}
                      </Text>
                    </HStack>
                    <HStack gap={2}>
                      <Badge
                        colorScheme={getSeverityColor(selectedAlert.severity)}
                      >
                        {getSeverityLabel(selectedAlert.severity)}
                      </Badge>
                      {selectedAlert.detection && (
                        <Badge variant="outline">
                          {getDetectionTypeLabel(
                            selectedAlert.detection.detection_type,
                          )}
                        </Badge>
                      )}
                      {selectedAlert.acknowledged_at && (
                        <Badge colorScheme="green">مقروء</Badge>
                      )}
                    </HStack>
                  </VStack>
                </Flex>

                {/* Alert Description */}
                <Box>
                  <Text
                    fontSize="sm"
                    color="gray.500"
                    mb={2}
                    textAlign={getTextAlign()}
                  >
                    الوصف
                  </Text>
                  <Text textAlign={getTextAlign()}>
                    {selectedAlert.description}
                  </Text>
                </Box>

                {/* Alert Details */}
                <Grid templateColumns="1fr 1fr" gap={4}>
                  <VStack align="start" gap={2}>
                    <Text
                      fontSize="sm"
                      color="gray.500"
                      textAlign={getTextAlign()}
                    >
                      تاريخ الإنشاء
                    </Text>
                    <Text fontWeight="medium" textAlign={getTextAlign()}>
                      {new Date(selectedAlert.created_at).toLocaleString(
                        "ar-SA",
                      )}
                    </Text>
                  </VStack>
                  {selectedAlert.acknowledged_at && (
                    <VStack align="start" gap={2}>
                      <Text
                        fontSize="sm"
                        color="gray.500"
                        textAlign={getTextAlign()}
                      >
                        تاريخ الإقرار
                      </Text>
                      <Text fontWeight="medium" textAlign={getTextAlign()}>
                        {new Date(selectedAlert.acknowledged_at).toLocaleString(
                          "ar-SA",
                        )}
                      </Text>
                    </VStack>
                  )}
                  {selectedAlert.acknowledged_by && (
                    <VStack align="start" gap={2}>
                      <Text
                        fontSize="sm"
                        color="gray.500"
                        textAlign={getTextAlign()}
                      >
                        تم الإقرار بواسطة
                      </Text>
                      <Text fontWeight="medium" textAlign={getTextAlign()}>
                        {selectedAlert.acknowledged_by}
                      </Text>
                    </VStack>
                  )}
                  {selectedAlert.action_taken && (
                    <VStack align="start" gap={2}>
                      <Text
                        fontSize="sm"
                        color="gray.500"
                        textAlign={getTextAlign()}
                      >
                        الإجراء المتخذ
                      </Text>
                      <Text fontWeight="medium" textAlign={getTextAlign()}>
                        {selectedAlert.action_taken}
                      </Text>
                    </VStack>
                  )}
                </Grid>

                {/* Detection Details */}
                {selectedAlert.detection && (
                  <Box>
                    <Text
                      fontSize="sm"
                      color="gray.500"
                      mb={2}
                      textAlign={getTextAlign()}
                    >
                      تفاصيل الاكتشاف
                    </Text>
                    <Card.Root size="sm">
                      <Card.Body>
                        <Grid templateColumns="1fr 1fr" gap={3}>
                          <VStack align="start" gap={1}>
                            <Text
                              fontSize="xs"
                              color="gray.500"
                              textAlign={getTextAlign()}
                            >
                              الكاميرا
                            </Text>
                            <Text
                              fontSize="sm"
                              fontWeight="medium"
                              textAlign={getTextAlign()}
                            >
                              {selectedAlert.detection.camera_id}
                            </Text>
                          </VStack>
                          <VStack align="start" gap={1}>
                            <Text
                              fontSize="xs"
                              color="gray.500"
                              textAlign={getTextAlign()}
                            >
                              درجة الثقة
                            </Text>
                            <Text
                              fontSize="sm"
                              fontWeight="medium"
                              textAlign={getTextAlign()}
                            >
                              {(
                                selectedAlert.detection.confidence_score * 100
                              ).toFixed(1)}
                              %
                            </Text>
                          </VStack>
                        </Grid>
                      </Card.Body>
                    </Card.Root>
                  </Box>
                )}

                {/* Acknowledgment Note */}
                {selectedAlert.acknowledgment_note && (
                  <Box>
                    <Text
                      fontSize="sm"
                      color="gray.500"
                      mb={2}
                      textAlign={getTextAlign()}
                    >
                      ملاحظة الإقرار
                    </Text>
                    <Box bg="gray.50" p={3} borderRadius="md">
                      <Text fontSize="sm" textAlign={getTextAlign()}>
                        {selectedAlert.acknowledgment_note}
                      </Text>
                    </Box>
                  </Box>
                )}

                {/* Acknowledgment Section */}
                {!selectedAlert.acknowledged_at && (
                  <Box>
                    <Text
                      fontSize="sm"
                      color="gray.500"
                      mb={2}
                      textAlign={getTextAlign()}
                    >
                      إقرار التنبيه
                    </Text>
                    <VStack gap={3} align="stretch">
                      <Textarea
                        placeholder="أضف ملاحظة حول الإجراء المتخذ (اختياري)..."
                        value={acknowledgmentNote}
                        onChange={(e) => setAcknowledgmentNote(e.target.value)}
                        rows={3}
                      />
                      <HStack gap={3}>
                        <Button
                          colorScheme="green"
                          onClick={() =>
                            handleAcknowledgeAlert(selectedAlert.id)
                          }
                          loading={acknowledgeAlertMutation.isPending}
                        >
                          <Check size={16} />
                          إقرار التنبيه
                        </Button>
                        <Button variant="outline" onClick={closeAlertModal}>
                          إلغاء
                        </Button>
                      </HStack>
                    </VStack>
                  </Box>
                )}
              </VStack>
            )}
          </DialogBody>
        </DialogContent>
      </DialogRoot>
    </VStack>
  )
}
