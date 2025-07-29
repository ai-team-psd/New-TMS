import { Button, DialogTitle, Text } from "@chakra-ui/react"
import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"
import { useForm } from "react-hook-form"
import { FiTrash2 } from "react-icons/fi"

import { AccidentsService } from "@/client"
import {
  DialogActionTrigger,
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogRoot,
  DialogTrigger,
} from "@/components/ui/dialog"
import useCustomToast from "@/hooks/useCustomToast"

interface DeleteAccidentProps {
  id: string
  onSuccess?: () => void
}

const DeleteAccident = ({ id, onSuccess }: DeleteAccidentProps) => {
  const [isOpen, setIsOpen] = useState(false)
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()
  const {
    handleSubmit,
    formState: { isSubmitting },
  } = useForm()

  const deleteAccident = async (id: string) => {
    await AccidentsService.deleteAccident({ id })
  }

  const mutation = useMutation({
    mutationFn: deleteAccident,
    onSuccess: () => {
      showSuccessToast("تم حذف الحادث بنجاح")
      setIsOpen(false)
      onSuccess?.()
    },
    onError: () => {
      showErrorToast("حدث خطأ أثناء حذف الحادث")
    },
    onSettled: () => {
      queryClient.invalidateQueries()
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
          حذف الحادث
        </Button>
      </DialogTrigger>
      <DialogContent>
        <form onSubmit={handleSubmit(onSubmit)}>
          <DialogHeader>
            <DialogTitle>حذف الحادث</DialogTitle>
          </DialogHeader>
          <DialogBody>
            <Text mb={4} textAlign="right">
              ستتم إزالة جميع العناصر المرتبطة بهذا الحادث أيضًا{" "}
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

export default DeleteAccident
