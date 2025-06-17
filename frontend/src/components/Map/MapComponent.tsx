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
            const trafficLevel = getTrafficLevel(
              road.duration_in_traffic,
              road.duration,
            )
            const extractNumber = (value: string): number => {
              const matches = value.match(/\d+(\.\d+)?/)
              return matches ? Number.parseFloat(matches[0]) : 0
            }
            const delay =
              extractNumber(road.duration_in_traffic) -
              extractNumber(road.duration)

            // Debug logging to see what values we're getting
            console.log(`Road: ${road.road_name}`)
            console.log(`Duration in traffic: ${road.duration_in_traffic}`)
            console.log(`Normal duration: ${road.duration}`)
            console.log(`Calculated delay: ${delay}`)
            console.log(`Traffic level:`, trafficLevel)
            console.log(`Color should be: ${trafficLevel.color}`)
            console.log('---')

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
                        {road.duration_in_traffic}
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
