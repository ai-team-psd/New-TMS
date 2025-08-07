import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from "recharts"
import { Box, Text } from "@chakra-ui/react"
import { useRTL } from "../../hooks/useRTL"
import { 
  formatArabicNumber,
  getChartColors
} from "../../utils/analyticsUtils"
import type { RoadTrafficData } from "../../utils/mockDataGenerators"

interface RoadComparisonChartProps {
  roadsData: RoadTrafficData[]
  height?: number
}

// Custom tooltip component
const CustomTooltip = ({ active, payload, label }: any) => {
  const { getTextAlign } = useRTL()
  
  if (active && payload && payload.length) {
    const data = payload[0].payload
    return (
      <Box 
        bg="white" 
        p={3} 
        borderRadius="md" 
        boxShadow="lg"
        border="1px solid"
        borderColor="border.muted"
        minW="250px"
      >
        <Text fontWeight="bold" mb={2} textAlign={getTextAlign()}>
          {label}
        </Text>
        <Text fontSize="sm" color="blue.500" textAlign={getTextAlign()}>
          متوسط الحركة اليومية: {formatArabicNumber(payload[0].value)} مركبة
        </Text>
        <Text fontSize="sm" color="gray.500" textAlign={getTextAlign()}>
          نوع الطريق: {
            data.roadType === 'highway' ? 'طريق سريع' :
            data.roadType === 'city' ? 'طريق مدني' : 'طريق سكني'
          }
        </Text>
        <Text fontSize="sm" color="green.500" textAlign={getTextAlign()}>
          أعلى ذروة: {formatArabicNumber(data.peakTraffic)} مركبة
        </Text>
      </Box>
    )
  }
  return null
}

// Format road name for display (truncate if too long)
const formatRoadName = (name: string): string => {
  return name.length > 20 ? name.substring(0, 20) + "..." : name
}

export default function RoadComparisonChart({ 
  roadsData, 
  height = 400 
}: RoadComparisonChartProps) {
  const { isRTL } = useRTL()
  
  // Prepare chart data
  const chartData = roadsData.map(road => {
    // Calculate daily average
    const dailyAverage = Math.round(
      road.historical.reduce((sum, point) => sum + point.carCount, 0) / road.historical.length
    )
    
    // Calculate peak traffic
    const peakTraffic = Math.max(...road.historical.map(point => point.carCount))
    
    return {
      name: formatRoadName(road.roadName),
      fullName: road.roadName,
      averageTraffic: dailyAverage,
      peakTraffic,
      roadType: road.roadType,
    }
  }).sort((a, b) => b.averageTraffic - a.averageTraffic) // Sort by traffic volume

  // Get colors for bars
  const colors = getChartColors(chartData.length)
  
  // Custom label formatter for Arabic numbers
  const formatYAxisLabel = (value: number) => {
    return formatArabicNumber(value)
  }

  return (
    <Box>
      {/* Chart Title */}
      <Text 
        fontSize="md" 
        fontWeight="bold" 
        mb={4}
        textAlign={isRTL ? "right" : "left"}
      >
        مقارنة متوسط حركة المرور بين الطرق (الـ{formatArabicNumber(roadsData.length)} الأكثر ازدحاماً)
      </Text>
      
      {/* Chart */}
      <ResponsiveContainer width="100%" height={height}>
        <BarChart
          data={chartData}
          margin={{
            top: 20,
            right: isRTL ? 20 : 30,
            left: isRTL ? 30 : 20,
            bottom: 60, // Extra space for rotated labels
          }}
          layout={isRTL ? "horizontal" : "vertical"}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
          
          <XAxis 
            dataKey="name"
            tick={{ fontSize: 10, textAnchor: 'middle' }}
            interval={0}
            angle={-45}
            textAnchor="end"
            height={60}
            axisLine={{ stroke: '#CBD5E0' }}
            tickLine={{ stroke: '#CBD5E0' }}
          />
          
          <YAxis 
            tick={{ fontSize: 11 }}
            tickFormatter={formatYAxisLabel}
            axisLine={{ stroke: '#CBD5E0' }}
            tickLine={{ stroke: '#CBD5E0' }}
            label={{ 
              value: 'متوسط عدد المركبات يومياً', 
              angle: isRTL ? 90 : -90, 
              position: 'insideLeft' 
            }}
          />
          
          <Tooltip content={<CustomTooltip />} />
          
          <Bar 
            dataKey="averageTraffic" 
            radius={[4, 4, 0, 0]}
            name="متوسط الحركة اليومية"
          >
            {chartData.map((_, index) => (
              <Cell key={`cell-${index}`} fill={colors[index]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
      
      {/* Summary Stats */}
      <Box 
        display="grid" 
        gridTemplateColumns={{ base: '1fr', md: 'repeat(3, 1fr)' }}
        gap={4}
        mt={4} 
        p={3} 
        bg="bg.muted" 
        borderRadius="md"
      >
        <Box textAlign={isRTL ? "right" : "left"}>
          <Text fontSize="sm" color="fg.muted">الطريق الأكثر ازدحاماً</Text>
          <Text fontWeight="bold" color="red.500" fontSize="sm">
            {chartData[0]?.fullName}
          </Text>
          <Text fontSize="xs" color="red.400">
            {formatArabicNumber(chartData[0]?.averageTraffic || 0)} مركبة/يوم
          </Text>
        </Box>
        
        <Box textAlign={isRTL ? "right" : "left"}>
          <Text fontSize="sm" color="fg.muted">المتوسط العام</Text>
          <Text fontWeight="bold" color="blue.500" fontSize="sm">
            {formatArabicNumber(
              Math.round(
                chartData.reduce((sum, road) => sum + road.averageTraffic, 0) / 
                chartData.length
              )
            )} مركبة/يوم
          </Text>
        </Box>
        
        <Box textAlign={isRTL ? "right" : "left"}>
          <Text fontSize="sm" color="fg.muted">إجمالي الحركة اليومية</Text>
          <Text fontWeight="bold" color="green.500" fontSize="sm">
            {formatArabicNumber(
              chartData.reduce((sum, road) => sum + road.averageTraffic, 0)
            )} مركبة
          </Text>
        </Box>
      </Box>
      
      {/* Road Type Distribution */}
      <Box 
        display="flex" 
        justifyContent="center" 
        alignItems="center" 
        mt={4}
        flexWrap="wrap"
        gap={4}
      >
        <Text fontSize="sm" fontWeight="bold">توزيع أنواع الطرق:</Text>
        
        {['highway', 'city', 'residential'].map((type, index) => {
          const count = chartData.filter(road => road.roadType === type).length
          const typeNames = {
            highway: 'طرق سريعة',
            city: 'طرق مدنية', 
            residential: 'طرق سكنية'
          }
          
          return count > 0 ? (
            <Box key={type} display="flex" alignItems="center">
              <Box 
                w={3} 
                h={3} 
                bg={colors[index]} 
                borderRadius="sm"
                mr={isRTL ? 0 : 2}
                ml={isRTL ? 2 : 0}
              />
              <Text fontSize="sm">
                {typeNames[type as keyof typeof typeNames]}: {formatArabicNumber(count)}
              </Text>
            </Box>
          ) : null
        })}
      </Box>
    </Box>
  )
}
