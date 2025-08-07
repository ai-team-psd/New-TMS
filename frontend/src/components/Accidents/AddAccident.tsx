import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useEffect, useState } from "react"
import { type SubmitHandler, useForm } from "react-hook-form"

import { type AccidentCreate, AccidentsService } from "@/client"
import type { ApiError } from "@/client/core/ApiError"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"
import {
  Box,
  Button,
  DialogActionTrigger,
  DialogTitle,
  Input,
  Text,
  VStack,
} from "@chakra-ui/react"
import { FaPlus } from "react-icons/fa"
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

interface AccidentCreateForm extends AccidentCreate {
  city: string
  name_calle: string
  phone_caller: string
  number_vehicles: number
  number_injury: number
  number_death: number
  road_name: string
  latitude: number
  longitude: number
  description: string
  responser_name: string
  responser_phone: string
  cad_number: string
}
interface AddAccidentProps {
  selectedPosition: { lat: number; lng: number }
  isOpen?: boolean
  onClose?: () => void
}

const AddAccident = ({
  selectedPosition,
  isOpen: externalIsOpen,
  onClose: externalOnClose,
}: AddAccidentProps) => {
  const [internalIsOpen, setInternalIsOpen] = useState(false)
  const isControlled = externalIsOpen !== undefined
  const isOpen = isControlled ? externalIsOpen : internalIsOpen

  const handleClose = () => {
    if (isControlled && externalOnClose) {
      externalOnClose()
    } else {
      setInternalIsOpen(false)
    }
  }

  const queryClient = useQueryClient()
  const { showSuccessToast } = useCustomToast()
  const {
    register,
    handleSubmit,
    reset,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<AccidentCreateForm>({
    mode: "onBlur",
    criteriaMode: "all",
    defaultValues: {
      city: "",
      name_calle: "",
      phone_caller: "",
      number_vehicles: 0,
      number_injury: 0,
      number_death: 0,
      road_name: "",
      latitude: selectedPosition.lat,
      longitude: selectedPosition.lng,
      description: "",
      responser_name: "",
      responser_phone: "",
      cad_number: "",
    }, // Remove spread of type
  })

  // Update coordinates when selectedPosition changes
  useEffect(() => {
    setValue("latitude", selectedPosition.lat)
    setValue("longitude", selectedPosition.lng)
  }, [selectedPosition, setValue])

  const mutation = useMutation({
    mutationFn: (data: AccidentCreate) =>
      AccidentsService.createAccident({ requestBody: data }),
    onSuccess: () => {
      showSuccessToast("تم إنشاء الحادث بنجاح")
      reset()
      handleClose()
    },
    onError: (err: ApiError) => {
      handleError(err)
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ["accidents"] })
    },
  })

  const onSubmit: SubmitHandler<AccidentCreateForm> = (data) => {
    // Ensure the latest coordinates are included
    data.latitude = selectedPosition.lat
    data.longitude = selectedPosition.lng
    mutation.mutate(data)
  }

  return (
    <DialogRoot
      size={{ base: "xs", md: "md" }}
      placement="center"
      open={isOpen}
      onOpenChange={({ open }) => {
        if (!open) {
          handleClose()
        } else if (!isControlled) {
          setInternalIsOpen(true)
        }
      }}
    >
      {!isControlled && (
        <DialogTrigger asChild>
          <Button value="add-user" my={4}>
            <FaPlus fontSize="16px" />
            إضافة حادث جديد
          </Button>
        </DialogTrigger>
      )}
      <DialogContent>
        <form onSubmit={handleSubmit(onSubmit)}>
          <DialogHeader>
            <DialogTitle>إضافة حادث جديد</DialogTitle>
          </DialogHeader>
          <DialogBody>
            <Text mb={4} textAlign="right">
              املأ النموذج أدناه لإضافة حادث جديد للنظام
            </Text>
            <VStack gap={4}>
              <Field
                invalid={!!errors.city}
                errorText={errors.city?.message}
                label="المدينة"
              >
                <Input
                  id="city"
                  {...register("city")}
                  placeholder="المدينة"
                  type="text"
                  dir="rtl"
                />
              </Field>

              <Field
                invalid={!!errors.name_calle}
                errorText={errors.name_calle?.message}
                label="اسم الشارع"
              >
                <Input
                  id="name_calle"
                  {...register("name_calle")}
                  placeholder="اسم الشارع"
                  type="text"
                  dir="rtl"
                />
              </Field>

              <Field
                invalid={!!errors.phone_caller}
                errorText={errors.phone_caller?.message}
                label="هاتف المبلغ"
              >
                <Input
                  id="phone_caller"
                  {...register("phone_caller")}
                  placeholder="هاتف المبلغ"
                  type="text"
                  dir="rtl"
                />
              </Field>

              <Field
                invalid={!!errors.number_vehicles}
                errorText={errors.number_vehicles?.message}
                label="عدد المركبات"
              >
                <Input
                  id="number_vehicles"
                  {...register("number_vehicles")}
                  placeholder="عدد المركبات"
                  type="number"
                />
              </Field>

              <Field
                invalid={!!errors.number_injury}
                errorText={errors.number_injury?.message}
                label="عدد الإصابات"
              >
                <Input
                  id="number_injury"
                  {...register("number_injury")}
                  placeholder="عدد الإصابات"
                  type="number"
                />
              </Field>

              <Field
                invalid={!!errors.number_death}
                errorText={errors.number_death?.message}
                label="عدد الوفيات"
              >
                <Input
                  id="number_death"
                  {...register("number_death")}
                  placeholder="عدد الوفيات"
                  type="number"
                />
              </Field>

              <Field
                invalid={!!errors.road_name}
                errorText={errors.road_name?.message}
                label="اسم الطريق"
              >
                <Input
                  id="road_name"
                  {...register("road_name")}
                  placeholder="اسم الطريق"
                  type="text"
                  dir="rtl"
                />
              </Field>

              <Field
                invalid={!!errors.description}
                errorText={errors.description?.message}
                label="الوصف"
              >
                <Input
                  id="description"
                  {...register("description")}
                  placeholder="الوصف"
                  type="text"
                  dir="rtl"
                />
              </Field>
{/* 
              <Field
                invalid={!!errors.responser_name}
                errorText={errors.responser_name?.message}
                label="اسم المستجيب"
              >
                <Input
                  id="responser_name"
                  {...register("responser_name")}
                  placeholder="اسم المستجيب"
                  type="text"
                  dir="rtl"
                />
              </Field>

              <Field
                invalid={!!errors.responser_phone}
                errorText={errors.responser_phone?.message}
                label="هاتف المستجيب"
              >
                <Input
                  id="responser_phone"
                  {...register("responser_phone")}
                  placeholder="هاتف المستجيب"
                  type="text"
                />
              </Field>

              <Field
                invalid={!!errors.cad_number}
                errorText={errors.cad_number?.message}
                label="رقم CAD"
              >
                <Input
                  id="cad_number"
                  {...register("cad_number")}
                  placeholder="رقم CAD"
                  type="text"
                />
              </Field> */}

              {/* Location Display */}
              <Box
                w="100%"
                p={3}
                bg="gray.100"
                _dark={{ bg: "gray.700" }}
                borderRadius="md"
              >
                <Text fontSize="sm" fontWeight="bold" mb={2} textAlign="right">
                  الموقع المحدد:
                </Text>
                <Text fontSize="sm" dir="ltr">
                  خط العرض: {selectedPosition.lat.toFixed(6)}
                </Text>
                <Text fontSize="sm" dir="ltr">
                  خط الطول: {selectedPosition.lng.toFixed(6)}
                </Text>
              </Box>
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
        <DialogCloseTrigger />
      </DialogContent>
    </DialogRoot>
  )
}

export default AddAccident
