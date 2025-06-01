// Export AI Surveillance components
export { AISystemVisualization } from "./AISystemVisualization"
export { AIModels } from "./AIModels"
export { AIDashboard } from "./AIDashboard"
export { AIDetections } from "./AIDetections"
export { AIAlerts } from "./AIAlerts"

// Re-export types from the hook for convenience
export type {
  AIModel,
  AIDetection,
  AIAlert,
  AIAnalytics,
  AIDashboard as AIDashboardData,
  AIModelPerformance,
} from "../../hooks/useAISurveillance"
