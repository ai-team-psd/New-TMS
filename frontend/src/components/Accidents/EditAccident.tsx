import { useMutation, useQueryClient } from "@tanstack/react-query"
import { type SubmitHandler, useForm } from "react-hook-form"

import {
  Button,
  DialogActionTrigger,
  DialogRoot,
  DialogTrigger,
  Input,
  NativeSelect,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useState } from "react"
import { FaExchangeAlt } from "react-icons/fa"

import {
  type AccidentPublic,
  type AccidentUpdate,
  AccidentsService,
} from "@/client"
import type { ApiError } from "@/client/core/ApiError"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"
import {
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "../ui/dialog"
import { Field } from "../ui/field"

interface EditAccidentProps {
  accident: AccidentPublic
  onClose?: () => void
  onSuccess?: () => void
}

const EditAccident = ({ accident, onClose, onSuccess }: EditAccidentProps) => {
  const [isOpen, setIsOpen] = useState(false)
  const queryClient = useQueryClient()
  const { showSuccessToast } = useCustomToast()
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<AccidentUpdate>({
    mode: "onBlur",
    criteriaMode: "all",
    defaultValues: accident,
  })

  const mutation = useMutation({
    mutationFn: (data: AccidentUpdate) =>
      AccidentsService.updateAccident({ id: accident.id, requestBody: data }),
    onSuccess: () => {
      showSuccessToast("تم تحديث الحادث بنجاح")
      reset()
      if (onClose) {
        onClose()
      } else {
        setIsOpen(false)
      }
      onSuccess?.()
    },
    onError: (err: ApiError) => {
      handleError(err)
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ["accidents"] })
    },
  })

  const onSubmit: SubmitHandler<AccidentUpdate> = async (data) => {
    mutation.mutate(data)
  }

  return (
    <DialogRoot
      size={{ base: "xs", md: "md" }}
      placement="center"
      open={isOpen}
      onOpenChange={({ open }) => {
        if (onClose && !open) {
          onClose()
        } else {
          setIsOpen(open)
        }
      }}
    >
      <DialogTrigger asChild>
        <Button variant="ghost" size="sm">
          <FaExchangeAlt fontSize="16px" />
          تعديل الحادث
        </Button>
      </DialogTrigger>
      <DialogContent>
        <form onSubmit={handleSubmit(onSubmit)}>
          <DialogHeader>
            <DialogTitle>تعديل الحادث</DialogTitle>
          </DialogHeader>
          <DialogBody>
            <Text mb={4} textAlign="right">
              قم بتحديث تفاصيل الحادث أدناه.
            </Text>
            <VStack gap={4}>
              <Field
                required
                invalid={!!errors.city}
                errorText={errors.city?.message}
                label="المدينة"
              >
                <Input
                  id="city"
                  {...register("city", {
                    required: "المدينة مطلوبة",
                  })}
                  placeholder="المدينة"
                  type="text"
                  dir="rtl"
                />
              </Field>

              <Field
                invalid={!!errors.name_caller}
                errorText={errors.name_caller?.message}
                label="Name of the Caller"
              >
                <Input
                  id="name_calle"
                  {...register("name_caller")}
                  placeholder="Name of the Caller"
                  type="text"
                />
              </Field>

              <Field
                invalid={!!errors.phone_caller}
                errorText={errors.phone_caller?.message}
                label="Phone of the Caller"
              >
                <Input
                  id="phone_caller"
                  {...register("phone_caller")}
                  placeholder="Phone of the Caller"
                  type="text"
                />
              </Field>

              <Field
                invalid={!!errors.number_vehicles}
                errorText={errors.number_vehicles?.message}
                label="Number of Vehicles"
              >
                <Input
                  id="number_vehicles"
                  {...register("number_vehicles")}
                  placeholder="Number of Vehicles"
                  type="number"
                />
              </Field>

              <Field
                invalid={!!errors.number_injury}
                errorText={errors.number_injury?.message}
                label="Number of Vehicles"
              >
                <Input
                  id="number_injury"
                  {...register("number_injury")}
                  placeholder="Number of Injury"
                  type="number"
                />
              </Field>

              <Field
                invalid={!!errors.number_death}
                errorText={errors.number_death?.message}
                label="Number of Death"
              >
                <Input
                  id="number_death"
                  {...register("number_death")}
                  placeholder="Number of Death"
                  type="number"
                />
              </Field>

              <Field
                invalid={!!errors.road_name}
                errorText={errors.road_name?.message}
                label="Road Name"
              >
                <Input
                  id="road_name"
                  {...register("road_name")}
                  placeholder="Road Name"
                  type="text"
                />
              </Field>

              <Field
                invalid={!!errors.description}
                errorText={errors.description?.message}
                label="Description"
              >
                <Input
                  id="description"
                  {...register("description")}
                  placeholder="Description"
                  type="text"
                />
              </Field>

              <Field
                invalid={!!errors.responser_name}
                errorText={errors.responser_name?.message}
                label="Responser Name"
              >
                <Input
                  id="responser_name"
                  {...register("responser_name")}
                  placeholder="Responser Name"
                  type="text"
                />
              </Field>

              <Field
                invalid={!!errors.number_vehicles}
                errorText={errors.number_vehicles?.message}
                label="Number of Vehicles"
              >
                <Input
                  id="number_vehicles"
                  {...register("number_vehicles")}
                  placeholder="Number of Vehicles"
                  type="number"
                />
              </Field>

              <Field
                invalid={!!errors.responser_phone}
                errorText={errors.responser_phone?.message}
                label="Responser Phone"
              >
                <Input
                  id="responser_phone"
                  {...register("responser_phone")}
                  placeholder="Responser Phone"
                  type="number"
                />
              </Field>

              <Field
                invalid={!!errors.cad_number}
                errorText={errors.cad_number?.message}
                label="Cad Number"
              >
                <Input
                  id="cad_number"
                  {...register("cad_number")}
                  placeholder="Cad Number"
                  type="number"
                />
              </Field>

              <Field
                invalid={!!errors.status}
                errorText={errors.status?.message}
                label="Status"
              >
                <NativeSelect.Root size="md">
                  <NativeSelect.Field
                    id="status"
                    {...register("status")}
                    style={{
                      backgroundColor: "#374151",
                      color: "#f3f4f6",
                      borderColor: "#4b5563",
                      direction: "rtl",
                      textAlign: "right",
                    }}
                  >
                    <option value="pending">Pending</option>
                    <option value="resolved">Resolved</option>
                    <option value="completed">Completed</option>
                    <option value="rejected">Rejected</option>
                    <option value="in_progress">In Progress</option>
                    <option value="cancelled">Cancelled</option>
                  </NativeSelect.Field>
                  <NativeSelect.Indicator />
                </NativeSelect.Root>
              </Field>

              <Field
                invalid={!!errors.latitude}
                errorText={errors.latitude?.message}
                label="Latitude"
              >
                <Input
                  id="latitude"
                  {...register("latitude")}
                  placeholder="Latitude"
                  type="number"
                />
              </Field>

              <Field
                invalid={!!errors.longitude}
                errorText={errors.longitude?.message}
                label="Longitude"
              >
                <Input
                  id="longitude"
                  {...register("longitude")}
                  placeholder="Longitude"
                  type="number"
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

export default EditAccident
