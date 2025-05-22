import { useMutation, useQueryClient } from "@tanstack/react-query"
import { type SubmitHandler, useForm } from "react-hook-form"

import { type AccidentCreate, AccidentsService } from "@/client"
import type { ApiError } from "@/client/core/ApiError"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"
import {
  Button,
  DialogActionTrigger,
  DialogTitle,
  Input,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useState } from "react"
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
  city: string;
  name_calle: string;
  phone_caller: string;
  number_vehicles: number;
  number_injury: number;
  number_death: number;
  road_name: string;
  latitude: number;
  longitude: number;
  description: string;
  responser_name: string;
  responser_phone: string;
  cad_number: string;
}

const AddAccident = () => {
  const [isOpen, setIsOpen] = useState(false)
  const queryClient = useQueryClient()
  const { showSuccessToast } = useCustomToast()
  const {
    control,
    register,
    handleSubmit,
    reset,
    getValues,
    formState: { errors, isValid, isSubmitting },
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
      latitude: 0,
      longitude: 0,
      description: "",
      responser_name: "",
      responser_phone: "",
      cad_number: "",
    } // Remove spread of type
  })

  const mutation = useMutation({
    mutationFn: (data: AccidentCreate) =>
      AccidentsService.createAccident({ requestBody: data }),
    onSuccess: () => {
      showSuccessToast("Accident created successfully.")
      reset()
      setIsOpen(false)
    },
    onError: (err: ApiError) => {
      handleError(err)
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ["accidents"] })
    },
  })

  const onSubmit: SubmitHandler<AccidentCreateForm> = (data) => {
    console.log(data)
    mutation.mutate(data)
  }

  return (
    <DialogRoot
      size={{ base: "xs", md: "md" }}
      placement="center"
      open={isOpen}
      onOpenChange={({ open }) => setIsOpen(open)}
    >
      <DialogTrigger asChild>
        <Button value="add-user" my={4}>
          <FaPlus fontSize="16px" />
          Add Accident
        </Button>
      </DialogTrigger>
      <DialogContent>
      <form onSubmit={handleSubmit(onSubmit)}>
          <DialogHeader>
            <DialogTitle>Add Accident</DialogTitle>
          </DialogHeader>
          <DialogBody>
            <Text mb={4}>Fill in the form below to add a new accident to the system.</Text>
            <VStack gap={4}>
              <Field
                invalid={!!errors.city}
                errorText={errors.city?.message}
                label="City"
              >
                <Input
                  id="city"
                  {...register("city")}
                  placeholder="City"
                  type="text"
                />
              </Field>

              <Field
                invalid={!!errors.name_calle}
                errorText={errors.name_calle?.message}
                label="Name of the Calle"
              >
                <Input
                  id="name_calle"
                  {...register("name_calle")}
                  placeholder="Name of the Calle"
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
                label="Number of Injury"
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
                required
                invalid={!!errors.latitude}
                errorText={errors.latitude?.message}
                label="Latitude"
              >
                <Input
                  id="latitude"
                  {...register("latitude", {
                    required: "Latitude is required",
                  })}
                  placeholder="Latitude"
                  type="text"
                />
              </Field>

              <Field
                required
                invalid={!!errors.longitude}
                errorText={errors.longitude?.message}
                label="Longitude"
              >
                <Input
                  id="longitude"
                  {...register("longitude", {
                    required: "Longitude is required",
                  })}
                  placeholder="Longitude"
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
                Cancel
              </Button>
            </DialogActionTrigger>
            <Button variant="solid" type="submit" loading={isSubmitting}>
              Save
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
