import {
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  ComposedChart,
} from "recharts"
import { Box, Text } from "@chakra-ui/react"
import { useRTL } from "../../hooks/useRTL"
import { 
  prepareTimeSeriesData,
  formatArabicNumber,
  formatChartTime 
} from "../../utils/analyticsUtils"
import type { RoadTrafficData } from "../../utils/mockDataGenerators"

interface TrafficPredictionChartProps {
  roadData: RoadTrafficData
  height?: number
}

// Custom tooltip component
const CustomTooltip = ({ active, payload, label }: any) => {
  const { getTextAlign } = useRTL()
  
  if (active && payload && payload.length) {
    return (
      <Box 
        bg="white" 
        p={3} 
        borderRadius="md" 
        boxShadow="lg"
        border="1px solid"
        borderColor="border.muted"
        minW="200px"
      >
        <Text fontWeight="bold" mb={2} textAlign={getTextAlign()}>
          الوقت: {label}
        </Text>
        {payload.map((entry: any, index: number) => (
          <Box key={index} mb={1}>
            <Text 
              color={entry.color} 
              fontSize="sm"
              textAlign={getTextAlign()}
            >
              {entry.dataKey === 'actual' && 'البيانات الفعلية: '}
              {entry.dataKey === 'predicted' && 'التنبؤ: '}
              {entry.dataKey === 'confidence' && 'مستوى الثقة: '}
              {entry.dataKey === 'confidence' 
                ? `${formatArabicNumber(Math.round(entry.value * 100))}%`
                : `${formatArabicNumber(entry.value)} مركبة`
              }
            </Text>
          </Box>
        ))}
      </Box>
    )
  }
  return null
}

// Custom label formatter for Arabic
const formatXAxisLabel = (value: string) => {
  return formatChartTime(value)
}

const formatYAxisLabel = (value: number) => {
  return formatArabicNumber(value)
}

