import { createSystem, defaultConfig } from "@chakra-ui/react"
import { buttonRecipe } from "./theme/button.recipe"
import "@fontsource/cairo"

export const system = createSystem(defaultConfig, {
  globalCss: {
    html: {
      fontSize: "16px",
      backgroundColor: "gray.900",
      direction: "rtl",
      textAlign: "right",
    },
    body: {
      fontSize: "0.875rem",
      margin: 0,
      padding: 0,
      backgroundColor: "gray.900",
      color: "gray.100",
      direction: "rtl",
      textAlign: "right",
    },
    ".main-link": {
      color: "brand.600",
      fontWeight: "bold",
    },
    // RTL specific styles
    "[dir='rtl']": {
      textAlign: "right",
    },
    // Fix for input and textarea elements
    "input, textarea": {
      textAlign: "right",
    },
    // Fix for number inputs
    "input[type='number']": {
      textAlign: "left",
    },
  },
  theme: {
    tokens: {
      colors: {
        ui: {
          main: { value: "#009688" },
        },
        bg: {
          subtle: { value: "#1f2937" },
        },
        brand: {
          50: { value: "#F5F8FF" },
          100: { value: "#EBF1FF" },
          200: { value: "#D6E4FF" },
          300: { value: "#ADC6FF" },
          400: { value: "#85A9FF" },
          500: { value: "#5C8BFF" },
          600: { value: "#336DFF" },
          700: { value: "#0A4FFF" },
          800: { value: "#0041E6" },
          900: { value: "#003399" },
        },
        gray: {
          50: { value: "#F9FAFB" },
          100: { value: "#F3F4F6" },
          200: { value: "#E5E7EB" },
          300: { value: "#D1D5DB" },
          400: { value: "#9CA3AF" },
          500: { value: "#6B7280" },
          600: { value: "#4B5563" },
          700: { value: "#374151" },
          800: { value: "#1F2937" },
          900: { value: "#111827" },
        },
      },
      fonts: {
        body: { value: "Cairo, sans-serif" },
        heading: { value: "Cairo, sans-serif" },
      },
    },
    recipes: {
      button: buttonRecipe,
      Card: {
        base: {
          borderRadius: "xl",
          backgroundColor: "gray.800",
          borderColor: "gray.700",
          borderWidth: "1px",
          overflow: "hidden",
        },
      },
      Input: {
        variants: {
          filled: {
            root: {
              backgroundColor: "gray.800",
              borderWidth: "1px",
              borderColor: "gray.700",
              _hover: {
                backgroundColor: "gray.700",
              },
              _focus: {
                borderColor: "brand.500",
                backgroundColor: "gray.700",
              },
            }
          },
        },
      },
    },
  },
})
