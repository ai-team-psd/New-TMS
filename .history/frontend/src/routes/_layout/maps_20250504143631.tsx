
import { Box, Stack, Container, Heading, Menu, Button } from "@chakra-ui/react"
import { useState } from "react"
import { createFileRoute } from "@tanstack/react-router"

export const Route = createFileRoute("/_layout/maps")({
  component: Maps,
})

function Maps() {
  const [timeFilter, setTimeFilter] = useState('last-hour')

  return(
    <Container maxW="full">
      <Heading size="lg">خريطة مرور عمان</Heading>
      <Stack>
        <Menu.Root>
          <Menu.Trigger>
            <Button
              size="sm"
              variant="outline" 
              display="flex"
              alignItems="center"
              gap={2}
            >
              النطاق الزمني
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <polyline points="6 9 12 15 18 9"></polyline>
              </svg>
            </Button>
          </Menu.Trigger>
          <Menu.Positioner>
            <Menu.Content>
              <Menu.Item value="last-hour" onClick={() => setTimeFilter('last-hour')}>
                آخر ساعة
              </Menu.Item>
              <Menu.Item value="morning" onClick={() => setTimeFilter('morning')}>
                ساعة الذروة الصباحية
              </Menu.Item>
              <Menu.Item value="evening" onClick={() => setTimeFilter('evening')}>
                ساعة الذروة المسائية
              </Menu.Item>
              <Menu.Item value="custom" onClick={() => setTimeFilter('custom')}>
                تخصيص
              </Menu.Item>
            </Menu.Content>
          </Menu.Positioner>
        </Menu.Root>
      </Stack>
    </Container>
  )
}