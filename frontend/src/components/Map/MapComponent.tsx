import { useEffect, useState } from 'react';
import { MapContainer, TileLayer, Marker, Popup, useMap, Polyline } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';
import {useCameras } from '@/hooks/useCamers';
import {customIcon} from './CustomMarker'
import { useHistoryRoads } from '@/hooks/useHistoryRoads';
import { decodePolyline, getTrafficColor } from '@/utils';
// Fix for default marker icons in react-leaflet
delete (L.Icon.Default.prototype as any)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
});

interface MapComponentProps {
  height?: string;
  setShowChart: (showChart: boolean) => void;
  setCamNumber: (camNumber: number) => void;
  stateFilter: string;
  position: {
    lat: number;
    lng: number;
  }
  zoom: number
}
function ChangeMapCenter({ center, zoom }: { center: { lat: number; lng: number }, zoom: number }) {
  const map = useMap();

  useEffect(() => {
    if (center) {
      map.setView(center, zoom);
    }
  }, [center, map]);

  return null;
}
const MapComponent = ({ height, setShowChart, setCamNumber, position, zoom, stateFilter }: MapComponentProps) => {
  const { cameras, isLoadingCameras, CamerasError } = useCameras()
  const { historyRoads, isLoadingHistoryRoads, HistoryRoadsError } = useHistoryRoads()
  useEffect(() => {
    // Force a resize event after the map is loaded
    setTimeout(() => {
      window.dispatchEvent(new Event('resize'));
    }, 200);
  }, []);
  console.log(position, "on MapComponent")
  return (
    <MapContainer
      center={position}
      zoom={zoom}
      scrollWheelZoom={false}
      // zoomControl={false}
      style={{ height: '100%', width: '100%', borderRadius: '0.375rem' }}
    >
      {
         stateFilter === "cameras" && cameras?.data.map((positionCamera) => 
          <Marker 
            eventHandlers={{
              click: () => {
                setShowChart(true)
                setCamNumber(positionCamera.cam_number)
              }
            }}
            position={[Number(positionCamera?.cam_location?.lat),Number(positionCamera?.cam_location?.lng)]} 
            icon={customIcon}
          >  
          <Popup>
              <div>
                <strong>{positionCamera.cam_name}</strong>
                <p>{positionCamera.description}</p>
              </div>
            </Popup>
          </Marker>
          
      )
      }
      {
        stateFilter === "roads" && historyRoads?.data.map((road) => 
          <Polyline positions={decodePolyline(road.polyline)} color={getTrafficColor(road.duration_in_traffic, road.duration)} />
        )
      }
      <TileLayer
        url="http://localhost:88/tile/{z}/{x}/{y}.png"
      />
      <ChangeMapCenter center={position} zoom={zoom} />
    </MapContainer>
  );
};

export default MapComponent; 