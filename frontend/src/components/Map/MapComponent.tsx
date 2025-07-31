import { useAccidents } from "@/hooks/useAccidents"
import { useCameras } from "@/hooks/useCamers"
import { useHistoryRoads } from "@/hooks/useHistoryRoads"
import { decodePolyline, getTrafficLevel } from "@/utils"
import { mapUrl } from "../../config/environment"

import L from "leaflet"
import "leaflet/dist/leaflet.css"
import { useEffect } from "react"
import {
  MapContainer,
  Marker,
  Polyline,
  Popup,
  TileLayer,
  useMap,
} from "react-leaflet"
import { accidentIcon } from "../Accidents/AccidentMarker"
import { customIcon } from "./CustomMarker"
import TrafficLegend from "./TrafficLegend"

export { accidentIcon } from "@/components/Accidents/AccidentMarker"

// Create maintenance icon (commented out as unused)
/*
const maintenanceIcon = new L.Icon({
  iconUrl: `data:image/svg+xml;base64,${btoa(`
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="#f59e0b" width="32" height="32">
      <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>
      <path d="M9 11h6v2H9z" fill="white"/>
      <path d="M11 9h2v6h-2z" fill="white"/>
    </svg>
  `)}`,
  iconSize: [32, 32],
  iconAnchor: [16, 32],
  popupAnchor: [0, -32],
})
*/

interface MapComponentProps {
  height?: string
  setShowChart: (showChart: boolean) => void
  setCamNumber: (camNumber: number) => void
  stateFilter: string
  position: {
    lat: number
    lng: number
  }
  zoom: number
  onRoadClick?: (roadId: string, roadName: string) => void
}

// Enhanced traffic level calculation that handles both legacy and new formats
interface TrafficLevel {
  color: string
  level: "free" | "light" | "moderate" | "heavy" | "very_heavy"
  description: string
  weight: number
}

/**
 * Extract delay percentage from traffic_conditions string
 * Format: "Traffic Level: TrafficLevel.SEVERE (Delay: 205.2%)"
 */
const extractDelayPercentage = (trafficConditions: string): number => {
  try {
    if (
      trafficConditions.includes("Delay: ") &&
      trafficConditions.includes("%")
    ) {
      const start = trafficConditions.indexOf("Delay: ") + 7
      const end = trafficConditions.indexOf("%", start)
      const delayStr = trafficConditions.substring(start, end)
      return Number.parseFloat(delayStr)
    }
  } catch (error) {
    console.warn("Error extracting delay percentage:", error)
  }
  return 0.0
}

/**
 * Extract traffic level from traffic_conditions string
 * Format: "Traffic Level: TrafficLevel.SEVERE (Delay: 205.2%)"
 */
const extractTrafficLevel = (trafficConditions: string): string => {
  try {
    if (trafficConditions.includes("Traffic Level: ")) {
      const start = trafficConditions.indexOf("Traffic Level: ") + 15
      let end = trafficConditions.indexOf(" ", start)
      if (end === -1) {
        end = trafficConditions.indexOf("(", start)
      }
      if (end === -1) {
        end = trafficConditions.length
      }
      const level = trafficConditions.substring(start, end).trim()
      // Remove "TrafficLevel." prefix if present
      return level.replace("TrafficLevel.", "")
    }
  } catch (error) {
    console.warn("Error extracting traffic level:", error)
  }
  return "UNKNOWN"
}

/**
 * Get traffic level based on delay percentage (new format)
 */
const getTrafficLevelFromPercentage = (
  delayPercentage: number,
): TrafficLevel => {
  if (delayPercentage <= 5) {
    return {
      color: "#22c55e", // green-500
      level: "free",
      description: "حركة مرور سلسة",
      weight: 2,
    }
  }
  if (delayPercentage <= 20) {
    return {
      color: "#84cc16", // lime-500
      level: "light",
      description: "حركة مرور خفيفة",
      weight: 3,
    }
  }
  if (delayPercentage <= 50) {
    return {
      color: "#f59e0b", // amber-500
      level: "moderate",
      description: "حركة مرور متوسطة",
      weight: 4,
    }
  }
  if (delayPercentage <= 100) {
    return {
      color: "#ef4444", // red-500
      level: "heavy",
      description: "حركة مرور كثيفة",
      weight: 5,
    }
  }
  return {
    color: "#b91c1c", // red-700
    level: "very_heavy",
    description: "حركة مرور كثيفة جداً",
    weight: 6,
  }
}

