import { Badge, Container, Flex, Heading, Table } from "@chakra-ui/react"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import { createFileRoute, useNavigate } from "@tanstack/react-router"
import { z } from "zod"

import { type AccidentPublic, AccidentsService } from "@/client"
import AddAccident from "@/components/Accidents/AddAccident"
import { AccidentActionsMenu } from "@/components/Accidents/AccidentActionMenu"
import PendingUsers from "@/components/Pending/PendingUsers"
import {
  PaginationItems,
  PaginationNextTrigger,
  PaginationPrevTrigger,
  PaginationRoot,
} from "@/components/ui/pagination.tsx"

const usersSearchSchema = z.object({
  page: z.number().catch(1),
})

const PER_PAGE = 5

function getUsersQueryOptions({ page }: { page: number }) {
  return {
    queryFn: () =>
      AccidentsService.readAccidents({ skip: (page - 1) * PER_PAGE, limit: PER_PAGE }),
    queryKey: ["accidents", { page }],
  }
}

export const Route = createFileRoute("/_layout/accidents")({
  component: Accidents,
  validateSearch: (search) => usersSearchSchema.parse(search),
})

function AccidentsTable() {
  const queryClient = useQueryClient()
  const navigate = useNavigate({ from: Route.fullPath })
  const { page } = Route.useSearch()

  const { data, isLoading, isPlaceholderData } = useQuery({
    ...getUsersQueryOptions({ page }),
    placeholderData: (prevData) => prevData,
  })

  const setPage = (page: number) =>
    navigate({
      search: (prev: { [key: string]: string }) => ({ ...prev, page }),
    })

  const accidents = data?.data.slice(0, PER_PAGE) ?? []
  const count = data?.count ?? 0

  if (isLoading) {
    return <PendingUsers />
  }

  return (
    <>
      <Table.Root size={{ base: "sm", md: "md" }}>
        <Table.Header>
          <Table.Row>
            <Table.ColumnHeader w="sm">Accident Number</Table.ColumnHeader>
            <Table.ColumnHeader w="sm">Accident Type</Table.ColumnHeader>
            <Table.ColumnHeader w="sm">Accident Date</Table.ColumnHeader>
            <Table.ColumnHeader w="sm">Accident Location</Table.ColumnHeader>
            <Table.ColumnHeader w="sm">Actions</Table.ColumnHeader>
          </Table.Row>
        </Table.Header>
        <Table.Body>
          {accidents?.map((accident) => (
            <Table.Row key={accident.id} opacity={isPlaceholderData ? 0.5 : 1}>
              <Table.Cell color={!accident.number_accident ? "gray" : "inherit"}>
                  <Badge ml="1" colorScheme="teal">
                    {accident.number_accident}
                  </Badge>
              </Table.Cell>
              <Table.Cell truncate maxW="sm">
                {accident.city}
              </Table.Cell>
              <Table.Cell>
                {accident.status}
              </Table.Cell>
              <Table.Cell>
                <AccidentActionsMenu
                  accident={accident}
                />
              </Table.Cell>
            </Table.Row>
          ))}
        </Table.Body>
      </Table.Root>
      <Flex justifyContent="flex-end" mt={4}>
        <PaginationRoot
          count={count}
          pageSize={PER_PAGE}
          onPageChange={({ page }) => setPage(page)}
        >
          <Flex>
            <PaginationPrevTrigger />
            <PaginationItems />
            <PaginationNextTrigger />
          </Flex>
        </PaginationRoot>
      </Flex>
    </>
  )
}

function Accidents() {
  return (
    <Container maxW="full">
      <Heading size="lg" pt={12}>
        Accidents Management
      </Heading>

      <AddAccident />
      <AccidentsTable />
    </Container>
  )
}