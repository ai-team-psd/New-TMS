
import { IconButton } from "@chakra-ui/react"
import { BsThreeDotsVertical } from "react-icons/bs"
import { MenuContent, MenuRoot, MenuTrigger } from "../ui/menu"

import type { RoadMaintenancePublic } from "../../client"

interface MaintenanceActionsMenuProps {
  maintenance: RoadMaintenancePublic
  disabled?: boolean
}

export const MaintenanceActionsMenu = ({
  disabled,
}: MaintenanceActionsMenuProps) => {
  return (
    <MenuRoot>
      <MenuTrigger asChild>
        <IconButton variant="ghost" color="inherit" disabled={disabled}>
          <BsThreeDotsVertical />
        </IconButton>
      </MenuTrigger>
      <MenuContent>
        <div>تعديل الصيانة</div>
        <div>حذف الصيانة</div>
      </MenuContent>
    </MenuRoot>
  )
} 