/**
 * Get traffic level from traffic level string (new format)
 */
const getTrafficLevelFromLevel = (levelString: string): TrafficLevel => {
  switch (levelString.toUpperCase()) {
    case "SMOOTH":
      return {
        color: "#22c55e", // green-500
        level: "free",
        description: "حركة مرور سلسة",
        weight: 2,
      }
    case "LIGHT":
      return {
        color: "#84cc16", // lime-500
        level: "light",
        description: "حركة مرور خفيفة",
        weight: 3,
      }
    case "MODERATE":
      return {
        color: "#f59e0b", // amber-500
        level: "moderate",
        description: "حركة مرور متوسطة",
        weight: 4,
      }
    case "HEAVY":
      return {
        color: "#ef4444", // red-500
        level: "heavy",
        description: "حركة مرور كثيفة",
        weight: 5,
      }
    case "SEVERE":
      return {
        color: "#b91c1c", // red-700
        level: "very_heavy",
        description: "حركة مرور كثيفة جداً",
        weight: 6,
      }
    default:
      return {
        color: "#6b7280", // gray-500
        level: "moderate",
        description: "بيانات غير متوفرة",
        weight: 3,
      }
  }
}

/**
 * Enhanced traffic level calculation that handles both legacy and new formats
 */
const getEnhancedTrafficLevel = (road: any): TrafficLevel => {
  // Priority 1: Use traffic_conditions if available (new format)
  if (road.traffic_conditions && road.traffic_conditions !== "Real-time") {
    const delayPercentage = extractDelayPercentage(road.traffic_conditions)
    const levelString = extractTrafficLevel(road.traffic_conditions)

    // Use level string if available, otherwise fall back to percentage
    if (levelString && levelString !== "UNKNOWN") {
      return getTrafficLevelFromLevel(levelString)
    }
    if (delayPercentage > 0) {
      return getTrafficLevelFromPercentage(delayPercentage)
    }
  }

  // Priority 2: Fall back to legacy duration-based calculation
  if (road.duration_in_traffic && road.duration) {
    return getTrafficLevel(road.duration_in_traffic, road.duration)
  }

  // Priority 3: Default to unknown/no data
  return {
    color: "#6b7280", // gray-500
    level: "moderate",
    description: "بيانات غير متوفرة",
    weight: 3,
  }
}

function ChangeMapCenter({
  center,
  zoom,
}: { center: { lat: number; lng: number }; zoom: number }) {
  const map = useMap()

  useEffect(() => {
    if (center) {
      map.setView(center, zoom)
    }
  }, [center, map, zoom])

  return null
}

