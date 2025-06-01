import L from "leaflet"

// Fix for Leaflet default icon with Vite
import iconRetinaUrl from "leaflet/dist/images/marker-icon-2x.png"
import iconUrl from "leaflet/dist/images/marker-icon.png"
import shadowUrl from "leaflet/dist/images/marker-shadow.png"

// Fix default icon configuration
;(L.Icon.Default.prototype as any)._getIconUrl = undefined
L.Icon.Default.mergeOptions({
  iconRetinaUrl,
  iconUrl,
  shadowUrl,
})

const accidentSvgIcon = `
<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32" fill="none">
  <circle cx="16" cy="16" r="16" fill="#FF4444" fill-opacity="0.2"/>
  <circle cx="16" cy="16" r="12" fill="#FF4444" fill-opacity="0.4"/>
  <path d="M22 10L10 22M10 10L22 22" stroke="#FF4444" stroke-width="3" stroke-linecap="round"/>
  <path d="M14 12.5L12.5 14M19.5 18L18 19.5" stroke="#FF4444" stroke-width="2" stroke-linecap="round"/>
  <path d="M18 12.5L19.5 14M12.5 18L14 19.5" stroke="#FF4444" stroke-width="2" stroke-linecap="round"/>
</svg>
`

const accidentSvgUrl = `data:image/svg+xml;base64,${btoa(accidentSvgIcon)}`

const shadowSvg = `
<svg xmlns="http://www.w3.org/2000/svg" width="40" height="10" viewBox="0 0 40 10">
  <ellipse cx="20" cy="5" rx="15" ry="4" fill="rgba(0, 0, 0, 0.3)" />
</svg>
`

const customShadowUrl = `data:image/svg+xml;base64,${btoa(shadowSvg)}`

export const accidentIcon = new L.Icon({
  iconUrl: accidentSvgUrl,
  shadowUrl: customShadowUrl,
  iconSize: [32, 32],
  iconAnchor: [16, 32],
  popupAnchor: [0, -32],
  shadowSize: [40, 10],
  shadowAnchor: [20, 5],
})
