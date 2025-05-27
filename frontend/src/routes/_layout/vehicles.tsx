import React from 'react'
import { createFileRoute } from '@tanstack/react-router'
import { Box, Container, Heading } from '@chakra-ui/react'

export const Route = createFileRoute('/_layout/vehicles')({
  component: VehiclesComponent,
})

function VehiclesComponent() {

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