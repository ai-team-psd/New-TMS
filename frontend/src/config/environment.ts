export const config = {
  mapUrl: import.meta.env.VITE_MAP_URL || 'http://localhost:88',
} as const

export const { mapUrl } = config