export default function TrafficPredictionChart({ 
  roadData, 
  height = 400 
}: TrafficPredictionChartProps) {
  const { isRTL } = useRTL()
  
  // Prepare data - last 48 hours of historical + 48 hours of predictions
  const recentHistorical = roadData.historical.slice(-48)
  const nearTermPredictions = roadData.predictions.slice(0, 48)
  
  const chartData = prepareTimeSeriesData(recentHistorical, nearTermPredictions)
  
  // Find the split point between historical and predicted data
  const historicalEndIndex = recentHistorical.length - 1
  
  return (
    <Box>
      {/* Chart Title */}
      <Text 
        fontSize="md" 
        fontWeight="bold" 
        mb={4}
        textAlign={isRTL ? "right" : "left"}
      >
        {roadData.roadName} - التنبؤ بحركة المرور للـ 48 ساعة القادمة
      </Text>
      
      {/* Chart */}
      <ResponsiveContainer width="100%" height={height}>
        <ComposedChart
          data={chartData}
          margin={{
            top: 20,
            right: isRTL ? 20 : 30,
            left: isRTL ? 30 : 20,
            bottom: 20,
          }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
          
          <XAxis 
            dataKey="name"
            tick={{ fontSize: 11, textAnchor: isRTL ? 'end' : 'start' }}
            tickFormatter={formatXAxisLabel}
            interval="preserveStartEnd"
            axisLine={{ stroke: '#CBD5E0' }}
            tickLine={{ stroke: '#CBD5E0' }}
          />
          
          <YAxis 
            tick={{ fontSize: 11, textAnchor: isRTL ? 'start' : 'end' }}
            tickFormatter={formatYAxisLabel}
            axisLine={{ stroke: '#CBD5E0' }}
            tickLine={{ stroke: '#CBD5E0' }}
            label={{ 
              value: 'عدد المركبات', 
              angle: isRTL ? 90 : -90, 
              position: 'insideLeft' 
            }}
          />
          
          <Tooltip content={<CustomTooltip />} />
          
          {/* Reference line to separate historical from predictions */}
          <ReferenceLine 
            x={chartData[historicalEndIndex]?.name} 
            stroke="#F56565" 
            strokeDasharray="5 5"
            label={{ value: "الآن", position: "top" }}
          />
          
          {/* Historical data line */}
          <Line
            type="monotone"
            dataKey="actual"
            stroke="#3182CE"
            strokeWidth={2}
            dot={{ fill: '#3182CE', strokeWidth: 0, r: 2 }}
            activeDot={{ r: 4, fill: '#3182CE' }}
            name="البيانات الفعلية"
            connectNulls={false}
          />
          
          {/* Prediction line */}
          <Line
            type="monotone"
            dataKey="predicted"
            stroke="#38A169"
            strokeWidth={2}
            strokeDasharray="8 4"
            dot={{ fill: '#38A169', strokeWidth: 0, r: 2 }}
            activeDot={{ r: 4, fill: '#38A169' }}
            name="التنبؤات"
            connectNulls={false}
          />
          
          {/* Confidence area could be added here */}
        </ComposedChart>
      </ResponsiveContainer>
      
      {/* Legend */}
      <Box 
        display="flex" 
        justifyContent="center" 
        alignItems="center" 
        mt={4}
        flexWrap="wrap"
        gap={4}
      >
        <Box display="flex" alignItems="center">
          <Box 
            w={3} 
            h={3} 
            bg="#3182CE" 
            borderRadius="sm"
            mr={isRTL ? 0 : 2}
            ml={isRTL ? 2 : 0}
          />
          <Text fontSize="sm">البيانات الفعلية</Text>
        </Box>
        <Box display="flex" alignItems="center">
          <Box 
            w={3} 
            h={3} 
            bg="#38A169" 
            borderRadius="sm"
            mr={isRTL ? 0 : 2}
            ml={isRTL ? 2 : 0}
            style={{ backgroundImage: 'repeating-linear-gradient(45deg, transparent, transparent 4px, white 4px, white 8px)' }}
          />
          <Text fontSize="sm">التنبؤات</Text>
        </Box>
        <Box display="flex" alignItems="center">
          <Box 
            w={3} 
            h={0.5} 
            bg="#F56565" 
            mr={isRTL ? 0 : 2}
            ml={isRTL ? 2 : 0}
            style={{ backgroundImage: 'repeating-linear-gradient(to right, transparent, transparent 4px, #F56565 4px, #F56565 8px)' }}
          />
          <Text fontSize="sm">الوقت الحالي</Text>
        </Box>
      </Box>
      
      {/* Stats */}
      <Box 
        display="flex" 
        justifyContent="space-between" 
        mt={4} 
        p={3} 
        bg="bg.muted" 
        borderRadius="md"
        flexWrap="wrap"
        gap={4}
      >
        <Box textAlign={isRTL ? "right" : "left"}>
          <Text fontSize="sm" color="fg.muted">متوسط الساعات الـ24 الماضية</Text>
          <Text fontWeight="bold" color="blue.500">
            {formatArabicNumber(
              Math.round(
                recentHistorical
                  .slice(-24)
                  .reduce((sum, point) => sum + point.carCount, 0) / 24
              )
            )} مركبة
          </Text>
        </Box>
        <Box textAlign={isRTL ? "right" : "left"}>
          <Text fontSize="sm" color="fg.muted">التنبؤ للساعات الـ24 القادمة</Text>
          <Text fontWeight="bold" color="green.500">
            {formatArabicNumber(
              Math.round(
                nearTermPredictions
                  .slice(0, 24)
                  .reduce((sum, point) => sum + (point.predictedCount || 0), 0) / 24
              )
            )} مركبة
          </Text>
        </Box>
        <Box textAlign={isRTL ? "right" : "left"}>
          <Text fontSize="sm" color="fg.muted">متوسط مستوى الثقة</Text>
          <Text fontWeight="bold" color="purple.500">
            {formatArabicNumber(
              Math.round(
                (nearTermPredictions
                  .reduce((sum, point) => sum + (point.confidence || 0), 0) / 
                  nearTermPredictions.length) * 100
              )
            )}%
          </Text>
        </Box>
      </Box>
    </Box>
  )
}
