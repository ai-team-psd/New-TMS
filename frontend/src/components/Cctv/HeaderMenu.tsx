import {
  MenuContent,
  MenuItem,
  MenuRoot,
  MenuTrigger,
} from "@/components/ui/menu"
import { Button } from "@chakra-ui/react"

interface HeaderMenuProps {
  setPositionFilter: (positionFilter: string) => void
}

export const HeaderMenu = ({ setPositionFilter }: HeaderMenuProps) => {
  return (
    <MenuRoot>
      <MenuTrigger>
        <Button
          size="sm"
          variant="outline"
          display="flex"
          alignItems="center"
          gap={2}
          colorScheme="blue"
        >
          جميع المناطق
          <svg
            width="16"
            height="16"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            role="img"
            aria-label="القائمة المنسدلة"
          >
            <polyline points="6 9 12 15 18 9" />
          </svg>
        </Button>
      </MenuTrigger>
      <MenuContent dir="rtl">
        <MenuItem
          value="last-hour"
          onClick={() => setPositionFilter("last_hour")}
        >
          المنطقة الوسطى
        </MenuItem>
        <MenuItem value="morning" onClick={() => setPositionFilter("morning")}>
          المنطقة الشمالية
        </MenuItem>
        <MenuItem value="evening" onClick={() => setPositionFilter("evening")}>
          المنطقة الجنوبية
        </MenuItem>
      </MenuContent>
    </MenuRoot>
  )
}
