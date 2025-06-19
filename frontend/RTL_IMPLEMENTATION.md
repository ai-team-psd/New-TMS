# RTL (Right-to-Left) Implementation Guide

## Overview

This document describes the comprehensive RTL (Right-to-Left) implementation for the Traffic Management System frontend, built with Chakra UI v3 and React.

## Features Implemented

### 1. Global RTL Support
- **HTML Direction**: Set to `dir="rtl"` in `index.html`
- **Chakra UI v3 LocaleProvider**: Integrated with Arabic locale (`ar-SA`)
- **Global CSS**: Comprehensive RTL styles for all components
- **Theme Integration**: RTL-aware theme configuration

### 2. Components Created

#### RTLProvider (`frontend/src/components/ui/rtl-provider.tsx`)
```typescript
<RTLProvider locale="ar-SA" direction="rtl">
  {children}
</RTLProvider>
```
- Wraps the entire application
- Uses Chakra UI v3's `LocaleProvider`
- Sets proper direction and text alignment

#### RTLBox (`frontend/src/components/ui/rtl-box.tsx`)
```typescript
<RTLBox rtlReverse={false}>
  {children}
</RTLBox>
```
- RTL-aware Box component
- Automatic direction and text alignment
- Optional reverse transformation for specific use cases

#### useRTL Hook (`frontend/src/hooks/useRTL.ts`)
```typescript
const { 
  isRTL, 
  direction, 
  getTextAlign, 
  getFlexDirection,
  getMarginStart,
  getMarginEnd 
} = useRTL()
```
- Provides RTL utilities and helpers
- Direction-aware styling functions
- Consistent RTL behavior across components

### 3. Theme Configuration

#### Enhanced Global CSS (`frontend/src/theme.tsx`)
- RTL-specific styles for all Chakra UI components
- Proper text alignment and direction
- Special handling for maps, forms, and inputs
- Arabic font support (Cairo)

#### Custom CSS File (`frontend/src/styles/rtl.css`)
- Comprehensive RTL fixes for edge cases
- Component-specific RTL adjustments
- Utility classes for manual RTL control
- Print and responsive RTL support

## Usage Examples

### Basic RTL Component
```typescript
import { RTLBox } from "@/components/ui/rtl-box"
import { useRTL } from "@/hooks/useRTL"

function MyComponent() {
  const { getTextAlign } = useRTL()
  
  return (
    <RTLBox>
      <Text textAlign={getTextAlign()}>
        النص العربي يظهر من اليمين إلى اليسار
      </Text>
    </RTLBox>
  )
}
```

### Form with RTL Support
```typescript
function RTLForm() {
  return (
    <Stack gap={4}>
      <Input placeholder="أدخل النص هنا..." />
      <Textarea placeholder="منطقة النص..." />
      <Button>إرسال</Button>
    </Stack>
  )
}
```

### Layout with RTL Flex
```typescript
function RTLLayout() {
  const { getFlexDirection } = useRTL()
  
  return (
    <Flex direction={getFlexDirection("row")} gap={4}>
      <Box>العنصر الأول</Box>
      <Box>العنصر الثاني</Box>
    </Flex>
  )
}
```

## Special Considerations

### 1. Maps and Geographic Components
Maps remain LTR for proper functionality:
```css
[dir="rtl"] .leaflet-container {
  direction: ltr !important;
  text-align: left !important;
}
```

### 2. Input Types
Certain input types remain LTR:
- `input[type="number"]`
- `input[type="email"]`
- `input[type="url"]`
- `input[type="password"]`

### 3. Code and Technical Content
```css
[dir="rtl"] code,
[dir="rtl"] pre {
  direction: ltr;
  text-align: left;
}
```

## Implementation Details

### 1. Provider Hierarchy
```typescript
<ChakraProvider value={system}>
  <ColorModeProvider defaultTheme="dark">
    <RTLProvider locale="ar-SA" direction="rtl">
      {children}
    </RTLProvider>
  </ColorModeProvider>
</ChakraProvider>
```

### 2. Theme System Integration
```typescript
export const system = createSystem(defaultConfig, {
  globalCss: {
    html: {
      direction: "rtl",
      textAlign: "right",
    },
    // ... RTL-specific styles
  },
  theme: {
    tokens: {
      fonts: {
        body: { value: "Cairo, sans-serif" },
        heading: { value: "Cairo, sans-serif" },
      },
    },
  },
})
```

