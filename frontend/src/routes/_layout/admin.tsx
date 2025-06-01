import { Badge, Container, Flex, Heading, Table, Tabs } from "@chakra-ui/react"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import { createFileRoute, useNavigate } from "@tanstack/react-router"
import React, { useState } from "react"
import { z } from "zod"

import { type UserPublic, UsersService } from "@/client"
import AddUser from "@/components/Admin/AddUser"
import { UserImportExport } from "@/components/Admin/UserImportExport"
import { VehicleManagement } from "@/components/Admin/VehicleManagement"
import { UserActionsMenu } from "@/components/Common/UserActionsMenu"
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
      UsersService.readUsers({ skip: (page - 1) * PER_PAGE, limit: PER_PAGE }),
    queryKey: ["users", { page }],
  }
}

export const Route = createFileRoute("/_layout/admin")({
  component: Admin,
  validateSearch: (search) => usersSearchSchema.parse(search),
})

function UsersTable({ refreshTrigger }: { refreshTrigger: number }) {
  const queryClient = useQueryClient()
  const currentUser = queryClient.getQueryData<UserPublic>(["currentUser"])
  const navigate = useNavigate({ from: Route.fullPath })
  const { page } = Route.useSearch()

  const { data, isLoading, isPlaceholderData, refetch } = useQuery({
    ...getUsersQueryOptions({ page }),
    placeholderData: (prevData) => prevData,
  })

  // Refetch when refreshTrigger changes
  React.useEffect(() => {
    if (refreshTrigger > 0) {
      refetch()
    }
  }, [refreshTrigger, refetch])

  const setPage = (page: number) =>
    navigate({
      search: (prev: { [key: string]: string }) => ({ ...prev, page }),
    })

  const users = data?.data.slice(0, PER_PAGE) ?? []
  const count = data?.count ?? 0

  if (isLoading) {
    return <PendingUsers />
  }

  return (
    <>
      <Table.Root size={{ base: "sm", md: "md" }}>
        <Table.Header>
          <Table.Row>
            <Table.ColumnHeader w="sm">الاسم الكامل</Table.ColumnHeader>
            <Table.ColumnHeader w="sm">البريد الإلكتروني</Table.ColumnHeader>
            <Table.ColumnHeader w="sm">الدور</Table.ColumnHeader>
            <Table.ColumnHeader w="sm">الحالة</Table.ColumnHeader>
            <Table.ColumnHeader w="sm">الإجراءات</Table.ColumnHeader>
          </Table.Row>
        </Table.Header>
        <Table.Body>
          {users?.map((user) => (
            <Table.Row key={user.id} opacity={isPlaceholderData ? 0.5 : 1}>
              <Table.Cell color={!user.full_name ? "gray" : "inherit"}>
                {user.full_name || "غير محدد"}
                {currentUser?.id === user.id && (
                  <Badge ml="1" colorPalette="teal">
                    أنت
                  </Badge>
                )}
              </Table.Cell>
              <Table.Cell truncate maxW="sm">
                {user.email}
              </Table.Cell>
              <Table.Cell>
                {user.is_superuser ? "مدير عام" : user.role || "مستخدم"}
              </Table.Cell>
              <Table.Cell>
                <Badge colorPalette={user.is_active ? "green" : "red"}>
                  {user.is_active ? "نشط" : "غير نشط"}
                </Badge>
              </Table.Cell>
              <Table.Cell>
                <UserActionsMenu
                  user={user}
                  disabled={currentUser?.id === user.id}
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

function Admin() {
  const [refreshTrigger, setRefreshTrigger] = useState(0)

  const handleRefresh = () => {
    setRefreshTrigger((prev) => prev + 1)
  }

  return (
    <Container maxW="full">
      <Heading size="lg" pt={12} mb={6}>
        لوحة الإدارة
      </Heading>

      <Tabs.Root defaultValue="users" variant="enclosed">
        <Tabs.List>
          <Tabs.Trigger value="users">إدارة المستخدمين</Tabs.Trigger>
          <Tabs.Trigger value="vehicles">إدارة المركبات</Tabs.Trigger>
          <Tabs.Trigger value="user-import-export">
            استيراد/تصدير المستخدمين
          </Tabs.Trigger>
        </Tabs.List>

        <Tabs.Content value="users" pt={4}>
          <AddUser />
          <UsersTable refreshTrigger={refreshTrigger} />
        </Tabs.Content>

        <Tabs.Content value="vehicles" pt={4}>
          <VehicleManagement />
        </Tabs.Content>

        <Tabs.Content value="user-import-export" pt={4}>
          <UserImportExport onRefresh={handleRefresh} />
        </Tabs.Content>
      </Tabs.Root>
    </Container>
  )
}
