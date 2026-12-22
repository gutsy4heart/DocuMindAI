import { expect, test } from '@playwright/test'

test('demo agreement answer links to the active source revision', async ({ page }) => {
  await page.goto('http://localhost:8080')
  await page.getByRole('button', { name: 'Explore demo workspace' }).click()
  await expect(page.getByLabel('Active workspace')).toContainText('Northstar Demo')
  await page.locator('nav a[href="#ask"]').click()
  await page.getByText('Search all documents').click()
  await page.getByRole('checkbox', { name: 'Service Agreement v1' }).check()
  await page.getByText('Selected documents (1)').click()
  await page.getByLabel('What would you like to know?').fill('What is the renewal notice deadline?')
  await page.getByRole('button', { name: 'Ask question' }).click()
  await expect(page.locator('.answer-text')).toContainText('28 September 2027')
  const citation = page.locator('.citation').first()
  await expect(citation).toContainText('Version 2')
  const source = await citation.getAttribute('href')
  expect(source).toMatch(/^\/api\/v1\/documents\/[\w-]+\/versions\/2\/download\/$/)
  const response = await page.request.get(new URL(source!, page.url()).href)
  expect(response.status()).toBe(200)
  expect(await response.text()).toContain('28 September 2027')
})

test('saved source selection survives reload and scopes the question', async ({ page }) => {
  const name = 'Renewals ' + Date.now()
  await page.goto('http://localhost:8080')
  await page.getByRole('button', { name: 'Explore demo workspace' }).click()
  await page.locator('nav a[href="#ask"]').click()
  await page.getByText('Search all documents').click()
  const agreement = page.getByRole('checkbox', { name: 'Service Agreement v1' })
  await agreement.check()
  await page.getByLabel('Collection name').fill(name)
  await page.getByRole('button', { name: 'Save collection' }).click()
  const saved = page.getByRole('button', { name: name + ' (1)', exact: true })
  await expect(saved).toBeVisible()
  await page.reload()
  await page.getByText('Search all documents').click()
  await saved.click()
  await expect(agreement).toBeChecked()
  await page.getByLabel('What would you like to know?').fill('What is the renewal notice deadline?')
  const request = page.waitForRequest('**/api/v1/ask/')
  await page.getByRole('button', { name: 'Ask question' }).click()
  const streamed = await request
  expect(streamed.postDataJSON().document_ids).toHaveLength(1)
  const response = await streamed.response()
  expect(response?.headers()['content-type']).toContain('application/x-ndjson')
  const events = (await response!.text()).trim().split('\n').map(line => JSON.parse(line))
  expect(events[0].status).toBe('searching')
  expect(events[1].draft).toContain('28 September 2027')
  expect(events.at(-1).result.citations).toHaveLength(1)
  await expect(page.locator('.answer-text')).toContainText('28 September 2027')
  page.once('dialog', dialog => dialog.accept())
  await page.getByRole('button', { name: 'Delete collection ' + name }).click()
  await expect(saved).toHaveCount(0)
})

test('upload, index, cite and remove a new document', async ({ page }) => {
  const title = 'Dispatch-' + crypto.randomUUID()
  const content = 'The sapphire dispatch deadline is 17 April 2032.'
  await page.goto('http://localhost:8080')
  await page.getByRole('button', { name: 'Explore demo workspace' }).click()
  const documents = page.locator('nav a[href="#documents"]')
  await documents.click()
  const uploaded = page.waitForResponse(response =>
    response.url().endsWith('/api/v1/documents/') && response.request().method() === 'POST')
  await page.getByLabel('Upload document file').setInputFiles({
    name: title + '.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from(content + '\n\n' + title),
  })
  const response = await uploaded
  expect(response.status()).toBe(201)
  const { id } = await response.json()
  const row = page.getByRole('row').filter({ hasText: title })
  try {
    await expect(row).toContainText('Ready', { timeout: 20_000 })
    await page.locator('nav a[href="#ask"]').click()
    await page.getByText('Search all documents').click()
    await page.getByRole('checkbox', { name: title }).check()
    await page.getByText('Selected documents (1)').click()
    await page.getByLabel('What would you like to know?').fill('What is the sapphire dispatch deadline?')
    await page.getByRole('button', { name: 'Ask question' }).click()
    await expect(page.locator('.answer-text')).toContainText('17 April 2032')
    await expect(page.locator('.citation').first()).toHaveAttribute(
      'href', `/api/v1/documents/${id}/versions/1/download/`)
  } finally {
    await documents.click()
    await page.getByRole('button', { name: 'Open ' + title }).click()
    page.once('dialog', dialog => dialog.accept())
    const removed = page.waitForResponse(r =>
      r.url().endsWith(`/api/v1/documents/${id}/`) && r.request().method() === 'DELETE')
    await page.getByRole('button', { name: 'Delete', exact: true }).click()
    expect((await removed).status()).toBe(204)
    await expect(row).toHaveCount(0)
  }
})
