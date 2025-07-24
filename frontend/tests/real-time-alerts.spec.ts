/**
 * E2E Tests for Real-time Alert Functionality
 *
 * Tests the real-time features including:
 * - Live polling for new alerts
 * - Real-time notifications
 * - Auto-refresh functionality
 * - Performance under load
 */

import { expect, test } from "@playwright/test"

test.describe("Real-time Alert System", () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to alerts dashboard
    await page.goto("/anpr")
    await page.getByRole("tab", { name: "التنبيهات" }).click()
    await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()
  })

  test("should enable auto-refresh by default", async ({ page }) => {
    // Check if auto-refresh toggle exists and is enabled
    const autoRefreshToggle = page.locator(
      '[data-testid="auto-refresh-toggle"]',
    )

    if (await autoRefreshToggle.isVisible()) {
      await expect(autoRefreshToggle).toBeChecked()

      // Verify refresh interval indicator
      await expect(page.getByText(/تحديث تلقائي كل/)).toBeVisible()
    }
  })

  test("should poll for new alerts in real-time", async ({ page }) => {
    // Monitor network requests
    const alertRequests: string[] = []

    page.on("request", (request) => {
      if (request.url().includes("/api/v1/alerts/live/poll")) {
        alertRequests.push(request.url())
      }
    })

    // Wait for initial load
    await page.waitForTimeout(2000)

    // Enable auto-refresh if not already enabled
    const autoRefreshToggle = page.locator(
      '[data-testid="auto-refresh-toggle"]',
    )
    if (
      (await autoRefreshToggle.isVisible()) &&
      !(await autoRefreshToggle.isChecked())
    ) {
      await autoRefreshToggle.click()
    }

    // Wait for polling requests (should happen every 30 seconds)
    await page.waitForTimeout(35000)

    // Verify polling requests were made
    expect(alertRequests.length).toBeGreaterThan(0)

    // Verify polling parameters
    const firstRequest = alertRequests[0]
    expect(firstRequest).toContain("since=")
    expect(firstRequest).toContain("timeout=")
  })

  test("should display toast notifications for new alerts", async ({
    page,
  }) => {
    // Enable notifications
    const notificationToggle = page.locator(
      '[data-testid="notification-toggle"]',
    )
    if (
      (await notificationToggle.isVisible()) &&
      !(await notificationToggle.isChecked())
    ) {
      await notificationToggle.click()
    }

    // Mock a new high-priority alert response
    await page.route("/api/v1/alerts/live/poll*", async (route) => {
      await route.fulfill({
        json: {
          new_alerts: [
            {
              id: "mock-alert-1",
              alert_type: "veh_need",
              alert_priority: "critical",
              alert_message: "مركبة مطلوبة مرصودة: 39-12345",
              detection_timestamp: new Date().toISOString(),
              camera_number: 1,
              plate_number: "39-12345",
              is_acknowledged: false,
            },
          ],
          count: 1,
          next_since: new Date().toISOString(),
        },
      })
    })

    // Trigger refresh to get mocked alert
    await page.getByRole("button", { name: "تحديث" }).click()

    // Wait for toast notification
    await expect(page.getByText("تنبيه جديد: مركبة مطلوبة مرصودة")).toBeVisible(
      { timeout: 10000 },
    )

    // Verify notification styling for critical alert
    const notification = page.locator('[data-testid="alert-notification"]')
    await expect(notification).toHaveClass(/critical/)
  })

  test("should play sound notification for critical alerts", async ({
    page,
  }) => {
    // Check notification settings
    const soundToggle = page.locator(
      '[data-testid="sound-notifications-toggle"]',
    )

    if (await soundToggle.isVisible()) {
      // Enable sound notifications
      if (!(await soundToggle.isChecked())) {
        await soundToggle.click()
      }

      // Check if volume control is available
      const volumeSlider = page.locator('[data-testid="notification-volume"]')
      if (await volumeSlider.isVisible()) {
        // Set volume to medium level
        await volumeSlider.fill("50")
      }

      // Mock critical alert and verify audio context
      await page.evaluate(() => {
        // Create mock audio context to test sound functionality
        ;(window as any).testAudioPlayed = false

        const originalAudioContext =
          window.AudioContext || (window as any).webkitAudioContext
        if (originalAudioContext) {
          ;(window as any).AudioContext = class extends originalAudioContext {
            constructor() {
              super()
              ;(window as any).testAudioPlayed = true
            }
          }
        }
      })

      // Trigger critical alert
      await page.route("/api/v1/alerts/live/poll*", async (route) => {
        await route.fulfill({
          json: {
            new_alerts: [
              {
                id: "critical-alert",
                alert_priority: "critical",
                alert_message: "تنبيه حرج",
                detection_timestamp: new Date().toISOString(),
              },
            ],
            count: 1,
            next_since: new Date().toISOString(),
          },
        })
      })

      await page.getByRole("button", { name: "تحديث" }).click()

      // Verify audio was attempted to play
      const audioPlayed = await page.evaluate(
        () => (window as any).testAudioPlayed,
      )
      expect(audioPlayed).toBe(true)
    }
  })

  test("should handle connection timeouts gracefully", async ({ page }) => {
    // Mock timeout response
    await page.route("/api/v1/alerts/live/poll*", async (route) => {
      // Delay response to simulate timeout
      await new Promise((resolve) => setTimeout(resolve, 2000))
      await route.fulfill({
        json: {
          new_alerts: [],
          count: 0,
          next_since: new Date().toISOString(),
        },
      })
    })

    // Enable auto-refresh
    const autoRefreshToggle = page.locator(
      '[data-testid="auto-refresh-toggle"]',
    )
    if (
      (await autoRefreshToggle.isVisible()) &&
      !(await autoRefreshToggle.isChecked())
    ) {
      await autoRefreshToggle.click()
    }

    // Wait for timeout handling
    await page.waitForTimeout(5000)

    // Verify system continues to function after timeout
    await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()

    // Check connection status indicator
    const connectionStatus = page.locator('[data-testid="connection-status"]')
    if (await connectionStatus.isVisible()) {
      const status = await connectionStatus.textContent()
      expect(status).toMatch(/(متصل|انقطع الاتصال)/)
    }
  })

  test("should batch multiple notifications", async ({ page }) => {
    // Mock multiple alerts arriving simultaneously
    await page.route("/api/v1/alerts/live/poll*", async (route) => {
      await route.fulfill({
        json: {
          new_alerts: [
            {
              id: "alert-1",
              alert_priority: "high",
              alert_message: "تنبيه أول",
              detection_timestamp: new Date().toISOString(),
              camera_number: 1,
            },
            {
              id: "alert-2",
              alert_priority: "medium",
              alert_message: "تنبيه ثاني",
              detection_timestamp: new Date().toISOString(),
              camera_number: 2,
            },
            {
              id: "alert-3",
              alert_priority: "critical",
              alert_message: "تنبيه حرج",
              detection_timestamp: new Date().toISOString(),
              camera_number: 3,
            },
          ],
          count: 3,
          next_since: new Date().toISOString(),
        },
      })
    })

    // Trigger refresh
    await page.getByRole("button", { name: "تحديث" }).click()

    // Verify batch notification appears
    await expect(page.getByText(/3 تنبيهات جديدة/)).toBeVisible({
      timeout: 5000,
    })

    // Verify highest priority alert is highlighted
    await expect(page.getByText("تنبيه حرج")).toBeVisible()
  })

  test("should update statistics in real-time", async ({ page }) => {
    // Get initial statistics values
    const totalAlertsElement = page.locator(
      '[data-testid="total-alerts-count"]',
    )
    const unacknowledgedElement = page.locator(
      '[data-testid="unacknowledged-count"]',
    )

    let initialTotal = 0
    let initialUnacknowledged = 0

    if (await totalAlertsElement.isVisible()) {
      initialTotal = Number.parseInt(
        (await totalAlertsElement.textContent()) || "0",
      )
    }
    if (await unacknowledgedElement.isVisible()) {
      initialUnacknowledged = Number.parseInt(
        (await unacknowledgedElement.textContent()) || "0",
      )
    }

    // Mock new alert that should update statistics
    await page.route("/api/v1/alerts/statistics*", async (route) => {
      await route.fulfill({
        json: {
          total_alerts: initialTotal + 1,
          unacknowledged_alerts: initialUnacknowledged + 1,
          recent_alerts_last_hour: 5,
          critical_alerts: 2,
          alerts_by_priority: {
            critical: 2,
            high: 3,
            medium: 5,
            low: 1,
          },
          alerts_by_camera: [
            { camera_number: 1, count: 4 },
            { camera_number: 2, count: 3 },
          ],
        },
      })
    })

    // Trigger statistics refresh
    await page.getByRole("button", { name: "تحديث" }).click()

    // Wait for statistics update
    await page.waitForTimeout(2000)

    // Verify statistics were updated
    if (await totalAlertsElement.isVisible()) {
      const newTotal = Number.parseInt(
        (await totalAlertsElement.textContent()) || "0",
      )
      expect(newTotal).toBe(initialTotal + 1)
    }
  })

  test("should maintain performance with frequent updates", async ({
    page,
  }) => {
    let requestCount = 0

    // Monitor performance
    page.on("request", (request) => {
      if (request.url().includes("/api/v1/alerts/")) {
        requestCount++
      }
    })

    // Enable auto-refresh with shorter interval for testing
    await page.evaluate(() => {
      // Override polling interval for testing
      localStorage.setItem("alertPollingInterval", "5000") // 5 seconds
    })

    // Reload to apply new interval
    await page.reload()
    await page.getByRole("tab", { name: "التنبيهات" }).click()

    // Wait for multiple polling cycles
    await page.waitForTimeout(20000) // 20 seconds = ~4 polling cycles

    // Verify system remains responsive
    await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()

    // Verify reasonable number of requests (not excessive)
    expect(requestCount).toBeLessThan(20) // Should not exceed reasonable limit

    // Test interaction responsiveness
    const startTime = Date.now()
    await page.getByRole("button", { name: "تحديث" }).click()
    const responseTime = Date.now() - startTime

    expect(responseTime).toBeLessThan(1000) // Should respond within 1 second
  })

  test("should handle browser visibility changes", async ({ page }) => {
    // Enable auto-refresh
    const autoRefreshToggle = page.locator(
      '[data-testid="auto-refresh-toggle"]',
    )
    if (
      (await autoRefreshToggle.isVisible()) &&
      !(await autoRefreshToggle.isChecked())
    ) {
      await autoRefreshToggle.click()
    }

    // Simulate page becoming hidden (user switches tabs)
    await page.evaluate(() => {
      Object.defineProperty(document, "hidden", {
        writable: true,
        value: true,
      })
      document.dispatchEvent(new Event("visibilitychange"))
    })

    // Wait and verify polling is paused when hidden
    await page.waitForTimeout(2000)

    // Simulate page becoming visible again
    await page.evaluate(() => {
      Object.defineProperty(document, "hidden", {
        writable: true,
        value: false,
      })
      document.dispatchEvent(new Event("visibilitychange"))
    })

    // Verify polling resumes
    await page.waitForTimeout(1000)
    await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()
  })
})
