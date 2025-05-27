import { Box } from '@chakra-ui/react';
import { MapContainer, TileLayer, Marker, useMapEvents } from 'react-leaflet';
import { AccidentsPublic } from '@/client';
import { accidentIcon } from './AccidentMarker';

interface AddByMapProps {
    position: {
        lat: number;
        lng: number;
    };
    zoom: number;
    setSelectedPosition: (position: { lat: number, lng: number }) => void;
    selectedPosition: { lat: number, lng: number };
    accidents: AccidentsPublic
}
const AddByMap = ({ position, zoom, setSelectedPosition, selectedPosition, accidents }: AddByMapProps) => {

    function LocationSelector() {
        useMapEvents({
          click(e) {
            const { lat, lng } = e.latlng;
            setSelectedPosition({ lat, lng });
          },
        });
        return null;
      }

    return (
        <Box w="100%" h="100%">
                <MapContainer
                center={position}
                zoom={zoom}
                // zoomControl={false}
                style={{ height: '100%', width: '100%', borderRadius: '0.375rem' }}
                >
                <LocationSelector />
                {selectedPosition && <Marker position={[selectedPosition.lat, selectedPosition.lng]} />}
                <TileLayer
                    url="http://localhost:88/tile/{z}/{x}/{y}.png"
                />
                {
                    accidents && accidents.data.map((accident) => (
                        <Marker 
                            key={accident.id} 
                            position={[accident.latitude, accident.longitude]}
                            icon={accidentIcon}
                        />
                    ))
                }
                </MapContainer>
        </Box>
    )
}

export default AddByMap;