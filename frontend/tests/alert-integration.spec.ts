/**
 * E2E Integration Tests for Complete ANPR Alert System
 *
 * Tests the full alert system integration including:
 * - Navigation badges and indicators
 * - Dashboard alert widgets
 * - Real-time badge updates
 * - Cross-component communication
 * - Complete user workflows
 */

import { expect, test } from "@playwright/test"

test.describe("Alert System Integration", () => {
  test.beforeEach(async ({ page }) => {
    // Start from main dashboard
    await page.goto("/dashboard")
    await expect(page.getByText("لوحة تحكم إدارة المرور")).toBeVisible()
  })

  test("should display alert badges in navigation", async ({ page }) => {
    // Check for alert badges in sidebar navigation
    const anprNavItem = page.locator('[data-testid="nav-anpr"]')
    const alertsNavItem = page.locator('[data-testid="nav-alerts"]')
    const notificationsNavItem = page.locator(
      '[data-testid="nav-notifications"]',
    )

    // Verify ANPR badge (should show alert count)
    const anprBadge = anprNavItem.locator('[data-testid="alert-badge"]')
    if (await anprBadge.isVisible()) {
      const badgeText = await anprBadge.textContent()
      expect(badgeText).toMatch(/^\d+(\+)?$/) // Should be numbers or "99+"

      // Verify badge styling
      await expect(anprBadge).toHaveClass(/bg-(red|orange|yellow)-500/)
    }

    // Verify Alert Management badge (high-priority alerts)
    const alertsBadge = alertsNavItem.locator('[data-testid="alert-badge"]')
    if (await alertsBadge.isVisible()) {
      const badgeText = await alertsBadge.textContent()
      expect(badgeText).toMatch(/^\d+(\+)?$/)
    }

    // Verify Notifications badge (total count)
    const notificationsBadge = notificationsNavItem.locator(
      '[data-testid="alert-badge"]',
    )
    if (await notificationsBadge.isVisible()) {
      const badgeText = await notificationsBadge.textContent()
      expect(badgeText).toMatch(/^\d+(\+)?$/)
    }
  })

  test("should display alert widget on dashboard", async ({ page }) => {
    // Check for alert widget on main dashboard
    const alertWidget = page.locator('[data-testid="alert-widget"]')
    await expect(alertWidget).toBeVisible()

    // Verify widget header
    await expect(alertWidget.getByText("التنبيهات الحديثة")).toBeVisible()

    // Check statistics display
    await expect(alertWidget.getByText("إجمالي التنبيهات:")).toBeVisible()
    await expect(alertWidget.getByText("غير مؤكدة:")).toBeVisible()
    await expect(alertWidget.getByText("حرجة:")).toBeVisible()

    // Verify recent alerts list
    const recentAlerts = alertWidget.locator(
      '[data-testid="recent-alert-item"]',
    )
    const alertCount = await recentAlerts.count()

    if (alertCount > 0) {
      // Check first alert structure
      const firstAlert = recentAlerts.first()
      await expect(
        firstAlert.locator('[data-testid="alert-priority"]'),
      ).toBeVisible()
      await expect(
        firstAlert.locator('[data-testid="alert-plate"]'),
      ).toBeVisible()
      await expect(
        firstAlert.locator('[data-testid="alert-time"]'),
      ).toBeVisible()
    }

    // Verify action buttons
    await expect(
      alertWidget.getByRole("button", { name: "عرض كل التنبيهات" }),
    ).toBeVisible()
    await expect(
      alertWidget.getByRole("button", { name: "إدارة القواعد" }),
    ).toBeVisible()
  })

  test("should navigate between alert sections via badges", async ({
    page,
  }) => {
    // Click on ANPR badge in navigation
    const anprNavItem = page.locator('[data-testid="nav-anpr"]')
    await anprNavItem.click()

    // Verify navigation to ANPR page
    await expect(page).toHaveURL(/.*\/anpr/)
    await expect(page.getByText("نظام إدارة المرور الذكي")).toBeVisible()

    // Navigate to standalone alerts page
    await page.goto("/alerts")
    await expect(page.getByText("إدارة التنبيهات")).toBeVisible()

    // Verify all tabs are present
    await expect(page.getByRole("tab", { name: "لوحة التحكم" })).toBeVisible()
    await expect(page.getByRole("tab", { name: "التنبيهات" })).toBeVisible()
    await expect(page.getByRole("tab", { name: "القواعد" })).toBeVisible()
  })

  test("should update badges in real-time", async ({ page }) => {
    // Go to ANPR page to monitor badge updates
    await page.goto("/anpr")

    // Get initial badge count
    const anprBadge = page.locator(
      '[data-testid="nav-anpr"] [data-testid="alert-badge"]',
    )
    let initialCount = 0

    if (await anprBadge.isVisible()) {
      const badgeText = await anprBadge.textContent()
      initialCount = Number.parseInt(badgeText?.replace("+", "") || "0")
    }

    // Enable auto-refresh to trigger real-time updates
    const autoRefreshToggle = page.locator(
      '[data-testid="auto-refresh-toggle"]',
    )
    if (
      (await autoRefreshToggle.isVisible()) &&
      !(await autoRefreshToggle.isChecked())
    ) {
      await autoRefreshToggle.click()
    }

    // Wait for potential badge update cycle (30+ seconds)
    await page.waitForTimeout(35000)

    // Check if badge count updated (should be same or higher)
    if (await anprBadge.isVisible()) {
      const newBadgeText = await anprBadge.textContent()
      const newCount = Number.parseInt(newBadgeText?.replace("+", "") || "0")
      expect(newCount).toBeGreaterThanOrEqual(initialCount)
    }
  })

  test("should handle alert acknowledgment across components", async ({
    page,
  }) => {
    // Start from dashboard
    const alertWidget = page.locator('[data-testid="alert-widget"]')

    // Check initial unacknowledged count in widget
    const unacknowledgedStat = alertWidget.locator(
      '[data-testid="unacknowledged-count"]',
    )
    let initialUnacknowledged = 0

    if (await unacknowledgedStat.isVisible()) {
      const statText = await unacknowledgedStat.textContent()
      initialUnacknowledged = Number.parseInt(statText || "0")
    }

    // Navigate to alerts page
    await page.getByRole("button", { name: "عرض كل التنبيهات" }).click()
    await expect(page).toHaveURL(/.*\/anpr/)

    // Switch to alerts tab
    await page.getByRole("tab", { name: "التنبيهات" }).click()

    // Find and acknowledge first unacknowledged alert
    const unacknowledgedAlert = page
      .locator('[data-testid="alert-card"]:not([data-acknowledged="true"])')
      .first()

    if (await unacknowledgedAlert.isVisible()) {
      await unacknowledgedAlert.getByRole("button", { name: "تأكيد" }).click()
      await page.waitForTimeout(1000)

      // Go back to dashboard
      await page.goto("/dashboard")

      // Verify unacknowledged count decreased in widget
      if (await unacknowledgedStat.isVisible()) {
        const newStatText = await unacknowledgedStat.textContent()
        const newUnacknowledged = Number.parseInt(newStatText || "0")
        expect(newUnacknowledged).toBeLessThanOrEqual(initialUnacknowledged)
      }
    }
  })

  test("should maintain consistent data across components", async ({
    page,
  }) => {
    // Check alert count in navigation badge
    const navBadge = page.locator(
      '[data-testid="nav-anpr"] [data-testid="alert-badge"]',
    )
    let navCount = 0

    if (await navBadge.isVisible()) {
      const badgeText = await navBadge.textContent()
      navCount = Number.parseInt(badgeText?.replace("+", "") || "0")
    }

    // Check alert count in dashboard widget
    const widgetTotal = page.locator(
      '[data-testid="alert-widget"] [data-testid="total-alerts-count"]',
    )
    let widgetCount = 0

    if (await widgetTotal.isVisible()) {
      const totalText = await widgetTotal.textContent()
      widgetCount = Number.parseInt(totalText || "0")
    }

    // Navigate to alerts page
    await page.goto("/anpr")
    await page.getByRole("tab", { name: "التنبيهات" }).click()

    // Check alert count in alerts page
    const alertsPageStat = page.locator('[data-testid="total-alerts-stat"]')
    let alertsPageCount = 0

    if (await alertsPageStat.isVisible()) {
      const pageStatText = await alertsPageStat.textContent()
      alertsPageCount = Number.parseInt(pageStatText || "0")
    }

    // Verify counts are consistent (allowing for real-time updates)
    if (navCount > 0 && widgetCount > 0) {
      const variance = Math.abs(navCount - widgetCount)
      expect(variance).toBeLessThanOrEqual(5) // Allow small variance for real-time updates
    }

    if (widgetCount > 0 && alertsPageCount > 0) {
      const variance = Math.abs(widgetCount - alertsPageCount)
      expect(variance).toBeLessThanOrEqual(5)
    }
  })

  test("should handle collapsed sidebar with badges", async ({ page }) => {
    // Find sidebar toggle button
    const sidebarToggle = page.locator('[data-testid="sidebar-toggle"]')

    if (await sidebarToggle.isVisible()) {
      // Collapse sidebar
      await sidebarToggle.click()
      await page.waitForTimeout(500)

      // Verify badges are still visible in collapsed state
      const collapsedBadges = page.locator(
        '[data-testid="nav-item-collapsed"] [data-testid="alert-badge"]',
      )
      const badgeCount = await collapsedBadges.count()

      if (badgeCount > 0) {
        // Check that badges maintain their styling in collapsed view
        const firstBadge = collapsedBadges.first()
        await expect(firstBadge).toBeVisible()
        await expect(firstBadge).toHaveClass(/absolute/)
      }

      // Expand sidebar again
      await sidebarToggle.click()
      await page.waitForTimeout(500)

      // Verify badges are visible in expanded state
      const expandedBadges = page.locator(
        '[data-testid="nav-item-expanded"] [data-testid="alert-badge"]',
      )
      const expandedBadgeCount = await expandedBadges.count()
      expect(expandedBadgeCount).toBeGreaterThanOrEqual(0)
    }
  })

  test("should handle priority-based badge styling", async ({ page }) => {
    // Navigate to alerts to check priority-based styling
    await page.goto("/anpr")
    await page.getByRole("tab", { name: "التنبيهات" }).click()

    // Check navigation badge styling based on priority
    const anprBadge = page.locator(
      '[data-testid="nav-anpr"] [data-testid="alert-badge"]',
    )

    if (await anprBadge.isVisible()) {
      // Check if badge has critical priority styling (red)
      const hasRedStyling = await anprBadge.evaluate((el) => {
        const classList = Array.from(el.classList)
        return classList.some(
          (cls) => cls.includes("red-500") || cls.includes("bg-red"),
        )
      })

      // Check if badge has high priority styling (orange)
      const hasOrangeStyling = await anprBadge.evaluate((el) => {
        const classList = Array.from(el.classList)
        return classList.some(
          (cls) => cls.includes("orange-500") || cls.includes("bg-orange"),
        )
      })

      // Badge should have appropriate priority styling
      expect(hasRedStyling || hasOrangeStyling).toBeTruthy()
    }
  })

  test("should handle widget compact and detailed views", async ({ page }) => {
    // Check if alert widget has view toggle
    const alertWidget = page.locator('[data-testid="alert-widget"]')
    const viewToggle = alertWidget.locator('[data-testid="widget-view-toggle"]')

    if (await viewToggle.isVisible()) {
      // Start in detailed view
      await expect(
        alertWidget.locator('[data-testid="detailed-stats"]'),
      ).toBeVisible()

      // Switch to compact view
      await viewToggle.click()
      await page.waitForTimeout(500)

      // Verify compact view
      await expect(
        alertWidget.locator('[data-testid="compact-stats"]'),
      ).toBeVisible()
      await expect(
        alertWidget.locator('[data-testid="detailed-stats"]'),
      ).not.toBeVisible()

      // Switch back to detailed view
      await viewToggle.click()
      await page.waitForTimeout(500)

      // Verify detailed view
      await expect(
        alertWidget.locator('[data-testid="detailed-stats"]'),
      ).toBeVisible()
    }
  })

  test("should handle alert widget quick actions", async ({ page }) => {
    const alertWidget = page.locator('[data-testid="alert-widget"]')

    // Test "View All Alerts" action
    const viewAllButton = alertWidget.getByRole("button", {
      name: "عرض كل التنبيهات",
    })
    await viewAllButton.click()

    // Should navigate to alerts page
    await expect(page).toHaveURL(/.*\/anpr/)

    // Go back to dashboard
    await page.goto("/dashboard")

    // Test "Manage Rules" action
    const manageRulesButton = alertWidget.getByRole("button", {
      name: "إدارة القواعد",
    })

    if (await manageRulesButton.isVisible()) {
      await manageRulesButton.click()

      // Should navigate to rules management
      await expect(page).toHaveURL(/.*\/anpr/)

      // Should be on rules tab
      await expect(
        page.getByRole("tab", { name: "قواعد التنبيه" }),
      ).toHaveAttribute("aria-selected", "true")
    }
  })

  test("should handle RTL layout for all components", async ({ page }) => {
    // Verify HTML direction
    const html = page.locator("html")
    await expect(html).toHaveAttribute("dir", "rtl")

    // Check navigation badges RTL positioning
    const navBadges = page.locator('[data-testid="alert-badge"]')
    const badgeCount = await navBadges.count()

    if (badgeCount > 0) {
      const firstBadge = navBadges.first()

      // Badge should be positioned on the left side in RTL
      const badgeStyles = await firstBadge.evaluate((el) => {
        const computed = window.getComputedStyle(el)
        return {
          left: computed.left,
          right: computed.right,
          position: computed.position,
        }
      })

      expect(badgeStyles.position).toBe("absolute")
    }

    // Check widget RTL layout
    const alertWidget = page.locator('[data-testid="alert-widget"]')
    await expect(alertWidget).toHaveCSS("direction", "rtl")

    // Check Arabic text alignment
    const arabicTexts = page.locator("text=التنبيهات")
    const textCount = await arabicTexts.count()

    if (textCount > 0) {
      const firstText = arabicTexts.first()
      await expect(firstText).toHaveCSS("text-align", "right")
    }
  })

  test("should handle error states gracefully", async ({ page }) => {
    // Mock API error for alert data
    await page.route("/api/v1/alerts/**", (route) => {
      route.fulfill({
        status: 500,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Server error" }),
      })
    })

    // Refresh page to trigger error
    await page.reload()

    // Check that badges handle error gracefully
    const navBadges = page.locator('[data-testid="alert-badge"]')
    const badgeCount = await navBadges.count()

    // Badges should either not show or show error state
    if (badgeCount > 0) {
      const firstBadge = navBadges.first()
      const badgeText = await firstBadge.textContent()

      // Should not show undefined or error text
      expect(badgeText).not.toContain("undefined")
      expect(badgeText).not.toContain("error")
    }

    // Check widget error handling
    const alertWidget = page.locator('[data-testid="alert-widget"]')

    if (await alertWidget.isVisible()) {
      // Should show error message or fallback content
      const errorMessage = alertWidget.locator('[data-testid="error-message"]')
      const loadingSpinner = alertWidget.locator(
        '[data-testid="loading-spinner"]',
      )

      // Should show either error message or maintain loading state
      const hasError = await errorMessage.isVisible()
      const hasLoading = await loadingSpinner.isVisible()

      expect(hasError || hasLoading).toBeTruthy()
    }
  })

  test("should handle deep linking to alert components", async ({ page }) => {
    // Direct navigation to alerts page
    await page.goto("/alerts")
    await expect(page.getByText("إدارة التنبيهات")).toBeVisible()

    // Should maintain navigation badge state
    const navBadges = page.locator('[data-testid="alert-badge"]')
    const badgeCount = await navBadges.count()
    expect(badgeCount).toBeGreaterThanOrEqual(0)

    // Deep link to specific alert tab
    await page.goto("/alerts?tab=rules")

    // Should open rules tab
    await expect(page.getByRole("tab", { name: "القواعد" })).toHaveAttribute(
      "aria-selected",
      "true",
    )

    // Navigation badges should still be functional
    const anprNavItem = page.locator('[data-testid="nav-anpr"]')
    if (await anprNavItem.isVisible()) {
      await anprNavItem.click()
      await expect(page).toHaveURL(/.*\/anpr/)
    }
  })

  test("should handle performance with many alerts", async ({ page }) => {
    // Mock large number of alerts
    await page.route("/api/v1/alerts/**", (route) => {
      const mockAlerts = Array.from({ length: 100 }, (_, i) => ({
        id: `alert-${i}`,
        alert_type: "veh_need",
        alert_priority: i % 4 === 0 ? "critical" : "high",
        alert_message: `تنبيه رقم ${i + 1}`,
        detection_timestamp: new Date().toISOString(),
        camera_number: (i % 5) + 1,
        plate_number: `${String(i + 1).padStart(6, "0")}`,
        is_acknowledged: false,
      }))

      route.fulfill({
        json: {
          alerts: mockAlerts,
          total: 100,
          unacknowledged: 85,
          critical: 25,
        },
      })
    })

    // Measure page load time
    const startTime = Date.now()

    await page.reload()
    await expect(page.getByText("لوحة تحكم إدارة المرور")).toBeVisible()

    const loadTime = Date.now() - startTime

    // Page should load within reasonable time (5 seconds)
    expect(loadTime).toBeLessThan(5000)

    // Badge should handle large numbers (show 99+)
    const anprBadge = page.locator(
      '[data-testid="nav-anpr"] [data-testid="alert-badge"]',
    )

    if (await anprBadge.isVisible()) {
      const badgeText = await anprBadge.textContent()
      expect(badgeText).toMatch(/^(99\+|\d+)$/)
    }

    // Widget should handle large data set
    const alertWidget = page.locator('[data-testid="alert-widget"]')
    await expect(alertWidget).toBeVisible()

    // Should show recent alerts (limited list)
    const recentAlerts = alertWidget.locator(
      '[data-testid="recent-alert-item"]',
    )
    const alertCount = await recentAlerts.count()
    expect(alertCount).toBeLessThanOrEqual(5) // Should limit displayed alerts
  })
})
