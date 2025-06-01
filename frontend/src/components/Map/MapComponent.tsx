import { useAccidents } from "@/hooks/useAccidents"
import { useCameras } from "@/hooks/useCamers"
import { useHistoryRoads } from "@/hooks/useHistoryRoads"
import { decodePolyline, getTrafficColor } from "@/utils"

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
        historyRoads?.data?.map((road, index) => (
          <Polyline
            key={road.id || index}
            positions={decodePolyline(road.polyline)}
            color={getTrafficColor(road.duration_in_traffic, road.duration)}
          />
        ))}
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
  )
}

export default MapComponent
