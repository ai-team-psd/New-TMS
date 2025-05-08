
import { Box } from "@chakra-ui/react"
import { createFileRoute } from "@tanstack/react-router"
import TrafficMap from "./TrafficMap"

export const Route = createFileRoute("/_layout/maps")({
  component: TrafficMap,
})