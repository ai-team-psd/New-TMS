"use client"

import {
  Box,
  Button,
  Card,
  Flex,
  Heading,
  Input,
  Stack,
  Text,
  Textarea,
} from "@chakra-ui/react"
import React, { useState } from "react"
import { useRTL } from "../../hooks/useRTL"
import { RTLBox } from "./rtl-box"

export function RTLDemo() {
  const { isRTL, direction, getTextAlign, getFlexDirection } = useRTL()
  const [inputValue, setInputValue] = useState("مرحباً بك في نظام إدارة المرور")

  return (
    <RTLBox p={6} maxW="4xl" mx="auto">
      <Stack gap={6}>
        <Card.Root>
          <Card.Header>
            <Heading size="lg">عرض توضيحي لدعم RTL</Heading>
            <Text color="gray.500">
              الاتجاه الحالي: {direction} | RTL نشط: {isRTL ? "نعم" : "لا"}
            </Text>
          </Card.Header>
          
          <Card.Body>
            <Stack gap={4}>
              {/* Text Examples */}
              <Box>
                <Heading size="md" mb={2}>النصوص العربية</Heading>
                <Text>
                  هذا نص تجريبي باللغة العربية لاختبار دعم RTL في النظام.
                  يجب أن يظهر النص من اليمين إلى اليسار بشكل صحيح.
                </Text>
              </Box>

              {/* Form Elements */}
              <Box>
                <Heading size="md" mb={2}>عناصر النموذج</Heading>
                <Stack gap={3}>
                  <Input
                    placeholder="أدخل النص هنا..."
                    value={inputValue}
                    onChange={(e) => setInputValue(e.target.value)}
                  />
                  <Textarea
                    placeholder="منطقة النص الطويل..."
                    rows={3}
                  />
                </Stack>
              </Box>

              {/* Buttons and Layout */}
              <Box>
                <Heading size="md" mb={2}>الأزرار والتخطيط</Heading>
                <Flex 
                  gap={3} 
                  direction={getFlexDirection("row")}
                  wrap="wrap"
                >
                  <Button colorScheme="blue">زر أساسي</Button>
                  <Button variant="outline">زر ثانوي</Button>
                  <Button variant="ghost">زر شفاف</Button>
                </Flex>
              </Box>

              {/* Numbers and Mixed Content */}
              <Box>
                <Heading size="md" mb={2}>الأرقام والمحتوى المختلط</Heading>
                <Text>
                  العدد: 12345 | التاريخ: 2024/01/15 | الوقت: 14:30
                </Text>
                <Text>
                  البريد الإلكتروني: user@example.com
                </Text>
                <Text>
                  الموقع: https://example.com
                </Text>
              </Box>

              {/* Direction Toggle Demo */}
              <Box>
                <Heading size="md" mb={2}>اختبار الاتجاه</Heading>
                <Box 
                  p={4} 
                  bg="gray.100" 
                  borderRadius="md"
                  textAlign={getTextAlign()}
                >
                  <Text>
                    هذا النص يتبع اتجاه النظام الحالي: {direction}
                  </Text>
                </Box>
              </Box>

              {/* Mixed Language Content */}
              <Box>
                <Heading size="md" mb={2}>المحتوى متعدد اللغات</Heading>
                <Text>
                  النص العربي: مرحباً بك | English Text: Welcome | 
                  Numbers: 123 | Email: test@example.com
                </Text>
              </Box>
            </Stack>
          </Card.Body>
        </Card.Root>
      </Stack>
    </RTLBox>
  )
}

export default RTLDemo 