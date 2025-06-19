import RoadStatusDashboard from "@/components/RoadStatus/RoadStatusDashboard"
import { createFileRoute } from "@tanstack/react-router"

export const Route = createFileRoute("/_layout/road-status")({
  component: RoadStatusPage,
})

function RoadStatusPage() {
  return <RoadStatusDashboard />
}
