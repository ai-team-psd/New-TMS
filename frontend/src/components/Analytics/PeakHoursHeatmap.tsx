import { Box, Text, Grid } from "@chakra-ui/react"
import { useRTL } from "../../hooks/useRTL"
import { 
  formatArabicNumber,
  formatArabicTime
} from "../../utils/analyticsUtils"
import type { RoadTrafficData } from "../../utils/mockDataGenerators"

interface PeakHoursHeatmapProps {
  roadData: RoadTrafficData
  height?: number
}

// Generate color intensity based on traffic volume
const getHeatmapColor = (value: number, max: number, min: number): string => {
  if (max === min) return '#E2E8F0' // Gray if all values are the same
  
  const intensity = (value - min) / (max - min)
  
  if (intensity < 0.2) return '#FED7D7' // Very light red
  if (intensity < 0.4) return '#FEB2B2' // Light red
  if (intensity < 0.6) return '#FC8181' // Medium red
  if (intensity < 0.8) return '#F56565' // Dark red
  return '#E53E3E' // Very dark red
}

// Get text color based on background intensity
const getTextColor = (value: number, max: number, min: number): string => {
  const intensity = (value - min) / (max - min)
  return intensity > 0.6 ? 'white' : 'black'
}

export default function PeakHoursHeatmap({ 
  roadData, 
  height = 300 
}: PeakHoursHeatmapProps) {
  const { isRTL, getTextAlign } = useRTL()
  
  // Get peak hours data
  const peakHours = roadData.peakHours
  const maxTraffic = Math.max(...peakHours.map(hour => hour.averageCount))
  const minTraffic = Math.min(...peakHours.map(hour => hour.averageCount))
  
  // Group hours by time periods
  const timeperiods = [
    { name: 'الفجر (٠٠-٠٦)', hours: peakHours.filter(h => h.hour >= 0 && h.hour < 6) },
    { name: 'الصباح (٠٦-١٢)', hours: peakHours.filter(h => h.hour >= 6 && h.hour < 12) },
    { name: 'الظهر (١٢-١٨)', hours: peakHours.filter(h => h.hour >= 12 && h.hour < 18) },
    { name: 'المساء (١٨-٢٤)', hours: peakHours.filter(h => h.hour >= 18 && h.hour < 24) },
  ]

  return (
    <Box>
      {/* Chart Title */}
      <Text 
        fontSize="md" 
        fontWeight="bold" 
        mb={4}
        textAlign={getTextAlign()}
      >
        خريطة حرارية لساعات الذروة - {roadData.roadName}
      </Text>
      
      {/* Heatmap Grid */}
      <Box maxH={height} overflowY="auto">
        <Grid templateColumns="repeat(6, 1fr)" gap={1} mb={4}>
          {peakHours.map((hourData) => {
            const bgColor = getHeatmapColor(hourData.averageCount, maxTraffic, minTraffic)
            const textColor = getTextColor(hourData.averageCount, maxTraffic, minTraffic)
            
            return (
              <Box
                key={hourData.hour}
                bg={bgColor}
                color={textColor}
                p={3}
                borderRadius="md"
                textAlign="center"
                cursor="pointer"
                transition="all 0.2s"
                _hover={{
                  transform: "scale(1.05)",
                  boxShadow: "md"
                }}
                border="1px solid"
                borderColor="gray.200"
                minH="70px"
                display="flex"
                flexDirection="column"
                justifyContent="center"
              >
                <Text fontSize="xs" fontWeight="bold" mb={1}>
                  {formatArabicTime(hourData.hour)}
                </Text>
                <Text fontSize="xs">
                  {formatArabicNumber(hourData.averageCount)}
                </Text>
                <Text fontSize="xs" opacity={0.8}>
                  مركبة
                </Text>
              </Box>
            )
          })}
        </Grid>
      </Box>
      
      {/* Time Period Analysis */}
      <Box mt={4}>
        <Text fontSize="sm" fontWeight="bold" mb={3} textAlign={getTextAlign()}>
          تحليل الفترات الزمنية:
        </Text>
        
        <Grid templateColumns={{ base: '1fr', md: 'repeat(2, 1fr)' }} gap={3}>
          {timeperiods.map((period, index) => {
            const avgTraffic = period.hours.length > 0 
              ? Math.round(period.hours.reduce((sum, h) => sum + h.averageCount, 0) / period.hours.length)
              : 0
            
            const peakHourInPeriod = period.hours.reduce((max, current) => 
              current.averageCount > max.averageCount ? current : max, 
              { hour: 0, averageCount: 0 }
            )
            
            return (
              <Box
                key={index}
                p={3}
                bg="bg.muted"
                borderRadius="md"
                border="1px solid"
                borderColor="border.muted"
              >
                <Text fontSize="sm" fontWeight="bold" mb={2} textAlign={getTextAlign()}>
                  {period.name}
                </Text>
                <Text fontSize="xs" color="blue.600" textAlign={getTextAlign()}>
                  متوسط: {formatArabicNumber(avgTraffic)} مركبة
                </Text>
                <Text fontSize="xs" color="red.600" textAlign={getTextAlign()}>
                  الذروة: {formatArabicTime(peakHourInPeriod.hour)} 
                  ({formatArabicNumber(peakHourInPeriod.averageCount)} مركبة)
                </Text>
              </Box>
            )
          })}
        </Grid>
      </Box>
      
      {/* Legend */}
      <Box mt={4}>
        <Text fontSize="sm" fontWeight="bold" mb={2} textAlign={getTextAlign()}>
          مقياس الكثافة:
        </Text>
        
        <Box 
          display="flex" 
          alignItems="center" 
          justifyContent={isRTL ? "flex-end" : "flex-start"}
          flexWrap="wrap"
          gap={2}
        >
          <Text fontSize="xs" color="gray.600">قليل</Text>
          
          {[0.1, 0.3, 0.5, 0.7, 0.9].map((intensity, index) => (
            <Box
              key={index}
              w={6}
              h={4}
              bg={getHeatmapColor(
                minTraffic + (maxTraffic - minTraffic) * intensity,
                maxTraffic,
                minTraffic
              )}
              borderRadius="sm"
              border="1px solid"
              borderColor="gray.300"
            />
          ))}
          
          <Text fontSize="xs" color="gray.600">كثيف</Text>
        </Box>
      </Box>
      
      {/* Peak Hours Summary */}
      <Box 
        mt={4}
        p={3}
        bg="blue.50"
        borderRadius="md"
        border="1px solid"
        borderColor="blue.200"
      >
        <Text fontSize="sm" fontWeight="bold" color="blue.800" mb={2} textAlign={getTextAlign()}>
          🕐 ملخص ساعات الذروة
        </Text>
        
        <Grid templateColumns={{ base: '1fr', md: 'repeat(3, 1fr)' }} gap={3}>
          <Box textAlign={getTextAlign()}>
            <Text fontSize="xs" color="blue.600">أعلى ذروة</Text>
            <Text fontSize="sm" fontWeight="bold" color="blue.800">
              {formatArabicTime(peakHours.reduce((max, current) => 
                current.averageCount > max.averageCount ? current : max
              ).hour)}
            </Text>
            <Text fontSize="xs" color="blue.600">
              {formatArabicNumber(maxTraffic)} مركبة
            </Text>
          </Box>
          
          <Box textAlign={getTextAlign()}>
            <Text fontSize="xs" color="blue.600">أقل حركة</Text>
            <Text fontSize="sm" fontWeight="bold" color="blue.800">
              {formatArabicTime(peakHours.reduce((min, current) => 
                current.averageCount < min.averageCount ? current : min
              ).hour)}
            </Text>
            <Text fontSize="xs" color="blue.600">
              {formatArabicNumber(minTraffic)} مركبة
            </Text>
          </Box>
          
          <Box textAlign={getTextAlign()}>
            <Text fontSize="xs" color="blue.600">المعدل اليومي</Text>
            <Text fontSize="sm" fontWeight="bold" color="blue.800">
              {formatArabicNumber(
                Math.round(peakHours.reduce((sum, h) => sum + h.averageCount, 0) / peakHours.length)
              )} مركبة
            </Text>
          </Box>
        </Grid>
      </Box>
    </Box>
  )
}
