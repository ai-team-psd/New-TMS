import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ScatterChart,
  Scatter,
  ReferenceLine,
} from "recharts"
import { Box, Text, Grid } from "@chakra-ui/react"
import { useRTL } from "../../hooks/useRTL"
import { 
  formatArabicNumber,
  formatChartTime,
  calculateCorrelation
} from "../../utils/analyticsUtils"
import type { RoadTrafficData } from "../../utils/mockDataGenerators"

interface PredictionAccuracyProps {
  roadData: RoadTrafficData
  height?: number
}

// Generate mock actual vs predicted data for accuracy analysis
const generateAccuracyData = (roadData: RoadTrafficData) => {
  // Take last 48 hours of historical data as "actual"
  // Generate corresponding "predicted" values with some accuracy
  const recentData = roadData.historical.slice(-48)
  
  return recentData.map(point => {
    // Simulate prediction with 85% accuracy and some noise
    const baseAccuracy = 0.85
    const randomFactor = 0.8 + Math.random() * 0.4 // ±20% variation
    const predicted = Math.floor(point.carCount * baseAccuracy * randomFactor)
    
    return {
      name: formatChartTime(point.timestamp),
      actual: point.carCount,
      predicted,
      difference: Math.abs(point.carCount - predicted),
      accuracy: Math.max(0, 1 - Math.abs(point.carCount - predicted) / point.carCount)
    }
  })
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
        minW="220px"
      >
        <Text fontWeight="bold" mb={2} textAlign={getTextAlign()}>
          الوقت: {label}
        </Text>
        <Text fontSize="sm" color="blue.500" textAlign={getTextAlign()}>
          الفعلي: {formatArabicNumber(data.actual)} مركبة
        </Text>
        <Text fontSize="sm" color="green.500" textAlign={getTextAlign()}>
          المتنبأ: {formatArabicNumber(data.predicted)} مركبة
        </Text>
        <Text fontSize="sm" color="red.500" textAlign={getTextAlign()}>
          الفرق: {formatArabicNumber(data.difference)} مركبة
        </Text>
        <Text fontSize="sm" color="purple.500" textAlign={getTextAlign()}>
          الدقة: {formatArabicNumber(Math.round(data.accuracy * 100))}%
        </Text>
      </Box>
    )
  }
  return null
}

