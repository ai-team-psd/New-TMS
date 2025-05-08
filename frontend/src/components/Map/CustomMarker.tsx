import L from 'leaflet';

const svgIcon = `
<svg xmlns="http://www.w3.org/2000/svg" width="32" height="48" viewBox="0 0 32 48">
  <path fill="#e74c3c" d="M16 0C7.2 0 0 7.2 0 16c0 11.6 16 32 16 32s16-20.4 16-32C32 7.2 24.8 0 16 0zm0 24c-4.4 0-8-3.6-8-8s3.6-8 8-8 8 3.6 8 8-3.6 8-8 8z"/>
</svg>
`;
const svgUrl = "data:image/svg+xml;base64," + btoa(svgIcon);
const shadowSvg = `
<svg xmlns="http://www.w3.org/2000/svg" width="60" height="20" viewBox="0 0 60 20">
  <ellipse cx="30" cy="10" rx="25" ry="8" fill="rgba(0, 0, 0, 0.3)" />
</svg>
`;

const shadowUrl = "data:image/svg+xml;base64," + btoa(shadowSvg);

export const customIcon = new L.Icon({
  iconUrl: svgUrl,
  shadowUrl: shadowUrl,
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41],
});

