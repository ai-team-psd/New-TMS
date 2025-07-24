/**
 * AlertBadge Component
 *
 * Displays alert count badges in navigation items with real-time updates.
 * Shows unacknowledged alert counts with priority-based styling.
 */

import { Badge } from "@chakra-ui/react"
import type React from "react"

interface AlertBadgeProps {
  /** Alert count to display */
  count?: number
  /** Show only high/critical priority alerts */
  highPriorityOnly?: boolean
  /** Custom styling */
  variant?: "solid" | "subtle" | "outline"
  /** Size of the badge */
  size?: "sm" | "md" | "lg"
  /** Max count to display before showing "99+" */
  maxCount?: number
}

export const AlertBadge: React.FC<AlertBadgeProps> = ({
  count = 0,
  highPriorityOnly = false,
  variant = "solid",
  size = "sm",
  maxCount = 99,
}) => {
  // Don't show badge if no alerts
  if (count === 0) {
    return null
  }

  // Determine badge color based on priority and count
  const getColorScheme = () => {
    if (highPriorityOnly) {
      return count > 10 ? "red" : count > 5 ? "orange" : "yellow"
    }
    return count > 20 ? "red" : count > 10 ? "orange" : "blue"
  }

  // Format count display
  const displayCount = count > maxCount ? `${maxCount}+` : count.toString()

  return (
    <Badge
      colorScheme={getColorScheme()}
      variant={variant}
      size={size}
      borderRadius="full"
      minW={5}
      textAlign="center"
      fontSize={size === "sm" ? "xs" : "sm"}
      px={size === "sm" ? 1.5 : 2}
      py={0.5}
      animation="pulse 2s infinite"
      data-testid="alert-badge"
    >
      {displayCount}
    </Badge>
  )
}

export default AlertBadge
