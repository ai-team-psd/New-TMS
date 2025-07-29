import {
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
  DialogHeader,
  DialogRoot,
  DialogTitle,
} from "@/components/ui/dialog"
import { InputGroup } from "@/components/ui/input-group"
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
  Image,
  Input,
  NativeSelect,
  Spinner,
  Table,
  Text,
  VStack,
} from "@chakra-ui/react"
import { Camera, Download, Eye, Search, Target, Zap } from "lucide-react"
import type React from "react"
import { useState } from "react"

interface DetectionFilters {
  detection_type?: string
  camera_id?: string
  min_confidence?: number
  start_date?: string
  end_date?: string
  search?: string
}

export const AIDetections = () => {
  const { useDetections } = useAISurveillance()
  const { getTextAlign } = useRTL()
  const [filters, setFilters] = useState<DetectionFilters>({})
  const [selectedDetection, setSelectedDetection] = useState<any>(null)
  const [isOpen, setIsOpen] = useState(false)
  const [viewMode, setViewMode] = useState<"grid" | "table">("grid")

  const {
    data: detectionsData,
    isLoading,
    error,
  } = useDetections(filters as any)

  const handleFilterChange = (
    key: keyof DetectionFilters,
    value: string | number,
  ) => {
    setFilters((prev) => ({
      ...prev,
      [key]: value || undefined,
    }))
  }

  const clearFilters = () => {
    setFilters({})
  }

  const openDetectionModal = (detection: any) => {
    setSelectedDetection(detection)
    setIsOpen(true)
  }

  const getDetectionTypeColor = (type: string) => {
    const colors: Record<string, string> = {
      person: "blue",
      vehicle: "green",
      object: "purple",
      face: "orange",
      license_plate: "cyan",
      anomaly: "red",
      crowd: "yellow",
      fire: "red",
      weapon: "red",
      accident: "red",
    }
    return colors[type] || "gray"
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
            خطأ في تحميل البيانات. فشل في تحميل الاكتشافات.
          </Text>
        </Card.Body>
      </Card.Root>
    )
  }

  return (
    <VStack gap={6} align="stretch">
      {/* Header & Controls */}
      <Flex justify="space-between" align="center" wrap="wrap" gap={4}>
        <Box>
          <Heading size="lg" textAlign={getTextAlign()}>
            اكتشافات الذكاء الاصطناعي
          </Heading>
          <Text color="gray.600" textAlign={getTextAlign()}>
            سجل جميع الاكتشافات والتعرف الآلي
          </Text>
        </Box>
        <HStack gap={3}>
          <Button
            variant={viewMode === "grid" ? "solid" : "outline"}
            size="sm"
            onClick={() => setViewMode("grid")}
          >
            شبكة
          </Button>
          <Button
            variant={viewMode === "table" ? "solid" : "outline"}
            size="sm"
            onClick={() => setViewMode("table")}
          >
            جدول
          </Button>
          <Button colorScheme="green" size="sm">
            <Download size={16} />
            تصدير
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
                  placeholder="البحث في الاكتشافات..."
                  value={filters.search || ""}
                  onChange={(e) => handleFilterChange("search", e.target.value)}
                />
              </InputGroup>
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
            <Box>
              <Text fontSize="sm" mb={2} textAlign={getTextAlign()}>
                الحد الأدنى للثقة
              </Text>
              <Input
                type="number"
                placeholder="0.8"
                min="0"
                max="1"
                step="0.1"
                value={filters.min_confidence || ""}
                onChange={(e) =>
                  handleFilterChange(
                    "min_confidence",
                    Number.parseFloat(e.target.value),
                  )
                }
              />
            </Box>
            <Box>
              <Text fontSize="sm" mb={2} textAlign={getTextAlign()}>
                الكاميرا
              </Text>
              <Input
                placeholder="معرف الكاميرا"
                value={filters.camera_id || ""}
                onChange={(e) =>
                  handleFilterChange("camera_id", e.target.value)
                }
              />
            </Box>
          </Grid>
          <HStack gap={3} mt={4}>
            <Button size="sm" onClick={clearFilters}>
              مسح المرشحات
            </Button>
            <Text fontSize="sm" color="gray.600">
              {(detectionsData as any)?.total || 0} اكتشاف
            </Text>
          </HStack>
        </Card.Body>
      </Card.Root>

      {/* Content */}
      {isLoading ? (
        <Flex justify="center" p={8}>
          <Spinner size="lg" />
        </Flex>
      ) : detectionsData?.data && detectionsData.data.length > 0 ? (
        viewMode === "grid" ? (
          <Grid templateColumns="repeat(auto-fill, minmax(350px, 1fr))" gap={6}>
            {detectionsData.data.map((detection: any) => (
              <Card.Root
                key={detection.id}
                cursor="pointer"
                onClick={() => openDetectionModal(detection)}
              >
                <Card.Body>
                  <VStack align="stretch" gap={3}>
                    {/* Detection Header */}
                    <Flex justify="space-between" align="start">
                      <HStack gap={2}>
                        <Target size={20} />
                        <VStack align="start" gap={0}>
                          <Text fontWeight="medium" textAlign={getTextAlign()}>
                            {getDetectionTypeLabel(detection.detection_type)}
                          </Text>
                          <Text
                            fontSize="xs"
                            color="gray.500"
                            textAlign={getTextAlign()}
                          >
                            {new Date(detection.created_at).toLocaleString(
                              "ar-SA",
                            )}
                          </Text>
                        </VStack>
                      </HStack>
                      <Badge
                        colorScheme={getDetectionTypeColor(
                          detection.detection_type,
                        )}
                        size="sm"
                      >
                        {(detection.confidence_score * 100).toFixed(1)}%
                      </Badge>
                    </Flex>

                    {/* Detection Image */}
                    {detection.image_path && (
                      <Box
                        borderRadius="md"
                        overflow="hidden"
                        bg="gray.100"
                        h="150px"
                      >
                        <Image
                          src={detection.image_path}
                          alt="Detection"
                          w="full"
                          h="full"
                          objectFit="cover"
                          onError={(e) => {
                            const target = e.target as HTMLImageElement
                            target.style.display = "none"
                            const parent = target.parentElement
                            if (parent) {
                              parent.innerHTML = `
                                <div style="display: flex; align-items: center; justify-content: center; height: 100%; color: var(--chakra-colors-gray-400);">
                                  <svg width="32" height="32" viewBox="0 0 24 24" fill="currentColor">
                                    <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/>
                                    <circle cx="12" cy="12" r="3"/>
                                  </svg>
                                </div>
                              `
                            }
                          }}
                        />
                      </Box>
                    )}

                    {/* Detection Info */}
                    <Grid templateColumns="1fr 1fr" gap={3}>
                      <VStack align="start" gap={1}>
                        <HStack gap={1}>
                          <Camera size={14} />
                          <Text
                            fontSize="xs"
                            color="gray.500"
                            textAlign={getTextAlign()}
                          >
                            الكاميرا
                          </Text>
                        </HStack>
                        <Text
                          fontSize="sm"
                          fontWeight="medium"
                          textAlign={getTextAlign()}
                        >
                          {detection.camera_id}
                        </Text>
                      </VStack>
                      <VStack align="start" gap={1}>
                        <HStack gap={1}>
                          <Zap size={14} />
                          <Text
                            fontSize="xs"
                            color="gray.500"
                            textAlign={getTextAlign()}
                          >
                            الثقة
                          </Text>
                        </HStack>
                        <Text
                          fontSize="sm"
                          fontWeight="medium"
                          textAlign={getTextAlign()}
                        >
                          {(detection.confidence_score * 100).toFixed(1)}%
                        </Text>
                      </VStack>
                    </Grid>

                    {/* Bounding Box Info */}
                    {detection.bounding_box && (
                      <Text
                        fontSize="xs"
                        color="gray.600"
                        textAlign={getTextAlign()}
                      >
                        المنطقة: {JSON.stringify(detection.bounding_box)}
                      </Text>
                    )}
                  </VStack>
                </Card.Body>
              </Card.Root>
            ))}
          </Grid>
        ) : (
          <Card.Root>
            <Card.Body p={0}>
              <Table.Root>
                <Table.Header>
                  <Table.Row>
                    <Table.ColumnHeader textAlign="right">
                      النوع
                    </Table.ColumnHeader>
                    <Table.ColumnHeader textAlign="right">
                      الكاميرا
                    </Table.ColumnHeader>
                    <Table.ColumnHeader textAlign="right">
                      الثقة
                    </Table.ColumnHeader>
                    <Table.ColumnHeader textAlign="right">
                      التاريخ
                    </Table.ColumnHeader>
                    <Table.ColumnHeader textAlign="right">
                      الإجراءات
                    </Table.ColumnHeader>
                  </Table.Row>
                </Table.Header>
                <Table.Body>
                  {detectionsData.data?.map((detection: any) => (
                    <Table.Row key={detection.id}>
                      <Table.Cell>
                        <HStack gap={2}>
                          <Badge
                            colorScheme={getDetectionTypeColor(
                              detection.detection_type,
                            )}
                            size="sm"
                          >
                            {getDetectionTypeLabel(detection.detection_type)}
                          </Badge>
                        </HStack>
                      </Table.Cell>
                      <Table.Cell>
                        <Text textAlign="right">{detection.camera_id}</Text>
                      </Table.Cell>
                      <Table.Cell>
                        <Text textAlign="right">
                          {(detection.confidence_score * 100).toFixed(1)}%
                        </Text>
                      </Table.Cell>
                      <Table.Cell>
                        <Text textAlign="right">
                          {new Date(detection.created_at).toLocaleString(
                            "ar-SA",
                          )}
                        </Text>
                      </Table.Cell>
                      <Table.Cell>
                        <IconButton
                          size="sm"
                          variant="ghost"
                          onClick={() => openDetectionModal(detection)}
                          aria-label="عرض التفاصيل"
                        >
                          <Eye size={16} />
                        </IconButton>
                      </Table.Cell>
                    </Table.Row>
                  ))}
                </Table.Body>
              </Table.Root>
            </Card.Body>
          </Card.Root>
        )
      ) : (
        <Card.Root>
          <Card.Body>
            <VStack gap={4} py={8}>
              <Target size={48} color="var(--chakra-colors-gray-400)" />
              <VStack gap={2}>
                <Text
                  fontSize="lg"
                  fontWeight="medium"
                  textAlign={getTextAlign()}
                >
                  لا توجد اكتشافات
                </Text>
                <Text color="gray.600" textAlign={getTextAlign()}>
                  لم يتم العثور على اكتشافات تطابق المعايير المحددة
                </Text>
              </VStack>
            </VStack>
          </Card.Body>
        </Card.Root>
      )}

      {/* Detection Detail Dialog */}
      <DialogRoot open={isOpen} onOpenChange={({ open }) => setIsOpen(open)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle textAlign={getTextAlign()}>
              تفاصيل الاكتشاف
            </DialogTitle>
          </DialogHeader>
          <DialogCloseTrigger />
          <DialogBody pb={6}>
            {selectedDetection && (
              <VStack gap={4} align="stretch">
                {/* Detection Image */}
                {selectedDetection.image_path && (
                  <Box borderRadius="md" overflow="hidden" bg="gray.100">
                    <Image
                      src={selectedDetection.image_path}
                      alt="Detection"
                      w="full"
                      maxH="300px"
                      objectFit="contain"
                    />
                  </Box>
                )}

                {/* Detection Details */}
                <Grid templateColumns="1fr 1fr" gap={4}>
                  <VStack align="start" gap={2}>
                    <Text
                      fontSize="sm"
                      color="gray.500"
                      textAlign={getTextAlign()}
                    >
                      نوع الاكتشاف
                    </Text>
                    <Badge
                      colorScheme={getDetectionTypeColor(
                        selectedDetection.detection_type,
                      )}
                    >
                      {getDetectionTypeLabel(selectedDetection.detection_type)}
                    </Badge>
                  </VStack>
                  <VStack align="start" gap={2}>
                    <Text
                      fontSize="sm"
                      color="gray.500"
                      textAlign={getTextAlign()}
                    >
                      درجة الثقة
                    </Text>
                    <Text fontWeight="medium" textAlign={getTextAlign()}>
                      {(selectedDetection.confidence_score * 100).toFixed(2)}%
                    </Text>
                  </VStack>
                  <VStack align="start" gap={2}>
                    <Text
                      fontSize="sm"
                      color="gray.500"
                      textAlign={getTextAlign()}
                    >
                      الكاميرا
                    </Text>
                    <Text fontWeight="medium" textAlign={getTextAlign()}>
                      {selectedDetection.camera_id}
                    </Text>
                  </VStack>
                  <VStack align="start" gap={2}>
                    <Text
                      fontSize="sm"
                      color="gray.500"
                      textAlign={getTextAlign()}
                    >
                      التاريخ والوقت
                    </Text>
                    <Text fontWeight="medium" textAlign={getTextAlign()}>
                      {new Date(selectedDetection.created_at).toLocaleString(
                        "ar-SA",
                      )}
                    </Text>
                  </VStack>
                </Grid>

                {/* Bounding Box */}
                {selectedDetection.bounding_box && (
                  <VStack align="start" gap={2}>
                    <Text
                      fontSize="sm"
                      color="gray.500"
                      textAlign={getTextAlign()}
                    >
                      إحداثيات المنطقة
                    </Text>
                    <Box bg="gray.50" p={3} borderRadius="md" w="full">
                      <Text
                        fontFamily="mono"
                        fontSize="sm"
                        textAlign={getTextAlign()}
                      >
                        {JSON.stringify(
                          selectedDetection.bounding_box,
                          null,
                          2,
                        )}
                      </Text>
                    </Box>
                  </VStack>
                )}

                {/* Metadata */}
                {selectedDetection.detection_metadata && (
                  <VStack align="start" gap={2}>
                    <Text
                      fontSize="sm"
                      color="gray.500"
                      textAlign={getTextAlign()}
                    >
                      بيانات إضافية
                    </Text>
                    <Box bg="gray.50" p={3} borderRadius="md" w="full">
                      <Text
                        fontFamily="mono"
                        fontSize="sm"
                        textAlign={getTextAlign()}
                      >
                        {JSON.stringify(
                          selectedDetection.detection_metadata,
                          null,
                          2,
                        )}
                      </Text>
                    </Box>
                  </VStack>
                )}
              </VStack>
            )}
          </DialogBody>
        </DialogContent>
      </DialogRoot>
    </VStack>
  )
}
