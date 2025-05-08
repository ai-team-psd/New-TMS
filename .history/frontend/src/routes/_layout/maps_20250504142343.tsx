
import { Box, Stack, Container, Heading } from "@chakra-ui/react"
import { createFileRoute } from "@tanstack/react-router"

export const Route = createFileRoute("/_layout/maps")({
  component: Maps,
})

function Maps() {
  return(
    <Container maxW="full">
      <Heading size="lg">خريطة مرور عمان</Heading>
      <Stack>
      </Stack>
    </Container>
  )
}