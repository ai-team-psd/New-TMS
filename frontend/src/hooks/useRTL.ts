import { useCallback, useMemo } from "react"

export type Direction = "rtl" | "ltr"

export interface UseRTLReturn {
  direction: Direction
  isRTL: boolean
  isLTR: boolean
  getMarginStart: (
    value: string | number,
  ) => { marginRight: string | number } | { marginLeft: string | number }
  getMarginEnd: (
    value: string | number,
  ) => { marginLeft: string | number } | { marginRight: string | number }
  getPaddingStart: (
    value: string | number,
  ) => { paddingRight: string | number } | { paddingLeft: string | number }
  getPaddingEnd: (
    value: string | number,
  ) => { paddingLeft: string | number } | { paddingRight: string | number }
  getBorderStart: (
    value: string | number,
  ) => { borderRight: string | number } | { borderLeft: string | number }
  getBorderEnd: (
    value: string | number,
  ) => { borderLeft: string | number } | { borderRight: string | number }
  getTextAlign: () => "right" | "left"
  getFlexDirection: (
    base: "row" | "column",
  ) => "row" | "row-reverse" | "column" | "column-reverse"
}

export function useRTL(customDirection?: Direction): UseRTLReturn {
  // Get direction from HTML element or use custom direction
  const direction = useMemo(() => {
    if (customDirection) return customDirection
    if (typeof document !== "undefined") {
      return (
        (document.documentElement.getAttribute("dir") as Direction) || "rtl"
      )
    }
    return "rtl"
  }, [customDirection])

  const isRTL = direction === "rtl"
  const isLTR = direction === "ltr"

  const getMarginStart = useCallback(
    (value: string | number) => {
      return isRTL ? { marginRight: value } : { marginLeft: value }
    },
    [isRTL],
  )

  const getMarginEnd = useCallback(
    (value: string | number) => {
      return isRTL ? { marginLeft: value } : { marginRight: value }
    },
    [isRTL],
  )

  const getPaddingStart = useCallback(
    (value: string | number) => {
      return isRTL ? { paddingRight: value } : { paddingLeft: value }
    },
    [isRTL],
  )

  const getPaddingEnd = useCallback(
    (value: string | number) => {
      return isRTL ? { paddingLeft: value } : { paddingRight: value }
    },
    [isRTL],
  )

  const getBorderStart = useCallback(
    (value: string | number) => {
      return isRTL ? { borderRight: value } : { borderLeft: value }
    },
    [isRTL],
  )

  const getBorderEnd = useCallback(
    (value: string | number) => {
      return isRTL ? { borderLeft: value } : { borderRight: value }
    },
    [isRTL],
  )

  const getTextAlign = useCallback((): "right" | "left" => {
    return isRTL ? "right" : "left"
  }, [isRTL])

  const getFlexDirection = useCallback(
    (base: "row" | "column") => {
      if (base === "column") return "column"
      return isRTL ? "row-reverse" : "row"
    },
    [isRTL],
  )

  return {
    direction,
    isRTL,
    isLTR,
    getMarginStart,
    getMarginEnd,
    getPaddingStart,
    getPaddingEnd,
    getBorderStart,
    getBorderEnd,
    getTextAlign,
    getFlexDirection,
  }
}
