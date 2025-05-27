import React, { useState } from 'react'
import { Box, Stack, Heading, Tabs } from '@chakra-ui/react'

import { VehiclesList } from '../Vehicles/VehiclesList'
import { VehicleImportExport } from '../Vehicles/VehicleImportExport'

export const VehicleManagement: React.FC = () => {
  const [refreshTrigger, setRefreshTrigger] = useState(0)

  const handleRefresh = () => {
    setRefreshTrigger(prev => prev + 1)
  }

  return (
    <Stack gap={6} align="stretch">
      <Heading size="md">إدارة المركبات</Heading>
      
      <Tabs.Root defaultValue="vehicles" variant="enclosed">
        <Tabs.List>
          <Tabs.Trigger value="vehicles">قائمة المركبات</Tabs.Trigger>
          <Tabs.Trigger value="import-export">استيراد وتصدير</Tabs.Trigger>
        </Tabs.List>

        <Tabs.Content value="vehicles" pt={4}>
          <VehiclesList key={refreshTrigger} />
        </Tabs.Content>

        <Tabs.Content value="import-export" pt={4}>
          <VehicleImportExport onRefresh={handleRefresh} />
        </Tabs.Content>
      </Tabs.Root>
    </Stack>
  )
} 