### 3. Layout Component Updates
```typescript
function Layout() {
  return (
    <RTLBox h="100vh" direction="rtl">
      <Flex direction="column" h="100vh">
        {/* Layout content */}
      </Flex>
    </RTLBox>
  )
}
```

## Testing RTL Implementation

### 1. Visual Testing
- Check text alignment in all components
- Verify form input behavior
- Test navigation and menus
- Validate table layouts

### 2. Functional Testing
- Form submissions work correctly
- Navigation flows properly
- Maps function correctly (remain LTR)
- Mixed content displays appropriately

### 3. Browser Testing
- Test across different browsers
- Verify mobile responsiveness
- Check print layouts
- Validate accessibility

## Troubleshooting

### Common Issues

1. **Component not following RTL**
   - Ensure component is wrapped in RTLProvider
   - Check if custom CSS is overriding RTL styles
   - Use RTLBox for custom components

2. **Form inputs not aligned**
   - Verify input type (some remain LTR by design)
   - Check for conflicting CSS
   - Use useRTL hook for custom alignment

3. **Maps displaying incorrectly**
   - Maps should remain LTR (this is intentional)
   - Check if map container has proper CSS classes

### Debugging Tools

1. **Browser DevTools**
   - Check computed styles for `direction` property
   - Verify CSS cascade and specificity
   - Inspect element alignment

2. **RTL Demo Component**
   ```typescript
   import { RTLDemo } from "@/components/ui/rtl-demo"
   
   // Use this component to test RTL functionality
   <RTLDemo />
   ```

## Best Practices

### 1. Component Development
- Always use RTL-aware components
- Test with Arabic content
- Consider mixed language scenarios
- Use logical properties (marginStart/End)

### 2. Styling
- Use Chakra UI's logical properties
- Avoid hardcoded left/right values
- Test with longer Arabic text
- Consider text expansion

### 3. Content Management
- Separate content from layout
- Use proper Unicode direction marks
- Handle mixed language content
- Test with real Arabic content

## Future Enhancements

1. **Dynamic Direction Switching**
   - Add toggle between RTL/LTR
   - User preference storage
   - Per-component direction control

2. **Enhanced Localization**
   - Full Arabic translation
   - Date/time formatting
   - Number formatting
   - Currency display

3. **Advanced RTL Features**
   - Bidirectional text support
   - Complex script handling
   - Advanced typography
   - Cultural adaptations

## Resources

