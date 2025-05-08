
import { Box } from "@chakra-ui/react"
import { createFileRoute } from "@tanstack/react-router"

export const Route = createFileRoute("/_layout/maps")({
  component: Maps,
})

function Maps() {
  return <Box>Maps</Box>
}