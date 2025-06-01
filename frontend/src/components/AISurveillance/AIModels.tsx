import {
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
  DialogHeader,
  DialogRoot,
  DialogTitle,
} from "@/components/ui/dialog"
import {
  Badge,
  Box,
  Button,
  Card,
  Flex,
  Grid,
  HStack,
  Heading,
  IconButton,
  Input,
  NativeSelect,
  Spinner,
  Switch,
  Text,
  Textarea,
  VStack,
} from "@chakra-ui/react"
import {
  Brain,
  Edit,
  Eye,
  EyeOff,
  Plus,
  Trash2,
} from "lucide-react"
import type React from "react"
import { useState } from "react"
import { useAISurveillance } from "../../hooks/useAISurveillance"
import type { AIModel } from "../../hooks/useAISurveillance"
import { useRTL } from "../../hooks/useRTL"

interface AIModelFormProps {
  model?: AIModel
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<AIModel>) => void
  isLoading: boolean
}

const AIModelForm = ({
  model,
  isOpen,
  onClose,
  onSubmit,
  isLoading,
}: AIModelFormProps) => {
  const { getTextAlign } = useRTL()
  const [formData, setFormData] = useState({
    name: model?.name || "",
    ai_type: model?.ai_type || "person",
    version: model?.version || "1.0.0",
    description: model?.description || "",
    accuracy: model?.accuracy || 0.8,
    confidence_threshold: model?.confidence_threshold || 0.5,
    is_enabled: model?.is_enabled ?? true,
    config: model?.config || {},
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit(formData)
  }

  const detectionTypes = [
    { value: "person", label: "شخص" },
    { value: "vehicle", label: "مركبة" },
    { value: "object", label: "كائن" },
    { value: "face", label: "وجه" },
    { value: "license_plate", label: "لوحة مرورية" },
    { value: "anomaly", label: "شذوذ" },
    { value: "crowd", label: "حشد" },
    { value: "fire", label: "حريق" },
    { value: "weapon", label: "سلاح" },
    { value: "accident", label: "حادث" },
  ]

  return (
    <DialogRoot
      open={isOpen}
      onOpenChange={({ open }) => !open && onClose()}
      size="lg"
    >
      <DialogContent>
        <DialogHeader>
          <DialogTitle textAlign={getTextAlign()}>
            {model ? "تعديل النموذج" : "إضافة نموذج جديد"}
          </DialogTitle>
        </DialogHeader>
        <DialogCloseTrigger />
        <DialogBody pb={6}>
          <form onSubmit={handleSubmit}>
            <VStack gap={4} align="stretch">
              <Box>
                <Text mb={2} textAlign={getTextAlign()}>
                  اسم النموذج
                </Text>
                <Input
                  value={formData.name}
                  onChange={(e) =>
                    setFormData({ ...formData, name: e.target.value })
                  }
                  placeholder="مثال: YOLOv8 Vehicle Detection"
                  required
                />
              </Box>

              <Box>
                <Text mb={2} textAlign={getTextAlign()}>
                  نوع الكشف
                </Text>
                <NativeSelect.Root>
                  <NativeSelect.Field
                    value={formData.ai_type}
                    onChange={(e: React.ChangeEvent<HTMLSelectElement>) =>
                      setFormData({ ...formData, ai_type: e.target.value })
                    }
                  >
                    {detectionTypes.map((type) => (
                      <option key={type.value} value={type.value}>
                        {type.label}
                      </option>
                    ))}
                  </NativeSelect.Field>
                  <NativeSelect.Indicator />
                </NativeSelect.Root>
              </Box>

              <Grid templateColumns="1fr 1fr" gap={4}>
                <Box>
                  <Text mb={2} textAlign={getTextAlign()}>
                    الإصدار
                  </Text>
                  <Input
                    value={formData.version}
                    onChange={(e) =>
                      setFormData({ ...formData, version: e.target.value })
                    }
                    placeholder="1.0.0"
                    required
                  />
                </Box>

                <Box>
                  <Text mb={2} textAlign={getTextAlign()}>
                    الدقة
                  </Text>
                  <Input
                    type="number"
                    min="0"
                    max="1"
                    step="0.01"
                    value={formData.accuracy}
                    onChange={(e) =>
                      setFormData({
                        ...formData,
                        accuracy: Number.parseFloat(e.target.value),
                      })
                    }
                    placeholder="0.85"
                  />
                </Box>
              </Grid>

              <Box>
                <Text mb={2} textAlign={getTextAlign()}>
                  عتبة الثقة
                </Text>
                <Input
                  type="number"
                  min="0"
                  max="1"
                  step="0.01"
                  value={formData.confidence_threshold}
                  onChange={(e) =>
                    setFormData({
                      ...formData,
                      confidence_threshold: Number.parseFloat(e.target.value),
                    })
                  }
                  placeholder="0.7"
                  required
                />
              </Box>

              <Box>
                <Text mb={2} textAlign={getTextAlign()}>
                  الوصف
                </Text>
                <Textarea
                  value={formData.description}
                  onChange={(e) =>
                    setFormData({ ...formData, description: e.target.value })
                  }
                  placeholder="وصف النموذج وقدراته..."
                  rows={3}
                />
              </Box>

              <Flex justify="space-between" align="center">
                <Text textAlign={getTextAlign()}>تفعيل النموذج</Text>
                <Switch.Root
                  checked={formData.is_enabled}
                  onCheckedChange={(details: { checked: boolean }) =>
                    setFormData({ ...formData, is_enabled: details.checked })
                  }
                >
                  <Switch.Control>
                    <Switch.Thumb />
                  </Switch.Control>
                </Switch.Root>
              </Flex>

              <HStack gap={3} justify="end">
                <Button variant="outline" onClick={onClose}>
                  إلغاء
                </Button>
                <Button
                  type="submit"
                  colorScheme="blue"
                  loading={isLoading}
                  onClick={handleSubmit}
                >
                  {model ? "تحديث" : "إضافة"}
                </Button>
              </HStack>
            </VStack>
          </form>
        </DialogBody>
      </DialogContent>
    </DialogRoot>
  )
}

interface AIModelCardProps {
  model: AIModel
  onEdit: (model: AIModel) => void
  onDelete: (id: string) => void
  onToggleStatus: (id: string, enabled: boolean) => void
  isDeleting: boolean
  isUpdating: boolean
}

const AIModelCard = ({
  model,
  onEdit,
  onDelete,
  onToggleStatus,
  isDeleting,
  isUpdating,
}: AIModelCardProps) => {
  const { getTextAlign } = useRTL()

  const getStatusColor = (status: string) => {
    switch (status) {
      case "active":
        return "green"
      case "inactive":
        return "gray"
      case "training":
        return "blue"
      case "error":
        return "red"
      case "maintenance":
        return "orange"
      default:
        return "gray"
    }
  }

  const getStatusLabel = (status: string) => {
    switch (status) {
      case "active":
        return "نشط"
      case "inactive":
        return "غير نشط"
      case "training":
        return "تدريب"
      case "error":
        return "خطأ"
      case "maintenance":
        return "صيانة"
      default:
        return status
    }
  }

  const getTypeLabel = (type: string) => {
    const types: Record<string, string> = {
      person: "شخص",
      vehicle: "مركبة",
      object: "كائن",
      face: "وجه",
      license_plate: "لوحة مرورية",
      anomaly: "شذوذ",
      crowd: "حشد",
      fire: "حريق",
      weapon: "سلاح",
      accident: "حادث",
    }
    return types[type] || type
  }

  return (
    <Card.Root>
      <Card.Header>
        <Flex justify="space-between" align="start">
          <VStack align="start" gap={1}>
            <HStack gap={2}>
              <Brain size={20} />
              <Heading size="md" textAlign={getTextAlign()}>
                {model.name}
              </Heading>
            </HStack>
            <HStack gap={2}>
              <Badge colorScheme={getStatusColor(model.status)} size="sm">
                {getStatusLabel(model.status)}
              </Badge>
              <Badge variant="outline" size="sm">
                {getTypeLabel(model.ai_type)}
              </Badge>
              <Badge variant="outline" size="sm">
                v{model.version}
              </Badge>
            </HStack>
          </VStack>
          <HStack gap={1}>
            <IconButton
              size="sm"
              variant="ghost"
              onClick={() => onToggleStatus(model.id, !model.is_enabled)}
              loading={isUpdating}
            >
              {model.is_enabled ? <Eye size={16} /> : <EyeOff size={16} />}
            </IconButton>
            <IconButton size="sm" variant="ghost" onClick={() => onEdit(model)}>
              <Edit size={16} />
            </IconButton>
            <IconButton
              size="sm"
              variant="ghost"
              colorScheme="red"
              onClick={() => onDelete(model.id)}
              loading={isDeleting}
            >
              <Trash2 size={16} />
            </IconButton>
          </HStack>
        </Flex>
      </Card.Header>
      <Card.Body>
        <VStack align="start" gap={3}>
          {model.description && (
            <Text fontSize="sm" color="gray.600" textAlign={getTextAlign()}>
              {model.description}
            </Text>
          )}
          <Grid templateColumns="1fr 1fr" gap={4} w="full">
            <VStack align="start" gap={1}>
              <Text fontSize="xs" color="gray.500" textAlign={getTextAlign()}>
                الدقة
              </Text>
              <Text fontWeight="medium" textAlign={getTextAlign()}>
                {model.accuracy
                  ? `${(model.accuracy * 100).toFixed(1)}%`
                  : "غير محدد"}
              </Text>
            </VStack>
            <VStack align="start" gap={1}>
              <Text fontSize="xs" color="gray.500" textAlign={getTextAlign()}>
                عتبة الثقة
              </Text>
              <Text fontWeight="medium" textAlign={getTextAlign()}>
                {(model.confidence_threshold * 100).toFixed(0)}%
              </Text>
            </VStack>
          </Grid>
          <Text fontSize="xs" color="gray.500" textAlign={getTextAlign()}>
            آخر تحديث: {new Date(model.updated_at).toLocaleString("ar-SA")}
          </Text>
        </VStack>
      </Card.Body>
    </Card.Root>
  )
}

export const AIModels = () => {
  const { useModels, useCreateModel, useUpdateModel, useDeleteModel } =
    useAISurveillance()
  const { data: modelsData, isLoading, error } = useModels()
  const createModel = useCreateModel()
  const updateModel = useUpdateModel()
  const deleteModel = useDeleteModel()
  const { getTextAlign } = useRTL()

  const [isOpen, setIsOpen] = useState(false)
  const [editingModel, setEditingModel] = useState<AIModel | undefined>()

  const handleCreateModel = (data: Partial<AIModel>) => {
    createModel.mutate(data, {
      onSuccess: () => {
        setIsOpen(false)
        setEditingModel(undefined)
      },
    })
  }

  const handleUpdateModel = (data: Partial<AIModel>) => {
    if (editingModel) {
      updateModel.mutate(
        { id: editingModel.id, data },
        {
          onSuccess: () => {
            setIsOpen(false)
            setEditingModel(undefined)
          },
        },
      )
    }
  }

  const handleEdit = (model: AIModel) => {
    setEditingModel(model)
    setIsOpen(true)
  }

  const handleDelete = (id: string) => {
    if (confirm("هل أنت متأكد من حذف هذا النموذج؟")) {
      deleteModel.mutate(id)
    }
  }

  const handleToggleStatus = (id: string, enabled: boolean) => {
    updateModel.mutate({ id, data: { is_enabled: enabled } })
  }

  const handleAddNew = () => {
    setEditingModel(undefined)
    setIsOpen(true)
  }

  if (error) {
    return (
      <Card.Root borderColor="red.500" borderWidth="2px">
        <Card.Body>
          <Text color="red.500" textAlign={getTextAlign()}>
            خطأ في تحميل البيانات. فشل في تحميل نماذج الذكاء الاصطناعي. يرجى
            المحاولة مرة أخرى.
          </Text>
        </Card.Body>
      </Card.Root>
    )
  }

  return (
    <VStack gap={6} align="stretch">
      {/* Header */}
      <Flex justify="space-between" align="center">
        <Box>
          <Heading size="lg" textAlign={getTextAlign()}>
            نماذج الذكاء الاصطناعي
          </Heading>
          <Text color="gray.600" textAlign={getTextAlign()}>
            إدارة نماذج الكشف والتعرف
          </Text>
        </Box>
        <Button colorScheme="blue" onClick={handleAddNew}>
          <Plus size={20} />
          إضافة نموذج
        </Button>
      </Flex>

      {/* Models Grid */}
      {isLoading ? (
        <Flex justify="center" p={8}>
          <Spinner size="lg" />
        </Flex>
      ) : modelsData?.data?.length ? (
        <Grid templateColumns="repeat(auto-fill, minmax(400px, 1fr))" gap={6}>
          {modelsData.data.map((model: any) => (
            <AIModelCard
              key={model.id}
              model={model}
              onEdit={handleEdit}
              onDelete={handleDelete}
              onToggleStatus={handleToggleStatus}
              isDeleting={deleteModel.isPending}
              isUpdating={updateModel.isPending}
            />
          ))}
        </Grid>
      ) : (
        <Card.Root>
          <Card.Body>
            <VStack gap={4} py={8}>
              <Brain size={48} color="var(--chakra-colors-gray-400)" />
              <VStack gap={2}>
                <Text
                  fontSize="lg"
                  fontWeight="medium"
                  textAlign={getTextAlign()}
                >
                  لا توجد نماذج ذكاء اصطناعي
                </Text>
                <Text color="gray.600" textAlign={getTextAlign()}>
                  ابدأ بإضافة نموذج جديد لبدء المراقبة الذكية
                </Text>
              </VStack>
              <Button colorScheme="blue" onClick={handleAddNew}>
                <Plus size={20} />
                إضافة نموذج جديد
              </Button>
            </VStack>
          </Card.Body>
        </Card.Root>
      )}

      {/* Model Form Modal */}
      <AIModelForm
        model={editingModel}
        isOpen={isOpen}
        onClose={() => setIsOpen(false)}
        onSubmit={editingModel ? handleUpdateModel : handleCreateModel}
        isLoading={createModel.isPending || updateModel.isPending}
      />
    </VStack>
  )
}