- [Chakra UI v3 RTL Documentation](https://chakra-ui.com/docs/guides/rtl-support)
- [CSS Logical Properties](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_Logical_Properties)
- [Arabic Typography Guidelines](https://www.w3.org/International/articles/arabic-type/)
- [RTL Web Development Best Practices](https://rtlstyling.com/)

## Support

For RTL-related issues or questions:
1. Check this documentation first
2. Test with the RTL demo component
3. Review browser console for CSS conflicts
4. Verify Chakra UI v3 compatibility

## Core RTL Architecture

### Traffic Map Component Improvements

The traffic-map component has been enhanced with Context7 MCP best practices and proper error handling:

#### Key Improvements:
1. **Enhanced Error Handling**: Graceful handling of permission errors for road data access
2. **RTL-Aware Layout**: Proper flex direction and alignment for Arabic interface
3. **Improved Collapsible Components**: Using proper Chakra UI v3 patterns
4. **Better Progress Indicators**: Loading states with appropriate RTL styling
5. **Permission-Based UI**: Conditional rendering based on user permissions

#### Permission Error Handling:
```typescript
// Check if the error is due to permissions
const hasPermissionError = HistoryRoadsError?.message?.includes("Not enough permissions") || 
                          HistoryRoadsError?.message?.includes("Not Found")

// Conditional rendering
{stateFilter === "roads" && !hasPermissionError && <CriticalTrafficAlerts />}
```

#### RTL-Aware Collapsible Component:
```typescript
<Collapsible.Root open={isExpanded}>
  <Collapsible.Trigger asChild>
    <Button
      variant="ghost"
      size="sm"
      w="full"
      justifyContent="space-between"
      onClick={() => setIsExpanded(!isExpanded)}
      _hover={{ bg: "gray.600" }}
    >
      <Text fontSize="sm" color="gray.100" fontWeight="medium">
        ملخص حالة الطرق
      </Text>
      {isExpanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
    </Button>
  </Collapsible.Trigger>
  <Collapsible.Content>
    {/* Content */}
  </Collapsible.Content>
</Collapsible.Root>
```

## Component Structure Improvements

### Enhanced Button States:
```typescript
<Button
  key={item.state}
  variant={stateFilter === item.state ? "solid" : "ghost"}
  colorScheme={stateFilter === item.state ? "blue" : "gray"}
  size="sm"
  justifyContent="flex-start"
  onClick={() => setStateFilter(item.state)}
  _hover={{ bg: stateFilter === item.state ? "blue.600" : "gray.600" }}
>
  <HStack>
    <Box color={stateFilter === item.state ? "white" : "gray.400"}>
      {item.icon}
    </Box>
    <Text color={stateFilter === item.state ? "white" : "gray.400"}>
      {item.title}
    </Text>
  </HStack>
</Button>
```

## Error Handling Best Practices

### Query Retry Logic:
```typescript
retry: (failureCount, error) => {
  // Don't retry on permission errors (401, 403) or not found (404)
  if (error?.message?.includes("Not enough permissions") || 
      error?.message?.includes("Not Found") ||
      error?.message?.includes("Unauthorized") ||
      error?.message?.includes("Forbidden")) {
    return false
  }
  // Retry up to 3 times for other errors
  return failureCount < 3
},
retryDelay: attemptIndex => Math.min(1000 * 2 ** attemptIndex, 30000),
```

### Error UI Components:
```typescript
if (hasError) {
  return (
    <Card.Root variant="outline" bg="red.500/10" borderColor="red.500/30">
      <Card.Body py={3}>
        <HStack>
          <AlertTriangle size={16} color="red" />
          <Text fontSize="sm" color="red.300">
            خطأ في تحميل بيانات الطرق
          </Text>
        </HStack>
        <Text fontSize="xs" color="gray.400" mt={1}>
          يتطلب صلاحيات إدارية لعرض حالة الطرق
        </Text>
      </Card.Body>
    </Card.Root>
  )
}
```

## Chakra UI v3 Migration Notes

### Updated Component Patterns:
- **Collapsible**: Use `Collapsible.Root`, `Collapsible.Trigger`, `Collapsible.Content`
- **Progress**: Use `Progress.Root`, `Progress.Track`, `Progress.Range`
- **Card**: Use `Card.Root`, `Card.Body`
- **IconButton**: Remove deprecated props, use proper variants

### Color System:
- Use semantic color tokens: `gray.100`, `red.500/10`
- Proper color contrast for accessibility
- Consistent color palette across components

## API Integration

### History Roads Service:
The traffic map now properly handles the HistoryRoads API which requires superuser permissions:

```typescript
// Backend endpoint requires superuser check
if (!current_user.is_superuser:
    raise HTTPException(status_code=400, detail="Not enough permissions")
```

### Frontend Handling:
```typescript
const { trafficStatistics, isLoadingHistoryRoads, HistoryRoadsError } = useHistoryRoads({
  enabled: stateFilter === "roads",
  refetchInterval: stateFilter === "roads" ? 30000 : undefined,
})
```

## TypeScript Improvements

### Proper Type Handling:
```typescript
// Convert undefined to boolean for strict typing
hasError={!!hasPermissionError}
disabled={!!isLoadingHistoryRoads}
```

### Error Type Guards:
```typescript
const hasPermissionError = HistoryRoadsError?.message?.includes("Not enough permissions") || 
                          HistoryRoadsError?.message?.includes("Not Found")
```

## Testing Considerations

### Permission-Based Testing:
- Test component behavior with and without superuser permissions
- Verify error states display correctly
- Ensure fallback UI works when API is unavailable

### RTL Layout Testing:
- Verify Arabic text alignment
- Test collapsible components in RTL mode
- Ensure button states work correctly with RTL flow

## Future Enhancements

1. **Road Status API Integration**: Implement dedicated road status endpoints
2. **Real-time Updates**: WebSocket integration for live traffic data
3. **Caching Strategy**: Implement proper caching for road data
4. **Offline Support**: Add offline capabilities for critical traffic information

This implementation follows Context7 MCP best practices and provides a robust, accessible, and culturally appropriate interface for Arabic users while maintaining excellent developer experience and type safety. 