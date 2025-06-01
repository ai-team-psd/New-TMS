"use client"

import { LocaleProvider } from "@chakra-ui/react"
import React, { type PropsWithChildren } from "react"

export interface RTLProviderProps extends PropsWithChildren {
  locale?: string
  direction?: "rtl" | "ltr"
}

export function RTLProvider({
  children,
  locale = "ar-SA",
  direction = "rtl",
}: RTLProviderProps) {
  return (
    <LocaleProvider locale={locale}>
      <div
        dir={direction}
        style={{ direction, textAlign: direction === "rtl" ? "right" : "left" }}
      >
        {children}
      </div>
    </LocaleProvider>
  )
}

export default RTLProvider
