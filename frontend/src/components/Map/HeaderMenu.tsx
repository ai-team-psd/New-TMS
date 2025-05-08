import React from 'react'
import { Button } from '@chakra-ui/react'
import {
  MenuRoot,
  MenuTrigger,
  MenuContent,
  MenuItem,
} from '@/components/ui/menu'

interface HeaderMenuProps {
  setTimeFilter: (timeFilter: string) => void
}

export const HeaderMenu = ({setTimeFilter}: HeaderMenuProps) => {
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
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <polyline points="6 9 12 15 18 9"></polyline>
              </svg>
            </Button>
          </MenuTrigger>
          <MenuContent dir="rtl">
            <MenuItem value="last-hour" onClick={() => setTimeFilter('last-hour')}>
              آخر ساعة
            </MenuItem>
            <MenuItem value="morning" onClick={() => setTimeFilter('morning')}>
              ساعة الذروة الصباحية
            </MenuItem>
            <MenuItem value="evening" onClick={() => setTimeFilter('evening')}>
              ساعة الذروة المسائية
            </MenuItem>
            <MenuItem value="custom" onClick={() => setTimeFilter('custom')}>
              تخصيص
            </MenuItem>
          </MenuContent>
        </MenuRoot>
  )
}