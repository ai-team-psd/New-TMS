import { useEffect, useState } from 'react';
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';
import {useCameras,useCamesDesc } from '@/hooks/useCamers';
import {customIcon} from './CustomMarker'

// Fix for default marker icons in react-leaflet
delete (L.Icon.Default.prototype as any)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
});

interface MapComponentProps {
  height?: string;
}

const MapComponent = ({ height = '400px' }: MapComponentProps) => {
  const [camId , setCamId] = useState("")
  const { cameras, isLoadingCameras, CamerasError } = useCameras()
  const {camDescription} = useCamesDesc(camId)
  // Center coordinates for Jordan (approximate)
  const center: [number, number] = [31.9522, 35.9334];
  const zoom = 13;

  useEffect(() => {
    // Force a resize event after the map is loaded
    setTimeout(() => {
      window.dispatchEvent(new Event('resize'));
    }, 200);
  }, []);

  return (
    <MapContainer
      center={center}
      zoom={zoom}
      style={{ height, width: '100%', borderRadius: '0.375rem' }}
    >
      {
        cameras?.data.map((position) => 
          <Marker position={[Number(position?.cam_location?.lat),Number(position?.cam_location?.lng)]} icon={customIcon} >  
          <Popup>
              <div>
                <strong>{position.cam_name}</strong>
                <p>{position.description}</p>
              </div>
            </Popup>
          </Marker>
          
      )
      }
      <TileLayer
        url="http://localhost:88/tile/{z}/{x}/{y}.png"
      />
    </MapContainer>
  );
};

export default MapComponent; 