export default function PredictionAccuracy({ 
  roadData, 
  height = 400 
}: PredictionAccuracyProps) {
  const { isRTL, getTextAlign } = useRTL()
  
  // Generate accuracy data
  const accuracyData = generateAccuracyData(roadData)
  
  // Calculate overall statistics
  const overallAccuracy = accuracyData.reduce((sum, point) => sum + point.accuracy, 0) / accuracyData.length
  const avgDifference = accuracyData.reduce((sum, point) => sum + point.difference, 0) / accuracyData.length
  const maxDifference = Math.max(...accuracyData.map(point => point.difference))
  
  // Calculate correlation between actual and predicted
  const actualValues = accuracyData.map(point => point.actual)
  const predictedValues = accuracyData.map(point => point.predicted)
  const correlation = calculateCorrelation(actualValues, predictedValues)
  
  // Prepare data for scatter plot (actual vs predicted)
  const scatterData = accuracyData.map(point => ({
    x: point.actual,
    y: point.predicted,
    name: point.name
  }))

  return (
    <Box>
      {/* Chart Title */}
      <Text 
        fontSize="md" 
        fontWeight="bold" 
        mb={4}
        textAlign={getTextAlign()}
      >
        دقة التنبؤات - {roadData.roadName}
      </Text>
      
      {/* Main Accuracy Chart */}
      <Box mb={6}>
        <ResponsiveContainer width="100%" height={height}>
          <LineChart
            data={accuracyData}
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
              tick={{ fontSize: 10 }}
              interval="preserveStartEnd"
              axisLine={{ stroke: '#CBD5E0' }}
              tickLine={{ stroke: '#CBD5E0' }}
            />
            
            <YAxis 
              tick={{ fontSize: 11 }}
              tickFormatter={formatArabicNumber}
              axisLine={{ stroke: '#CBD5E0' }}
              tickLine={{ stroke: '#CBD5E0' }}
              label={{ 
                value: 'عدد المركبات', 
                angle: isRTL ? 90 : -90, 
                position: 'insideLeft' 
              }}
            />
            
            <Tooltip content={<CustomTooltip />} />
            
            {/* Actual values line */}
            <Line
              type="monotone"
              dataKey="actual"
              stroke="#3182CE"
              strokeWidth={2}
              dot={{ fill: '#3182CE', strokeWidth: 0, r: 3 }}
              name="القيم الفعلية"
            />
            
            {/* Predicted values line */}
            <Line
              type="monotone"
              dataKey="predicted"
              stroke="#38A169"
              strokeWidth={2}
              strokeDasharray="5 5"
              dot={{ fill: '#38A169', strokeWidth: 0, r: 3 }}
              name="القيم المتنبأة"
            />
          </LineChart>
        </ResponsiveContainer>
      </Box>
      
      {/* Scatter Plot: Actual vs Predicted */}
      <Box mb={6}>
        <Text fontSize="sm" fontWeight="bold" mb={3} textAlign={getTextAlign()}>
          رسم بياني للعلاقة: الفعلي مقابل المتنبأ
        </Text>
        
        <ResponsiveContainer width="100%" height={300}>
          <ScatterChart
            data={scatterData}
            margin={{
              top: 20,
              right: isRTL ? 20 : 30,
              left: isRTL ? 30 : 20,
              bottom: 20,
            }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
            
            <XAxis 
              dataKey="x"
              type="number"
              tick={{ fontSize: 11 }}
              tickFormatter={formatArabicNumber}
              axisLine={{ stroke: '#CBD5E0' }}
              tickLine={{ stroke: '#CBD5E0' }}
              label={{ value: 'القيم الفعلية', position: 'insideBottom', offset: -10 }}
            />
            
            <YAxis 
              dataKey="y"
              type="number"
              tick={{ fontSize: 11 }}
              tickFormatter={formatArabicNumber}
              axisLine={{ stroke: '#CBD5E0' }}
              tickLine={{ stroke: '#CBD5E0' }}
              label={{ 
                value: 'القيم المتنبأة', 
                angle: isRTL ? 90 : -90, 
                position: 'insideLeft' 
              }}
            />
            
            <Tooltip 
              formatter={(value: number) => [formatArabicNumber(value), 'مركبة']}
              labelFormatter={() => ''}
              content={({ active, payload }) => {
                if (active && payload && payload.length) {
                  return (
                    <Box 
                      bg="white" 
                      p={2} 
                      borderRadius="md" 
                      boxShadow="md"
                      border="1px solid"
                      borderColor="border.muted"
                    >
                      <Text fontSize="sm">
                        فعلي: {formatArabicNumber(payload[0].payload.x)}
                      </Text>
                      <Text fontSize="sm">
                        متنبأ: {formatArabicNumber(payload[0].payload.y)}
                      </Text>
                    </Box>
                  )
                }
                return null
              }}
            />
            
            {/* Perfect prediction line (y = x) */}
            <ReferenceLine 
              segment={[
                { x: Math.min(...scatterData.map(d => d.x)), y: Math.min(...scatterData.map(d => d.x)) },
                { x: Math.max(...scatterData.map(d => d.x)), y: Math.max(...scatterData.map(d => d.x)) }
              ]}
              stroke="#F56565" 
              strokeDasharray="8 8"
            />
            
            <Scatter dataKey="y" fill="#8884d8" />
          </ScatterChart>
        </ResponsiveContainer>
        
        <Text fontSize="xs" color="red.500" textAlign={getTextAlign()} mt={2}>
          * الخط المتقطع يمثل التنبؤ المثالي (١٠٠٪ دقة)
        </Text>
      </Box>
      
      {/* Accuracy Statistics */}
      <Grid templateColumns={{ base: '1fr', md: 'repeat(2, 1fr)', lg: 'repeat(4, 1fr)' }} gap={4} mb={6}>
        <Box
          p={4}
          bg="blue.50"
          borderRadius="md"
          border="1px solid"
          borderColor="blue.200"
          textAlign={getTextAlign()}
        >
          <Text fontSize="xs" color="blue.600" mb={1}>الدقة الإجمالية</Text>
          <Text fontSize="xl" fontWeight="bold" color="blue.800">
            {formatArabicNumber(Math.round(overallAccuracy * 100))}%
          </Text>
        </Box>
        
        <Box
          p={4}
          bg="green.50"
          borderRadius="md"
          border="1px solid"
          borderColor="green.200"
          textAlign={getTextAlign()}
        >
          <Text fontSize="xs" color="green.600" mb={1}>متوسط الانحراف</Text>
          <Text fontSize="xl" fontWeight="bold" color="green.800">
            {formatArabicNumber(Math.round(avgDifference))}
          </Text>
          <Text fontSize="xs" color="green.600">مركبة</Text>
        </Box>
        
        <Box
          p={4}
          bg="orange.50"
          borderRadius="md"
          border="1px solid"
          borderColor="orange.200"
          textAlign={getTextAlign()}
        >
          <Text fontSize="xs" color="orange.600" mb={1}>أكبر انحراف</Text>
          <Text fontSize="xl" fontWeight="bold" color="orange.800">
            {formatArabicNumber(Math.round(maxDifference))}
          </Text>
          <Text fontSize="xs" color="orange.600">مركبة</Text>
        </Box>
        
        <Box
          p={4}
          bg="purple.50"
          borderRadius="md"
          border="1px solid"
          borderColor="purple.200"
          textAlign={getTextAlign()}
        >
          <Text fontSize="xs" color="purple.600" mb={1}>معامل الارتباط</Text>
          <Text fontSize="xl" fontWeight="bold" color="purple.800">
            {formatArabicNumber(Math.round(correlation * 100))}%
          </Text>
        </Box>
      </Grid>
      
      {/* Performance Analysis */}
      <Box
        p={4}
        bg="gray.50"
        borderRadius="md"
        border="1px solid"
        borderColor="gray.200"
      >
        <Text fontSize="sm" fontWeight="bold" mb={3} textAlign={getTextAlign()}>
          📊 تحليل الأداء:
        </Text>
        
        <Grid templateColumns={{ base: '1fr', md: 'repeat(2, 1fr)' }} gap={4}>
          <Box>
            <Text fontSize="sm" color="gray.700" textAlign={getTextAlign()}>
              <strong>جودة النموذج:</strong> {
                overallAccuracy > 0.9 ? 'ممتاز (أكثر من ٩٠٪)' :
                overallAccuracy > 0.8 ? 'جيد جداً (أكثر من ٨٠٪)' :
                overallAccuracy > 0.7 ? 'جيد (أكثر من ٧٠٪)' :
                'يحتاج تحسين'
              }
            </Text>
          </Box>
          
          <Box>
            <Text fontSize="sm" color="gray.700" textAlign={getTextAlign()}>
              <strong>قوة الارتباط:</strong> {
                correlation > 0.9 ? 'قوي جداً' :
                correlation > 0.7 ? 'قوي' :
                correlation > 0.5 ? 'متوسط' :
                'ضعيف'
              }
            </Text>
          </Box>
        </Grid>
        
        <Text fontSize="sm" color="gray.600" mt={3} textAlign={getTextAlign()}>
          💡 <strong>توصية:</strong> {
            overallAccuracy > 0.85 && correlation > 0.8 
              ? 'النموذج يعمل بكفاءة عالية ويمكن الاعتماد عليه للتنبؤات.'
              : overallAccuracy > 0.75
              ? 'النموذج جيد ولكن يمكن تحسينه بإضافة المزيد من البيانات التاريخية.'
              : 'النموذج يحتاج إلى تحسين كبير. يُنصح بمراجعة خوارزميات التنبؤ.'
          }
        </Text>
      </Box>
    </Box>
  )
}