const MapComponent = ({
  setShowChart,
  setCamNumber,
  position,
  zoom,
  stateFilter,
  onRoadClick,
}: MapComponentProps) => {
  // Conditionally fetch data based on stateFilter
  const { cameras, isLoadingCameras, CamerasError } = useCameras({
    enabled: stateFilter === "cameras",
  })
  console.log(stateFilter)
  const { historyRoads, isLoadingHistoryRoads, HistoryRoadsError } =
    useHistoryRoads({
      enabled: stateFilter === "roads",
      refetchInterval: stateFilter === "roads" ? 3000 : undefined, // Real-time updates when viewing roads
    })

  const { accidents, isLoadingAccidents, AccidentsError } = useAccidents({
    enabled: stateFilter === "accidents",
  })

  // Mock weather data when stateFilter is weather
  const getMockWeatherData = () => {
    // Only return mock data when stateFilter is weather
    if (stateFilter !== "weather") {
      return []
    }
    // 31.98727974106023, 35.98740084684863
    // 32.03655523891358, 35.845630585412486
    // 31.889642773655126, 35.83919534595917
    // 31.860000212114553, 35.960879864662
    return [
      {
        id: "weather_1",
        location_name: "وسط عمان",
        latitude: 31.956565,
        longitude: 35.934566,
        temperature: 28,
        condition: "sunny",
        humidity: 45,
        wind_speed: 12,
        visibility: 10,
        description: "صافية",
        feels_like: 32,
        uv_index: 8,
        last_updated: "2025-07-20T14:30:00Z",
      },
      {
        id: "weather_2",
        location_name: "شرق عمان",
        latitude: 31.98727974106023,
        longitude: 35.98740084684863,
        temperature: 26,
        condition: "partly_cloudy",
        humidity: 52,
        wind_speed: 8,
        visibility: 9,
        description: "غائم جزئياً",
        feels_like: 29,
        uv_index: 6,
        last_updated: "2025-07-20T14:30:00Z",
      },
      {
        id: "weather_3",
        location_name: "غرب عمان",
        latitude: 31.889642773655126,
        longitude: 35.83919534595917,
        temperature: 24,
        condition: "rainy",
        humidity: 78,
        wind_speed: 15,
        visibility: 6,
        description: "ممطر",
        feels_like: 26,
        uv_index: 3,
        last_updated: "2025-07-20T14:30:00Z",
      },
      {
        id: "weather_4",
        location_name: "شمال عمان",
        latitude: 32.03655523891358,
        longitude: 35.845630585412486,
        temperature: 22,
        condition: "cloudy",
        humidity: 65,
        wind_speed: 10,
        visibility: 8,
        description: "غائم",
        feels_like: 25,
        uv_index: 4,
        last_updated: "2025-07-20T14:30:00Z",
      },
      {
        id: "weather_5",
        location_name: "جنوب عمان",
        latitude: 31.860000212114553,
        longitude: 35.960879864662,
        temperature: 30,
        condition: "hot",
        humidity: 35,
        wind_speed: 6,
        visibility: 12,
        description: "حار",
        feels_like: 35,
        uv_index: 9,
        last_updated: "2025-07-20T14:30:00Z",
      },
    ]
  }

  // Mock maintenance data when stateFilter is maintenance
  const getMockMaintenanceData = () => {
    // Only return mock data when stateFilter is maintenance
    if (stateFilter !== "maintenance") {
      return []
    }

    return [
      {
        id: "maint_1",
        road_name: "شارع الملكة رانيا العبد الله",
        latitude: 31.963158,
        longitude: 35.930359,
        polyline:
          "k~l~Fo}|_EsAaBuCqDwBmCyBoCqCsD_CwCuBuCkByBoAkBw@cBs@_B{@sBs@oBs@qBu@uBw@wBu@uB{@_C",
        status: "under_construction",
        priority: "high",
        expected_completion: "2025-08-15",
        description: "تجديد طبقة الأسفلت",
        contractor: "شركة الإنشاءات الحديثة",
        start_date: "2025-07-01",
        affected_lanes: 2,
      },
      {
        id: "maint_2",
        road_name: "شارع عمان - الزرقاء",
        latitude: 31.945621,
        longitude: 35.928374,
        polyline:
          "s~l~Fq||_EuB{CwBsC}BaD_CcDaBmCeBoC{AqCsAoCqAqC{A{C{AaD}AmC}AqCaB{C",
        status: "planned",
        priority: "medium",
        expected_completion: "2025-09-30",
        description: "صيانة الإشارات الضوئية",
        contractor: "مؤسسة الصيانة المتقدمة",
        start_date: "2025-08-01",
        affected_lanes: 1,
      },
      {
        id: "maint_3",
        road_name: "طريق المطار",
        latitude: 31.978234,
        longitude: 35.945123,
        polyline:
          "a}l~Fm}|_EqDuEsDwEoDuE_DsEaD{EcD}EmCcF_C_FkBcFkB{FmBaGkBcGeBgGgBgG",
        status: "completed",
        priority: "low",
        expected_completion: "2025-07-20",
        description: "إصلاح الحفر",
        contractor: "شركة الطرق الملكية",
        start_date: "2025-06-15",
        affected_lanes: 1,
      },
    ]
  }

  // Get current loading state based on active filter (commented out as unused)
  /*
  const isLoading = () => {
    switch (stateFilter) {
      case "cameras":
        return isLoadingCameras
      case "roads":
        return isLoadingHistoryRoads
      case "accidents":
        return isLoadingAccidents
      default:
        return false
    }
  }
  */

  // Get current error state based on active filter
  const getError = () => {
    switch (stateFilter) {
      case "cameras":
        return CamerasError
      case "roads":
        return HistoryRoadsError
      case "accidents":
        return AccidentsError
      default:
        return null
    }
  }

  // const { maintenance, isLoadingMaintenance, MaintenanceError } = useMaintenance()
  useEffect(() => {
    // Force a resize event after the map is loaded
    setTimeout(() => {
      window.dispatchEvent(new Event("resize"))
    }, 200)
  }, [])

  // Log errors only when they occur
  if (getError()) {
    console.error(`Error loading ${stateFilter} data:`, getError())
  }

  return (
    <div style={{ position: "relative", height: "100%", width: "100%" }}>
      <MapContainer
        center={position}
        zoom={zoom}
        scrollWheelZoom={false}
        // zoomControl={false}
        style={{ height: "100%", width: "100%", borderRadius: "0.375rem" }}
      >
        {stateFilter === "cameras" &&
          !isLoadingCameras &&
          cameras?.data?.map((positionCamera) => (
            <Marker
              key={positionCamera.cam_number}
              eventHandlers={{
                click: () => {
                  setShowChart(true)
                  setCamNumber(positionCamera.cam_number)
                },
              }}
              position={[
                Number(positionCamera?.cam_location?.lat),
                Number(positionCamera?.cam_location?.lng),
              ]}
              icon={customIcon}
            >
              <Popup>
                <div>
                  <strong>{positionCamera.cam_name}</strong>
                  <p>{positionCamera.description}</p>
                </div>
              </Popup>
            </Marker>
          ))}
        {stateFilter === "roads" &&
          !isLoadingHistoryRoads &&
          historyRoads?.data?.map((road, index) => {
            // Use enhanced traffic level calculation
            const trafficLevel = getEnhancedTrafficLevel(road)

            // Calculate delay for display purposes
            let delay = 0
            if (
              road.traffic_conditions &&
              road.traffic_conditions !== "Real-time"
            ) {
              const delayPercentage = extractDelayPercentage(
                road.traffic_conditions,
              )
              const extractNumber = (value: string): number => {
                const matches = value.match(/\d+(\.\d+)?/)
                return matches ? Number.parseFloat(matches[0]) : 0
              }
              const normalDuration = extractNumber(road.duration || "0")
              delay = (normalDuration * delayPercentage) / 100
            } else if (road.duration_in_traffic && road.duration) {
              const extractNumber = (value: string): number => {
                const matches = value.match(/\d+(\.\d+)?/)
                return matches ? Number.parseFloat(matches[0]) : 0
              }
              delay =
                extractNumber(road.duration_in_traffic) -
                extractNumber(road.duration)
            }

            // Traffic level and delay calculation complete

            return (
              <Polyline
                key={road.id || index}
                positions={decodePolyline(road.polyline)}
                color={trafficLevel.color}
                weight={trafficLevel.weight}
                opacity={0.8}
                eventHandlers={{
                  mouseover: (e) => {
                    e.target.setStyle({
                      weight: trafficLevel.weight + 2,
                      opacity: 1,
                    })
                  },
                  mouseout: (e) => {
                    e.target.setStyle({
                      weight: trafficLevel.weight,
                      opacity: 0.8,
                    })
                  },
                  click: () => {
                    if (onRoadClick && road.id) {
                      onRoadClick(road.id, road.road_name)
                    }
                  },
                }}
              >
                <Popup>
                  <div
                    style={{
                      minWidth: "200px",
                      fontFamily: "Tajawal, system-ui, sans-serif",
                    }}
                  >
                    <div style={{ marginBottom: "8px", direction: "rtl" }}>
                      <strong style={{ fontSize: "16px", color: "#1a202c" }}>
                        {road.road_name}
                      </strong>
                    </div>
                    <div style={{ marginBottom: "6px", direction: "rtl" }}>
                      <span style={{ color: "#4a5568", fontSize: "14px" }}>
                        الحالة:{" "}
                      </span>
                      <span
                        style={{
                          color: trafficLevel.color,
                          fontWeight: "bold",
                          backgroundColor: `${trafficLevel.color}20`,
                          padding: "2px 6px",
                          borderRadius: "4px",
                          fontSize: "13px",
                        }}
                      >
                        {trafficLevel.description}
                      </span>
                    </div>
                    <div
                      style={{
                        marginBottom: "4px",
                        direction: "rtl",
                        fontSize: "13px",
                      }}
                    >
                      <span style={{ color: "#4a5568" }}>المدة العادية: </span>
                      <span style={{ color: "#1a202c" }}>{road.duration}</span>
                    </div>
                    <div
                      style={{
                        marginBottom: "4px",
                        direction: "rtl",
                        fontSize: "13px",
                      }}
                    >
                      <span style={{ color: "#4a5568" }}>
                        مدة حركة المرور:{" "}
                      </span>
                      <span style={{ color: "#1a202c" }}>
                        {road.duration_in_traffic || "غير متوفر"}
                      </span>
                    </div>
                    {delay > 0 && (
                      <div
                        style={{
                          marginBottom: "4px",
                          direction: "rtl",
                          fontSize: "13px",
                        }}
                      >
                        <span style={{ color: "#4a5568" }}>التأخير: </span>
                        <span style={{ color: "#e53e3e", fontWeight: "bold" }}>
                          +{Math.round(delay * 10) / 10} دقيقة
                        </span>
                      </div>
                    )}
                    <div
                      style={{
                        marginBottom: "4px",
                        direction: "rtl",
                        fontSize: "13px",
                      }}
                    >
                      <span style={{ color: "#4a5568" }}>المسافة: </span>
                      <span style={{ color: "#1a202c" }}>{road.distance}</span>
                    </div>
                    {road.traffic_conditions && (
                      <div
                        style={{
                          marginBottom: "4px",
                          direction: "rtl",
                          fontSize: "12px",
                          color: "#718096",
                        }}
                      >
                        <span style={{ color: "#4a5568" }}>حالة المرور: </span>
                        <span>{road.traffic_conditions}</span>
                      </div>
                    )}
                    <div
                      style={{
                        fontSize: "12px",
                        color: "#718096",
                        direction: "rtl",
                        marginTop: "8px",
                      }}
                    >
                      آخر تحديث:{" "}
                      {new Date(road.updated_at).toLocaleString("ar-EG")}
                    </div>
                    {onRoadClick && road.id && (
                      <div style={{ marginTop: "8px", direction: "rtl" }}>
                        <button
                          type="button"
                          onClick={() => onRoadClick(road.id!, road.road_name)}
                          style={{
                            backgroundColor: "#3182ce",
                            color: "white",
                            border: "none",
                            borderRadius: "4px",
                            padding: "4px 8px",
                            fontSize: "12px",
                            cursor: "pointer",
                          }}
                        >
                          عرض التفاصيل
                        </button>
                      </div>
                    )}
                  </div>
                </Popup>
              </Polyline>
            )
          })}
        {stateFilter === "accidents" &&
          !isLoadingAccidents &&
          accidents?.data?.map((accident) => (
            <Marker
              key={accident.id}
              position={[accident.latitude, accident.longitude]}
              icon={accidentIcon}
            />
          ))}

        {/* Weather Data - Mock Data with Markers */}
        {stateFilter === "weather" &&
          (() => {
            const weatherData = getMockWeatherData()
            console.log("Rendering weather data:", weatherData)
            return weatherData.map((weather) => {
              console.log(
                "Processing weather item:",
                weather.id,
                weather.location_name,
              )

              // Get weather condition icon and color
              const getWeatherIcon = (condition: string) => {
                const getConditionColor = (condition: string) => {
                  switch (condition) {
                    case "sunny":
                      return "#f59e0b" // amber-500
                    case "partly_cloudy":
                      return "#6b7280" // gray-500
                    case "cloudy":
                      return "#4b5563" // gray-600
                    case "rainy":
                      return "#3b82f6" // blue-500
                    case "hot":
                      return "#ef4444" // red-500
                    default:
                      return "#6b7280" // gray-500
                  }
                }

                const getWeatherSymbol = (condition: string) => {
                  switch (condition) {
                    case "sunny":
                      return `<circle cx="12" cy="12" r="6" stroke="white" stroke-width="1" fill="none"/>
                              <path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" stroke="white" stroke-width="1.5"/>`
                    case "partly_cloudy":
                      return `<path d="M18 10h-1.26A8 8 0 1 0 9 20h9a5 5 0 0 0 0-10z" stroke="white" stroke-width="1.5" fill="none"/>
                              <circle cx="16" cy="8" r="3" stroke="white" stroke-width="1" fill="none"/>`
                    case "cloudy":
                      return `<path d="M18 10h-1.26A8 8 0 1 0 9 20h9a5 5 0 0 0 0-10z" stroke="white" stroke-width="1.5" fill="none"/>`
                    case "rainy":
                      return `<path d="M18 10h-1.26A8 8 0 1 0 9 20h9a5 5 0 0 0 0-10z" stroke="white" stroke-width="1.5" fill="none"/>
                              <path d="M16 17v1a3 3 0 0 1-3 3M12 17v1a3 3 0 0 1-3 3M8 17v1a3 3 0 0 1-3 3" stroke="white" stroke-width="1.5"/>`
                    case "hot":
                      return `<path d="M14 4v10.54a4 4 0 1 1-4 0V4a2 2 0 0 1 4 0z" stroke="white" stroke-width="1.5" fill="none"/>
                              <circle cx="12" cy="16" r="2" fill="white"/>`
                    default:
                      return `<circle cx="12" cy="12" r="6" stroke="white" stroke-width="1.5" fill="none"/>`
                  }
                }

                const color = getConditionColor(condition)
                const symbol = getWeatherSymbol(condition)

                return new L.Icon({
                  iconUrl: `data:image/svg+xml;base64,${btoa(`
                    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="${color}" width="36" height="36">
                      <circle cx="12" cy="12" r="11" stroke="white" stroke-width="2"/>
                      ${symbol}
                    </svg>
                  `)}`,
                  iconSize: [36, 36],
                  iconAnchor: [18, 18],
                  popupAnchor: [0, -18],
                })
              }

              const getConditionText = (condition: string) => {
                switch (condition) {
                  case "sunny":
                    return "مشمس"
                  case "partly_cloudy":
                    return "غائم جزئياً"
                  case "cloudy":
                    return "غائم"
                  case "rainy":
                    return "ممطر"
                  case "hot":
                    return "حار"
                  default:
                    return "غير محدد"
                }
              }

              const getTemperatureColor = (temp: number) => {
                if (temp >= 30) return "#ef4444" // red-500 - hot
                if (temp >= 25) return "#f59e0b" // amber-500 - warm
                if (temp >= 20) return "#22c55e" // green-500 - pleasant
                if (temp >= 15) return "#3b82f6" // blue-500 - cool
                return "#6366f1" // indigo-500 - cold
              }

              return (
                <Marker
                  key={weather.id}
                  position={[weather.latitude, weather.longitude]}
                  icon={getWeatherIcon(weather.condition)}
                >
                  <Popup>
                    <div
                      style={{
                        minWidth: "240px",
                        fontFamily: "Tajawal, system-ui, sans-serif",
                      }}
                    >
                      <div style={{ marginBottom: "12px", direction: "rtl" }}>
                        <strong style={{ fontSize: "18px", color: "#1a202c" }}>
                          {weather.location_name}
                        </strong>
                      </div>

                      <div
                        style={{
                          marginBottom: "8px",
                          direction: "rtl",
                          display: "flex",
                          alignItems: "center",
                          gap: "8px",
                        }}
                      >
                        <span
                          style={{
                            fontSize: "24px",
                            fontWeight: "bold",
                            color: getTemperatureColor(weather.temperature),
                          }}
                        >
                          {weather.temperature}°م
                        </span>
                        <span
                          style={{
                            color: "#4b5563",
                            backgroundColor: "#f3f4f6",
                            padding: "4px 8px",
                            borderRadius: "6px",
                            fontSize: "14px",
                            fontWeight: "500",
                          }}
                        >
                          {getConditionText(weather.condition)}
                        </span>
                      </div>

                      <div
                        style={{
                          marginBottom: "6px",
                          direction: "rtl",
                          fontSize: "13px",
                        }}
                      >
                        <span style={{ color: "#6b7280" }}>الشعور بـ: </span>
                        <span style={{ color: "#1f2937", fontWeight: "500" }}>
                          {weather.feels_like}°م
                        </span>
                      </div>

                      <div
                        style={{
                          marginBottom: "8px",
                          direction: "rtl",
                          fontSize: "13px",
                          display: "grid",
                          gridTemplateColumns: "1fr 1fr",
                          gap: "6px",
                        }}
                      >
                        <div>
                          <span style={{ color: "#6b7280" }}>الرطوبة: </span>
                          <span style={{ color: "#1f2937", fontWeight: "500" }}>
                            {weather.humidity}%
                          </span>
                        </div>
                        <div>
                          <span style={{ color: "#6b7280" }}>الرياح: </span>
                          <span style={{ color: "#1f2937", fontWeight: "500" }}>
                            {weather.wind_speed} كم/س
                          </span>
                        </div>
                        <div>
                          <span style={{ color: "#6b7280" }}>الرؤية: </span>
                          <span style={{ color: "#1f2937", fontWeight: "500" }}>
                            {weather.visibility} كم
                          </span>
                        </div>
                        <div>
                          <span style={{ color: "#6b7280" }}>
                            الأشعة فوق البنفسجية:{" "}
                          </span>
                          <span
                            style={{
                              color:
                                weather.uv_index >= 8
                                  ? "#ef4444"
                                  : weather.uv_index >= 6
                                    ? "#f59e0b"
                                    : "#22c55e",
                              fontWeight: "500",
                            }}
                          >
                            {weather.uv_index}
                          </span>
                        </div>
                      </div>

                      <div
                        style={{
                          fontSize: "11px",
                          color: "#9ca3af",
                          direction: "rtl",
                          marginTop: "8px",
                          borderTop: "1px solid #e5e7eb",
                          paddingTop: "6px",
                        }}
                      >
                        آخر تحديث:{" "}
                        {new Date(weather.last_updated).toLocaleString("ar-EG")}
                      </div>

                      <div
                        style={{
                          fontSize: "11px",
                          color: "#9ca3af",
                          direction: "rtl",
                          marginTop: "4px",
                          fontStyle: "italic",
                        }}
                      >
                        بيانات تجريبية لأغراض العرض
                      </div>
                    </div>
                  </Popup>
                </Marker>
              )
            })
          })()}

        {/* Maintenance Roads - Mock Data with Markers */}
        {stateFilter === "maintenance" &&
          (() => {
            const maintenanceData = getMockMaintenanceData()
            console.log("Rendering maintenance data:", maintenanceData)
            return maintenanceData.map((maintenance) => {
              console.log(
                "Processing maintenance item:",
                maintenance.id,
                maintenance.road_name,
              )

              // Get maintenance status color
              const getMaintenanceColor = (status: string) => {
                switch (status) {
                  case "under_construction":
                    return "#ef4444" // red-500
                  case "planned":
                    return "#f59e0b" // amber-500
                  case "completed":
                    return "#22c55e" // green-500
                  default:
                    return "#6b7280" // gray-500
                }
              }

              const getStatusText = (status: string) => {
                switch (status) {
                  case "under_construction":
                    return "قيد التنفيذ"
                  case "planned":
                    return "مخطط"
                  case "completed":
                    return "مكتمل"
                  default:
                    return "غير محدد"
                }
              }

              const getPriorityText = (priority: string) => {
                switch (priority) {
                  case "high":
                    return "عالية"
                  case "medium":
                    return "متوسطة"
                  case "low":
                    return "منخفضة"
                  default:
                    return "غير محدد"
                }
              }

              // Create custom icon based on status
              const createMaintenanceIcon = (status: string) => {
                const color = getMaintenanceColor(status)
                return new L.Icon({
                  iconUrl: `data:image/svg+xml;base64,${btoa(`
                    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="${color}" width="32" height="32">
                      <circle cx="12" cy="12" r="10" stroke="white" stroke-width="2"/>
                      <path d="M8 12h8" stroke="white" stroke-width="2"/>
                      <path d="M12 8v8" stroke="white" stroke-width="2"/>
                    </svg>
                  `)}`,
                  iconSize: [32, 32],
                  iconAnchor: [16, 16],
                  popupAnchor: [0, -16],
                })
              }

              return (
                <Marker
                  key={maintenance.id}
                  position={[maintenance.latitude, maintenance.longitude]}
                  icon={createMaintenanceIcon(maintenance.status)}
                >
                  <Popup>
                    <div
                      style={{
                        minWidth: "220px",
                        fontFamily: "Tajawal, system-ui, sans-serif",
                      }}
                    >
                      <div style={{ marginBottom: "8px", direction: "rtl" }}>
                        <strong style={{ fontSize: "16px", color: "#1a202c" }}>
                          {maintenance.road_name}
                        </strong>
                      </div>
                      <div style={{ marginBottom: "6px", direction: "rtl" }}>
                        <span style={{ color: "#4a5568", fontSize: "14px" }}>
                          الحالة:{" "}
                        </span>
                        <span
                          style={{
                            color: getMaintenanceColor(maintenance.status),
                            fontWeight: "bold",
                            backgroundColor: `${getMaintenanceColor(
                              maintenance.status,
                            )}20`,
                            padding: "2px 6px",
                            borderRadius: "4px",
                            fontSize: "13px",
                          }}
                        >
                          {getStatusText(maintenance.status)}
                        </span>
                      </div>
                      <div
                        style={{
                          marginBottom: "4px",
                          direction: "rtl",
                          fontSize: "13px",
                        }}
                      >
                        <span style={{ color: "#4a5568" }}>الأولوية: </span>
                        <span style={{ color: "#1a202c" }}>
                          {getPriorityText(maintenance.priority)}
                        </span>
                      </div>
                      <div
                        style={{
                          marginBottom: "4px",
                          direction: "rtl",
                          fontSize: "13px",
                        }}
                      >
                        <span style={{ color: "#4a5568" }}>الوصف: </span>
                        <span style={{ color: "#1a202c" }}>
                          {maintenance.description}
                        </span>
                      </div>
                      <div
                        style={{
                          marginBottom: "4px",
                          direction: "rtl",
                          fontSize: "13px",
                        }}
                      >
                        <span style={{ color: "#4a5568" }}>المقاول: </span>
                        <span style={{ color: "#1a202c" }}>
                          {maintenance.contractor}
                        </span>
                      </div>
                      <div
                        style={{
                          marginBottom: "4px",
                          direction: "rtl",
                          fontSize: "13px",
                        }}
                      >
                        <span style={{ color: "#4a5568" }}>
                          تاريخ البداية:{" "}
                        </span>
                        <span style={{ color: "#1a202c" }}>
                          {new Date(maintenance.start_date).toLocaleDateString(
                            "ar-EG",
                          )}
                        </span>
                      </div>
                      <div
                        style={{
                          marginBottom: "4px",
                          direction: "rtl",
                          fontSize: "13px",
                        }}
                      >
                        <span style={{ color: "#4a5568" }}>
                          تاريخ الإنجاز المتوقع:{" "}
                        </span>
                        <span style={{ color: "#1a202c" }}>
                          {new Date(
                            maintenance.expected_completion,
                          ).toLocaleDateString("ar-EG")}
                        </span>
                      </div>
                      <div
                        style={{
                          marginBottom: "4px",
                          direction: "rtl",
                          fontSize: "13px",
                        }}
                      >
                        <span style={{ color: "#4a5568" }}>
                          المسارات المتأثرة:{" "}
                        </span>
                        <span style={{ color: "#e53e3e", fontWeight: "bold" }}>
                          {maintenance.affected_lanes} مسار
                        </span>
                      </div>
                      <div
                        style={{
                          fontSize: "12px",
                          color: "#718096",
                          direction: "rtl",
                          marginTop: "8px",
                          fontStyle: "italic",
                        }}
                      >
                        بيانات تجريبية لأغراض العرض
                      </div>
                    </div>
                  </Popup>
                </Marker>
              )
            })
          })()}

        <TileLayer url={`${mapUrl}/tile/{z}/{x}/{y}.png`} />
        <ChangeMapCenter center={position} zoom={zoom} />
      </MapContainer>

      {/* Show traffic legend only when viewing roads */}
      {stateFilter === "roads" && !isLoadingHistoryRoads && <TrafficLegend />}
    </div>
  )
}

export default MapComponent
