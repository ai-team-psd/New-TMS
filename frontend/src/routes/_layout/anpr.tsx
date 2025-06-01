import { Box, Container, Heading } from "@chakra-ui/react"
import { createFileRoute } from "@tanstack/react-router"


export const Route = createFileRoute("/_layout/anpr")({
  component: AnprComponent,
})

function AnprComponent() {
  return (
    <Container maxW="full" p={4}>
      <Box>
        <Heading size="lg" mb={4}>
          إدارة المركبات
        </Heading>
      </Box>
    </Container>
  )
}
