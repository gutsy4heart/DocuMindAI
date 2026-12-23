import { defineConfig } from '@playwright/test'

const baseURL = process.env.WORKSPACE_URL
if (!baseURL) throw new Error('Run make test-workspace to create the disposable database.')

export default defineConfig({
  testMatch: '**/workspace.flow.ts',
  use: { baseURL },
})
