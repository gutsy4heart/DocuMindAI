import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'

const password = 'Synthetic-Workspace-2026!'
const teammate = 'reader@example.test'

async function register(page: Page, name: string, email: string) {
  await page.goto('/')
  await page.getByRole('button', { name: 'Create an account' }).click()
  await page.getByLabel('Full name').fill(name)
  await page.getByLabel('Email address').fill(email)
  await page.getByLabel('Password').fill(password)
  await page.getByRole('button', { name: 'Create account' }).click()
  await expect(page.getByLabel('Active workspace')).toBeVisible()
}

async function createWorkspace(page: Page, name: string) {
  await page.getByRole('button', { name: 'New workspace' }).click()
  const modal = page.getByRole('dialog')
  await modal.getByLabel('Workspace name').fill(name)
  await modal.getByRole('button', { name: 'Create workspace' }).click()
  await expect(page.locator('select option:checked')).toHaveText(name)
}

test('members switch workspaces, share history and keep ratings private', async ({ page, browser }) => {
  const member = await browser.newPage()
  try {
    await register(page, 'Owner', 'owner@example.test')
    await createWorkspace(page, 'Shared')
    await register(member, 'Reader', teammate)
    await createWorkspace(member, 'Personal')
    await member.getByRole('button', { name: 'Log out' }).click()
    await member.getByLabel('Email address').fill(teammate)
    await member.getByLabel('Password').fill(password)
    await member.getByRole('button', { name: 'Log in' }).click()
    await expect(member.getByLabel('Active workspace')).toContainText('Personal')

    await page.getByRole('link', { name: 'Organization', exact: true }).click()
    await page.getByLabel('Add an existing account').fill(teammate)
    await page.getByRole('button', { name: 'Add member' }).click()
    const role = page.getByLabel('Role for ' + teammate)
    await expect(role).toHaveValue('viewer')
    await member.reload()
    const picker = member.getByLabel('Active workspace')
    await picker.selectOption({ label: 'Shared' })
    await expect(member.locator('select option:checked')).toHaveText('Shared')
    await expect(member.getByRole('link', { name: 'Upload document' })).toHaveCount(0)
    await member.locator('nav a[href="#ask"]').click()
    const question = 'When does the cobalt office open?'
    await member.getByLabel('What would you like to know?').fill(question)
    await member.getByRole('button', { name: 'Ask question' }).click()
    const negative = member.getByRole('button', { name: 'Unhelpful answer' })
    await negative.click()
    await member.getByLabel('What could be better?').fill('Private note')
    await member.getByRole('button', { name: 'Cancel' }).click()
    await expect(negative).toHaveAttribute('aria-pressed', 'false')
    await negative.click()
    await member.getByLabel('What could be better?').fill('Private note')
    await member.getByRole('button', { name: 'Save feedback' }).click()
    await expect(negative).toHaveAttribute('aria-pressed', 'true')

    await picker.selectOption({ label: 'Personal' })
    await expect(member.locator('select option:checked')).toHaveText('Personal')
    await expect(member.locator('.history-item')).toHaveCount(0)
    await picker.selectOption({ label: 'Shared' })
    await member.locator('.history-item').filter({ hasText: question }).click()
    await expect(negative).toHaveAttribute('aria-pressed', 'true')

    await page.locator('nav a[href="#dashboard"]').click()
    await expect(page.locator('.stat').filter({ hasText: 'Questions asked' }).locator('strong')).toHaveText('1')
    await page.locator('nav a[href="#ask"]').click()
    await page.locator('.history-item').filter({ hasText: question }).click()
    await expect(page.getByRole('button', { name: 'Unhelpful answer' })).toHaveAttribute('aria-pressed', 'false')
    await page.locator('nav a[href="#organization"]').click()
    const updated = page.waitForResponse(response =>
      response.url().endsWith('/members/') && response.request().method() === 'POST')
    await role.selectOption('editor')
    expect((await updated).status()).toBe(200)
    await expect(role).toHaveValue('editor')
    await member.reload()
    await member.locator('nav a[href="#documents"]').click()
    await expect(member.getByRole('button', { name: 'Upload document', exact: true })).toBeVisible()

    page.once('dialog', dialog => dialog.accept())
    await page.getByRole('button', { name: 'Remove ' + teammate }).click()
    await expect(role).toHaveCount(0)
    expect((await member.request.get('/api/v1/questions/')).status()).toBe(403)
    await member.reload()
    await expect(member.locator('select option:checked')).toHaveText('Personal')
    await expect(picker).not.toContainText('Shared')
  } finally {
    await member.close()
  }
})
