import { createSystem, defaultConfig } from "@chakra-ui/react"
import "@fontsource/cairo"
import { buttonRecipe } from "./theme/button.recipe"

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
      color: "gray.100",
      bg: "gray.800",
      direction: "rtl",
      textAlign: "right",
    },
    ".main-link": {
      color: "brand.600",
      fontWeight: "bold",
    },
    // Enhanced RTL specific styles
    "[dir='rtl']": {
      textAlign: "right",
      "& *": {
        direction: "rtl",
      },
    },
    "[dir='ltr']": {
      textAlign: "left",
      "& *": {
        direction: "ltr",
      },
    },
    // Fix for input and textarea elements in RTL
    "input, textarea, select": {
      textAlign: "right",
      direction: "rtl",
    },
    // Fix for number inputs (should remain LTR)
    "input[type='number']": {
      textAlign: "left",
      direction: "ltr",
    },
    // Fix for email and URL inputs (should remain LTR)
    "input[type='email'], input[type='url'], input[type='password']": {
      textAlign: "left",
      direction: "ltr",
    },
    // RTL fixes for common UI elements
    ".chakra-button": {
      direction: "rtl",
    },
    ".chakra-menu__list": {
      direction: "rtl",
    },
    ".chakra-modal__content": {
      direction: "rtl",
    },
    ".chakra-drawer__content": {
      direction: "rtl",
    },
    // Map specific RTL fixes
    ".leaflet-container": {
      direction: "ltr", // Maps should remain LTR for proper functionality
    },
    ".leaflet-control": {
      direction: "ltr",
    },
    // Table RTL support
    table: {
      direction: "rtl",
    },
    "th, td": {
      textAlign: "right",
    },
    // Table hover fixes
    "tbody tr:hover": {
      backgroundColor: "gray.600 !important",
      color: "gray.100 !important",
    },
    "tbody tr:hover td": {
      backgroundColor: "gray.600 !important",
      color: "gray.100 !important",
    },
    ".chakra-table tbody tr:hover": {
      backgroundColor: "gray.600 !important",
      color: "gray.100 !important",
    },
    ".chakra-table tbody tr:hover td": {
      backgroundColor: "gray.600 !important",
      color: "gray.100 !important",
    },
    // Chakra UI v3 table hover fixes
    '[data-scope="table"] tbody tr:hover': {
      backgroundColor: "gray.600 !important",
      color: "gray.100 !important",
    },
    '[data-scope="table"] tbody tr:hover td': {
      backgroundColor: "gray.600 !important",
      color: "gray.100 !important",
    },
    // Generic table row hover for any table in the app
    "tr:hover": {
      backgroundColor: "gray.600 !important",
      color: "gray.100 !important",
    },
    "tr:hover td": {
      backgroundColor: "gray.600 !important",
      color: "gray.100 !important",
    },
    "tr:hover th": {
      backgroundColor: "gray.600 !important",
      color: "gray.100 !important",
    },
    // Form elements RTL alignment
    ".chakra-form__label": {
      textAlign: "right",
    },
    ".chakra-form__error-message": {
      textAlign: "right",
    },
    ".chakra-form__helper-text": {
      textAlign: "right",
    },
    // Fix dropdown and select components styling
    ".chakra-select": {
      backgroundColor: "gray.700",
      color: "gray.100",
      borderColor: "gray.600",
      direction: "rtl",
    },
    ".chakra-select:hover": {
      borderColor: "gray.500",
      backgroundColor: "gray.600",
    },
    ".chakra-select:focus": {
      borderColor: "brand.500",
      backgroundColor: "gray.600",
      boxShadow: "0 0 0 1px var(--chakra-colors-brand-500)",
    },
    ".chakra-select option": {
      backgroundColor: "gray.700",
      color: "gray.100",
    },
    ".chakra-menu__list, .chakra-menu__content": {
      backgroundColor: "gray.700",
      borderColor: "gray.600",
      color: "gray.100",
      direction: "rtl",
    },
    ".chakra-menu__item": {
      backgroundColor: "transparent",
      color: "gray.100",
      direction: "rtl",
      textAlign: "right",
    },
    ".chakra-menu__item:hover, .chakra-menu__item:focus": {
      backgroundColor: "gray.600",
      color: "white",
    },
    // NativeSelect specific fixes
    select: {
      backgroundColor: "gray.700 !important",
      color: "gray.100 !important",
      borderColor: "gray.600 !important",
      direction: "rtl !important",
      textAlign: "right !important",
    },
    "select:hover": {
      backgroundColor: "gray.600 !important",
      borderColor: "gray.500 !important",
    },
    "select:focus": {
      backgroundColor: "gray.600 !important",
      borderColor: "#336DFF !important", // brand.600 color
      boxShadow: "0 0 0 1px #336DFF !important",
    },
    "select option": {
      backgroundColor: "gray.700 !important",
      color: "gray.100 !important",
    },
    // Chakra UI v3 specific selectors
    '[data-scope="select"][data-part="content"]': {
      backgroundColor: "gray.700",
      borderColor: "gray.600",
      color: "gray.100",
    },
    '[data-scope="select"][data-part="item"]': {
      backgroundColor: "transparent",
      color: "gray.100",
      direction: "rtl",
    },
    '[data-scope="select"][data-part="item"]:hover': {
      backgroundColor: "gray.600",
      color: "white",
    },
    '[data-scope="menu"][data-part="content"]': {
      backgroundColor: "gray.700",
      borderColor: "gray.600",
      color: "gray.100",
    },
    '[data-scope="menu"][data-part="item"]': {
      backgroundColor: "transparent",
      color: "gray.100",
      direction: "rtl",
    },
    '[data-scope="menu"][data-part="item"]:hover': {
      backgroundColor: "gray.600",
      color: "white",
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
          backgroundColor: "gray.700", // Changed from gray.800 to gray.700
          borderColor: "gray.700",
          borderWidth: "1px",
          overflow: "hidden",
          direction: "rtl",
        },
        variants: {
          background: {
            dark: {
              backgroundColor: "gray.900",
            },
            light: {
              backgroundColor: "gray.600",
            },
            brand: {
              backgroundColor: "gray.800",
            },
            subtle: {
              backgroundColor: "bg.subtle",
            },
          },
        },
      },
      Input: {
        variants: {
          filled: {
            root: {
              backgroundColor: "gray.800",
              borderWidth: "1px",
              borderColor: "gray.700",
              direction: "rtl",
              textAlign: "right",
              _hover: {
                backgroundColor: "gray.700",
              },
              _focus: {
                borderColor: "brand.500",
                backgroundColor: "gray.700",
              },
            },
          },
        },
      },
      Textarea: {
        base: {
          direction: "rtl",
          textAlign: "right",
        },
      },
      Select: {
        base: {
          direction: "rtl",
          textAlign: "right",
        },
      },
    },
  },
})
