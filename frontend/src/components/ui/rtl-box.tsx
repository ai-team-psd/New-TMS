"use client"

import { Box, type BoxProps } from "@chakra-ui/react"
import React from "react"
import { useRTL } from "../../hooks/useRTL"

export interface RTLBoxProps extends BoxProps {
  rtlReverse?: boolean
}

export function RTLBox({ children, rtlReverse = false, ...props }: RTLBoxProps) {
  const { isRTL, getTextAlign } = useRTL()
  
  const rtlProps = {
    direction: isRTL ? "rtl" : "ltr",
    textAlign: getTextAlign(),
    ...(rtlReverse && isRTL && { transform: "scaleX(-1)" }),
  }

  return (
    <Box {...rtlProps} {...props}>
      {children}
    </Box>
  )
}

export default RTLBox 