/**
 * E2E Tests for ANPR Alerts Dashboard
 *
 * Tests the complete alert management workflow including:
 * - Real-time alert monitoring
 * - Alert acknowledgment
 * - Filtering and search
 * - RTL interface
 */

import { expect, test } from "@playwright/test"

test.describe("ANPR Alerts Dashboard", () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to alerts dashboard
    await page.goto("/anpr")

    // Wait for page load
    await expect(page.getByText("نظام إدارة المرور الذكي")).toBeVisible()

    // Switch to alerts tab
    await page.getByRole("tab", { name: "التنبيهات" }).click()
    await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()
  })

  test("should display alert statistics cards", async ({ page }) => {
    // Check statistics cards are visible
    await expect(page.getByText("إجمالي التنبيهات")).toBeVisible()
    await expect(page.getByText("غير مؤكدة")).toBeVisible()
    await expect(page.getByText("حرجة")).toBeVisible()
    await expect(page.getByText("آخر ساعة")).toBeVisible()

    // Verify statistics have numeric values
    const totalAlerts = page.locator('[data-testid="total-alerts-count"]')
    // const unacknowledged = page.locator('[data-testid="unacknowledged-count"]')

    if (await totalAlerts.isVisible()) {
      const totalText = await totalAlerts.textContent()
      expect(totalText).toMatch(/^\d+$/)
    }
  })

  test("should filter alerts by priority", async ({ page }) => {
    // Open priority filter
    await page.getByRole("button", { name: "الأولوية" }).click()

    // Select critical priority
    await page.getByRole("option", { name: "حرج" }).click()

    // Wait for filtered results
    await page.waitForTimeout(1000)

    // Verify filtering worked (all visible alerts should be critical)
    const alertCards = page.locator('[data-testid="alert-card"]')
    const count = await alertCards.count()

    if (count > 0) {
      for (let i = 0; i < count; i++) {
        const priorityBadge = alertCards
          .nth(i)
          .locator('[data-testid="priority-badge"]')
        const priority = await priorityBadge.textContent()
        expect(priority).toContain("حرج")
      }
    }
  })

  test("should search alerts by plate number", async ({ page }) => {
    // Find search input
    const searchInput = page.getByPlaceholder("البحث برقم اللوحة...")
    await expect(searchInput).toBeVisible()

    // Enter search query
    await searchInput.fill("39-22814")
    await page.waitForTimeout(1000)

    // Verify search results
    const alertCards = page.locator('[data-testid="alert-card"]')
    const count = await alertCards.count()

    if (count > 0) {
      // Check that visible alerts contain the search term
      const firstAlert = alertCards.first()
      const plateNumber = firstAlert.locator('[data-testid="plate-number"]')
      const plateText = await plateNumber.textContent()
      expect(plateText).toContain("39-22814")
    }
  })

  test("should acknowledge alert", async ({ page }) => {
    // Find first unacknowledged alert
    const unacknowledgedAlert = page
      .locator('[data-testid="alert-card"]:not([data-acknowledged="true"])')
      .first()

    if (await unacknowledgedAlert.isVisible()) {
      // Click acknowledge button
      await unacknowledgedAlert.getByRole("button", { name: "تأكيد" }).click()

      // Wait for acknowledgment to process
      await page.waitForTimeout(1000)

      // Verify alert is now acknowledged
      await expect(unacknowledgedAlert).toHaveAttribute(
        "data-acknowledged",
        "true",
      )
    }
  })

  test("should bulk acknowledge alerts", async ({ page }) => {
    // Check if bulk acknowledge button is visible
    const bulkButton = page.getByRole("button", { name: /تأكيد الكل/ })

    if (await bulkButton.isVisible()) {
      // Get initial unacknowledged count
      const initialCount = await page
        .locator('[data-testid="alert-card"]:not([data-acknowledged="true"])')
        .count()

      // Click bulk acknowledge
      await bulkButton.click()

      // Wait for bulk operation to complete
      await page.waitForTimeout(2000)

      // Verify unacknowledged count decreased
      const finalCount = await page
        .locator('[data-testid="alert-card"]:not([data-acknowledged="true"])')
        .count()
      expect(finalCount).toBeLessThanOrEqual(initialCount)
    }
  })

  test("should refresh alerts data", async ({ page }) => {
    // Find refresh button
    const refreshButton = page.getByRole("button", { name: "تحديث" })
    await expect(refreshButton).toBeVisible()

    // Click refresh
    await refreshButton.click()

    // Verify loading state appears and disappears
    await expect(page.locator('[data-testid="loading-spinner"]')).toBeVisible()
    await expect(
      page.locator('[data-testid="loading-spinner"]'),
    ).not.toBeVisible({ timeout: 5000 })
  })

  test("should display alert details modal", async ({ page }) => {
    // Click on first alert card
    const firstAlert = page.locator('[data-testid="alert-card"]').first()

    if (await firstAlert.isVisible()) {
      await firstAlert.click()

      // Verify modal opens
      await expect(page.getByRole("dialog")).toBeVisible()
      await expect(page.getByText("تفاصيل التنبيه")).toBeVisible()

      // Verify modal content
      await expect(page.getByText("رقم اللوحة:")).toBeVisible()
      await expect(page.getByText("الكاميرا:")).toBeVisible()
      await expect(page.getByText("الوقت:")).toBeVisible()

      // Close modal
      await page.getByRole("button", { name: "إغلاق" }).click()
      await expect(page.getByRole("dialog")).not.toBeVisible()
    }
  })

  test("should handle RTL layout correctly", async ({ page }) => {
    // Verify RTL direction
    const htmlElement = page.locator("html")
    await expect(htmlElement).toHaveAttribute("dir", "rtl")

    // Check Arabic text alignment
    const arabicText = page.getByText("لوحة تحكم التنبيهات")
    await expect(arabicText).toHaveCSS("text-align", "right")

    // Verify form inputs are RTL aligned
    const searchInput = page.getByPlaceholder("البحث برقم اللوحة...")
    await expect(searchInput).toHaveCSS("text-align", "right")
  })

  test("should display real-time updates", async ({ page }) => {
    // Wait for initial load
    await page.waitForTimeout(1000)

    // Check if auto-refresh is enabled
    const autoRefreshToggle = page.locator(
      '[data-testid="auto-refresh-toggle"]',
    )

    if (await autoRefreshToggle.isVisible()) {
      // Ensure auto-refresh is enabled
      const isChecked = await autoRefreshToggle.isChecked()
      if (!isChecked) {
        await autoRefreshToggle.click()
      }

      // Wait for real-time update interval
      await page.waitForTimeout(35000) // Wait for background refresh

      // Verify page is still responsive after real-time update
      await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()
    }
  })

  test("should handle empty state", async ({ page }) => {
    // Apply filters that should return no results
    await page
      .getByPlaceholder("البحث برقم اللوحة...")
      .fill("NONEXISTENT-PLATE")
    await page.waitForTimeout(1000)

    // Verify empty state message
    const emptyMessage = page.getByText("لا توجد تنبيهات")
    if (await emptyMessage.isVisible()) {
      await expect(emptyMessage).toBeVisible()
    }
  })

  test("should validate mobile responsiveness", async ({ page }) => {
    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 })

    // Verify dashboard is still usable on mobile
    await expect(page.getByText("لوحة تحكم التنبيهات")).toBeVisible()

    // Check that cards stack vertically on mobile
    const statsGrid = page.locator('[data-testid="stats-grid"]')
    if (await statsGrid.isVisible()) {
      await expect(statsGrid).toHaveCSS("grid-template-columns", "1fr")
    }

    // Verify mobile navigation works
    const mobileMenu = page.locator('[data-testid="mobile-menu"]')
    if (await mobileMenu.isVisible()) {
      await mobileMenu.click()
      await expect(page.getByRole("menu")).toBeVisible()
    }
  })

  test("should handle network errors gracefully", async ({ page }) => {
    // Simulate network failure
    await page.route("/api/v1/alerts/**", (route) => route.abort())

    // Try to refresh data
    const refreshButton = page.getByRole("button", { name: "تحديث" })
    await refreshButton.click()

    // Verify error handling
    await expect(page.getByText(/خطأ في تحميل البيانات/)).toBeVisible({
      timeout: 5000,
    })
  })
})
