import React, { useState } from 'react'
import {
  Box,
  Table,
  Button,
  Text,
  HStack,
  Badge,
  Spinner,
  Alert,
} from '@chakra-ui/react'
import { useQuery } from '@tanstack/react-query'

import { VehiclesService } from '@/client'
import type { VehiclesPublic } from '@/client'

interface VehiclesListProps {
  onRefresh?: () => void
}

export const VehiclesList: React.FC<VehiclesListProps> = ({ onRefresh }) => {
  const [currentPage, setCurrentPage] = useState(0)
  const [pageSize] = useState(50)

  const {
    data: vehiclesData,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey: ['vehicles', currentPage, pageSize],
    queryFn: () => VehiclesService.readVehicles({
      skip: currentPage * pageSize,
      limit: pageSize,
    }),
  })

  const handleRefresh = () => {
    refetch()
    onRefresh?.()
  }

  const handlePreviousPage = () => {
    setCurrentPage(prev => Math.max(0, prev - 1))
  }

  const handleNextPage = () => {
    if (vehiclesData && vehiclesData.data.length === pageSize) {
      setCurrentPage(prev => prev + 1)
    }
  }

  if (isLoading) {
    return (
      <Box textAlign="center" py={8}>
        <Spinner size="lg" />
        <Text mt={4}>جاري تحميل بيانات المركبات...</Text>
      </Box>
    )
  }

  if (error) {
    return (
      <Alert.Root status="error">
        <Alert.Indicator />
        <Alert.Title>خطأ في تحميل البيانات</Alert.Title>
        <Alert.Description>
          {error instanceof Error ? error.message : 'حدث خطأ غير متوقع'}
        </Alert.Description>
      </Alert.Root>
    )
  }

  if (!vehiclesData || vehiclesData.data.length === 0) {
    return (
      <Box textAlign="center" py={8}>
        <Text fontSize="lg" color="gray.500">
          لا توجد مركبات مسجلة
        </Text>
      </Box>
    )
  }

  return (
    <Box>
      <HStack justify="space-between" mb={4}>
        <Text fontSize="sm" color="gray.600">
          إجمالي المركبات: {vehiclesData.count}
        </Text>
        <Button onClick={handleRefresh} size="sm" variant="outline">
          تحديث
        </Button>
      </HStack>

      <Box overflowX="auto">
        <Table.Root size="sm">
          <Table.Header>
            <Table.Row>
              <Table.ColumnHeader>رقم اللوحة الخارجي</Table.ColumnHeader>
              <Table.ColumnHeader>رقم اللوحة</Table.ColumnHeader>
              <Table.ColumnHeader>فئة المركبة</Table.ColumnHeader>
              <Table.ColumnHeader>سعة المحرك</Table.ColumnHeader>
              <Table.ColumnHeader>نوع الوقود</Table.ColumnHeader>
              <Table.ColumnHeader>المدينة</Table.ColumnHeader>
              <Table.ColumnHeader>تاريخ الإنشاء</Table.ColumnHeader>
            </Table.Row>
          </Table.Header>
          <Table.Body>
            {vehiclesData.data.map((vehicle) => (
              <Table.Row key={vehicle.id}>
                <Table.Cell>
                  <Badge variant="outline">{vehicle.plat_num_extid}</Badge>
                </Table.Cell>
                <Table.Cell>
                  <Badge colorPalette="blue">{vehicle.plat_num}</Badge>
                </Table.Cell>
                <Table.Cell>{vehicle.veh_class}</Table.Cell>
                <Table.Cell>{vehicle.eng_capcity}</Table.Cell>
                <Table.Cell>{vehicle.fuel_type}</Table.Cell>
                <Table.Cell>{vehicle.veh_city}</Table.Cell>
                <Table.Cell>
                  <Text fontSize="sm" color="gray.600">
                    {new Date(vehicle.created_at).toLocaleDateString('ar-SA')}
                  </Text>
                </Table.Cell>
              </Table.Row>
            ))}
          </Table.Body>
        </Table.Root>
      </Box>

      <HStack justify="space-between" mt={4}>
        <Button
          onClick={handlePreviousPage}
          disabled={currentPage === 0}
          size="sm"
          variant="outline"
        >
          السابق
        </Button>
        
        <Text fontSize="sm" color="gray.600">
          الصفحة {currentPage + 1}
        </Text>
        
        <Button
          onClick={handleNextPage}
          disabled={!vehiclesData || vehiclesData.data.length < pageSize}
          size="sm"
          variant="outline"
        >
          التالي
        </Button>
      </HStack>
    </Box>
  )
} 