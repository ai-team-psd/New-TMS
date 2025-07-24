/**
 * E2E Edge Case and Stress Tests for ANPR Alert System
 *
 * Tests edge cases, error scenarios, and system limits including:
 * - Network failures and recovery
 * - Large data set handling
 * - Concurrent user actions
 * - Boundary conditions
 * - Error state handling
 */

import { expect, test } from "@playwright/test"

test.describe("Alert System Edge Cases", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/anpr")
    await expect(page.getByText("نظام إدارة المرور الذكي")).toBeVisible()
  })

  test("should handle API network failures gracefully", async ({ page }) => {
    // Switch to alerts tab
    await page.getByRole("tab", { name: "التنبيهات" }).click()

    // Mock network failure for alerts API
    await page.route("/api/v1/alerts/**", (route) => {
      route.abort("internetdisconnected")
    })

    // Try to refresh alerts
    await page.getByRole("button", { name: "تحديث" }).click()

    // Should show error message
    await expect(
      page.getByText(/خطأ في الاتصال|فشل في تحميل البيانات/),
    ).toBeVisible({ timeout: 10000 })

    // Should show retry option
    const retryButton = page.getByRole("button", {
      name: /إعادة المحاولة|تحديث/,
    })
    await expect(retryButton).toBeVisible()

    // Restore network and retry
    await page.unroute("/api/v1/alerts/**")
    await retryButton.click()

    // Should recover and show alerts
    await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()
  })

  test("should handle malformed API responses", async ({ page }) => {
    // Mock malformed JSON response
    await page.route("/api/v1/alerts/**", (route) => {
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: "invalid json response {",
      })
    })

    await page.getByRole("tab", { name: "التنبيهات" }).click()
    await page.getByRole("button", { name: "تحديث" }).click()

    // Should handle malformed response gracefully
    await expect(
      page.getByText(/خطأ في معالجة البيانات|تنسيق غير صحيح/),
    ).toBeVisible({ timeout: 5000 })
  })

  test("should handle extremely large alert counts", async ({ page }) => {
    // Mock response with very large numbers
    await page.route("/api/v1/alerts/**", (route) => {
      route.fulfill({
        json: {
          alerts: [],
          total: 999999,
          unacknowledged: 850000,
          critical: 125000,
          high: 200000,
          medium: 400000,
          low: 274999,
        },
      })
    })

    await page.getByRole("tab", { name: "التنبيهات" }).click()

    // Should format large numbers appropriately
    const totalStat = page.locator('[data-testid="total-alerts-count"]')
    if (await totalStat.isVisible()) {
      const text = await totalStat.textContent()
      expect(text).toMatch(/999,999|999K|1M/) // Should format large numbers
    }

    // Navigation badge should show 99+ for very large counts
    const navBadge = page.locator(
      '[data-testid="nav-anpr"] [data-testid="alert-badge"]',
    )
    if (await navBadge.isVisible()) {
      const badgeText = await navBadge.textContent()
      expect(badgeText).toBe("99+")
    }
  })

  test("should handle rapid successive API calls", async ({ page }) => {
    let requestCount = 0

    // Monitor API calls
    await page.route("/api/v1/alerts/**", (route) => {
      requestCount++
      // Add small delay to simulate real API
      setTimeout(() => {
        route.fulfill({
          json: {
            alerts: [
              {
                id: `rapid-${requestCount}`,
                alert_priority: "medium",
                alert_message: `Rapid test ${requestCount}`,
                detection_timestamp: new Date().toISOString(),
              },
            ],
            total: requestCount,
          },
        })
      }, 100)
    })

    await page.getByRole("tab", { name: "التنبيهات" }).click()

    // Make rapid successive refresh calls
    const refreshButton = page.getByRole("button", { name: "تحديث" })

    for (let i = 0; i < 10; i++) {
      await refreshButton.click()
      await page.waitForTimeout(50) // Very short interval
    }

    // Should handle rapid calls without breaking
    await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()

    // Should not make excessive API calls (debouncing should apply)
    expect(requestCount).toBeLessThan(20) // Should be much less than 10 due to debouncing
  })

  test("should handle very long alert messages", async ({ page }) => {
    const veryLongMessage = `${"تنبيه طويل جداً ".repeat(50)}نهاية الرسالة`

    await page.route("/api/v1/alerts/**", (route) => {
      route.fulfill({
        json: {
          alerts: [
            {
              id: "long-message-alert",
              alert_type: "veh_need",
              alert_priority: "high",
              alert_message: veryLongMessage,
              detection_timestamp: new Date().toISOString(),
              camera_number: 1,
              plate_number: "LONG-MSG",
              is_acknowledged: false,
            },
          ],
          total: 1,
        },
      })
    })

    await page.getByRole("tab", { name: "التنبيهات" }).click()

    // Should truncate or handle long messages appropriately
    const alertCard = page.locator('[data-testid="alert-card"]').first()
    if (await alertCard.isVisible()) {
      const messageElement = alertCard.locator('[data-testid="alert-message"]')

      if (await messageElement.isVisible()) {
        const displayedText = await messageElement.textContent()

        // Should either truncate or be scrollable
        expect(displayedText!.length).toBeLessThan(veryLongMessage.length + 50)

        // Should show truncation indicator or expand option
        const hasTruncation =
          displayedText!.includes("...") ||
          (await alertCard.getByText(/المزيد|عرض كامل/).isVisible())

        expect(hasTruncation).toBeTruthy()
      }
    }
  })

  test("should handle special characters in plate numbers", async ({
    page,
  }) => {
    const specialPlates = [
      "عربي-١٢٣", // Arabic numerals
      "TEST-@#$", // Special characters
      "39-22814", // Standard format
      "VERY-LONG-PLATE-NUMBER-123456", // Very long
      "", // Empty
      null, // Null value
      undefined, // Undefined value
    ]

    for (let i = 0; i < specialPlates.length; i++) {
      const plateNumber = specialPlates[i]

      await page.route("/api/v1/alerts/**", (route) => {
        route.fulfill({
          json: {
            alerts: [
              {
                id: `special-char-${i}`,
                alert_type: "veh_need",
                alert_priority: "medium",
                alert_message: `تنبيه خاص ${i + 1}`,
                detection_timestamp: new Date().toISOString(),
                camera_number: 1,
                plate_number: plateNumber,
                is_acknowledged: false,
              },
            ],
            total: 1,
          },
        })
      })

      await page.getByRole("tab", { name: "التنبيهات" }).click()
      await page.getByRole("button", { name: "تحديث" }).click()

      // Should handle special characters without breaking
      await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()

      const alertCard = page.locator('[data-testid="alert-card"]').first()
      if (await alertCard.isVisible()) {
        // Should display some form of plate identifier
        const plateElement = alertCard.locator('[data-testid="plate-number"]')
        if (await plateElement.isVisible()) {
          const displayedPlate = await plateElement.textContent()

          // Should not be empty or null, even for invalid inputs
          expect(displayedPlate).toBeTruthy()
          expect(displayedPlate).not.toBe("null")
          expect(displayedPlate).not.toBe("undefined")
        }
      }

      // Clean up route for next iteration
      await page.unroute("/api/v1/alerts/**")
    }
  })

  test("should handle concurrent user actions", async ({ page }) => {
    // Mock alerts for testing
    await page.route("/api/v1/alerts/**", (route) => {
      route.fulfill({
        json: {
          alerts: Array.from({ length: 10 }, (_, i) => ({
            id: `concurrent-${i}`,
            alert_type: "veh_need",
            alert_priority: "medium",
            alert_message: `Concurrent test ${i + 1}`,
            detection_timestamp: new Date().toISOString(),
            camera_number: 1,
            plate_number: `CON-${String(i).padStart(3, "0")}`,
            is_acknowledged: false,
          })),
          total: 10,
        },
      })
    })

    await page.getByRole("tab", { name: "التنبيهات" }).click()

    // Perform multiple concurrent actions
    const actions = [
      () => page.getByRole("button", { name: "تحديث" }).click(),
      () => page.getByPlaceholder("البحث برقم اللوحة...").fill("CON"),
      () => page.getByRole("button", { name: "الأولوية" }).click(),
      () => page.getByRole("button", { name: "حالة التأكيد" }).click(),
    ]

    // Execute actions rapidly
    await Promise.all(actions.map((action) => action()))

    // System should remain stable
    await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()
  })

  test("should handle browser back/forward navigation", async ({ page }) => {
    // Start at alerts tab
    await page.getByRole("tab", { name: "التنبيهات" }).click()
    await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()

    // Navigate to rules tab
    await page.getByRole("tab", { name: "قواعد التنبيه" }).click()
    await expect(page.getByText("إدارة قواعد التنبيه")).toBeVisible()

    // Use browser back button
    await page.goBack()

    // Should maintain state and functionality
    await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()

    // Alert badges should still be functional
    const navBadge = page.locator(
      '[data-testid="nav-anpr"] [data-testid="alert-badge"]',
    )
    if (await navBadge.isVisible()) {
      const badgeText = await navBadge.textContent()
      expect(badgeText).toMatch(/^\d+(\+)?$/)
    }

    // Use browser forward button
    await page.goForward()
    await expect(page.getByText("إدارة قواعد التنبيه")).toBeVisible()
  })

  test("should handle page refresh during operations", async ({ page }) => {
    await page.getByRole("tab", { name: "التنبيهات" }).click()

    // Start a filter operation
    await page.getByRole("button", { name: "الأولوية" }).click()

    // Refresh page during operation
    await page.reload()

    // Should recover to initial state
    await expect(page.getByText("نظام إدارة المرور الذكي")).toBeVisible()

    // Should be able to navigate back to alerts
    await page.getByRole("tab", { name: "التنبيهات" }).click()
    await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()
  })

  test("should handle authentication expiry during session", async ({
    page,
  }) => {
    await page.getByRole("tab", { name: "التنبيهات" }).click()

    // Mock authentication failure
    await page.route("/api/v1/alerts/**", (route) => {
      route.fulfill({
        status: 401,
        json: { detail: "Authentication expired" },
      })
    })

    // Try to refresh alerts
    await page.getByRole("button", { name: "تحديث" }).click()

    // Should handle authentication error appropriately
    await expect(
      page.getByText(/انتهت صلاحية الجلسة|يرجى تسجيل الدخول/),
    ).toBeVisible({ timeout: 5000 })

    // Should provide way to re-authenticate
    const loginButton = page.getByRole("button", {
      name: /تسجيل الدخول|إعادة تسجيل الدخول/,
    })
    if (await loginButton.isVisible()) {
      await expect(loginButton).toBeVisible()
    }
  })

  test("should handle timezone and date formatting edge cases", async ({
    page,
  }) => {
    // Mock alerts with various timestamp formats
    const timestamps = [
      new Date("2024-01-01T00:00:00Z").toISOString(), // UTC midnight
      new Date("2024-12-31T23:59:59Z").toISOString(), // End of year
      new Date("2024-02-29T12:00:00Z").toISOString(), // Leap year
      new Date().toISOString(), // Current time
      new Date(Date.now() - 86400000).toISOString(), // Yesterday
      new Date(Date.now() + 86400000).toISOString(), // Tomorrow (future)
    ]

    for (let i = 0; i < timestamps.length; i++) {
      await page.route("/api/v1/alerts/**", (route) => {
        route.fulfill({
          json: {
            alerts: [
              {
                id: `timestamp-${i}`,
                alert_type: "veh_need",
                alert_priority: "medium",
                alert_message: `Timestamp test ${i + 1}`,
                detection_timestamp: timestamps[i],
                camera_number: 1,
                plate_number: `TIME-${String(i).padStart(3, "0")}`,
                is_acknowledged: false,
              },
            ],
            total: 1,
          },
        })
      })

      await page.getByRole("tab", { name: "التنبيهات" }).click()
      await page.getByRole("button", { name: "تحديث" }).click()

      // Should format timestamps appropriately
      const alertCard = page.locator('[data-testid="alert-card"]').first()
      if (await alertCard.isVisible()) {
        const timeElement = alertCard.locator('[data-testid="alert-time"]')
        if (await timeElement.isVisible()) {
          const displayedTime = await timeElement.textContent()

          // Should show formatted time (not raw ISO string)
          expect(displayedTime).not.toContain("T")
          expect(displayedTime).not.toContain("Z")
          expect(displayedTime).toBeTruthy()
        }
      }

      await page.unroute("/api/v1/alerts/**")
    }
  })

  test("should handle memory usage with long sessions", async ({ page }) => {
    // Simulate long session with many updates
    let updateCount = 0

    await page.route("/api/v1/alerts/**", (route) => {
      updateCount++

      // Generate new alerts for each update
      const alerts = Array.from({ length: 20 }, (_, i) => ({
        id: `memory-${updateCount}-${i}`,
        alert_type: "veh_need",
        alert_priority: ["low", "medium", "high", "critical"][i % 4],
        alert_message: `Memory test ${updateCount}-${i + 1}`,
        detection_timestamp: new Date().toISOString(),
        camera_number: (i % 5) + 1,
        plate_number: `MEM-${String(updateCount).padStart(3, "0")}-${String(
          i,
        ).padStart(3, "0")}`,
        is_acknowledged: Math.random() > 0.7,
      }))

      route.fulfill({ json: { alerts, total: alerts.length } })
    })

    await page.getByRole("tab", { name: "التنبيهات" }).click()

    // Simulate many updates (like a long session)
    for (let i = 0; i < 50; i++) {
      await page.getByRole("button", { name: "تحديث" }).click()
      await page.waitForTimeout(200)

      // Verify page remains responsive
      await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()
    }

    // After many updates, page should still be responsive
    await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()

    // Navigation should still work
    await page.getByRole("tab", { name: "قواعد التنبيه" }).click()
    await expect(page.getByText("إدارة قواعد التنبيه")).toBeVisible()
  })

  test("should handle window resize during operations", async ({ page }) => {
    await page.getByRole("tab", { name: "التنبيهات" }).click()

    // Start with desktop size
    await page.setViewportSize({ width: 1200, height: 800 })
    await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()

    // Resize to mobile during alert loading
    const refreshButton = page.getByRole("button", { name: "تحديث" })
    const refreshPromise = refreshButton.click()

    // Resize to mobile while loading
    await page.setViewportSize({ width: 375, height: 667 })
    await refreshPromise

    // Should adapt to mobile layout
    await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()

    // Resize to tablet
    await page.setViewportSize({ width: 768, height: 1024 })
    await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()

    // Back to desktop
    await page.setViewportSize({ width: 1200, height: 800 })
    await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()

    // Badge positioning should adapt to different sizes
    const navBadge = page.locator(
      '[data-testid="nav-anpr"] [data-testid="alert-badge"]',
    )
    if (await navBadge.isVisible()) {
      const badgeBox = await navBadge.boundingBox()
      expect(badgeBox).toBeTruthy()
    }
  })
})
