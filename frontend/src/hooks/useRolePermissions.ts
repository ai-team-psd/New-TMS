import { useMemo } from "react"
import useAuth from "./useAuth"

export enum UserRole {
  user = "user",
  admin = "admin",
  accident = "accident",
  maintenance = "maintenance",
  road = "road",
  ai_surveillance = "ai_surveillance",
}

export interface RolePermissions {
  // Accident permissions
  canViewAccidents: boolean
  canCreateAccidents: boolean
  canEditAccidents: boolean
  canDeleteAccidents: boolean
  canManageAccidents: boolean

  // Admin permissions
  isAdmin: boolean
  isSuperuser: boolean

  // Role checks
  hasAccidentRole: boolean
  hasMaintenanceRole: boolean
  hasRoadRole: boolean
  hasAISurveillanceRole: boolean
}

export const useRolePermissions = (): RolePermissions => {
  const { user } = useAuth()

  const permissions = useMemo(() => {
    if (!user) {
      return {
        canViewAccidents: false,
        canCreateAccidents: false,
        canEditAccidents: false,
        canDeleteAccidents: false,
        canManageAccidents: false,
        isAdmin: false,
        isSuperuser: false,
        hasAccidentRole: false,
        hasMaintenanceRole: false,
        hasRoadRole: false,
        hasAISurveillanceRole: false,
      }
    }

    const userRole = user.role as UserRole
    const isSuperuser = user.is_superuser || false
    const isAdmin = userRole === UserRole.admin || isSuperuser
    const hasAccidentRole = userRole === UserRole.accident || isAdmin
    const hasMaintenanceRole = userRole === UserRole.maintenance || isAdmin
    const hasRoadRole = userRole === UserRole.road || isAdmin
    const hasAISurveillanceRole =
      userRole === UserRole.ai_surveillance || isAdmin

    return {
      // Accident permissions
      canViewAccidents: hasAccidentRole,
      canCreateAccidents: hasAccidentRole,
      canEditAccidents: hasAccidentRole,
      canDeleteAccidents: hasAccidentRole,
      canManageAccidents: hasAccidentRole,

      // Admin permissions
      isAdmin,
      isSuperuser,

      // Role checks
      hasAccidentRole,
      hasMaintenanceRole,
      hasRoadRole,
      hasAISurveillanceRole,
    }
  }, [user])

  return permissions
}

export default useRolePermissions
