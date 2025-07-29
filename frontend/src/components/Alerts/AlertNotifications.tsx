/**
 * Alert Notifications Component
 *
 * Handles real-time notifications for new alerts including:
 * - Toast notifications for new alerts
 * - Sound notifications (configurable)
 * - Desktop notifications (with permission)
 * - Notification settings management
 * - RTL layout support
 */

import {
  Badge,
  Box,
  Button,
  Card,
  Flex,
  HStack,
  IconButton,
  NativeSelect,
  Separator,
  Slider,
  Switch,
  Text,
  VStack,
} from "@chakra-ui/react"
import {
  AlertTriangle,
  Bell,
  BellOff,
  Info,
  Settings,
  Volume2,
  X,
  Zap,
} from "lucide-react"
import { useEffect, useState } from "react"
import { useAlerts } from "../../hooks/useAlerts"

interface AlertNotificationsProps {
  isEnabled?: boolean
  onToggle?: (enabled: boolean) => void
}

interface NotificationSettings {
  enabled: boolean
  soundEnabled: boolean
  desktopEnabled: boolean
  volume: number
  soundType: string
  showOnlyHighPriority: boolean
  autoHideDelay: number
}

interface AlertNotification {
  id: string
  alert: any
  timestamp: Date
  isVisible: boolean
}

