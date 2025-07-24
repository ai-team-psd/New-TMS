/**
 * Alert Rules Manager Component (Admin Only)
 *
 * Comprehensive admin interface for managing alert rules configuration.
 * Includes CRUD operations, rule testing, effectiveness statistics, and RTL layout.
 */

import type { NotificationChannel } from "@/client"
import {
  Badge,
  Box,
  Button,
  Card,
  Flex,
  Grid,
  HStack,
  IconButton,
  Input,
  NativeSelect,
  Separator,
  Spinner,
  Stat,
  Switch,
  Table,
  Text,
  Textarea,
  VStack,
} from "@chakra-ui/react"
import {
  AlertTriangle,
  BarChart3,
  Car,
  CheckCircle,
  Edit,
  Pause,
  Play,
  Plus,
  Settings,
  TestTube,
  Trash2,
  XCircle,
} from "lucide-react"
import type React from "react"
import { useCallback, useState } from "react"
import { useForm } from "react-hook-form"
import { useAlertRulesManager } from "../../hooks/useAlertRules"
import VehicleManagement from "./VehicleManagement"

// Form data type
interface AlertRuleFormData {
  rule_name: string
  description: string
  alert_priority: "low" | "medium" | "high" | "critical"
  vehicle_classes: string[]
  check_veh_need: boolean
  alert_message_template: string
  notification_channels: NotificationChannel[]
}

interface AlertRulesManagerProps {
  isAdminView?: boolean
}

