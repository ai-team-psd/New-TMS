import { Button, DialogTitle, Text } from "@chakra-ui/react"
import { useMutation, useQueryClient } from "@tanstack/react-query"
import React, { useState } from "react"
import { useForm } from "react-hook-form"
import { FiTrash2 } from "react-icons/fi"

import { RoadsService } from "../../client"
import useCustomToast from "../../hooks/useCustomToast"
import {
  DialogActionTrigger,
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogRoot,
  DialogTrigger,
} from "../ui/dialog"

interface DeleteMaintenanceProps {
  id: string
}

export const DeleteMaintenance = ({ id }: DeleteMaintenanceProps) => {
  const [isOpen, setIsOpen] = useState(false)
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()
  const {
    handleSubmit,
    formState: { isSubmitting },
  } = useForm()

  const deleteMaintenanceRecord = async (id: string) => {
    await RoadsService.deleteMaintenanceRecord({ id })
  }

  const mutation = useMutation({
    mutationFn: deleteMaintenanceRecord,
    onSuccess: () => {
      showSuccessToast("تم حذف سجل الصيانة بنجاح")
      setIsOpen(false)
    },
    onError: () => {
      showErrorToast("حدث خطأ أثناء حذف سجل الصيانة")
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ["roadMaintenance"] })
    },
  })

  const onSubmit = async () => {
    mutation.mutate(id)
  }

  return (
    <DialogRoot
      size={{ base: "xs", md: "md" }}
      placement="center"
      role="alertdialog"
      open={isOpen}
      onOpenChange={({ open }) => setIsOpen(open)}
    >
      <DialogTrigger asChild>
        <Button variant="ghost" size="sm" colorPalette="red">
          <FiTrash2 fontSize="16px" />
          حذف الصيانة
        </Button>
      </DialogTrigger>
      <DialogContent>
        <form onSubmit={handleSubmit(onSubmit)}>
          <DialogHeader>
            <DialogTitle textAlign="right">حذف سجل الصيانة</DialogTitle>
          </DialogHeader>
          <DialogBody>
            <Text mb={4} textAlign="right">
              سيتم حذف جميع البيانات المرتبطة بسجل الصيانة هذا{" "}
              <strong>نهائياً.</strong> هل أنت متأكد؟ لن تتمكن من التراجع عن هذا
              الإجراء.
            </Text>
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
            <Button
              variant="solid"
              colorPalette="red"
              type="submit"
              loading={isSubmitting}
            >
              حذف
            </Button>
          </DialogFooter>
          <DialogCloseTrigger />
        </form>
      </DialogContent>
    </DialogRoot>
  )
}
