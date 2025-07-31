import {
  Badge,
  Box,
  Card,
  HStack,
  Heading,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useCallback } from "react"
import {
  MapContainer,
  Marker,
  Popup,
  TileLayer,
  useMapEvents,
} from "react-leaflet"

import type { AccidentPublic, AccidentsPublic } from "../../client"
import { mapUrl } from "../../config/environment"
import { useRTL } from "../../hooks/useRTL"
import {
  accidentIcon,
  addModeIcon,
  selectedAccidentIcon,
  selectedPositionIcon,
} from "./AccidentMarker"

interface AccidentMapProps {
  accidents?: AccidentsPublic
  selectedPosition: { lat: number; lng: number }
  setSelectedPosition: (position: { lat: number; lng: number }) => void
  onAccidentSelect?: (accident: AccidentPublic) => void
  isAddMode?: boolean
  onMapClick?: (position: { lat: number; lng: number }) => void
  selectedAccidentId?: string | number
  onClearSelection?: () => void
}

const AccidentMap = ({
  accidents,
  selectedPosition,
  setSelectedPosition,
  onAccidentSelect,
  isAddMode = false,
  onMapClick,
  selectedAccidentId,
  onClearSelection,
}: AccidentMapProps) => {
  const { getTextAlign } = useRTL()

  // Utility function to format status in Arabic
  const getStatusInArabic = (status: string) => {
    const statusMap: Record<string, string> = {
      pending: "قيد المعالجة",
      resolved: "تم الحل",
      in_progress: "جاري العمل",
      cancelled: "ملغي",
    }
    return statusMap[status] || status
  }

  // Utility function to get status color
  const getStatusColor = (status: string) => {
    const colorMap: Record<string, string> = {
      pending: "yellow",
      resolved: "green",
      in_progress: "blue",
      cancelled: "red",
    }
    return colorMap[status] || "gray"
  }

  // Utility function to format date
  const formatDate = (dateString: string) => {
    const date = new Date(dateString)
    return date.toLocaleString("ar-JO", {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    })
  }

  const getSelectedPositionIcon = () => {
    if (isAddMode) {
      return addModeIcon
    }
    return selectedPositionIcon
  }

  const getAccidentIcon = (accident: AccidentPublic) => {
    if (selectedAccidentId && accident.id === selectedAccidentId) {
      return selectedAccidentIcon
    }
    return accidentIcon
  }

  const LocationSelector = useCallback(() => {
    useMapEvents({
      click(e) {
        const position = {
          lat: e.latlng.lat,
          lng: e.latlng.lng,
        }
        setSelectedPosition(position)

        // Clear selected accident when clicking on empty area
        if (!isAddMode && onClearSelection) {
          onClearSelection()
        }

        // If in add mode, trigger the add dialog
        if (isAddMode && onMapClick) {
          onMapClick(position)
        }
      },
    })
    return null
  }, [setSelectedPosition, isAddMode, onMapClick, onClearSelection])

  const handleAccidentClick = (accident: AccidentPublic) => {
    setSelectedPosition({
      lat: accident.latitude,
      lng: accident.longitude,
    })
    onAccidentSelect?.(accident)
  }

  return (
    <VStack align="stretch" gap={4}>
      <Card.Root>
        <Card.Body>
          <Heading size="md" mb={2} textAlign={getTextAlign()}>
            خريطة الحوادث المرورية
          </Heading>
          <Text color="gray.600" fontSize="sm" textAlign={getTextAlign()}>
            {isAddMode
              ? "انقر على أي نقطة في الخريطة لإضافة حادث جديد في ذلك الموقع - الأيقونة الخضراء تشير للموقع المحدد. انقر على أي علامة لعرض التفاصيل في نافذة منبثقة."
              : "انقر على أي نقطة في الخريطة لتحديد موقع أو انقر على علامة حادث لعرض التفاصيل - الأيقونة الزرقاء تشير للموقع المحدد. انقر على أي علامة لعرض معلومات مفصلة."}
          </Text>
        </Card.Body>
      </Card.Root>

      <Card.Root>
        <Card.Body p={0}>
          <Box h="600px" w="100%" borderRadius="md" overflow="hidden">
            <MapContainer
              center={[selectedPosition.lat, selectedPosition.lng]}
              zoom={13}
              style={{ height: "100%", width: "100%" }}
            >
              <LocationSelector />

              {/* Custom Popup Styles */}
              <style>
                {`
                  .leaflet-popup-content-wrapper {
                    border-radius: 8px;
                    box-shadow: 0 10px 25px rgba(0, 0, 0, 0.1);
                    border: 1px solid #e2e8f0;
                  }
                  .leaflet-popup-content {
                    margin: 0;
                    font-family: 'Cairo', 'Tajawal', sans-serif;
                  }
                  .leaflet-popup-tip {
                    background: white;
                    border: 1px solid #e2e8f0;
                  }
                  .leaflet-popup-close-button {
                    font-size: 18px;
                    padding: 4px 8px;
                    color: #718096;
                  }
                `}
              </style>

              {/* Selected Position Marker */}
              <Marker
                position={[selectedPosition.lat, selectedPosition.lng]}
                icon={getSelectedPositionIcon()}
              >
                <Popup>
                  <Box dir="rtl" p={2} minW="200px">
                    <VStack align="stretch" gap={2}>
                      <Heading
                        size="sm"
                        color={isAddMode ? "green.600" : "blue.600"}
                      >
                        {isAddMode
                          ? "🎯 موقع الحادث الجديد"
                          : "📍 الموقع المحدد"}
                      </Heading>
                      <Box>
                        <Text
                          fontSize="sm"
                          fontWeight="medium"
                          color="gray.700"
                        >
                          الإحداثيات:
                        </Text>
                        <Text
                          fontSize="sm"
                          color="gray.600"
                          fontFamily="monospace"
                        >
                          {selectedPosition.lat.toFixed(6)},{" "}
                          {selectedPosition.lng.toFixed(6)}
                        </Text>
                      </Box>
                      {isAddMode && (
                        <Box
                          borderTop="1px solid"
                          borderColor="gray.200"
                          pt={2}
                        >
                          <Text
                            fontSize="xs"
                            color="green.500"
                            textAlign="center"
                          >
                            سيتم إنشاء الحادث في هذا الموقع
                          </Text>
                        </Box>
                      )}
                    </VStack>
                  </Box>
                </Popup>
              </Marker>

              {/* Tile Layer */}
              <TileLayer url={`${mapUrl}/tile/{z}/{x}/{y}.png`} />

              {/* Accident Markers */}
              {accidents?.data?.map((accident) => (
                <Marker
                  key={accident.id}
                  position={[accident.latitude, accident.longitude]}
                  icon={getAccidentIcon(accident)}
                  eventHandlers={{
                    click: () => handleAccidentClick(accident),
                  }}
                >
                  <Popup>
                    <Box dir="rtl" p={2} minW="280px" maxW="320px">
                      <VStack align="stretch" gap={3}>
                        {/* Header */}
                        <HStack justify="space-between" align="flex-start">
                          <VStack align="start" gap={0}>
                            <Heading size="sm" color="blue.600">
                              حادث #{accident.number_accident}
                            </Heading>
                            <Text fontSize="xs" color="gray.500">
                              {formatDate(accident.created_at)}
                            </Text>
                          </VStack>
                          <Badge
                            colorScheme={getStatusColor(accident.status)}
                            size="sm"
                          >
                            {getStatusInArabic(accident.status)}
                          </Badge>
                        </HStack>

                        {/* Location */}
                        {(accident.city || accident.road_name) && (
                          <Box>
                            <Text
                              fontSize="sm"
                              fontWeight="medium"
                              color="gray.700"
                            >
                              📍 الموقع
                            </Text>
                            {accident.city && (
                              <Text fontSize="sm" color="gray.600">
                                المدينة: {accident.city}
                              </Text>
                            )}
                            {accident.road_name && (
                              <Text fontSize="sm" color="gray.600">
                                الطريق: {accident.road_name}
                              </Text>
                            )}
                          </Box>
                        )}

                        {/* Casualties */}
                        {(accident.number_vehicles ||
                          accident.number_injury ||
                          accident.number_death) && (
                          <Box>
                            <Text
                              fontSize="sm"
                              fontWeight="medium"
                              color="gray.700"
                            >
                              📊 الإحصائيات
                            </Text>
                            <VStack align="stretch" gap={1}>
                              {accident.number_vehicles && (
                                <HStack justify="space-between">
                                  <Text fontSize="sm" color="gray.600">
                                    عدد المركبات:
                                  </Text>
                                  <Badge colorScheme="blue" size="sm">
                                    {accident.number_vehicles}
                                  </Badge>
                                </HStack>
                              )}
                              {accident.number_injury && (
                                <HStack justify="space-between">
                                  <Text fontSize="sm" color="gray.600">
                                    عدد المصابين:
                                  </Text>
                                  <Badge colorScheme="orange" size="sm">
                                    {accident.number_injury}
                                  </Badge>
                                </HStack>
                              )}
                              {accident.number_death && (
                                <HStack justify="space-between">
                                  <Text fontSize="sm" color="gray.600">
                                    عدد الوفيات:
                                  </Text>
                                  <Badge colorScheme="red" size="sm">
                                    {accident.number_death}
                                  </Badge>
                                </HStack>
                              )}
                            </VStack>
                          </Box>
                        )}

                        {/* Contact Info */}
                        {(accident.name_caller || accident.phone_caller) && (
                          <Box>
                            <Text
                              fontSize="sm"
                              fontWeight="medium"
                              color="gray.700"
                            >
                              📞 معلومات المتصل
                            </Text>
                            {accident.name_caller && (
                              <Text fontSize="sm" color="gray.600">
                                الاسم: {accident.name_caller}
                              </Text>
                            )}
                            {accident.phone_caller && (
                              <Text fontSize="sm" color="gray.600">
                                الهاتف: {accident.phone_caller}
                              </Text>
                            )}
                          </Box>
                        )}

                        {/* Description */}
                        {accident.description && (
                          <Box>
                            <Text
                              fontSize="sm"
                              fontWeight="medium"
                              color="gray.700"
                            >
                              📝 الوصف
                            </Text>
                            <Text
                              fontSize="sm"
                              color="gray.600"
                              css={{
                                display: "-webkit-box",
                                WebkitLineClamp: 3,
                                WebkitBoxOrient: "vertical",
                                overflow: "hidden",
                                textOverflow: "ellipsis",
                              }}
                            >
                              {accident.description}
                            </Text>
                          </Box>
                        )}

                        {/* Responder Info */}
                        {(accident.responser_name ||
                          accident.responser_phone) && (
                          <Box>
                            <Text
                              fontSize="sm"
                              fontWeight="medium"
                              color="gray.700"
                            >
                              🚑 معلومات المستجيب
                            </Text>
                            {accident.responser_name && (
                              <Text fontSize="sm" color="gray.600">
                                الاسم: {accident.responser_name}
                              </Text>
                            )}
                            {accident.responser_phone && (
                              <Text fontSize="sm" color="gray.600">
                                الهاتف: {accident.responser_phone}
                              </Text>
                            )}
                          </Box>
                        )}

                        {/* CAD Number */}
                        {accident.cad_number && (
                          <Box>
                            <Text
                              fontSize="sm"
                              fontWeight="medium"
                              color="gray.700"
                            >
                              🔢 رقم CAD
                            </Text>
                            <Text
                              fontSize="sm"
                              color="gray.600"
                              fontFamily="monospace"
                            >
                              {accident.cad_number}
                            </Text>
                          </Box>
                        )}

                        {/* Action hint */}
                        <Box
                          borderTop="1px solid"
                          borderColor="gray.200"
                          pt={2}
                        >
                          <Text
                            fontSize="xs"
                            color="blue.500"
                            textAlign="center"
                          >
                            انقر على العلامة لتحديد الحادث
                          </Text>
                        </Box>
                      </VStack>
                    </Box>
                  </Popup>
                </Marker>
              ))}
            </MapContainer>
          </Box>
        </Card.Body>
      </Card.Root>

      <Card.Root>
        <Card.Body>
          <VStack align="stretch" gap={3}>
            <Heading size="sm" textAlign={getTextAlign()}>
              إحصائيات الخريطة
            </Heading>
            <Box>
              <Text fontSize="sm" color="gray.600">
                إجمالي الحوادث المعروضة: {accidents?.data?.length || 0}
              </Text>
              <Text fontSize="sm" color="gray.600">
                الموقع المحدد: {selectedPosition.lat.toFixed(6)},{" "}
                {selectedPosition.lng.toFixed(6)}
              </Text>
              {selectedAccidentId && (
                <Text fontSize="sm" color="blue.600" fontWeight="medium">
                  الحادث المحدد: #{selectedAccidentId}
                </Text>
              )}
            </Box>
          </VStack>
        </Card.Body>
      </Card.Root>

      <Card.Root>
        <Card.Body>
          <VStack align="stretch" gap={3}>
            <Heading size="sm" textAlign={getTextAlign()}>
              دليل الأيقونات
            </Heading>
            <VStack align="stretch" gap={2}>
              <Box display="flex" alignItems="center" gap={3}>
                <Box w="24px" h="24px" bg="red.500" borderRadius="50%" />
                <Text fontSize="sm" color="gray.600">
                  حادث مروري موجود
                </Text>
              </Box>
              <Box display="flex" alignItems="center" gap={3}>
                <Box
                  w="24px"
                  h="24px"
                  bg="red.500"
                  borderRadius="50%"
                  border="3px solid"
                  borderColor="yellow.400"
                />
                <Text fontSize="sm" color="gray.600">
                  حادث محدد (مُبرز)
                </Text>
              </Box>
              <Box display="flex" alignItems="center" gap={3}>
                <Box w="24px" h="24px" bg="blue.500" borderRadius="50%" />
                <Text fontSize="sm" color="gray.600">
                  {isAddMode ? "موقع الإضافة الجديد" : "الموقع المحدد"}
                </Text>
              </Box>
              {isAddMode && (
                <Box display="flex" alignItems="center" gap={3}>
                  <Box
                    w="24px"
                    h="24px"
                    bg="green.500"
                    borderRadius="50%"
                    position="relative"
                  >
                    <Box
                      position="absolute"
                      top="50%"
                      left="50%"
                      transform="translate(-50%, -50%)"
                      color="white"
                      fontSize="16px"
                      fontWeight="bold"
                    >
                      +
                    </Box>
                  </Box>
                  <Text fontSize="sm" color="gray.600">
                    وضع إضافة حادث جديد
                  </Text>
                </Box>
              )}

              {/* Popup information */}
              <Box borderTop="1px solid" borderColor="gray.200" pt={2}>
                <Text
                  fontSize="xs"
                  color="blue.500"
                  textAlign={getTextAlign()}
                  fontWeight="medium"
                >
                  💡 انقر على أي علامة لعرض نافذة معلومات مفصلة
                </Text>
              </Box>
            </VStack>
          </VStack>
        </Card.Body>
      </Card.Root>
    </VStack>
  )
}

export default AccidentMap