export const AlertNotifications = ({
  isEnabled = true,
  onToggle,
}: AlertNotificationsProps) => {
  const [settings, setSettings] = useState<NotificationSettings>({
    enabled: isEnabled,
    soundEnabled: true,
    desktopEnabled: false,
    volume: 70,
    soundType: "beep",
    showOnlyHighPriority: false,
    autoHideDelay: 5000,
  })

  const [notifications, setNotifications] = useState<AlertNotification[]>([])
  const [showSettings, setShowSettings] = useState(false)
  const [desktopPermission, setDesktopPermission] =
    useState<NotificationPermission>("default")

  const { alerts } = useAlerts()

  // Initialize desktop notification permission
  useEffect(() => {
    if ("Notification" in window) {
      setDesktopPermission(Notification.permission)
    }
  }, [])

  // Request desktop notification permission
  const requestDesktopPermission = async () => {
    if ("Notification" in window) {
      const permission = await Notification.requestPermission()
      setDesktopPermission(permission)
      if (permission === "granted") {
        setSettings((prev) => ({ ...prev, desktopEnabled: true }))
      }
    }
  }

  // Play notification sound
  const playNotificationSound = () => {
    if (!settings.soundEnabled) return

    try {
      // Create audio context for sound generation
      const audioContext = new (
        window.AudioContext || (window as any).webkitAudioContext
      )()
      const oscillator = audioContext.createOscillator()
      const gainNode = audioContext.createGain()

      oscillator.connect(gainNode)
      gainNode.connect(audioContext.destination)

      // Configure sound based on type
      const soundConfigs = {
        beep: { frequency: 800, duration: 200 },
        alert: { frequency: 1000, duration: 300 },
        warning: { frequency: 600, duration: 500 },
        critical: { frequency: 1200, duration: 150 },
      }

      const config =
        soundConfigs[settings.soundType as keyof typeof soundConfigs] ||
        soundConfigs.beep

      oscillator.frequency.setValueAtTime(
        config.frequency,
        audioContext.currentTime,
      )
      gainNode.gain.setValueAtTime(
        (settings.volume / 100) * 0.1,
        audioContext.currentTime,
      )
      gainNode.gain.exponentialRampToValueAtTime(
        0.01,
        audioContext.currentTime + config.duration / 1000,
      )

      oscillator.start(audioContext.currentTime)
      oscillator.stop(audioContext.currentTime + config.duration / 1000)
    } catch (error) {
      console.warn("Sound notification failed:", error)
    }
  }

  // Show desktop notification
  const showDesktopNotification = (alert: any) => {
    if (!settings.desktopEnabled || desktopPermission !== "granted") return

    const priorityLabels = {
      low: "منخفض",
      medium: "متوسط",
      high: "عالي",
      critical: "حرج",
    }

    const notification = new Notification(
      `تنبيه جديد - الأولوية: ${
        priorityLabels[alert.alert_priority as keyof typeof priorityLabels]
      }`,
      {
        body: `كاميرا ${alert.camera_number}: ${alert.alert_message}`,
        icon: "/favicon.png",
        badge: "/favicon.png",
        tag: `alert-${alert.id}`,
        requireInteraction: alert.alert_priority === "critical",
      },
    )

    notification.onclick = () => {
      window.focus()
      notification.close()
    }

    // Auto-close non-critical notifications
    if (alert.alert_priority !== "critical") {
      setTimeout(() => notification.close(), settings.autoHideDelay)
    }
  }

  // Add new notification to display queue
  const addNotification = (alert: any) => {
    if (!settings.enabled) return

    // Filter by priority if enabled
    if (
      settings.showOnlyHighPriority &&
      !["high", "critical"].includes(alert.alert_priority)
    ) {
      return
    }

    const notification: AlertNotification = {
      id: `notif-${alert.id}-${Date.now()}`,
      alert,
      timestamp: new Date(),
      isVisible: true,
    }

    setNotifications((prev) => [notification, ...prev.slice(0, 4)]) // Keep max 5 notifications

    // Play sound
    playNotificationSound()

    // Show desktop notification
    showDesktopNotification(alert)

    // Auto-hide after delay
    setTimeout(() => {
      setNotifications((prev) =>
        prev.map((n) =>
          n.id === notification.id ? { ...n, isVisible: false } : n,
        ),
      )
    }, settings.autoHideDelay)

    // Remove from list after fade out
    setTimeout(() => {
      setNotifications((prev) => prev.filter((n) => n.id !== notification.id))
    }, settings.autoHideDelay + 500)
  }

  // Watch for new alerts
  useEffect(() => {
    if (!alerts || !settings.enabled) return

    // This would normally compare with previous alerts to detect new ones
    // For now, we'll simulate by adding the latest alert occasionally
    const latestAlert = alerts[0]
    if (latestAlert && Math.random() < 0.1) {
      // 10% chance to simulate new alert
      addNotification(latestAlert)
    }
  }, [alerts, settings.enabled, addNotification])

  // Handle settings change
  const updateSetting = <K extends keyof NotificationSettings>(
    key: K,
    value: NotificationSettings[K],
  ) => {
    setSettings((prev) => ({ ...prev, [key]: value }))
    if (key === "enabled" && onToggle) {
      onToggle(value as boolean)
    }
  }

  // Remove notification
  const removeNotification = (id: string) => {
    setNotifications((prev) =>
      prev.map((n) => (n.id === id ? { ...n, isVisible: false } : n)),
    )
    setTimeout(() => {
      setNotifications((prev) => prev.filter((n) => n.id !== id))
    }, 300)
  }

  // Get priority color and icon
  const getPriorityDisplay = (priority: string) => {
    const configs = {
      low: { color: "green", icon: Info, label: "منخفض" },
      medium: { color: "blue", icon: Info, label: "متوسط" },
      high: { color: "orange", icon: AlertTriangle, label: "عالي" },
      critical: { color: "red", icon: Zap, label: "حرج" },
    }
    return configs[priority as keyof typeof configs] || configs.medium
  }

  return (
    <>
      {/* Notifications Container */}
      <Box
        position="fixed"
        top="80px"
        left="20px"
        zIndex="toast"
        w="400px"
        pointerEvents="none"
      >
        <VStack gap={3} align="stretch">
          {notifications.map((notification) => {
            const {
              color,
              icon: Icon,
              label,
            } = getPriorityDisplay(notification.alert.alert_priority)

            return (
              <Card.Root
                key={notification.id}
                bg="white"
                shadow="lg"
                border="1px"
                borderColor="gray.200"
                transform={
                  notification.isVisible ? "translateX(0)" : "translateX(-120%)"
                }
                opacity={notification.isVisible ? 1 : 0}
                transition="all 0.3s ease-in-out"
                pointerEvents="auto"
              >
                <Card.Body p={4}>
                  <Flex justify="space-between" align="start" gap={3}>
                    <HStack gap={3} flex="1">
                      <Box color={`${color}.500`}>
                        <Icon size={20} />
                      </Box>
                      <VStack align="start" gap={1} flex="1">
                        <Flex gap={2} align="center">
                          <Badge colorScheme={color} size="sm">
                            {label}
                          </Badge>
                          <Text fontSize="xs" color="gray.500">
                            كاميرا {notification.alert.camera_number}
                          </Text>
                        </Flex>
                        <Text
                          fontSize="sm"
                          fontWeight="medium"
                          style={{
                            display: "-webkit-box",
                            WebkitLineClamp: 2,
                            WebkitBoxOrient: "vertical",
                            overflow: "hidden",
                          }}
                        >
                          {notification.alert.alert_message}
                        </Text>
                        <Text fontSize="xs" color="gray.500">
                          {notification.alert.plate_number} -{" "}
                          {notification.timestamp.toLocaleTimeString("ar-SA")}
                        </Text>
                      </VStack>
                    </HStack>
                    <IconButton
                      aria-label="إغلاق التنبيه"
                      size="xs"
                      variant="ghost"
                      onClick={() => removeNotification(notification.id)}
                    >
                      <X size={14} />
                    </IconButton>
                  </Flex>
                </Card.Body>
              </Card.Root>
            )
          })}
        </VStack>
      </Box>

      {/* Settings Panel */}
      {showSettings && (
        <Box
          position="fixed"
          top="0"
          left="0"
          right="0"
          bottom="0"
          bg="blackAlpha.600"
          zIndex="modal"
          display="flex"
          alignItems="center"
          justifyContent="center"
          p={4}
        >
          <Card.Root maxW="500px" w="full">
            <Card.Header>
              <Flex justify="space-between" align="center">
                <Text fontSize="lg" fontWeight="bold">
                  إعدادات التنبيهات
                </Text>
                <IconButton
                  aria-label="إغلاق"
                  size="sm"
                  variant="ghost"
                  onClick={() => setShowSettings(false)}
                >
                  <X size={20} />
                </IconButton>
              </Flex>
            </Card.Header>

            <Card.Body>
              <VStack gap={6} align="stretch">
                {/* Enable/Disable Notifications */}
                <HStack justify="space-between">
                  <VStack align="start" gap={1}>
                    <Text fontWeight="medium">تفعيل التنبيهات</Text>
                    <Text fontSize="sm" color="gray.600">
                      تفعيل أو إلغاء جميع التنبيهات
                    </Text>
                  </VStack>
                  <Switch.Root
                    checked={settings.enabled}
                    onCheckedChange={(details) =>
                      updateSetting("enabled", details.checked)
                    }
                  >
                    <Switch.Thumb />
                  </Switch.Root>
                </HStack>

                <Separator />

                {/* Sound Notifications */}
                <VStack gap={4} align="stretch">
                  <HStack justify="space-between">
                    <VStack align="start" gap={1}>
                      <Text fontWeight="medium">التنبيهات الصوتية</Text>
                      <Text fontSize="sm" color="gray.600">
                        تشغيل صوت عند وصول تنبيه جديد
                      </Text>
                    </VStack>
                    <Switch.Root
                      checked={settings.soundEnabled}
                      onCheckedChange={(details) =>
                        updateSetting("soundEnabled", details.checked)
                      }
                    >
                      <Switch.Thumb />
                    </Switch.Root>
                  </HStack>

                  {settings.soundEnabled && (
                    <>
                      <VStack align="stretch" gap={2}>
                        <Text fontSize="sm" fontWeight="medium">
                          مستوى الصوت
                        </Text>
                        <Slider.Root
                          value={[settings.volume]}
                          onValueChange={(details) =>
                            updateSetting("volume", details.value[0])
                          }
                          min={0}
                          max={100}
                          step={5}
                        >
                          <Slider.Track>
                            <Slider.Range />
                          </Slider.Track>
                          <Slider.Thumb index={0} />
                        </Slider.Root>
                        <Text fontSize="xs" color="gray.500" textAlign="center">
                          {settings.volume}%
                        </Text>
                      </VStack>

                      <VStack align="stretch" gap={2}>
                        <Text fontSize="sm" fontWeight="medium">
                          نوع الصوت
                        </Text>
                        <Box>
                          <Text fontSize="sm" fontWeight="medium" mb={2}>
                            نوع الصوت
                          </Text>
                          <NativeSelect.Root>
                            <NativeSelect.Field
                              value={settings.soundType}
                              onChange={(
                                e: React.ChangeEvent<HTMLSelectElement>,
                              ) => updateSetting("soundType", e.target.value)}
                            >
                              <option value="beep">نغمة قصيرة</option>
                              <option value="alert">تنبيه عادي</option>
                              <option value="warning">تحذير</option>
                              <option value="critical">طوارئ</option>
                            </NativeSelect.Field>
                          </NativeSelect.Root>
                        </Box>
                      </VStack>
                    </>
                  )}
                </VStack>

                <Separator />

                {/* Desktop Notifications */}
                <VStack gap={3} align="stretch">
                  <HStack justify="space-between">
                    <VStack align="start" gap={1}>
                      <Text fontWeight="medium">تنبيهات سطح المكتب</Text>
                      <Text fontSize="sm" color="gray.600">
                        إظهار تنبيهات النظام على سطح المكتب
                      </Text>
                    </VStack>
                    {desktopPermission === "granted" ? (
                      <Switch.Root
                        checked={settings.desktopEnabled}
                        onCheckedChange={(details) =>
                          updateSetting("desktopEnabled", details.checked)
                        }
                      >
                        <Switch.Thumb />
                      </Switch.Root>
                    ) : (
                      <Button size="sm" onClick={requestDesktopPermission}>
                        طلب إذن
                      </Button>
                    )}
                  </HStack>

                  {desktopPermission === "denied" && (
                    <Box
                      p={3}
                      bg="red.50"
                      borderRadius="md"
                      border="1px"
                      borderColor="red.200"
                    >
                      <Text fontSize="sm" color="red.700">
                        تم رفض إذن التنبيهات. يرجى تفعيلها من إعدادات المتصفح.
                      </Text>
                    </Box>
                  )}
                </VStack>

                <Separator />

                {/* Additional Settings */}
                <VStack gap={4} align="stretch">
                  <HStack justify="space-between">
                    <VStack align="start" gap={1}>
                      <Text fontWeight="medium">الأولوية العالية فقط</Text>
                      <Text fontSize="sm" color="gray.600">
                        إظهار التنبيهات عالية الأولوية فقط
                      </Text>
                    </VStack>
                    <Switch.Root
                      checked={settings.showOnlyHighPriority}
                      onCheckedChange={(details) =>
                        updateSetting("showOnlyHighPriority", details.checked)
                      }
                    >
                      <Switch.Thumb />
                    </Switch.Root>
                  </HStack>

                  <VStack align="stretch" gap={2}>
                    <Text fontSize="sm" fontWeight="medium">
                      مدة الإظهار (ثانية)
                    </Text>
                    <Slider.Root
                      value={[settings.autoHideDelay / 1000]}
                      onValueChange={(details) =>
                        updateSetting("autoHideDelay", details.value[0] * 1000)
                      }
                      min={3}
                      max={30}
                      step={1}
                    >
                      <Slider.Track>
                        <Slider.Range />
                      </Slider.Track>
                      <Slider.Thumb index={0} />
                    </Slider.Root>
                    <Text fontSize="xs" color="gray.500" textAlign="center">
                      {settings.autoHideDelay / 1000} ثانية
                    </Text>
                  </VStack>
                </VStack>
              </VStack>

              <Flex gap={3} justify="end" pt={6}>
                <Button
                  variant="outline"
                  onClick={() => setShowSettings(false)}
                >
                  إغلاق
                </Button>
                <Button onClick={playNotificationSound}>
                  <Volume2 size={16} />
                  اختبار الصوت
                </Button>
              </Flex>
            </Card.Body>
          </Card.Root>
        </Box>
      )}

      {/* Settings Button */}
      <Box position="fixed" bottom="20px" left="20px" zIndex="float">
        <HStack gap={2}>
          <IconButton
            aria-label="إعدادات التنبيهات"
            size="lg"
            colorScheme={settings.enabled ? "blue" : "gray"}
            onClick={() => setShowSettings(true)}
          >
            <Settings size={20} />
          </IconButton>
          <IconButton
            aria-label={
              settings.enabled ? "إيقاف التنبيهات" : "تفعيل التنبيهات"
            }
            size="lg"
            colorScheme={settings.enabled ? "green" : "red"}
            onClick={() => updateSetting("enabled", !settings.enabled)}
          >
            {settings.enabled ? <Bell size={20} /> : <BellOff size={20} />}
          </IconButton>
        </HStack>
      </Box>
    </>
  )
}
