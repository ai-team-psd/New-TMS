
import { Box, Stack, Container, Heading, Menu } from "@chakra-ui/react"
import { createFileRoute } from "@tanstack/react-router"

export const Route = createFileRoute("/_layout/maps")({
  component: Maps,
})

function Maps() {
  return(
    <Container maxW="full">
      <Heading size="lg">خريطة مرور عمان</Heading>
      <Stack>
      <Menu.Root>
        <Menu.Trigger />
        <Menu.Positioner>
          <Menu.Content>
            <Menu.Item value="some-value">Menu Item Text</Menu.Item>

            <Menu.ItemGroup>
              <Menu.Item value="some-value">Menu Item Text</Menu.Item>
            </Menu.ItemGroup>

            <Menu.Separator />
            <Menu.Arrow />

            <Menu.CheckboxItem value="some-value" checked={false}>
              <Menu.ItemIndicator />
            </Menu.CheckboxItem>

            <Menu.RadioItemGroup value="some-value">
              <Menu.RadioItem value="some-value">
                <Menu.ItemIndicator />
              </Menu.RadioItem>
            </Menu.RadioItemGroup>
          </Menu.Content>
        </Menu.Positioner>
      </Menu.Root>
      </Stack>
    </Container>
  )
}