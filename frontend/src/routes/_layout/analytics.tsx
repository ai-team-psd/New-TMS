import { createFileRoute } from "@tanstack/react-router"
import {
  Box,
  Container,
  Heading,
  Grid,
  Card,
  Stat,
  Spinner,
  Text,
  Alert,
  Tabs
} from "@chakra-ui/react"
import { useState, useMemo } from "react"
import { useRoads } from "../../hooks/useRoads"
import { useRTL } from "../../hooks/useRTL"
import {
  generateRoadTrafficData,
  generateAnalyticsOverview,
  type RoadTrafficData
} from "../../utils/mockDataGenerators"
import {
  formatArabicNumber,
  getTrendIndicator
} from "../../utils/analyticsUtils"
import {
  TrafficPredictionChart,
  RoadComparisonChart,
  PeakHoursHeatmap,
  PredictionAccuracy
} from "../../components/Analytics"

function AnalyticsPage() {
  const { getTextAlign, getMarginStart } = useRTL()
  const [selectedRoadId, setSelectedRoadId] = useState<string>("")
  
  // Fetch roads data
  const { roads, isLoadingRoads, roadsError } = useRoads({ limit: 50 })
  
  // Generate mock analytics data
  const analyticsData = useMemo(() => {
    if (!roads.length) return null
    
    const roadsTrafficData: RoadTrafficData[] = roads.map(road => 
      generateRoadTrafficData(road)
    )
    
    const overview = generateAnalyticsOverview(roadsTrafficData)
    
    return {
      roadsTrafficData,
      overview
    }
  }, [roads])
  
  // Set default selected road
  const selectedRoadData = useMemo(() => {
    if (!analyticsData || !selectedRoadId) {
      return analyticsData?.roadsTrafficData[0] || null
    }
    return analyticsData.roadsTrafficData.find(road => road.roadId === selectedRoadId) || null
  }, [analyticsData, selectedRoadId])

  if (isLoadingRoads) {
    return (
      <Container maxW="container.xl" py={8}>
        <Box display="flex" justifyContent="center" alignItems="center" minH="400px">
          <Spinner size="xl" />
          <Text {...getMarginStart("16px")}>جاري تحميل البيانات التحليلية...</Text>
        </Box>
      </Container>
    )
  }

  if (roadsError || !analyticsData) {
    return (
      <Container maxW="container.xl" py={8}>
        <Alert.Root status="error">
          <Alert.Indicator />
          <Alert.Title>خطأ في تحميل البيانات!</Alert.Title>
          <Alert.Description>
            حدث خطأ أثناء تحميل بيانات الطرق. يرجى المحاولة مرة أخرى.
          </Alert.Description>
        </Alert.Root>
      </Container>
    )
  }

  const { overview } = analyticsData
  const trendIndicator = getTrendIndicator(
    overview.trafficTrend === 'increasing' ? 10 : 
    overview.trafficTrend === 'decreasing' ? -10 : 0
  )

  return (
    <Container maxW="container.xl" py={8}>
      {/* Header */}
      <Box mb={8}>
        <Heading size="2xl" textAlign={getTextAlign()} mb={4}>
          📊 التحليلات والتنبؤات المرورية
        </Heading>
        <Text 
          fontSize="lg" 
          color="fg.muted" 
          textAlign={getTextAlign()}
        >
          تحليل شامل لحركة المرور مع التنبؤات المبنية على الوقت وعدد المركبات
        </Text>
      </Box>

      {/* Overview Cards */}
      <Grid templateColumns={{ base: '1fr', md: 'repeat(2, 1fr)', lg: 'repeat(4, 1fr)' }} gap={6} mb={8}>
        <Card.Root>
          <Card.Body>
            <Stat.Root>
              <Stat.Label>إجمالي الطرق المراقبة</Stat.Label>
              <Stat.ValueText fontSize="3xl" color="blue.500">
                {formatArabicNumber(overview.totalRoads)}
              </Stat.ValueText>
            </Stat.Root>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body>
            <Stat.Root>
              <Stat.Label>متوسط الحركة اليومية</Stat.Label>
              <Stat.ValueText fontSize="3xl" color="green.500">
                {formatArabicNumber(overview.averageDailyTraffic)}
              </Stat.ValueText>
              <Stat.HelpText>مركبة/يوم</Stat.HelpText>
            </Stat.Root>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body>
            <Stat.Root>
              <Stat.Label>وقت الذروة</Stat.Label>
              <Stat.ValueText fontSize="3xl" color="orange.500">
                {overview.peakTrafficTime}
              </Stat.ValueText>
              <Stat.HelpText>الوقت الأكثر ازدحاماً</Stat.HelpText>
            </Stat.Root>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body>
            <Stat.Root>
              <Stat.Label>دقة التنبؤات</Stat.Label>
              <Stat.ValueText fontSize="3xl" color="purple.500">
                {formatArabicNumber(Math.round(overview.predictionAccuracy * 100))}%
              </Stat.ValueText>
              <Stat.HelpText>
                <Box display="flex" alignItems="center">
                  <Text color={trendIndicator.color}>{trendIndicator.arrow}</Text>
                  <Text {...getMarginStart("8px")}>{trendIndicator.description}</Text>
                </Box>
              </Stat.HelpText>
            </Stat.Root>
          </Card.Body>
        </Card.Root>
      </Grid>

      {/* Main Analytics Content */}
      <Tabs.Root defaultValue="predictions" variant="enclosed" size="lg">
        <Tabs.List mb={6}>
          <Tabs.Trigger value="predictions">التنبؤات المرورية</Tabs.Trigger>
          <Tabs.Trigger value="comparison">مقارنة الطرق</Tabs.Trigger>
          <Tabs.Trigger value="patterns">أنماط الحركة</Tabs.Trigger>
          <Tabs.Trigger value="accuracy">دقة التنبؤات</Tabs.Trigger>
        </Tabs.List>

        <Tabs.Content value="predictions">
          <Grid templateColumns={{ base: '1fr', xl: '2fr 1fr' }} gap={6}>
            <Card.Root>
              <Card.Header>
                <Heading size="lg">التنبؤ بحركة المرور - الأسبوع القادم</Heading>
                <Text color="fg.muted">
                  تنبؤات مبنية على البيانات التاريخية وأنماط الحركة
                </Text>
              </Card.Header>
              <Card.Body>
                {selectedRoadData && (
                  <TrafficPredictionChart 
                    roadData={selectedRoadData}
                    height={400}
                  />
                )}
              </Card.Body>
            </Card.Root>

            <Box>
              <Card.Root mb={6}>
                <Card.Header>
                  <Heading size="md">اختيار الطريق</Heading>
                </Card.Header>
                <Card.Body>
                  <select
                    value={selectedRoadId}
                    onChange={(e) => setSelectedRoadId(e.target.value)}
                    style={{
                      width: '100%',
                      padding: '8px 12px',
                      borderRadius: '8px',
                      border: '2px solid #E2E8F0',
                      fontSize: '14px'
                    }}
                  >
                    {analyticsData.roadsTrafficData.map(road => (
                      <option key={road.roadId} value={road.roadId}>
                        {road.roadName}
                      </option>
                    ))}
                  </select>
                </Card.Body>
              </Card.Root>

              <Card.Root>
                <Card.Header>
                  <Heading size="md">الطرق الأكثر ازدحاماً</Heading>
                </Card.Header>
                <Card.Body>
                  {overview.busyRoads.map((road, index) => (
                    <Box 
                      key={index}
                      p={3}
                      bg="bg.muted"
                      borderRadius="md"
                      mb={3}
                      _last={{ mb: 0 }}
                    >
                      <Text fontWeight="bold" mb={1}>
                        {road.roadName}
                      </Text>
                      <Text fontSize="sm" color="fg.muted">
                        متوسط: {formatArabicNumber(road.averageTraffic)} مركبة
                      </Text>
                      <Text 
                        fontSize="sm" 
                        color={road.growth > 0 ? "red.500" : "green.500"}
                      >
                        {road.growth > 0 ? '↗' : '↘'} {formatArabicNumber(Math.abs(road.growth))}%
                      </Text>
                    </Box>
                  ))}
                </Card.Body>
              </Card.Root>
            </Box>
          </Grid>
        </Tabs.Content>

        <Tabs.Content value="comparison">
          <Card.Root>
            <Card.Header>
              <Heading size="lg">مقارنة أداء الطرق</Heading>
              <Text color="fg.muted">
                مقارنة متوسط حركة المرور بين الطرق المختلفة
              </Text>
            </Card.Header>
            <Card.Body>
              <RoadComparisonChart 
                roadsData={analyticsData.roadsTrafficData.slice(0, 10)}
                height={400}
              />
            </Card.Body>
          </Card.Root>
        </Tabs.Content>

        <Tabs.Content value="patterns">
          <Grid templateColumns={{ base: '1fr', lg: '1fr 1fr' }} gap={6}>
            <Card.Root>
              <Card.Header>
                <Heading size="lg">ساعات الذروة</Heading>
                <Text color="fg.muted">
                  كثافة الحركة على مدار ٢٤ ساعة
                </Text>
              </Card.Header>
              <Card.Body>
                {selectedRoadData && (
                  <PeakHoursHeatmap 
                    roadData={selectedRoadData}
                    height={300}
                  />
                )}
              </Card.Body>
            </Card.Root>

            <Card.Root>
              <Card.Header>
                <Heading size="lg">الأنماط الأسبوعية</Heading>
                <Text color="fg.muted">
                  متوسط الحركة حسب أيام الأسبوع
                </Text>
              </Card.Header>
              <Card.Body>
                {selectedRoadData && (
                  <Box>
                    {selectedRoadData.weeklyPattern.map((day, index) => (
                      <Box 
                        key={index}
                        display="flex" 
                        justifyContent="space-between" 
                        alignItems="center"
                        p={3}
                        borderBottom="1px solid"
                        borderColor="border.muted"
                        _last={{ borderBottom: 'none' }}
                      >
                        <Text fontWeight="bold">{day.day}</Text>
                        <Text color="blue.500">
                          {formatArabicNumber(day.averageCount)} مركبة
                        </Text>
                      </Box>
                    ))}
                  </Box>
                )}
              </Card.Body>
            </Card.Root>
          </Grid>
        </Tabs.Content>

        <Tabs.Content value="accuracy">
          <Card.Root>
            <Card.Header>
              <Heading size="lg">دقة التنبؤات</Heading>
              <Text color="fg.muted">
                مقارنة بين التنبؤات والقيم الفعلية
              </Text>
            </Card.Header>
            <Card.Body>
              {selectedRoadData && (
                <PredictionAccuracy 
                  roadData={selectedRoadData}
                  height={400}
                />
              )}
            </Card.Body>
          </Card.Root>
        </Tabs.Content>
      </Tabs.Root>
    </Container>
  )
}

export const Route = createFileRoute("/_layout/analytics")({
  component: AnalyticsPage,
})