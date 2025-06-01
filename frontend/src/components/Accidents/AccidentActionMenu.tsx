import { IconButton } from "@chakra-ui/react"
import { BsThreeDotsVertical } from "react-icons/bs"
import { MenuContent, MenuRoot, MenuTrigger } from "../ui/menu"

import type { AccidentPublic } from "@/client"
import DeleteAccident from "./DeleteAccident"
import EditAccident from "./EditAccident"

interface AccidentActionsMenuProps {
  accident: AccidentPublic
  disabled?: boolean
}

export const AccidentActionsMenu = ({
  accident,
  disabled,
}: AccidentActionsMenuProps) => {
  return (
    <MenuRoot>
      <MenuTrigger asChild>
        <IconButton variant="ghost" color="inherit" disabled={disabled}>
          <BsThreeDotsVertical />
        </IconButton>
      </MenuTrigger>
      <MenuContent>
        <EditAccident accident={accident} />
        <DeleteAccident id={accident.id} />
      </MenuContent>
    </MenuRoot>
  )
}
