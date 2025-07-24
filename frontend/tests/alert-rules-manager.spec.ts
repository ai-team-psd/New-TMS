/**
 * E2E Tests for Alert Rules Manager
 *
 * Tests the admin interface for managing alert rules including:
 * - CRUD operations for alert rules
 * - Rule validation and configuration
 * - Vehicle class selection
 * - Rule activation/deactivation
 */

import { expect, test } from "@playwright/test"

test.describe("Alert Rules Manager (Admin)", () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to ANPR page
    await page.goto("/anpr")

    // Wait for page load
    await expect(page.getByText("نظام إدارة المرور الذكي")).toBeVisible()

    // Switch to alert rules tab
    await page.getByRole("tab", { name: "قواعد التنبيه" }).click()
    await expect(page.getByText("إدارة قواعد التنبيه")).toBeVisible()
  })

  test("should display alert rules list", async ({ page }) => {
    // Check if rules list is visible
    await expect(page.getByText("قواعد التنبيه النشطة")).toBeVisible()

    // Verify table headers
    await expect(page.getByText("اسم القاعدة")).toBeVisible()
    await expect(page.getByText("الأولوية")).toBeVisible()
    await expect(page.getByText("الحالة")).toBeVisible()
    await expect(page.getByText("الإجراءات")).toBeVisible()
  })

  test("should create new alert rule", async ({ page }) => {
    // Click add new rule button
    await page.getByRole("button", { name: "إضافة قاعدة جديدة" }).click()

    // Verify modal opens
    await expect(page.getByRole("dialog")).toBeVisible()
    await expect(page.getByText("إضافة قاعدة تنبيه جديدة")).toBeVisible()

    // Fill rule form
    await page.getByLabel("اسم القاعدة").fill("قاعدة اختبار جديدة")
    await page.getByLabel("الوصف").fill("قاعدة تجريبية للاختبار")

    // Select priority
    await page.getByRole("button", { name: "اختر الأولوية" }).click()
    await page.getByRole("option", { name: "عالية" }).click()

    // Select vehicle classes
    await page.getByRole("button", { name: "اختر أنواع المركبات" }).click()
    await page.getByRole("option", { name: "سيارة" }).click()
    await page.getByRole("option", { name: "شاحنة" }).click()

    // Enable veh_need check
    await page.getByLabel("فحص المركبات المطلوبة").check()

    // Set alert message template
    await page
      .getByLabel("قالب رسالة التنبيه")
      .fill("تم رصد مركبة: {plate_number}")

    // Submit form
    await page.getByRole("button", { name: "حفظ القاعدة" }).click()

    // Verify success message
    await expect(page.getByText("تم إنشاء قاعدة التنبيه بنجاح")).toBeVisible()

    // Verify modal closes
    await expect(page.getByRole("dialog")).not.toBeVisible()
  })

  test("should edit existing alert rule", async ({ page }) => {
    // Find first rule in the list
    const firstRule = page.locator('[data-testid="rule-row"]').first()

    if (await firstRule.isVisible()) {
      // Click edit button
      await firstRule.getByRole("button", { name: "تعديل" }).click()

      // Verify edit modal opens
      await expect(page.getByRole("dialog")).toBeVisible()
      await expect(page.getByText("تعديل قاعدة التنبيه")).toBeVisible()

      // Modify rule name
      const nameInput = page.getByLabel("اسم القاعدة")
      await nameInput.clear()
      await nameInput.fill("قاعدة محدثة")

      // Save changes
      await page.getByRole("button", { name: "حفظ التغييرات" }).click()

      // Verify success message
      await expect(page.getByText("تم تحديث قاعدة التنبيه بنجاح")).toBeVisible()
    }
  })

  test("should toggle rule activation", async ({ page }) => {
    // Find first rule with toggle switch
    const ruleToggle = page.locator('[data-testid="rule-toggle"]').first()

    if (await ruleToggle.isVisible()) {
      // Get initial state
      const initialState = await ruleToggle.isChecked()

      // Toggle the rule
      await ruleToggle.click()

      // Wait for update
      await page.waitForTimeout(1000)

      // Verify state changed
      const newState = await ruleToggle.isChecked()
      expect(newState).toBe(!initialState)

      // Verify success message
      const statusMessage = initialState
        ? "تم إلغاء تفعيل القاعدة"
        : "تم تفعيل القاعدة"
      await expect(page.getByText(statusMessage)).toBeVisible()
    }
  })

  test("should delete alert rule", async ({ page }) => {
    // Find first rule
    const firstRule = page.locator('[data-testid="rule-row"]').first()

    if (await firstRule.isVisible()) {
      // Click delete button
      await firstRule.getByRole("button", { name: "حذف" }).click()

      // Verify confirmation dialog
      await expect(page.getByText("تأكيد الحذف")).toBeVisible()
      await expect(
        page.getByText("هل أنت متأكد من حذف هذه القاعدة؟"),
      ).toBeVisible()

      // Confirm deletion
      await page.getByRole("button", { name: "حذف" }).click()

      // Verify success message
      await expect(page.getByText("تم حذف قاعدة التنبيه بنجاح")).toBeVisible()
    }
  })

  test("should validate rule form inputs", async ({ page }) => {
    // Open new rule form
    await page.getByRole("button", { name: "إضافة قاعدة جديدة" }).click()

    // Try to submit empty form
    await page.getByRole("button", { name: "حفظ القاعدة" }).click()

    // Verify validation errors
    await expect(page.getByText("اسم القاعدة مطلوب")).toBeVisible()
    await expect(page.getByText("الوصف مطلوب")).toBeVisible()
    await expect(page.getByText("يجب اختيار الأولوية")).toBeVisible()

    // Fill invalid data
    await page.getByLabel("اسم القاعدة").fill("a") // Too short
    await page.getByLabel("قالب رسالة التنبيه").fill("رسالة بدون متغيرات") // No template variables

    // Try to submit
    await page.getByRole("button", { name: "حفظ القاعدة" }).click()

    // Verify specific validation errors
    await expect(
      page.getByText("اسم القاعدة يجب أن يكون 3 أحرف على الأقل"),
    ).toBeVisible()
    await expect(
      page.getByText("يجب تضمين متغير واحد على الأقل في الرسالة"),
    ).toBeVisible()
  })

  test("should filter rules by status", async ({ page }) => {
    // Test active rules filter
    await page.getByRole("button", { name: "القواعد النشطة" }).click()

    // Verify only active rules are shown
    const activeRules = page.locator(
      '[data-testid="rule-row"][data-active="true"]',
    )
    const inactiveRules = page.locator(
      '[data-testid="rule-row"][data-active="false"]',
    )

    const activeCount = await activeRules.count()
    const inactiveCount = await inactiveRules.count()

    expect(activeCount).toBeGreaterThanOrEqual(0)
    expect(inactiveCount).toBe(0)

    // Test inactive rules filter
    await page.getByRole("button", { name: "القواعد المعطلة" }).click()

    // Wait for filter to apply
    await page.waitForTimeout(1000)
  })

  test("should search rules by name", async ({ page }) => {
    // Find search input
    const searchInput = page.getByPlaceholder("البحث في القواعد...")
    await expect(searchInput).toBeVisible()

    // Enter search query
    await searchInput.fill("مطلوبة")
    await page.waitForTimeout(1000)

    // Verify search results
    const ruleRows = page.locator('[data-testid="rule-row"]')
    const count = await ruleRows.count()

    if (count > 0) {
      // Check that visible rules contain the search term
      for (let i = 0; i < count; i++) {
        const ruleName = ruleRows.nth(i).locator('[data-testid="rule-name"]')
        const nameText = await ruleName.textContent()
        expect(nameText?.toLowerCase()).toContain("مطلوبة")
      }
    }
  })

  test("should display rule statistics", async ({ page }) => {
    // Check statistics section
    await expect(page.getByText("إحصائيات القواعد")).toBeVisible()

    // Verify statistics cards
    await expect(page.getByText("إجمالي القواعد")).toBeVisible()
    await expect(page.getByText("القواعد النشطة")).toBeVisible()
    await expect(page.getByText("التنبيهات المولدة اليوم")).toBeVisible()
    await expect(page.getByText("معدل الفعالية")).toBeVisible()

    // Verify numeric values
    const totalRulesCount = page.locator('[data-testid="total-rules-count"]')
    if (await totalRulesCount.isVisible()) {
      const countText = await totalRulesCount.textContent()
      expect(countText).toMatch(/^\d+$/)
    }
  })

  test("should handle multi-select vehicle classes", async ({ page }) => {
    // Open new rule form
    await page.getByRole("button", { name: "إضافة قاعدة جديدة" }).click()

    // Open vehicle classes dropdown
    await page.getByRole("button", { name: "اختر أنواع المركبات" }).click()

    // Select multiple vehicle classes
    await page.getByRole("option", { name: "سيارة" }).click()
    await page.getByRole("option", { name: "شاحنة" }).click()
    await page.getByRole("option", { name: "حافلة" }).click()

    // Verify selections are shown
    await expect(page.getByText("سيارة")).toBeVisible()
    await expect(page.getByText("شاحنة")).toBeVisible()
    await expect(page.getByText("حافلة")).toBeVisible()

    // Remove one selection
    await page.getByRole("button", { name: "إزالة شاحنة" }).click()

    // Verify removal
    await expect(page.getByText("شاحنة")).not.toBeVisible()
  })

  test("should test rule effectiveness", async ({ page }) => {
    // Find a rule with test button
    const testButton = page
      .getByRole("button", { name: "اختبار القاعدة" })
      .first()

    if (await testButton.isVisible()) {
      await testButton.click()

      // Verify test modal opens
      await expect(page.getByRole("dialog")).toBeVisible()
      await expect(page.getByText("اختبار فعالية القاعدة")).toBeVisible()

      // Enter test plate number
      await page.getByLabel("رقم اللوحة للاختبار").fill("39-22814")

      // Run test
      await page.getByRole("button", { name: "تشغيل الاختبار" }).click()

      // Wait for test results
      await page.waitForTimeout(2000)

      // Verify test results appear
      await expect(page.getByText("نتائج الاختبار")).toBeVisible()
    }
  })

  test("should handle rule priority colors", async ({ page }) => {
    // Check that different priorities have different visual styling
    const criticalRules = page.locator(
      '[data-testid="rule-row"][data-priority="critical"]',
    )
    const highRules = page.locator(
      '[data-testid="rule-row"][data-priority="high"]',
    )

    if ((await criticalRules.count()) > 0) {
      const criticalBadge = criticalRules
        .first()
        .locator('[data-testid="priority-badge"]')
      await expect(criticalBadge).toHaveClass(/critical/)
    }

    if ((await highRules.count()) > 0) {
      const highBadge = highRules
        .first()
        .locator('[data-testid="priority-badge"]')
      await expect(highBadge).toHaveClass(/high/)
    }
  })

  test("should export rules configuration", async ({ page }) => {
    // Find export button
    const exportButton = page.getByRole("button", { name: "تصدير القواعد" })

    if (await exportButton.isVisible()) {
      // Set up download handler
      const downloadPromise = page.waitForEvent("download")

      // Click export
      await exportButton.click()

      // Wait for download
      const download = await downloadPromise

      // Verify download
      expect(download.suggestedFilename()).toMatch(/alert-rules.*\.json$/)
    }
  })
})
