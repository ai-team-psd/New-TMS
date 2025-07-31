import { Box } from "@chakra-ui/react"
import { MapContainer, Marker, TileLayer, useMapEvents } from "react-leaflet"
import type { RoadMaintenancePublic } from "../../client"
import { mapUrl } from "../../config/environment"
import { maintenanceIcon } from "./MaintenanceMarker"

interface MaintenanceByMapProps {
  position: {
    lat: number
    lng: number
  }
  zoom: number
  setSelectedPosition: (position: { lat: number; lng: number }) => void
  selectedPosition: { lat: number; lng: number }
  maintenance: RoadMaintenancePublic[]
}

export const MaintenanceByMap = ({
  position,
  zoom,
  setSelectedPosition,
  selectedPosition,
  maintenance,
}: MaintenanceByMapProps) => {
  function LocationSelector() {
    useMapEvents({
      click(e) {
        const { lat, lng } = e.latlng
        setSelectedPosition({ lat, lng })
      },
    })
    return null
  }

  return (
    <Box w="100%" h="500px" borderRadius="md" overflow="hidden">
      <MapContainer
        center={position}
        zoom={zoom}
        style={{ height: "100%", width: "100%", borderRadius: "0.375rem" }}
      >
        <LocationSelector />
        <Marker
          position={[selectedPosition.lat, selectedPosition.lng]}
          icon={maintenanceIcon}
        />
        <TileLayer url={`${mapUrl}/tile/{z}/{x}/{y}.png`} />
        {maintenance &&
          maintenance.length > 0 &&
          maintenance.map((item) => {
            // Extract coordinates from location_coordinates object
            const coords = item.location_coordinates as {
              lat: number
              lng: number
            } | null
            const lat = coords?.lat || 0
            const lng = coords?.lng || 0

            return (
              <Marker
                key={item.id}
                position={[lat, lng]}
                icon={maintenanceIcon}
              />
            )
          })}
      </MapContainer>
    </Box>
  )
}
