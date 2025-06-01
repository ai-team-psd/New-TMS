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


import useCustomToast from "../../hooks/useCustomToast"

interface UserImportExportProps {
  onRefresh: () => void
}

export const UserImportExport: React.FC<UserImportExportProps> = ({
  onRefresh,
}) => {
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [updateExisting, setUpdateExisting] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const { showSuccessToast, showErrorToast } = useCustomToast()

  // Import mutation (placeholder - would need backend implementation)
  const importMutation = useMutation({
    mutationFn: async () => {
      // This would need to be implemented in the backend
      throw new Error("User CSV import not yet implemented in backend")
    },
    onSuccess: () => {
      showSuccessToast("تم استيراد بيانات المستخدمين بنجاح")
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

  // Export mutation (placeholder - would need backend implementation)
  const exportMutation = useMutation({
    mutationFn: async () => {
      // This would need to be implemented in the backend
      throw new Error("User CSV export not yet implemented in backend")
    },
    onSuccess: () => {
      showSuccessToast("تم تصدير بيانات المستخدمين بنجاح")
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
    importMutation.mutate()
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
            استيراد وتصدير بيانات المستخدمين
          </Text>

          {/* Export Section */}
          <Box>
            <Text fontSize="md" fontWeight="medium" mb={2}>
              تصدير البيانات
            </Text>
            <Text fontSize="sm" color="gray.600" mb={3}>
              تصدير جميع بيانات المستخدمين إلى ملف CSV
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
              استيراد بيانات المستخدمين من ملف CSV. الأعمدة المطلوبة: email,
              full_name, role, is_active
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
                  تحديث المستخدمين الموجودين (إذا لم يتم تحديد هذا الخيار، سيتم
                  إنشاء مستخدمين جدد فقط)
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
                  • يجب أن يحتوي ملف CSV على الأعمدة التالية: email, full_name,
                  role, is_active
                </Text>
                <Text>• يجب أن تكون عناوين البريد الإلكتروني صحيحة وفريدة</Text>
                <Text>
                  • قيم الأدوار المسموحة: admin, user, accident, camera, road,
                  vehicle
                </Text>
                <Text>• قيم is_active المسموحة: true, false</Text>
                <Text>
                  • سيتم تجاهل الصفوف التي تحتوي على أخطاء وعرض تقرير بالأخطاء
                </Text>
                <Text>
                  • يمكن تحديث المستخدمين الموجودين بناءً على عنوان البريد
                  الإلكتروني
                </Text>
              </Stack>
            </Alert.Description>
          </Alert.Root>

          {/* Note about implementation */}
          <Alert.Root status="warning">
            <Alert.Indicator />
            <Alert.Title>ملاحظة</Alert.Title>
            <Alert.Description>
              هذه الميزة تحتاج إلى تطوير إضافي في الخادم الخلفي لدعم استيراد
              وتصدير بيانات المستخدمين.
            </Alert.Description>
          </Alert.Root>
        </Stack>
      </Card.Body>
    </Card.Root>
  )
}
