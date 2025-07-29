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

// Accident icon (existing accidents)
const accidentSvgIcon = `
<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32" fill="none">
  <circle cx="16" cy="16" r="16" fill="#FF4444" fill-opacity="0.2"/>
  <circle cx="16" cy="16" r="12" fill="#FF4444" fill-opacity="0.4"/>
  <path d="M22 10L10 22M10 10L22 22" stroke="#FF4444" stroke-width="3" stroke-linecap="round"/>
  <path d="M14 12.5L12.5 14M19.5 18L18 19.5" stroke="#FF4444" stroke-width="2" stroke-linecap="round"/>
  <path d="M18 12.5L19.5 14M12.5 18L14 19.5" stroke="#FF4444" stroke-width="2" stroke-linecap="round"/>
</svg>
`

// Selected position icon (for location selection)
const selectedPositionSvgIcon = `
<svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="0 0 36 36" fill="none">
  <circle cx="18" cy="18" r="18" fill="#4299E1" fill-opacity="0.3"/>
  <circle cx="18" cy="18" r="14" fill="#4299E1" fill-opacity="0.6"/>
  <circle cx="18" cy="18" r="8" fill="#4299E1"/>
  <circle cx="18" cy="18" r="4" fill="#FFFFFF"/>
  <circle cx="18" cy="18" r="18" stroke="#4299E1" stroke-width="2" fill="none" stroke-dasharray="4,4">
    <animateTransform attributeName="transform" type="rotate" values="0 18 18;360 18 18" dur="3s" repeatCount="indefinite"/>
  </circle>
</svg>
`

// Add mode icon (for new accident placement)
const addModeSvgIcon = `
<svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="0 0 36 36" fill="none">
  <circle cx="18" cy="18" r="18" fill="#38A169" fill-opacity="0.3"/>
  <circle cx="18" cy="18" r="14" fill="#38A169" fill-opacity="0.6"/>
  <circle cx="18" cy="18" r="10" fill="#38A169"/>
  <path d="M18 10V26M10 18H26" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/>
  <circle cx="18" cy="18" r="18" stroke="#38A169" stroke-width="2" fill="none" stroke-dasharray="6,2">
    <animateTransform attributeName="transform" type="rotate" values="0 18 18;360 18 18" dur="2s" repeatCount="indefinite"/>
  </circle>
</svg>
`

// Selected accident icon (highlighted accident)
const selectedAccidentSvgIcon = `
<svg xmlns="http://www.w3.org/2000/svg" width="38" height="38" viewBox="0 0 38 38" fill="none">
  <circle cx="19" cy="19" r="19" fill="#FF4444" fill-opacity="0.4"/>
  <circle cx="19" cy="19" r="15" fill="#FF4444" fill-opacity="0.7"/>
  <circle cx="19" cy="19" r="11" fill="#FF4444"/>
  <path d="M27 11L11 27M11 11L27 27" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round"/>
  <path d="M15 13.5L13.5 15M24.5 22L23 23.5" stroke="#FFFFFF" stroke-width="2.5" stroke-linecap="round"/>
  <path d="M23 13.5L24.5 15M13.5 22L15 23.5" stroke="#FFFFFF" stroke-width="2.5" stroke-linecap="round"/>
  <circle cx="19" cy="19" r="19" stroke="#FFD700" stroke-width="3" fill="none" stroke-dasharray="8,4">
    <animateTransform attributeName="transform" type="rotate" values="0 19 19;360 19 19" dur="2.5s" repeatCount="indefinite"/>
  </circle>
</svg>
`

const accidentSvgUrl = `data:image/svg+xml;base64,${btoa(accidentSvgIcon)}`
const selectedPositionSvgUrl = `data:image/svg+xml;base64,${btoa(
  selectedPositionSvgIcon,
)}`
const addModeSvgUrl = `data:image/svg+xml;base64,${btoa(addModeSvgIcon)}`
const selectedAccidentSvgUrl = `data:image/svg+xml;base64,${btoa(
  selectedAccidentSvgIcon,
)}`

const shadowSvg = `
<svg xmlns="http://www.w3.org/2000/svg" width="40" height="10" viewBox="0 0 40 10">
  <ellipse cx="20" cy="5" rx="15" ry="4" fill="rgba(0, 0, 0, 0.3)" />
</svg>
`

const customShadowUrl = `data:image/svg+xml;base64,${btoa(shadowSvg)}`

// Default accident icon
export const accidentIcon = new L.Icon({
  iconUrl: accidentSvgUrl,
  shadowUrl: customShadowUrl,
  iconSize: [32, 32],
  iconAnchor: [16, 32],
  popupAnchor: [0, -32],
  shadowSize: [40, 10],
  shadowAnchor: [20, 5],
})

// Selected position icon (blue with animation)
export const selectedPositionIcon = new L.Icon({
  iconUrl: selectedPositionSvgUrl,
  shadowUrl: customShadowUrl,
  iconSize: [36, 36],
  iconAnchor: [18, 36],
  popupAnchor: [0, -36],
  shadowSize: [40, 10],
  shadowAnchor: [20, 5],
})

// Add mode icon (green with plus sign and animation)
export const addModeIcon = new L.Icon({
  iconUrl: addModeSvgUrl,
  shadowUrl: customShadowUrl,
  iconSize: [36, 36],
  iconAnchor: [18, 36],
  popupAnchor: [0, -36],
  shadowSize: [40, 10],
  shadowAnchor: [20, 5],
})

// Selected accident icon (highlighted with golden border)
export const selectedAccidentIcon = new L.Icon({
  iconUrl: selectedAccidentSvgUrl,
  shadowUrl: customShadowUrl,
  iconSize: [38, 38],
  iconAnchor: [19, 38],
  popupAnchor: [0, -38],
  shadowSize: [40, 10],
  shadowAnchor: [20, 5],
})
