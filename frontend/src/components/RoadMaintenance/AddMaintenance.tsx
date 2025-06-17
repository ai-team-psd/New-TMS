import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"
import { type SubmitHandler, useForm } from "react-hook-form"

import {
  Button,
  DialogActionTrigger,
  DialogTitle,
  Input,
  NativeSelect,
  Text,
  Textarea,
  VStack,
} from "@chakra-ui/react"
import { FaPlus } from "react-icons/fa"
import { type RoadMaintenanceCreate, RoadsService } from "../../client"
import type { ApiError } from "../../client/core/ApiError"
import useCustomToast from "../../hooks/useCustomToast"
import { handleError } from "../../utils"
import {
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogRoot,
  DialogTrigger,
} from "../ui/dialog"
import { Field } from "../ui/field"

interface MaintenanceCreateForm
  extends Omit<RoadMaintenanceCreate, "location_coordinates"> {
  latitude?: number
  longitude?: number
}

interface AddMaintenanceProps {
  selectedPosition: { lat: number; lng: number }
}

export const AddMaintenance = ({ selectedPosition }: AddMaintenanceProps) => {
  const [isOpen, setIsOpen] = useState(false)
  const queryClient = useQueryClient()
  const { showSuccessToast } = useCustomToast()
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<MaintenanceCreateForm>({
    mode: "onBlur",
    criteriaMode: "all",
    defaultValues: {
      title: "",
      description: "",
      priority: "medium",
      maintenance_type: "routine",
      planned_start_date: "",
      estimated_cost: 0,
      assigned_to: "",
      road_id: "",
      latitude: selectedPosition.lat,
      longitude: selectedPosition.lng,
    },
  })

  const mutation = useMutation({
    mutationFn: (data: RoadMaintenanceCreate) =>
      RoadsService.createMaintenanceRecord({ requestBody: data }),
    onSuccess: () => {
      showSuccessToast("تم إنشاء سجل الصيانة بنجاح.")
      reset()
      setIsOpen(false)
    },
    onError: (err: ApiError) => {
      handleError(err)
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ["roadMaintenance"] })
    },
  })

  const onSubmit: SubmitHandler<MaintenanceCreateForm> = (data) => {
    const { latitude, longitude, ...formData } = data
    const maintenanceData: RoadMaintenanceCreate = {
      ...formData,
      location_coordinates: {
        lat: selectedPosition.lat,
        lng: selectedPosition.lng,
      },
      planned_start_date: data.planned_start_date,
    }
    mutation.mutate(maintenanceData)
  }

  return (
    <DialogRoot
      size={{ base: "xs", md: "lg" }}
      placement="center"
      open={isOpen}
      onOpenChange={({ open }) => setIsOpen(open)}
    >
      <DialogTrigger asChild>
        <Button colorScheme="blue" size="lg">
          <FaPlus fontSize="16px" />
          إضافة صيانة جديدة
        </Button>
      </DialogTrigger>
      <DialogContent>
        <form onSubmit={handleSubmit(onSubmit)}>
          <DialogHeader>
            <DialogTitle>إضافة صيانة جديدة</DialogTitle>
          </DialogHeader>
          <DialogBody>
            <Text mb={4} textAlign="right">
              املأ النموذج أدناه لإضافة سجل صيانة جديد إلى النظام.
            </Text>
            <VStack gap={4}>
              <Field
                required
                invalid={!!errors.title}
                errorText={errors.title?.message}
                label="العنوان"
              >
                <Input
                  id="title"
                  {...register("title", {
                    required: "العنوان مطلوب",
                  })}
                  placeholder="عنوان أعمال الصيانة"
                  type="text"
                />
              </Field>

              <Field
                required
                invalid={!!errors.road_id}
                errorText={errors.road_id?.message}
                label="معرف الطريق"
              >
                <Input
                  id="road_id"
                  {...register("road_id", {
                    required: "معرف الطريق مطلوب",
                  })}
                  placeholder="أدخل معرف الطريق"
                  type="text"
                />
              </Field>

              <Field
                invalid={!!errors.description}
                errorText={errors.description?.message}
                label="الوصف"
              >
                <Textarea
                  id="description"
                  {...register("description")}
                  placeholder="وصف تفصيلي لأعمال الصيانة"
                />
              </Field>

              <Field
                invalid={!!errors.priority}
                errorText={errors.priority?.message}
                label="الأولوية"
              >
                <NativeSelect.Root>
                  <NativeSelect.Field id="priority" {...register("priority")}>
                    <option value="low">منخفضة</option>
                    <option value="medium">متوسطة</option>
                    <option value="high">عالية</option>
                    <option value="urgent">عاجلة</option>
                    <option value="emergency">طوارئ</option>
                  </NativeSelect.Field>
                  <NativeSelect.Indicator />
                </NativeSelect.Root>
              </Field>

              <Field
                invalid={!!errors.maintenance_type}
                errorText={errors.maintenance_type?.message}
                label="نوع الصيانة"
              >
                <NativeSelect.Root>
                  <NativeSelect.Field
                    id="maintenance_type"
                    {...register("maintenance_type")}
                  >
                    <option value="routine">روتينية</option>
                    <option value="preventive">وقائية</option>
                    <option value="corrective">تصحيحية</option>
                    <option value="emergency">طوارئ</option>
                    <option value="resurfacing">إعادة تعبيد</option>
                    <option value="pothole_repair">إصلاح حفر</option>
                    <option value="line_marking">رسم خطوط</option>
                    <option value="sign_maintenance">صيانة علامات</option>
                    <option value="drainage">تصريف</option>
                    <option value="bridge_repair">إصلاح جسور</option>
                  </NativeSelect.Field>
                  <NativeSelect.Indicator />
                </NativeSelect.Root>
              </Field>

              <Field
                required
                invalid={!!errors.planned_start_date}
                errorText={errors.planned_start_date?.message}
                label="تاريخ البداية المخطط"
              >
                <Input
                  id="planned_start_date"
                  {...register("planned_start_date", {
                    required: "تاريخ البداية مطلوب",
                  })}
                  type="datetime-local"
                />
              </Field>

              <Field
                invalid={!!errors.estimated_cost}
                errorText={errors.estimated_cost?.message}
                label="التكلفة المقدرة (ريال)"
              >
                <Input
                  id="estimated_cost"
                  {...register("estimated_cost", {
                    valueAsNumber: true,
                  })}
                  placeholder="0"
                  type="number"
                  min="0"
                  step="0.01"
                />
              </Field>

              <Field
                invalid={!!errors.assigned_to}
                errorText={errors.assigned_to?.message}
                label="المخصص إليه"
              >
                <Input
                  id="assigned_to"
                  {...register("assigned_to")}
                  placeholder="اسم المسؤول أو الفريق"
                  type="text"
                />
              </Field>

              <Field
                invalid={!!errors.latitude}
                errorText={errors.latitude?.message}
                label="خط العرض"
              >
                <Input
                  id="latitude"
                  value={selectedPosition.lat}
                  readOnly
                  type="number"
                  step="any"
                />
              </Field>

              <Field
                invalid={!!errors.longitude}
                errorText={errors.longitude?.message}
                label="خط الطول"
              >
                <Input
                  id="longitude"
                  value={selectedPosition.lng}
                  readOnly
                  type="number"
                  step="any"
                />
              </Field>
            </VStack>
          </DialogBody>

          <DialogFooter gap={2}>
            <DialogActionTrigger asChild>
              <Button
                variant="subtle"
                colorPalette="gray"
                disabled={isSubmitting}
              >
                إلغاء
              </Button>
            </DialogActionTrigger>
            <Button variant="solid" type="submit" loading={isSubmitting}>
              حفظ
            </Button>
          </DialogFooter>
          <DialogCloseTrigger />
        </form>
      </DialogContent>
    </DialogRoot>
  )
}
