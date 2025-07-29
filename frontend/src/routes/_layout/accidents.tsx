import {
  Box,
  Card,
  Container,
  Heading,
  Icon,
  Text,
  VStack,
} from "@chakra-ui/react"
import { createFileRoute } from "@tanstack/react-router"
import { FaExclamationTriangle } from "react-icons/fa"
import { z } from "zod"

import AccidentManagementPage from "@/components/Accidents/AccidentManagementPage"
import { useRTL } from "@/hooks/useRTL"
import { useRolePermissions } from "@/hooks/useRolePermissions"

const accidentsSearchSchema = z.object({
  page: z.number().catch(1),
  view: z.enum(["list", "map", "analytics"]).catch("list"),
})

export const Route = createFileRoute("/_layout/accidents")({
  component: Accidents,
  validateSearch: (search) => accidentsSearchSchema.parse(search),
})

function Accidents() {
  const permissions = useRolePermissions()
  const { view } = Route.useSearch()
  const { getTextAlign } = useRTL()

  if (!permissions.canViewAccidents) {
    return (
      <Container maxW="full" py={8}>
        <Card.Root maxW="md" mx="auto">
          <Card.Body textAlign="center" py={12}>
            <VStack gap={6}>
              <Icon fontSize="4xl" color="red.500">
                <FaExclamationTriangle />
              </Icon>
              <Box>
                <Heading
                  size="lg"
                  mb={3}
                  color="red.500"
                  textAlign={getTextAlign()}
                >
                  غير مخول للوصول
                </Heading>
                <Text color="gray.400" textAlign={getTextAlign()}>
                  ليس لديك صلاحية الوصول إلى إدارة الحوادث المرورية
                </Text>
                <Text
                  color="gray.500"
                  fontSize="sm"
                  mt={2}
                  textAlign={getTextAlign()}
                >
                  يرجى التواصل مع المسؤول لطلب الصلاحيات المطلوبة
                </Text>
              </Box>
            </VStack>
          </Card.Body>
        </Card.Root>
      </Container>
    )
  }

  return (
    <Box minH="100vh" bg="gray.800">
      <AccidentManagementPage initialView={view} />
    </Box>
  )
}
