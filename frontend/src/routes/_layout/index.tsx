import { Alert } from "@/components/Dashboard/Alert"
import { StatCard } from "@/components/Dashboard/StatCard"
import MapComponent from "@/components/Map/MapComponent"
import {
  useANPRDaily,
  useANPRHourly,
  useANPRMinutely,
} from "@/hooks/useANPRTimeline"
import useAuth from "@/hooks/useAuth"
import { useDashboardData } from "@/hooks/useDashboard"
import {
  Badge,
  Box,
  Card,

  Container,
  Flex,
  Grid,
  GridItem,
  HStack,
  Heading,
  Progress,
  SimpleGrid,
  Stack,
  Text,
} from "@chakra-ui/react"

import { createFileRoute } from "@tanstack/react-router"
import {
  AlertCircle,
  Car,
  TrendingDown,
} from "lucide-react"

export const Route = createFileRoute("/_layout/")({
  component: Dashboard,
})

function Dashboard() {
  const {} = useAuth()
  const { stats, loading, error } = useDashboardData()

  const {
    anprMinutely,

    averageChange: averageChangeMinutely,
  } = useANPRMinutely()
  const {
    anprHourly,
    anprHourlyLoading,
    anprHourlyError,
    averageChange: avarageChangeHourly,
  } = useANPRHourly()
  const {
    anprDaily,
    anprDailyLoading,
    anprDailyError,
    averageChange: averageChangeDaily,
  } = useANPRDaily()
  if (loading) return <div>جاري التحميل...</div>
  if (error) return <div>{error}</div>

  return (
    <>
      <Container maxW="full">
        <Stack gap={6}>
          <Flex justify="space-between" align="center">
            <Heading size="lg">لوحة تحكم إدارة المرور</Heading>
            <Text color="gray.400">مرحباً بك، المشرف</Text>
          </Flex>

          <SimpleGrid columns={4} gap={12} mx={"4"}>
            <StatCard
              title="المركبات النشطة"
              value={stats.activeVehicles.toString()}
              change={12}
              icon={Car}
              color="blue"
            />
            <StatCard
              title="متوسط السرعة"
              value={`${stats.averageSpeed} كم/س`}
              change={-8}
              icon={TrendingDown}
              color="purple"
            />
            <StatCard
              title="نقاط الازدحام"
              value={stats.congestionPoints.toString()}
              change={-25}
              icon={TrendingDown}
              color="green"
            />
            <StatCard
              title="الحوادث النشطة"
              value={stats.activeIncidents.toString()}
              change={100}
              icon={AlertCircle}
              color="red"
            />
          </SimpleGrid>

          <Grid
            templateColumns={{ base: "repeat(1, 1fr)", lg: "repeat(3, 1fr)" }}
            gap={5}
            mx={"4"}
          >
            <GridItem colSpan={{ base: 1, lg: 2 }}>
              <Card.Root
                bg={"#1f2937"}
                borderWidth={"1px"}
                borderColor={"gray.500"}
              >
                <Card.Header>
                  <Heading size="md" color={"gray.200"}>
                    تحليل حركة المرور
                  </Heading>
                </Card.Header>
                <Card.Body bg={"#1f2937"}>
                  <Box
                    h="400px"
                    bg="gray.400"
                    borderRadius="md"
                    p={4}
                    borderWidth={"1px"}
                    borderColor={"gray.400"}
                  >
                    <MapComponent
                      height="100%"
                      setShowChart={() => {}}
                      setCamNumber={() => {}}
                      position={{ lat: 31.9522, lng: 35.9334 }}
                      zoom={13}
                      stateFilter="roads"
                    />
                  </Box>
                </Card.Body>
              </Card.Root>
            </GridItem>

            <GridItem>
              <Card.Root
                bg={"#1f2937"}
                borderWidth={"1px"}
                borderColor={"gray.500"}
              >
                <Card.Header>
                  <Heading size="md" color={"gray.200"}>
                    التنبيهات الأخيرة
                  </Heading>
                </Card.Header>
                <Card.Body bg={"#1f2937"}>
                  <Stack gap={4} h="400px" overflowY="auto">
                    <Alert
                      title="مركبة مطلوبة"
                      location="البوابة الشمالية - نظام قراءة اللوحات"
                      time="منذ دقيقتين"
                      severity="low"
                    />
                    <Alert
                      title="ازدحام شديد"
                      location="الشارع الرئيسي والشارع الخامس"
                      time="منذ 5 دقائق"
                      severity="high"
                    />
                    <Alert
                      title="عطل في إشارة المرور"
                      location="الجسر الغربي"
                      time="منذ 15 دقيقة"
                      severity="medium"
                    />
                    <Alert
                      title="مركبة مطلوبة"
                      location="البوابة الشمالية - نظام قراءة اللوحات"
                      time="منذ دقيقتين"
                      severity="low"
                    />
                    <Alert
                      title="ازدحام شديد"
                      location="الشارع الرئيسي والشارع الخامس"
                      time="منذ 5 دقائق"
                      severity="high"
                    />
                    <Alert
                      title="عطل في إشارة المرور"
                      location="الجسر الغربي"
                      time="منذ 15 دقيقة"
                      severity="medium"
                    />
                  </Stack>
                </Card.Body>
              </Card.Root>
            </GridItem>

            <GridItem colSpan={{ base: 1, lg: 2 }}>
              <Card.Root
                bg={"#1f2937"}
                borderWidth={"1px"}
                borderColor={"gray.500"}
              >
                <Card.Header>
                  <Heading size="md" color={"gray.200"}>
                    نظام قراءة اللوحات
                  </Heading>
                </Card.Header>
                <Card.Body bg={"#1f2937"}>
                  <SimpleGrid
                    columns={{ base: 1, md: 2, lg: 4 }}
                    gap={4}
                    bg={"#1f2937"}
                  >
                    <Card.Root
                      bg={"#1f2937"}
                      borderWidth={"1px"}
                      borderColor={"gray.500"}
                    >
                      <Card.Body>
                        {anprHourlyLoading && (
                          <Flex gap={2} justify={"center"} align={"center"}>
                            <Text color="gray.200">المركبات المكتشفة</Text>
                            <Text color="red.300">جاري التحميل</Text>
                          </Flex>
                        )}
                        {anprHourlyError && (
                          <Flex gap={2} justify={"center"} align={"center"}>
                            <Text color="gray.200">المركبات المكتشفة</Text>
                            <Text color="red.300">خطأ اثناء التحميل</Text>
                          </Flex>
                        )}
                        <Flex gap={2} justify={"center"} align={"center"}>
                          <Text color="gray.200">المركبات المكتشفة</Text>
                          <Text
                            borderRadius={"md"}
                            borderWidth={"1px"}
                            borderColor={"transparent"}
                            bg={"gray.500"}
                            p={1}
                            top={-5}
                            right={2}
                            color={"orange.200"}
                          >
                            بالدقيقة
                          </Text>{" "}
                        </Flex>
                        <Text
                          fontSize="2xl"
                          fontWeight="bold"
                          color={"gray.200"}
                        >
                          {anprMinutely?.count}
                        </Text>
                        <Text fontSize="sm" color="green.500" direction={"rtl"}>
                          %{averageChangeMinutely} عن 10 دقائق الماضية
                        </Text>
                      </Card.Body>
                    </Card.Root>
                    <Card.Root
                      bg={"#1f2937"}
                      borderWidth={"1px"}
                      borderColor={"gray.500"}
                    >
                      <Card.Body>
                        <Flex gap={2} justify={"center"} align={"center"}>
                          <Text color="gray.200">المركبات المكتشفة</Text>
                          <Text
                            borderRadius={"md"}
                            borderWidth={"1px"}
                            borderColor={"transparent"}
                            bg={"gray.500"}
                            p={1}
                            top={-5}
                            right={2}
                            color={"orange.200"}
                          >
                            بالساعة
                          </Text>{" "}
                        </Flex>
                        <Text
                          fontSize="2xl"
                          fontWeight="bold"
                          color={"gray.200"}
                        >
                          {anprHourly?.count}
                        </Text>
                        <Progress.Root value={avarageChangeHourly / 100}>
                          <Progress.Track>
                            <Progress.Range />
                          </Progress.Track>
                          <Progress.Label />
                          <Progress.ValueText />
                        </Progress.Root>
                        <Text fontSize="sm" color="green.500" direction={"rtl"}>
                          %{avarageChangeHourly} عن 10 دقائق الماضية
                        </Text>
                      </Card.Body>
                    </Card.Root>
                    <Card.Root
                      bg={"#1f2937"}
                      borderWidth={"1px"}
                      borderColor={"gray.500"}
                    >
                      <Card.Body>
                        {anprDailyLoading && (
                          <Flex gap={2} justify={"center"} align={"center"}>
                            <Text color="gray.200">المركبات المكتشفة</Text>
                            <Text color="red.300">جاري التحميل</Text>
                          </Flex>
                        )}
                        {anprDailyError && (
                          <Flex gap={2} justify={"center"} align={"center"}>
                            <Text color="gray.200">المركبات المكتشفة</Text>
                            <Text color="red.300">خطأ اثناء التحميل</Text>
                          </Flex>
                        )}
                        <Flex gap={2} justify={"center"} align={"center"}>
                          <Text color="gray.200">المركبات المكتشفة</Text>
                          <Text
                            borderRadius={"md"}
                            borderWidth={"1px"}
                            borderColor={"transparent"}
                            bg={"gray.500"}
                            p={1}
                            top={-5}
                            right={2}
                            color={"orange.200"}
                          >
                            باليوم
                          </Text>{" "}
                        </Flex>
                        <Text
                          fontSize="2xl"
                          fontWeight="bold"
                          color={"gray.200"}
                        >
                          {anprDaily?.count}
                        </Text>
                        <Text fontSize="sm" color="green.500" direction={"rtl"}>
                          %{averageChangeDaily} عن 10 دقائق الماضية
                        </Text>
                      </Card.Body>
                    </Card.Root>
                    <Card.Root
                      bg={"#1f2937"}
                      borderWidth={"1px"}
                      borderColor={"gray.500"}
                    >
                      <Card.Body>
                        <Text color="gray.200">تنبيهات نشطة</Text>
                        <HStack gap={2} mt={1}>
                          <Text
                            fontSize="2xl"
                            fontWeight="bold"
                            color={"gray.200"}
                          >
                            3
                          </Text>
                          <Badge colorScheme="red">عاجل</Badge>
                        </HStack>
                        <Text fontSize="sm" color="red.500">
                          +2 خلال الساعة
                        </Text>
                      </Card.Body>
                    </Card.Root>
                  </SimpleGrid>
                </Card.Body>
              </Card.Root>
            </GridItem>
          </Grid>
        </Stack>
      </Container>
    </>
  )
}
