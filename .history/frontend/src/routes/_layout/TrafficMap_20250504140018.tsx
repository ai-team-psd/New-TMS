import { useEffect, useState } from 'react';
import {
  Box,
  Heading,
  Flex,
  Stack,
  Card,
  CardBody,
  Text,
  Select,
  HStack,
  Button,
  Menu,
  MenuButton,
  MenuList,
  MenuItem,
  Drawer,
  DrawerBody,
  DrawerHeader,
  DrawerOverlay,
  DrawerContent,
  DrawerCloseButton,
  useDisclosure,
  Tab,
  TabList,
  TabPanel,
  TabPanels,
  Tabs,
  Progress,
  SimpleGrid,
} from '@chakra-ui/react';
import { MapContainer, TileLayer, Marker, Popup, Circle, LayersControl, ZoomControl } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import { BarChart2, AlertTriangle, Car, Construction, CloudRain, ChevronDown } from 'lucide-react';

// عمان coordinates
const AMMAN_CENTER: [number, number] = [31.9775, 36.0489];
const ZOOM_LEVEL = 12;

export default function TrafficMap() {
  const { isOpen, onOpen, onClose } = useDisclosure();
  const [timeFilter, setTimeFilter] = useState('last-hour');
  const [regionFilter, setRegionFilter] = useState('all');

  useEffect(() => {
    setTimeout(() => {
      window.dispatchEvent(new Event('resize'));
    }, 200);
  }, []);

  return (
    <Box h="calc(100vh - 4rem)">
      <Flex h="full" direction="column">
        <Flex justify="space-between" align="center" mb={4}>
          <Heading size="lg">خريطة مرور عمان</Heading>
          <HStack spacing={2}>
            <Menu>
              <MenuButton
                as={Button}
                rightIcon={<ChevronDown size={16} />}
                size="sm"
                variant="outline"
              >
                النطاق الزمني
              </MenuButton>
              <MenuList>
                <MenuItem onClick={() => setTimeFilter('last-hour')}>آخر ساعة</MenuItem>
                <MenuItem onClick={() => setTimeFilter('morning')}>ساعة الذروة الصباحية</MenuItem>
                <MenuItem onClick={() => setTimeFilter('evening')}>ساعة الذروة المسائية</MenuItem>
                <MenuItem onClick={() => setTimeFilter('custom')}>تخصيص</MenuItem>
              </MenuList>
            </Menu>
            <Button
              leftIcon={<BarChart2 size={16} />}
              size="sm"
              colorScheme="blue"
              onClick={onOpen}
            >
              الإحصائيات
            </Button>
          </HStack>
        </Flex>

        <Flex flex="1" gap={4}>
          <Card w="64" display={{ base: 'none', lg: 'block' }}>
            <CardBody>
              <Stack spacing={4}>
                <Box>
                  <Text fontWeight="medium" mb={2}>التصفية</Text>
                  <Stack spacing={3}>
                    <Select
                      size="sm"
                      value={regionFilter}
                      onChange={(e) => setRegionFilter(e.target.value)}
                    >
                      <option value="all">جميع المناطق</option>
                      <option value="downtown">وسط البلد</option>
                      <option value="north">شمال عمان</option>
                      <option value="south">جنوب عمان</option>
                    </Select>
                  </Stack>
                </Box>

                <Box>
                  <Text fontWeight="medium" mb={2}>الطبقات</Text>
                  <Stack spacing={2}>
                    <Button size="sm" leftIcon={<Car size={16} />} justifyContent="flex-start" variant="ghost">
                      حركة المرور
                    </Button>
                    <Button size="sm" leftIcon={<AlertTriangle size={16} />} justifyContent="flex-start" variant="ghost">
                      الحوادث
                    </Button>
                    <Button size="sm" leftIcon={<Construction size={16} />} justifyContent="flex-start" variant="ghost">
                      أعمال الصيانة
                    </Button>
                    <Button size="sm" leftIcon={<CloudRain size={16} />} justifyContent="flex-start" variant="ghost">
                      الطقس
                    </Button>
                  </Stack>
                </Box>

                <Box>
                  <Text fontWeight="medium" mb={2}>إحصائيات سريعة</Text>
                  <Stack spacing={3}>
                    <Card variant="outline">
                      <CardBody py={3}>
                        <Text fontSize="sm" color="gray.400">الحوادث النشطة</Text>
                        <Text fontSize="2xl" fontWeight="bold">12</Text>
                      </CardBody>
                    </Card>
                    <Card variant="outline">
                      <CardBody py={3}>
                        <Text fontSize="sm" color="gray.400">متوسط السرعة</Text>
                        <Text fontSize="2xl" fontWeight="bold">42 كم/س</Text>
                      </CardBody>
                    </Card>
                  </Stack>
                </Box>
              </Stack>
            </CardBody>
          </Card>

          <Box flex="1" position="relative" borderRadius="lg" overflow="hidden">
            <MapContainer
              center={AMMAN_CENTER}
              zoom={ZOOM_LEVEL}
              style={{ height: '100%', width: '100%' }}
              zoomControl={false}
            >
              <ZoomControl position="bottomright" />
              <LayersControl position="topright">
                <LayersControl.BaseLayer checked name="خريطة الشوارع">
                  <TileLayer
                    attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                    url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                  />
                </LayersControl.BaseLayer>
              </LayersControl>
            </MapContainer>
          </Box>
        </Flex>
      </Flex>

      <Drawer
        isOpen={isOpen}
        placement="right"
        onClose={onClose}
        size="lg"
      >
        <DrawerOverlay />
        <DrawerContent>
          <DrawerCloseButton />
          <DrawerHeader>إحصائيات المرور</DrawerHeader>

          <DrawerBody>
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
          </DrawerBody>
        </DrawerContent>
      </Drawer>
    </Box>
  );
}
