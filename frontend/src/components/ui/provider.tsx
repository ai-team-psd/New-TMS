"use client"

import { ChakraProvider } from "@chakra-ui/react"
import React, { type PropsWithChildren } from "react"
import { system } from "../../theme"
import { ColorModeProvider } from "./color-mode"
import { RTLProvider } from "./rtl-provider"
import { Toaster } from "./toaster"

export function CustomProvider(props: PropsWithChildren) {
  return (
    <ChakraProvider value={system}>
      <ColorModeProvider defaultTheme="dark">
        <RTLProvider locale="ar-SA" direction="rtl">
          {props.children}
        </RTLProvider>
      </ColorModeProvider>
      <Toaster />
    </ChakraProvider>
  )
}