export const AlertRulesManager = ({
  isAdminView = true,
}: AlertRulesManagerProps) => {
  const [selectedRule, setSelectedRule] = useState<any>(null)
  const [isFormOpen, setIsFormOpen] = useState(false)
  const [searchTerm, setSearchTerm] = useState("")
  const [priorityFilter, setPriorityFilter] = useState("")
  const [statusFilter, setStatusFilter] = useState("")
  const [activeTab, setActiveTab] = useState<"rules" | "vehicles">("rules")

  const {
    alertRules,
    vehicleClasses,
    statistics,
    isLoading,
    hasError,
    createRule,
    updateRule,
    deleteRule,
    toggleRule,
    refetchAlertRules,
    isCreating,
    isUpdating,
    isDeleting,
    isToggling,
  } = useAlertRulesManager()

  const {
    register,
    handleSubmit,
    formState: { errors, isValid },
    reset,
    setValue,
  } = useForm<AlertRuleFormData>({
    mode: "onBlur",
    criteriaMode: "all",
    defaultValues: {
      rule_name: "",
      description: "",
      alert_priority: "medium",
      vehicle_classes: [],
      check_veh_need: true,
      alert_message_template:
        "تم رصد مركبة: {plate_number} في الكاميرا {camera_number}",
      notification_channels: ["dashboard"],
    },
  })

  // Filter rules based on search and filters
  const filteredRules = alertRules.filter((rule) => {
    const matchesSearch =
      rule.rule_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      (rule.description?.toLowerCase() || "").includes(searchTerm.toLowerCase())
    const matchesPriority =
      !priorityFilter || rule.alert_priority === priorityFilter
    const matchesStatus =
      !statusFilter ||
      (statusFilter === "active" && rule.is_active) ||
      (statusFilter === "inactive" && !rule.is_active)

    return matchesSearch && matchesPriority && matchesStatus
  })

  // Handle form submission
  const onSubmit = useCallback(
    (data: AlertRuleFormData) => {
      // Cast notification_channels properly
      const processedData = {
        ...data,
        notification_channels:
          data.notification_channels as NotificationChannel[],
      }

      if (selectedRule) {
        // Update existing rule
        updateRule(
          { id: selectedRule.id, data: processedData },
          {
            onSuccess: () => {
              setIsFormOpen(false)
              setSelectedRule(null)
              reset()
            },
          },
        )
      } else {
        // Create new rule
        createRule(processedData, {
          onSuccess: () => {
            setIsFormOpen(false)
            reset()
          },
        })
      }
    },
    [selectedRule, updateRule, createRule, reset],
  )

  // Handle edit rule
  const handleEditRule = useCallback(
    (rule: any) => {
      setSelectedRule(rule)
      setIsFormOpen(true)

      // Populate form with rule data
      setValue("rule_name", rule.rule_name)
      setValue("description", rule.description || "")
      setValue("alert_priority", rule.alert_priority || "medium")
      setValue("vehicle_classes", rule.vehicle_classes || [])
      setValue("check_veh_need", rule.check_veh_need || true)
      setValue(
        "alert_message_template",
        rule.alert_message_template ||
          "تم رصد مركبة: {plate_number} في الكاميرا {camera_number}",
      )
      setValue(
        "notification_channels",
        (rule.notification_channels as NotificationChannel[]) || ["dashboard"],
      )
    },
    [setValue],
  )

  // Handle delete rule
  const handleDeleteRule = useCallback(
    (ruleId: string) => {
      if (confirm("هل أنت متأكد من حذف هذه القاعدة؟")) {
        deleteRule(ruleId)
      }
    },
    [deleteRule],
  )

  // Handle toggle rule
  const handleToggleRule = useCallback(
    (ruleId: string) => {
      toggleRule(ruleId)
    },
    [toggleRule],
  )

  // Get priority color
  const getPriorityColor = (priority: string | undefined): string => {
    const colors = {
      low: "green",
      medium: "blue",
      high: "orange",
      critical: "red",
    }
    return colors[priority as keyof typeof colors] || "gray"
  }

  // Get priority label
  const getPriorityLabel = (priority: string | undefined): string => {
    const labels = {
      low: "منخفض",
      medium: "متوسط",
      high: "عالي",
      critical: "حرج",
    }
    return labels[priority as keyof typeof labels] || priority || "غير محدد"
  }

  if (!isAdminView) {
    return (
      <Box p={6} textAlign="center">
        <Text color="red.500" fontSize="lg">
          غير مصرح لك بالوصول إلى إدارة قواعد التنبيه
        </Text>
      </Box>
    )
  }

  if (isLoading) {
    return (
      <Flex justify="center" align="center" h="400px">
        <Spinner size="xl" color="blue.500" />
        <Text ms={4}>جاري تحميل قواعد التنبيه...</Text>
      </Flex>
    )
  }

  if (hasError) {
    return (
      <Box p={6} textAlign="center">
        <Text color="red.500">خطأ في تحميل قواعد التنبيه</Text>
        <Button mt={4} onClick={() => refetchAlertRules()}>
          إعادة المحاولة
        </Button>
      </Box>
    )
  }

  // Statistics with proper typing
  const ruleStatistics = statistics as any

  return (
    <Box p={6}>
      {/* Header */}
      <Flex justify="space-between" align="center" mb={6}>
        <Box>
          <Text fontSize="2xl" fontWeight="bold">
            إدارة قواعد التنبيه والمركبات
          </Text>
          <Text color="gray.500" mt={1}>
            إعداد وإدارة قواعد كشف المركبات المطلوبة وتحديث حالة المركبات
          </Text>
        </Box>
        {activeTab === "rules" && (
          <Button
            onClick={() => {
              setSelectedRule(null)
              setIsFormOpen(true)
              reset()
            }}
          >
            <Plus size={20} />
            قاعدة جديدة
          </Button>
        )}
      </Flex>

      {/* Tab Navigation */}
      <Flex gap={2} mb={6}>
        <Button
          variant={activeTab === "rules" ? "solid" : "outline"}
          colorScheme={activeTab === "rules" ? "blue" : "gray"}
          onClick={() => setActiveTab("rules")}
        >
          <Settings size={16} />
          قواعد التنبيه
        </Button>
        <Button
          variant={activeTab === "vehicles" ? "solid" : "outline"}
          colorScheme={activeTab === "vehicles" ? "blue" : "gray"}
          onClick={() => setActiveTab("vehicles")}
        >
          <Car size={16} />
          إدارة المركبات
        </Button>
      </Flex>

      {/* Rules Tab Content */}
      {activeTab === "rules" && (
        <>
          {/* Statistics Cards */}
          {ruleStatistics && (
            <Grid
              templateColumns="repeat(auto-fit, minmax(200px, 1fr))"
              gap={4}
              mb={6}
            >
              <Card.Root>
                <Card.Body>
                  <Stat.Root>
                    <Flex justify="space-between" align="center">
                      <Box>
                        <Stat.Label fontSize="sm" color="gray.500">
                          إجمالي القواعد
                        </Stat.Label>
                        <Stat.ValueText fontSize="2xl" fontWeight="bold">
                          {ruleStatistics.total_rules || 0}
                        </Stat.ValueText>
                      </Box>
                      <Box
                        p={3}
                        borderRadius="lg"
                        bg="blue.100"
                        color="blue.600"
                      >
                        <Settings size={24} />
                      </Box>
                    </Flex>
                  </Stat.Root>
                </Card.Body>
              </Card.Root>

              <Card.Root>
                <Card.Body>
                  <Stat.Root>
                    <Flex justify="space-between" align="center">
                      <Box>
                        <Stat.Label fontSize="sm" color="gray.500">
                          القواعد النشطة
                        </Stat.Label>
                        <Stat.ValueText
                          fontSize="2xl"
                          fontWeight="bold"
                          color="green.500"
                        >
                          {ruleStatistics.active_rules || 0}
                        </Stat.ValueText>
                      </Box>
                      <Box
                        p={3}
                        borderRadius="lg"
                        bg="green.100"
                        color="green.600"
                      >
                        <CheckCircle size={24} />
                      </Box>
                    </Flex>
                  </Stat.Root>
                </Card.Body>
              </Card.Root>

              <Card.Root>
                <Card.Body>
                  <Stat.Root>
                    <Flex justify="space-between" align="center">
                      <Box>
                        <Stat.Label fontSize="sm" color="gray.500">
                          القواعد غير النشطة
                        </Stat.Label>
                        <Stat.ValueText
                          fontSize="2xl"
                          fontWeight="bold"
                          color="orange.500"
                        >
                          {ruleStatistics.inactive_rules || 0}
                        </Stat.ValueText>
                      </Box>
                      <Box
                        p={3}
                        borderRadius="lg"
                        bg="orange.100"
                        color="orange.600"
                      >
                        <Pause size={24} />
                      </Box>
                    </Flex>
                  </Stat.Root>
                </Card.Body>
              </Card.Root>

              <Card.Root>
                <Card.Body>
                  <Stat.Root>
                    <Flex justify="space-between" align="center">
                      <Box>
                        <Stat.Label fontSize="sm" color="gray.500">
                          القواعد الحرجة
                        </Stat.Label>
                        <Stat.ValueText
                          fontSize="2xl"
                          fontWeight="bold"
                          color="red.500"
                        >
                          {ruleStatistics.rules_by_priority?.critical || 0}
                        </Stat.ValueText>
                      </Box>
                      <Box p={3} borderRadius="lg" bg="red.100" color="red.600">
                        <AlertTriangle size={24} />
                      </Box>
                    </Flex>
                  </Stat.Root>
                </Card.Body>
              </Card.Root>
            </Grid>
          )}

          {/* Filters */}
          <Card.Root mb={6}>
            <Card.Body>
              <Flex gap={4} wrap="wrap" align="end">
                <Box flex="1" minW="200px">
                  <Text fontSize="sm" mb={2} fontWeight="medium">
                    البحث
                  </Text>
                  <Input
                    placeholder="البحث في اسم القاعدة أو الوصف..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                  />
                </Box>

                <Box minW="150px">
                  <Text fontSize="sm" mb={2} fontWeight="medium">
                    الأولوية
                  </Text>
                  <NativeSelect.Root>
                    <NativeSelect.Field
                      value={priorityFilter}
                      onChange={(e: React.ChangeEvent<HTMLSelectElement>) =>
                        setPriorityFilter(e.target.value)
                      }
                    >
                      <option value="">جميع الأولويات</option>
                      <option value="critical">حرج</option>
                      <option value="high">عالي</option>
                      <option value="medium">متوسط</option>
                      <option value="low">منخفض</option>
                    </NativeSelect.Field>
                    <NativeSelect.Indicator />
                  </NativeSelect.Root>
                </Box>

                <Box minW="150px">
                  <Text fontSize="sm" mb={2} fontWeight="medium">
                    الحالة
                  </Text>
                  <NativeSelect.Root>
                    <NativeSelect.Field
                      value={statusFilter}
                      onChange={(e: React.ChangeEvent<HTMLSelectElement>) =>
                        setStatusFilter(e.target.value)
                      }
                    >
                      <option value="">جميع الحالات</option>
                      <option value="active">نشط</option>
                      <option value="inactive">غير نشط</option>
                    </NativeSelect.Field>
                    <NativeSelect.Indicator />
                  </NativeSelect.Root>
                </Box>

                <Button
                  variant="outline"
                  onClick={() => {
                    setSearchTerm("")
                    setPriorityFilter("")
                    setStatusFilter("")
                  }}
                >
                  مسح المرشحات
                </Button>
              </Flex>
            </Card.Body>
          </Card.Root>

          {/* Rules Table */}
          <Card.Root>
            <Card.Body>
              <Table.Root>
                <Table.Header>
                  <Table.Row>
                    <Table.ColumnHeader textAlign="right">
                      اسم القاعدة
                    </Table.ColumnHeader>
                    <Table.ColumnHeader textAlign="right">
                      الوصف
                    </Table.ColumnHeader>
                    <Table.ColumnHeader textAlign="right">
                      الأولوية
                    </Table.ColumnHeader>
                    <Table.ColumnHeader textAlign="right">
                      أنواع المركبات
                    </Table.ColumnHeader>
                    <Table.ColumnHeader textAlign="right">
                      الحالة
                    </Table.ColumnHeader>
                    <Table.ColumnHeader textAlign="right">
                      الإجراءات
                    </Table.ColumnHeader>
                  </Table.Row>
                </Table.Header>
                <Table.Body>
                  {filteredRules.map((rule) => (
                    <Table.Row key={rule.id}>
                      <Table.Cell>
                        <VStack align="start" gap={1}>
                          <Text fontWeight="medium">{rule.rule_name}</Text>
                          <Text fontSize="xs" color="gray.500">
                            آخر تحديث:{" "}
                            {new Date(rule.updated_at).toLocaleDateString(
                              "ar-SA",
                            )}
                          </Text>
                        </VStack>
                      </Table.Cell>
                      <Table.Cell maxW="200px">
                        <Text
                          fontSize="sm"
                          style={{
                            display: "-webkit-box",
                            WebkitLineClamp: 2,
                            WebkitBoxOrient: "vertical",
                            overflow: "hidden",
                          }}
                        >
                          {rule.description || "لا يوجد وصف"}
                        </Text>
                      </Table.Cell>
                      <Table.Cell>
                        <Badge
                          colorScheme={getPriorityColor(
                            rule.alert_priority || "medium",
                          )}
                        >
                          {getPriorityLabel(rule.alert_priority || "medium")}
                        </Badge>
                      </Table.Cell>
                      <Table.Cell>
                        <Flex gap={1} wrap="wrap">
                          {(rule.vehicle_classes || [])
                            .slice(0, 2)
                            .map((vehClass: string, index: number) => (
                              <Badge
                                key={index}
                                variant="outline"
                                fontSize="xs"
                              >
                                {vehClass}
                              </Badge>
                            ))}
                          {(rule.vehicle_classes || []).length > 2 && (
                            <Badge variant="outline" fontSize="xs">
                              +{(rule.vehicle_classes || []).length - 2}
                            </Badge>
                          )}
                        </Flex>
                      </Table.Cell>
                      <Table.Cell>
                        <Flex align="center" gap={2}>
                          <Switch.Root
                            checked={rule.is_active}
                            onCheckedChange={(details: { checked: boolean }) =>
                              handleToggleRule(rule.id)
                            }
                            disabled={isToggling}
                          >
                            <Switch.Control>
                              <Switch.Thumb />
                            </Switch.Control>
                          </Switch.Root>
                          {rule.is_active ? (
                            <Badge colorScheme="green">نشط</Badge>
                          ) : (
                            <Badge colorScheme="gray">غير نشط</Badge>
                          )}
                        </Flex>
                      </Table.Cell>
                      <Table.Cell>
                        <HStack gap={1}>
                          <IconButton
                            aria-label="تعديل القاعدة"
                            size="sm"
                            variant="ghost"
                            onClick={() => handleEditRule(rule)}
                          >
                            <Edit size={16} />
                          </IconButton>
                          <IconButton
                            aria-label="اختبار القاعدة"
                            size="sm"
                            variant="ghost"
                            colorScheme="blue"
                          >
                            <TestTube size={16} />
                          </IconButton>
                          <IconButton
                            aria-label="حذف القاعدة"
                            size="sm"
                            variant="ghost"
                            colorScheme="red"
                            onClick={() => handleDeleteRule(rule.id)}
                            loading={isDeleting}
                          >
                            <Trash2 size={16} />
                          </IconButton>
                        </HStack>
                      </Table.Cell>
                    </Table.Row>
                  ))}
                </Table.Body>
              </Table.Root>

              {filteredRules.length === 0 && (
                <Box textAlign="center" py={8}>
                  <Text color="gray.500">
                    لا توجد قواعد تطابق المرشحات المحددة
                  </Text>
                </Box>
              )}
            </Card.Body>
          </Card.Root>

          {/* Rule Form Modal */}
          {isFormOpen && (
            <Box
              position="fixed"
              top="0"
              left="0"
              right="0"
              bottom="0"
              bg="blackAlpha.600"
              zIndex="modal"
              display="flex"
              alignItems="center"
              justifyContent="center"
              p={4}
            >
              <Card.Root maxW="600px" w="full" maxH="90vh" overflow="auto">
                <Card.Header>
                  <Flex justify="space-between" align="center">
                    <Text fontSize="lg" fontWeight="bold">
                      {selectedRule
                        ? "تعديل قاعدة التنبيه"
                        : "قاعدة تنبيه جديدة"}
                    </Text>
                    <IconButton
                      aria-label="إغلاق"
                      size="sm"
                      variant="ghost"
                      onClick={() => {
                        setIsFormOpen(false)
                        setSelectedRule(null)
                        reset()
                      }}
                    >
                      <XCircle size={20} />
                    </IconButton>
                  </Flex>
                </Card.Header>

                <Card.Body>
                  <form onSubmit={handleSubmit(onSubmit)}>
                    <VStack gap={4} align="stretch">
                      {/* Rule Name */}
                      <Box>
                        <Text fontSize="sm" mb={2} fontWeight="medium">
                          اسم القاعدة *
                        </Text>
                        <Input
                          {...register("rule_name")}
                          placeholder="مثال: مركبات مطلوبة"
                        />
                        {errors.rule_name && (
                          <Text color="red.500" fontSize="sm" mt={1}>
                            {errors.rule_name.message}
                          </Text>
                        )}
                      </Box>

                      {/* Description */}
                      <Box>
                        <Text fontSize="sm" mb={2} fontWeight="medium">
                          الوصف *
                        </Text>
                        <Textarea
                          {...register("description")}
                          placeholder="وصف تفصيلي للقاعدة وظروف تطبيقها..."
                          rows={3}
                        />
                        {errors.description && (
                          <Text color="red.500" fontSize="sm" mt={1}>
                            {errors.description.message}
                          </Text>
                        )}
                      </Box>

                      {/* Priority */}
                      <Box>
                        <Text fontSize="sm" mb={2} fontWeight="medium">
                          أولوية التنبيه *
                        </Text>
                        <NativeSelect.Root>
                          <NativeSelect.Field {...register("alert_priority")}>
                            <option value="low">منخفض</option>
                            <option value="medium">متوسط</option>
                            <option value="high">عالي</option>
                            <option value="critical">حرج</option>
                          </NativeSelect.Field>
                          <NativeSelect.Indicator />
                        </NativeSelect.Root>
                        {errors.alert_priority && (
                          <Text color="red.500" fontSize="sm" mt={1}>
                            {errors.alert_priority.message}
                          </Text>
                        )}
                      </Box>

                      {/* Vehicle Classes */}
                      <Box>
                        <Text fontSize="sm" mb={2} fontWeight="medium">
                          أنواع المركبات *
                        </Text>
                        <Grid templateColumns="repeat(2, 1fr)" gap={2}>
                          {vehicleClasses.map((vehClass) => (
                            <label
                              key={vehClass}
                              style={{
                                display: "flex",
                                alignItems: "center",
                                gap: "8px",
                              }}
                            >
                              <input
                                type="checkbox"
                                value={vehClass}
                                {...register("vehicle_classes")}
                              />
                              <Text fontSize="sm">{vehClass}</Text>
                            </label>
                          ))}
                        </Grid>
                        {errors.vehicle_classes && (
                          <Text color="red.500" fontSize="sm" mt={1}>
                            {errors.vehicle_classes.message}
                          </Text>
                        )}
                      </Box>

                      {/* Check Vehicle Need */}
                      <Box>
                        <label
                          style={{
                            display: "flex",
                            alignItems: "center",
                            gap: "8px",
                          }}
                        >
                          <input
                            type="checkbox"
                            {...register("check_veh_need")}
                          />
                          <Text fontSize="sm">
                            فحص المركبات المطلوبة (veh_need = true)
                          </Text>
                        </label>
                      </Box>

                      {/* Message Template */}
                      <Box>
                        <Text fontSize="sm" mb={2} fontWeight="medium">
                          قالب رسالة التنبيه *
                        </Text>
                        <Textarea
                          {...register("alert_message_template")}
                          placeholder="تم رصد مركبة: {plate_number} في الكاميرا {camera_number}"
                          rows={2}
                        />
                        <Text fontSize="xs" color="gray.500" mt={1}>
                          يمكن استخدام: {"{plate_number}"}, {"{camera_number}"},{" "}
                          {"{vehicle_class}"}
                        </Text>
                        {errors.alert_message_template && (
                          <Text color="red.500" fontSize="sm" mt={1}>
                            {errors.alert_message_template.message}
                          </Text>
                        )}
                      </Box>

                      {/* Notification Channels */}
                      <Box>
                        <Text fontSize="sm" mb={2} fontWeight="medium">
                          قنوات الإشعار *
                        </Text>
                        <VStack align="start" gap={2}>
                          <label
                            style={{
                              display: "flex",
                              alignItems: "center",
                              gap: "8px",
                            }}
                          >
                            <input
                              type="checkbox"
                              value="dashboard"
                              {...register("notification_channels")}
                            />
                            <Text fontSize="sm">لوحة التحكم</Text>
                          </label>
                          <label
                            style={{
                              display: "flex",
                              alignItems: "center",
                              gap: "8px",
                            }}
                          >
                            <input
                              type="checkbox"
                              value="email"
                              {...register("notification_channels")}
                            />
                            <Text fontSize="sm">البريد الإلكتروني</Text>
                          </label>
                          <label
                            style={{
                              display: "flex",
                              alignItems: "center",
                              gap: "8px",
                            }}
                          >
                            <input
                              type="checkbox"
                              value="sms"
                              {...register("notification_channels")}
                            />
                            <Text fontSize="sm">الرسائل النصية</Text>
                          </label>
                        </VStack>
                        {errors.notification_channels && (
                          <Text color="red.500" fontSize="sm" mt={1}>
                            {errors.notification_channels.message}
                          </Text>
                        )}
                      </Box>

                      <Separator />

                      {/* Form Actions */}
                      <Flex gap={3} justify="end">
                        <Button
                          variant="outline"
                          onClick={() => {
                            setIsFormOpen(false)
                            setSelectedRule(null)
                            reset()
                          }}
                        >
                          إلغاء
                        </Button>
                        <Button
                          type="submit"
                          colorScheme="blue"
                          loading={isCreating || isUpdating}
                          disabled={!isValid}
                        >
                          {selectedRule ? "تحديث القاعدة" : "إنشاء القاعدة"}
                        </Button>
                      </Flex>
                    </VStack>
                  </form>
                </Card.Body>
              </Card.Root>
            </Box>
          )}
        </>
      )}

      {/* Vehicles Tab Content */}
      {activeTab === "vehicles" && <VehicleManagement />}
    </Box>
  )
}
