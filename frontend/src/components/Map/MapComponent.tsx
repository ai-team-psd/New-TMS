import { useAccidents } from "@/hooks/useAccidents"
import { useCameras } from "@/hooks/useCamers"
import { useHistoryRoads } from "@/hooks/useHistoryRoads"
import { decodePolyline, getTrafficLevel } from "@/utils"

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

  const { historyRoads, isLoadingHistoryRoads, HistoryRoadsError } =
    useHistoryRoads({
      enabled: stateFilter === "roads",
      refetchInterval: stateFilter === "roads" ? 30000 : undefined, // Real-time updates when viewing roads
    })

  const { accidents, isLoadingAccidents, AccidentsError } = useAccidents({
    enabled: stateFilter === "accidents",
  })

  // Get current loading state based on active filter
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

  console.log(position, "on MapComponent")
  console.log(`Loading ${stateFilter} data:`, isLoading())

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

            // Debug logging to see what values we're getting
            console.log(`Road: ${road.road_name}`)
            console.log(`Traffic conditions: ${road.traffic_conditions}`)
            console.log(`Duration in traffic: ${road.duration_in_traffic}`)
            console.log(`Normal duration: ${road.duration}`)
            console.log(`Calculated delay: ${delay}`)
            console.log("Traffic level:", trafficLevel)
            console.log(`Color should be: ${trafficLevel.color}`)
            console.log("---")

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
        <TileLayer url="http://localhost:88/tile/{z}/{x}/{y}.png" />
        <ChangeMapCenter center={position} zoom={zoom} />
      </MapContainer>

      {/* Show traffic legend only when viewing roads */}
      {stateFilter === "roads" && !isLoadingHistoryRoads && <TrafficLegend />}
    </div>
  )
}

export default MapComponent
