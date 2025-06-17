import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"
import { type SubmitHandler, useForm } from "react-hook-form"

import {
  Button,
  DialogActionTrigger,
  DialogRoot,
  DialogTrigger,
  Input,
  NativeSelect,
  Text,
  Textarea,
  VStack,
} from "@chakra-ui/react"
import { FaEdit } from "react-icons/fa"

import {
  type RoadMaintenancePublic,
  type RoadMaintenanceUpdate,
  RoadsService,
} from "../../client"
import type { ApiError } from "../../client/core/ApiError"
import useCustomToast from "../../hooks/useCustomToast"
import { handleError } from "../../utils"
import {
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "../ui/dialog"
import { Field } from "../ui/field"

interface EditMaintenanceProps {
  maintenance: RoadMaintenancePublic
}

export const EditMaintenance = ({ maintenance }: EditMaintenanceProps) => {
  const [isOpen, setIsOpen] = useState(false)
  const queryClient = useQueryClient()
  const { showSuccessToast } = useCustomToast()
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<RoadMaintenanceUpdate>({
    mode: "onBlur",
    criteriaMode: "all",
    defaultValues: {
      title: maintenance.title,
      description: maintenance.description,
      priority: maintenance.priority,
      maintenance_type: maintenance.maintenance_type,
      planned_start_date: maintenance.planned_start_date,
      estimated_cost: maintenance.estimated_cost,
      assigned_to: maintenance.assigned_to,
      road_id: maintenance.road_id,
    },
  })

  const mutation = useMutation({
    mutationFn: (data: RoadMaintenanceUpdate) =>
      RoadsService.updateMaintenanceRecord({
        id: maintenance.id,
        requestBody: data,
      }),
    onSuccess: () => {
      showSuccessToast("تم تحديث سجل الصيانة بنجاح.")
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

  const onSubmit: SubmitHandler<RoadMaintenanceUpdate> = async (data) => {
    mutation.mutate(data)
  }

  return (
    <DialogRoot
      size={{ base: "xs", md: "lg" }}
      placement="center"
      open={isOpen}
      onOpenChange={({ open }) => setIsOpen(open)}
    >
      <DialogTrigger asChild>
        <Button variant="ghost" size="sm">
          <FaEdit fontSize="16px" />
          تعديل الصيانة
        </Button>
      </DialogTrigger>
      <DialogContent>
        <form onSubmit={handleSubmit(onSubmit)}>
          <DialogHeader>
            <DialogTitle>تعديل سجل الصيانة</DialogTitle>
          </DialogHeader>
          <DialogBody>
            <Text mb={4} textAlign="right">
              قم بتحديث تفاصيل سجل الصيانة أدناه.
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
