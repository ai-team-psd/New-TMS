import {
  MenuContent,
  MenuItem,
  MenuRoot,
  MenuTrigger,
} from "@/components/ui/menu"
import { Button } from "@chakra-ui/react"

interface HeaderMenuProps {
  setTimeFilter: (timeFilter: string) => void
}

export const HeaderMenu = ({ setTimeFilter }: HeaderMenuProps) => {
  return (
    <MenuRoot>
      <MenuTrigger>
        <Button
          size="sm"
          variant="outline"
          display="flex"
          alignItems="center"
          gap={2}
        >
          النطاق الزمني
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
        <MenuItem value="last-hour" onClick={() => setTimeFilter("last_hour")}>
          آخر ساعة
        </MenuItem>
        <MenuItem value="morning" onClick={() => setTimeFilter("morning")}>
          ساعة الذروة الصباحية
        </MenuItem>
        <MenuItem value="evening" onClick={() => setTimeFilter("evening")}>
          ساعة الذروة المسائية
        </MenuItem>
      </MenuContent>
    </MenuRoot>
  )
}
