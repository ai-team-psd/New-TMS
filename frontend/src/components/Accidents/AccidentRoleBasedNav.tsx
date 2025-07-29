import {
  Badge,
  Button,
  Card,
  HStack,
  Heading,
  Icon,
  Text,
  VStack,
} from "@chakra-ui/react"
import { FaList } from "react-icons/fa"
import { MdAnalytics, MdMap } from "react-icons/md"

import useAuth from "../../hooks/useAuth"
import { useRTL } from "../../hooks/useRTL"
import { useRolePermissions } from "../../hooks/useRolePermissions"

interface AccidentRoleBasedNavProps {
  currentView?: string
  onViewChange?: (view: "list" | "map" | "analytics") => void
}

const AccidentRoleBasedNav = ({
  currentView,
  onViewChange,
}: AccidentRoleBasedNavProps) => {
  const { getTextAlign } = useRTL()
  const permissions = useRolePermissions()
  const { user } = useAuth()

  if (!permissions.canViewAccidents) {
    return null
  }

  const navigationItems = [
    {
      id: "list",
      title: "قائمة الحوادث",
      description: "عرض جميع الحوادث في جدول تفصيلي",
      icon: FaList,
      color: "blue",
      available: permissions.canViewAccidents,
    },
    {
      id: "map",
      title: "خريطة الحوادث",
      description: "عرض الحوادث على الخريطة",
      icon: MdMap,
      color: "green",
      available: permissions.canViewAccidents,
    },
    {
      id: "analytics",
      title: "التحليلات والإحصائيات",
      description: "تحليل بيانات الحوادث والاتجاهات",
      icon: MdAnalytics,
      color: "purple",
      available: permissions.canViewAccidents,
    },
  ]

  return (
    <VStack align="stretch" gap={6}>
      {/* User Role Info */}
      <Card.Root>
        <Card.Body>
          <VStack align="stretch" gap={3}>
            <Heading size="md" textAlign={getTextAlign()}>
              مرحباً، {user?.full_name || "المستخدم"}
            </Heading>
            <HStack>
              <Badge colorScheme="blue" variant="solid">
                دور المستخدم:{" "}
                {permissions.hasAccidentRole ? "إدارة الحوادث" : "عام"}
              </Badge>
              {permissions.isAdmin && (
                <Badge colorScheme="purple" variant="solid">
                  مدير النظام
                </Badge>
              )}
            </HStack>
            <Text fontSize="sm" color="gray.600" textAlign={getTextAlign()}>
              لديك صلاحيات {permissions.canManageAccidents ? "كاملة" : "محدودة"}{" "}
              لإدارة الحوادث المرورية
            </Text>
          </VStack>
        </Card.Body>
      </Card.Root>

      {/* Navigation Options */}
      <Card.Root>
        <Card.Body>
          <Heading size="sm" mb={4} textAlign={getTextAlign()}>
            خيارات العرض
          </Heading>
          <VStack align="stretch" gap={3}>
            {navigationItems
              .filter((item) => item.available)
              .map((item) => (
                <Button
                  key={item.id}
                  variant={currentView === item.id ? "solid" : "outline"}
                  colorScheme={item.color}
                  onClick={() =>
                    onViewChange?.(item.id as "list" | "map" | "analytics")
                  }
                  size="lg"
                  justifyContent="flex-start"
                  h="auto"
                  py={4}
                >
                  <HStack w="full" align="start">
                    <Icon fontSize="xl">
                      <item.icon />
                    </Icon>
                    <VStack align="start" gap={1}>
                      <Text fontWeight="bold" textAlign={getTextAlign()}>
                        {item.title}
                      </Text>
                      <Text
                        fontSize="sm"
                        opacity={0.8}
                        textAlign={getTextAlign()}
                      >
                        {item.description}
                      </Text>
                    </VStack>
                  </HStack>
                </Button>
              ))}
          </VStack>
        </Card.Body>
      </Card.Root>
    </VStack>
  )
}

export default AccidentRoleBasedNav
