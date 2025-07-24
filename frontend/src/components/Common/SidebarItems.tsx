import type { UserPublic } from "@/client"
import { HStack, Icon, Text, VStack } from "@chakra-ui/react"
import { Tooltip } from "@chakra-ui/react"
import { useQueryClient } from "@tanstack/react-query"
import { Link as RouterLink, useRouterState } from "@tanstack/react-router"
import {
  Activity,
  AlertTriangle,
  BarChart2,
  Bell,
  Camera,
  Car,
  FileText,
  Home,
  Leaf,
  Map as MapIcon,
  Settings,
} from "lucide-react"
import { FiUsers } from "react-icons/fi"
import { AlertBadge } from "../Alerts/AlertBadge"

const items = [
  { icon: Home, title: "اللوحة الرئيسية", path: "/" },
  { icon: MapIcon, title: "خريطة المرور", path: "/traffic-map" },
  { icon: Activity, title: "حالة الطرق", path: "/road-status" },
  { icon: Camera, title: "الكاميرات", path: "/ai-cctv" },
  { icon: Car, title: "نظام قراءة اللوحات", path: "/anpr" },
  { icon: BarChart2, title: "التحليلات", path: "/analytics" },
  { icon: FileText, title: "التقارير", path: "/reports" },
  { icon: Leaf, title: "المراقبة البيئية", path: "/environmental-monitoring" },
  { icon: Settings, title: "الإعدادات", path: "/settings" },
]
const accidentItems = [
  { icon: Home, title: "اللوحة الرئيسية", path: "/" },
  { icon: AlertTriangle, title: "الحوادث المرورية", path: "/accidents" },
]
const maintenanceItems = [
  { icon: Home, title: "اللوحة الرئيسية", path: "/" },
  { icon: AlertTriangle, title: "الصيانة", path: "/maintenance" },
]
interface SidebarItemsProps {
  onClose?: () => void
  isCollapsed?: boolean
}

interface NavItemProps {
  icon: React.ComponentType<any>
  title: string
  path: string
  isCollapsed?: boolean
  onClose?: () => void
}

const NavItem = ({ icon, title, path, isCollapsed, onClose }: NavItemProps) => {
  const isActive = useRouterState().location.pathname === path
  const content = (
    <RouterLink to={path} onClick={onClose}>
      <HStack
        transition="all 0.2s"
        p={3}
        borderRadius="lg"
        bg={isActive ? "gray.700" : "transparent"}
        color={isActive ? "brand.400" : "gray.400"}
        _hover={{
          bg: "gray.700",
          color: isActive ? "brand.400" : "white",
        }}
        gap={3}
        w="full"
        position="relative"
      >
        <Icon as={icon} boxSize={5} />
        {!isCollapsed && (
          <HStack justify="space-between" flex="1">
            <Text fontSize="sm">{title}</Text>
            {/* Alert badges for specific routes */}
            {path === "/anpr" && <AlertBadge count={5} size="sm" />}
            {path === "/alerts" && (
              <AlertBadge count={8} highPriorityOnly={true} size="sm" />
            )}
            {path === "/notifications" && (
              <AlertBadge count={12} highPriorityOnly={false} size="sm" />
            )}
          </HStack>
        )}
        {/* Collapsed view badge */}
        {isCollapsed &&
          (path === "/anpr" ||
            path === "/alerts" ||
            path === "/notifications") && (
            <AlertBadge
              count={path === "/anpr" ? 5 : path === "/alerts" ? 8 : 12}
              size="sm"
              highPriorityOnly={path === "/anpr" || path === "/alerts"}
            />
          )}
      </HStack>
    </RouterLink>
  )

  return isCollapsed ? <Tooltip.Root>{content}</Tooltip.Root> : content
}

const NavGroup = ({
  label,
  isCollapsed,
}: { label: string; isCollapsed?: boolean }) => {
  if (isCollapsed) return null
  return (
    <Text
      fontSize="xs"
      fontWeight="bold"
      color="gray.400"
      px={4}
      py={2}
      textTransform="uppercase"
      letterSpacing="wider"
    >
      {label}
    </Text>
  )
}

const SidebarItems = ({ onClose, isCollapsed = false }: SidebarItemsProps) => {
  const queryClient = useQueryClient()
  const currentUser = queryClient.getQueryData<UserPublic>(["currentUser"])

  const finalItems = currentUser?.is_superuser
    ? [...items, { icon: FiUsers, title: "Admin", path: "/admin" }]
    : currentUser?.role === "accident"
      ? accidentItems
      : currentUser?.role === "maintenance"
        ? maintenanceItems
        : items
  return (
    <VStack gap={1} align="stretch" py={4}>
      <NavGroup label="نظرة عامة" isCollapsed={isCollapsed} />
      {finalItems.map((item) => (
        <NavItem
          key={item.path}
          {...item}
          isCollapsed={isCollapsed}
          onClose={onClose}
        />
      ))}
    </VStack>
  )
}

export default SidebarItems
