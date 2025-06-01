import {
  Alert,
  Badge,
  Box,
  Button,
  Card,
  HStack,
  Input,
  Progress,
  Stack,
  Text,
} from "@chakra-ui/react"
import { useMutation } from "@tanstack/react-query"
import { Download, FileText, Upload } from "lucide-react"
import type React from "react"
import { useRef, useState } from "react"

import { VehiclesService } from "../../client"
import useCustomToast from "../../hooks/useCustomToast"

interface VehicleImportExportProps {
  onRefresh: () => void
}

export const VehicleImportExport: React.FC<VehicleImportExportProps> = ({
  onRefresh,
}) => {
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [updateExisting, setUpdateExisting] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const { showSuccessToast, showErrorToast } = useCustomToast()

  // Import mutation
  const importMutation = useMutation({
    mutationFn: async (data: { file: File; updateExisting: boolean }) => {
      return VehiclesService.importVehiclesCsv({
        formData: {
          file: data.file,
        },
        updateExisting: data.updateExisting,
      })
    },
    onSuccess: (data) => {
      showSuccessToast(data.message)
      setSelectedFile(null)
      if (fileInputRef.current) {
        fileInputRef.current.value = ""
      }
      onRefresh()
    },
    onError: (error) => {
      showErrorToast(error.message)
    },
    onSettled: () => {
      setIsUploading(false)
    },
  })

  // Export mutation
  const exportMutation = useMutation({
    mutationFn: async () => {
      // Use direct fetch for file download since the generated client doesn't handle blob responses well
      const response = await fetch("/api/v1/vehicles/export/csv", {
        method: "GET",
        headers: {
          Authorization: `Bearer ${localStorage.getItem("access_token")}`,
        },
      })

      if (!response.ok) {
        const errorData = await response.json()
        throw new Error(errorData.detail || "فشل في تصدير البيانات")
      }

      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement("a")
      link.href = url
      link.download = `vehicles_export_${
        new Date().toISOString().split("T")[0]
      }.csv`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
    },
    onSuccess: () => {
      showSuccessToast("تم تصدير بيانات المركبات بنجاح")
    },
    onError: (error) => {
      showErrorToast(error.message)
    },
  })

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (file) {
      if (!file.name.endsWith(".csv")) {
        showErrorToast("يرجى اختيار ملف CSV فقط")
        return
      }
      setSelectedFile(file)
    }
  }

  const handleImport = () => {
    if (!selectedFile) {
      showErrorToast("يرجى اختيار ملف CSV للاستيراد")
      return
    }

    setIsUploading(true)
    importMutation.mutate({ file: selectedFile, updateExisting })
  }

  const handleExport = () => {
    exportMutation.mutate()
  }

  const handleBrowseFiles = () => {
    fileInputRef.current?.click()
  }

  const handleUpdateExistingChange = (
    event: React.ChangeEvent<HTMLInputElement>,
  ) => {
    setUpdateExisting(event.target.checked)
  }

  return (
    <Card.Root>
      <Card.Body>
        <Stack gap={4} align="stretch">
          <Text fontSize="lg" fontWeight="semibold">
            استيراد وتصدير بيانات المركبات
          </Text>

          {/* Export Section */}
          <Box>
            <Text fontSize="md" fontWeight="medium" mb={2}>
              تصدير البيانات
            </Text>
            <Text fontSize="sm" color="gray.600" mb={3}>
              تصدير جميع بيانات المركبات إلى ملف CSV
            </Text>
            <Button
              onClick={handleExport}
              loading={exportMutation.isPending}
              variant="outline"
              colorPalette="blue"
            >
              <Download size={16} />
              تصدير إلى CSV
            </Button>
          </Box>

          {/* Import Section */}
          <Box>
            <Text fontSize="md" fontWeight="medium" mb={2}>
              استيراد البيانات
            </Text>
            <Text fontSize="sm" color="gray.600" mb={3}>
              استيراد بيانات المركبات من ملف CSV. الأعمدة المطلوبة:
              plat_num_extid, plat_num, veh_class, eng_capcity, fuel_type,
              veh_city
            </Text>

            <Stack gap={3} align="stretch">
              <HStack>
                <Input
                  ref={fileInputRef}
                  type="file"
                  accept=".csv"
                  onChange={handleFileSelect}
                  display="none"
                />
                <Button onClick={handleBrowseFiles} variant="outline">
                  <FileText size={16} />
                  اختيار ملف CSV
                </Button>
                {selectedFile && (
                  <Badge colorPalette="green" variant="subtle">
                    {selectedFile.name}
                  </Badge>
                )}
              </HStack>

              <Box>
                <label>
                  <input
                    type="checkbox"
                    checked={updateExisting}
                    onChange={handleUpdateExistingChange}
                    style={{ marginLeft: "8px" }}
                  />
                  تحديث المركبات الموجودة (إذا لم يتم تحديد هذا الخيار، سيتم
                  إنشاء مركبات جديدة فقط)
                </label>
              </Box>

              {isUploading && (
                <Box>
                  <Progress.Root value={undefined} size="sm">
                    <Progress.Track>
                      <Progress.Range />
                    </Progress.Track>
                  </Progress.Root>
                  <Text fontSize="sm" color="gray.600" mt={1}>
                    جاري رفع الملف...
                  </Text>
                </Box>
              )}

              <HStack>
                <Button
                  onClick={handleImport}
                  disabled={!selectedFile || isUploading}
                  loading={importMutation.isPending}
                  colorPalette="green"
                >
                  <Upload size={16} />
                  استيراد البيانات
                </Button>
              </HStack>
            </Stack>
          </Box>

          {/* Instructions */}
          <Alert.Root status="info">
            <Alert.Indicator />
            <Alert.Title>تعليمات مهمة</Alert.Title>
            <Alert.Description>
              <Stack align="start" gap={1} fontSize="sm">
                <Text>
                  • يجب أن يحتوي ملف CSV على الأعمدة التالية: plat_num_extid,
                  plat_num, veh_class, eng_capcity, fuel_type, veh_city
                </Text>
                <Text>
                  • يجب أن تكون القيم الرقمية صحيحة (plat_num_extid, plat_num,
                  eng_capcity)
                </Text>
                <Text>
                  • سيتم تجاهل الصفوف التي تحتوي على أخطاء وعرض تقرير بالأخطاء
                </Text>
                <Text>
                  • يمكن تحديث المركبات الموجودة بناءً على رقم اللوحة الخارجي
                </Text>
              </Stack>
            </Alert.Description>
          </Alert.Root>
        </Stack>
      </Card.Body>
    </Card.Root>
  )
}
