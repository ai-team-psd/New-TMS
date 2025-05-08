import { Drawer, 
  DrawerTrigger, 
  DrawerOverlay, 
  DrawerContent, 
  DrawerHeader, 
  DrawerBody, 
  DrawerCloseButton, 
  Tabs, TabList, Tab, 
  TabPanels, TabPanel, 
  Stack, Box, Text, Flex, 
  Progress, SimpleGrid, Card, CardBody } from '@chakra-ui/react';

interface CustomDrawerProps {
  isOpen: boolean;
  onClose: () => void;
}

export const CustomDrawer = ({ isOpen, onClose }: CustomDrawerProps) => {
  return (
    <Drawer.Root isOpen={isOpen} onClose={onClose}>
      <Drawer.Backdrop />
      <Drawer.Trigger />
      <Drawer.Positioner>
        <Drawer.Content>
          <Drawer.CloseTrigger />
          <Drawer.Header>
            <Drawer.Title>إحصائيات المرور</Drawer.Title>
          </Drawer.Header>
          <Drawer.Body>
            <Tabs>
              <TabList>
                <Tab>يومي</Tab>
                <Tab>أسبوعي</Tab>
                <Tab>شهري</Tab>
              </TabList>

              <TabPanels>
                <TabPanel>
                  <Stack spacing={6}>
                    <Box>
                      <Text fontWeight="medium" mb={3}>مستويات الازدحام اليوم</Text>
                      <Stack spacing={4}>
                        {[
                          { time: '06:00', level: 45 },
                          { time: '09:00', level: 80 },
                          { time: '12:00', level: 60 },
                          { time: '15:00', level: 70 },
                          { time: '18:00', level: 85 },
                          { time: '21:00', level: 40 },
                        ].map((data, index) => (
                          <Box key={index}>
                            <Flex justify="space-between" mb={1}>
                              <Text fontSize="sm">{data.time}</Text>
                              <Text fontSize="sm" fontWeight="medium">{data.level}%</Text>
                            </Flex>
                            <Progress
                              value={data.level}
                              colorScheme={data.level > 70 ? 'red' : data.level > 40 ? 'yellow' : 'green'}
                              borderRadius="full"
                            />
                          </Box>
                        ))}
                      </Stack>
                    </Box>

                    <SimpleGrid columns={2} spacing={4}>
                      <Card>
                        <CardBody>
                          <Text fontSize="sm" color="gray.400">ساعات الذروة</Text>
                          <Text fontSize="xl" fontWeight="bold">08:00 - 09:00</Text>
                          <Text fontSize="sm" color="gray.400">18:00 - 19:00</Text>
                        </CardBody>
                      </Card>
                      <Card>
                        <CardBody>
                          <Text fontSize="sm" color="gray.400">إجمالي الحوادث</Text>
                          <Text fontSize="xl" fontWeight="bold">24</Text>
                          <Text fontSize="sm" color="red.500">+12% عن الأمس</Text>
                        </CardBody>
                      </Card>
                    </SimpleGrid>
                  </Stack>
                </TabPanel>

                <TabPanel>
                  <Text>محتوى الإحصائيات الأسبوعية</Text>
                </TabPanel>

                <TabPanel>
                  <Text>محتوى الإحصائيات الشهرية</Text>
                </TabPanel>
              </TabPanels>
            </Tabs>
          </Drawer.Body>
        </Drawer.Content>
      </Drawer.Positioner>
    </Drawer.Root>
  );
};
