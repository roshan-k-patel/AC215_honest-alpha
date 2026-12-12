const { defineConfig } = require('@playwright/test');
module.exports = defineConfig({
  testDir: './tests/e2e', outputDir: './test-results/browser', workers: 1, timeout: 120000,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: { baseURL: process.env.MS4_BASE_URL || 'http://127.0.0.1:18770',
    extraHTTPHeaders: process.env.OPERATOR_TOKEN_FILE ? {Authorization: `Bearer ${require('node:fs').readFileSync(process.env.OPERATOR_TOKEN_FILE,'utf8').trim()}`} : {},
    trace: 'retain-on-failure', screenshot: 'only-on-failure', viewport: {width: 1440, height: 1000} }
});
