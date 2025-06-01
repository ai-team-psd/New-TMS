import * as L from "leaflet"

// Fix for Leaflet default icon with Vite
// Remove problematic imports and use working approach
const maintenanceSvgIcon = `
<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32" fill="none">
  <circle cx="16" cy="16" r="16" fill="#FF8C00" fill-opacity="0.2"/>
  <circle cx="16" cy="16" r="12" fill="#FF8C00" fill-opacity="0.4"/>
  <path d="M10 14L16 8L22 14M10 18L16 24L22 18" stroke="#FF8C00" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M13 11L16 8L19 11" stroke="#FF8C00" stroke-width="2" stroke-linecap="round"/>
  <path d="M13 21L16 24L19 21" stroke="#FF8C00" stroke-width="2" stroke-linecap="round"/>
  <circle cx="16" cy="16" r="2" fill="#FF8C00"/>
</svg>
`

const maintenanceSvgUrl = `data:image/svg+xml;base64,${btoa(
  maintenanceSvgIcon,
)}`

const shadowSvg = `
<svg xmlns="http://www.w3.org/2000/svg" width="40" height="10" viewBox="0 0 40 10">
  <ellipse cx="20" cy="5" rx="15" ry="4" fill="rgba(0, 0, 0, 0.3)" />
</svg>
`

const customShadowUrl = `data:image/svg+xml;base64,${btoa(shadowSvg)}`

export const maintenanceIcon = new L.Icon({
  iconUrl: maintenanceSvgUrl,
  shadowUrl: customShadowUrl,
  iconSize: [32, 32],
  iconAnchor: [16, 32],
  popupAnchor: [0, -32],
  shadowSize: [40, 10],
  shadowAnchor: [20, 5],
})

// Priority-based icons
const urgentMaintenanceSvgIcon = `
<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32" fill="none">
  <circle cx="16" cy="16" r="16" fill="#FF4444" fill-opacity="0.3"/>
  <circle cx="16" cy="16" r="12" fill="#FF4444" fill-opacity="0.5"/>
  <path d="M10 14L16 8L22 14M10 18L16 24L22 18" stroke="#FF4444" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M16 10V22" stroke="#FF4444" stroke-width="2" stroke-linecap="round"/>
  <circle cx="16" cy="16" r="2" fill="#FF4444"/>
</svg>
`

const emergencyMaintenanceSvgIcon = `
<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32" fill="none">
  <circle cx="16" cy="16" r="16" fill="#CC0000" fill-opacity="0.3"/>
  <circle cx="16" cy="16" r="12" fill="#CC0000" fill-opacity="0.6"/>
  <path d="M16 6L19 12H26L20.5 17L23 24L16 19L9 24L11.5 17L6 12H13L16 6Z" fill="#CC0000"/>
</svg>
`

const completedMaintenanceSvgIcon = `
<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32" fill="none">
  <circle cx="16" cy="16" r="16" fill="#22C55E" fill-opacity="0.2"/>
  <circle cx="16" cy="16" r="12" fill="#22C55E" fill-opacity="0.4"/>
  <path d="M9 17L13 21L23 11" stroke="#22C55E" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
`

const inProgressMaintenanceSvgIcon = `
<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32" fill="none">
  <circle cx="16" cy="16" r="16" fill="#3B82F6" fill-opacity="0.2"/>
  <circle cx="16" cy="16" r="12" fill="#3B82F6" fill-opacity="0.4"/>
  <path d="M10 14L16 8L22 14M10 18L16 24L22 18" stroke="#3B82F6" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="16" cy="16" r="3" fill="none" stroke="#3B82F6" stroke-width="2"/>
  <path d="M16 14L16 18M14 16L18 16" stroke="#3B82F6" stroke-width="1.5" stroke-linecap="round"/>
</svg>
`

export const urgentMaintenanceIcon = new L.Icon({
  iconUrl: `data:image/svg+xml;base64,${btoa(urgentMaintenanceSvgIcon)}`,
  shadowUrl: customShadowUrl,
  iconSize: [32, 32],
  iconAnchor: [16, 32],
  popupAnchor: [0, -32],
  shadowSize: [40, 10],
  shadowAnchor: [20, 5],
})

export const emergencyMaintenanceIcon = new L.Icon({
  iconUrl: `data:image/svg+xml;base64,${btoa(emergencyMaintenanceSvgIcon)}`,
  shadowUrl: customShadowUrl,
  iconSize: [32, 32],
  iconAnchor: [16, 32],
  popupAnchor: [0, -32],
  shadowSize: [40, 10],
  shadowAnchor: [20, 5],
})

export const completedMaintenanceIcon = new L.Icon({
  iconUrl: `data:image/svg+xml;base64,${btoa(completedMaintenanceSvgIcon)}`,
  shadowUrl: customShadowUrl,
  iconSize: [32, 32],
  iconAnchor: [16, 32],
  popupAnchor: [0, -32],
  shadowSize: [40, 10],
  shadowAnchor: [20, 5],
})

export const inProgressMaintenanceIcon = new L.Icon({
  iconUrl: `data:image/svg+xml;base64,${btoa(inProgressMaintenanceSvgIcon)}`,
  shadowUrl: customShadowUrl,
  iconSize: [32, 32],
  iconAnchor: [16, 32],
  popupAnchor: [0, -32],
  shadowSize: [40, 10],
  shadowAnchor: [20, 5],
})

// Helper function to get appropriate icon based on status and priority
export const getMaintenanceIcon = (status: string, priority: string) => {
  if (status === "completed") return completedMaintenanceIcon
  if (status === "in_progress") return inProgressMaintenanceIcon
  if (priority === "emergency") return emergencyMaintenanceIcon
  if (priority === "urgent") return urgentMaintenanceIcon
  return maintenanceIcon
}
