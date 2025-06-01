import { Box, Flex, SimpleGrid, Stack, Text } from "@chakra-ui/react"
import { Progress } from "@chakra-ui/react"
import { Card } from "@chakra-ui/react"
import { Drawer } from "@chakra-ui/react"
import { Tabs } from "@chakra-ui/react"

import { CloseButton } from "../ui/close-button"

interface CustomDrawerProps {
  isOpen: boolean
  onClose: () => void
}

const CustomDrawer = ({ isOpen, onClose }: CustomDrawerProps) => {
  return (
    <Drawer.Root open={isOpen} onOpenChange={onClose} placement="end" size="xl">
      <Drawer.Positioner>
        <Drawer.Content width="lg">
          <Drawer.CloseTrigger position="absolute" top="4" right="4">
            <CloseButton size="sm" />
          </Drawer.CloseTrigger>
          <Drawer.Header bg="gray.600">إحصائيات المرور</Drawer.Header>
          <Drawer.Body bg="gray.600">
            <Tabs.Root defaultValue="daily" bg="gray.600">
              <Tabs.List dir="rtl">
                <Tabs.Trigger value="daily" color="gray.200">
                  يومي
                </Tabs.Trigger>
                <Tabs.Trigger value="weekly" color="gray.200">
                  أسبوعي
                </Tabs.Trigger>
                <Tabs.Trigger value="monthly" color="gray.200">
                  شهري
                </Tabs.Trigger>
              </Tabs.List>
              <Tabs.Content value="daily" dir="rtl" bg="gray.600">
                <Stack gap={6}>
                  <Box>
                    <Text fontWeight="medium" mb={3} color="gray.200">
                      مستويات الازدحام اليوم
                    </Text>
                    <Stack gap={4}>
                      {[
                        { time: "06:00", level: 45 },
                        { time: "09:00", level: 80 },
                        { time: "12:00", level: 60 },
                        { time: "15:00", level: 70 },
                        { time: "18:00", level: 85 },
                        { time: "21:00", level: 40 },
                      ].map((data, index) => (
                        <Box key={index}>
                          <Flex justify="space-between" mb={1}>
                            <Text fontSize="sm">{data.time}</Text>
                            <Text fontSize="sm" fontWeight="medium">
                              {data.level}%
                            </Text>
                          </Flex>
                          <Progress.Root value={data.level}>
                            <Progress.Track dir="rtl">
                              <Progress.Range
                                bg={
                                  data.level > 70
                                    ? "red.500"
                                    : data.level > 40
                                      ? "yellow.500"
                                      : "green.500"
                                }
                                borderRadius="full"
                              />
                            </Progress.Track>
                          </Progress.Root>
                        </Box>
                      ))}
                    </Stack>
                  </Box>
                  <SimpleGrid columns={2} gap={4}>
                    <Card.Root bg="colorPalette.700">
                      <Card.Body>
                        <Text fontSize="sm" color="gray.400">
                          ساعات الذروة
                        </Text>
                        <Text fontSize="xl" fontWeight="bold">
                          08:00 - 09:00
                        </Text>
                        <Text fontSize="sm" color="gray.400">
                          18:00 - 19:00
                        </Text>
                      </Card.Body>
                    </Card.Root>
                    <Card.Root bg="colorPalette.700">
                      <Card.Body>
                        <Text fontSize="sm" color="gray.400">
                          إجمالي الحوادث
                        </Text>
                        <Text fontSize="xl" fontWeight="bold">
                          24
                        </Text>
                        <Text fontSize="sm" color="red.500">
                          +12% عن الأمس
                        </Text>
                      </Card.Body>
                    </Card.Root>
                  </SimpleGrid>
                </Stack>
              </Tabs.Content>
              <Tabs.Content value="weekly">
                <Text>محتوى الإحصائيات الأسبوعية</Text>
              </Tabs.Content>
              <Tabs.Content value="monthly">
                <Text>محتوى الإحصائيات الشهرية</Text>
              </Tabs.Content>
            </Tabs.Root>
          </Drawer.Body>
        </Drawer.Content>
      </Drawer.Positioner>
    </Drawer.Root>
  )
}

export default CustomDrawer
