// Render a self-contained Feishu HTML block in a fresh, offline browser context.
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

function loadBrowser() {
  const bundled = path.join(os.homedir(), '.cache', 'codex-runtimes', 'codex-primary-runtime', 'dependencies', 'node');
  for (const base of [process.cwd(), bundled]) {
    try {
      return require(require.resolve('playwright', {paths: [base]})).chromium;
    } catch (error) {
      if (error.code !== 'MODULE_NOT_FOUND') throw error;
    }
  }
  throw new Error('未找到 Playwright，请从实际原型取得可见文案后使用 --observed');
}

async function readView(context, html, state) {
  const page = await context.newPage();
  try {
    page.setDefaultTimeout(3000);
    await page.setContent(html, {waitUntil: 'load'});
    if (state !== '默认') {
      const choices = page.getByRole('button', {name: state, exact: true})
        .or(page.getByRole('tab', {name: state, exact: true}));
      await choices.click();
    }
    const dialog = await page.waitForFunction(() => {
      const candidates = document.querySelectorAll('dialog, [role="dialog"], [role="alertdialog"]');
      const visible = Array.from(candidates).filter(node => {
        const rect = node.getBoundingClientRect();
        return node.checkVisibility({checkVisibilityCSS: true, checkOpacity: true})
          && rect.width > 0 && rect.height > 0 && rect.bottom > 0 && rect.right > 0
          && rect.top < innerHeight && rect.left < innerWidth;
      });
      return visible.length === 1 ? visible[0] : false;
    });
    return await dialog.evaluate(element => {
      // innerText follows the rendered layout. Remove controls only in this
      // disposable page to compare their labels separately from the body.
      for (const child of element.querySelectorAll('*')) {
        if (getComputedStyle(child).opacity === '0') child.style.display = 'none';
      }
      const controls = element.querySelectorAll('button, [role="button"], input[type="button"], input[type="submit"]');
      const buttons = [];
      for (const control of controls) {
        if (control.checkVisibility({checkVisibilityCSS: true, checkOpacity: true})) {
          const label = (control.innerText || control.value || '').trim();
          if (label) buttons.push(label);
        }
        control.style.display = 'none';
      }
      const lines = element.innerText.split(/\n+/).map(line => line.trim()).filter(Boolean);
      return {lines, buttons};
    });
  } catch (error) {
    return {error: '未读到该状态的唯一可见弹窗，请打开对应原型核对（' + error.message.split('\n')[0] + '）'};
  } finally {
    await page.close();
  }
}

async function main() {
  const request = JSON.parse(fs.readFileSync(0, 'utf8'));
  const chromium = loadBrowser();
  const options = {headless: true, timeout: 10000};
  if (process.env.PRD_CHROME) options.executablePath = process.env.PRD_CHROME;
  else if (!fs.existsSync(chromium.executablePath())) options.channel = 'chrome';
  const browser = await chromium.launch(options);
  try {
    const context = await browser.newContext({offline: true, serviceWorkers: 'block'});
    await context.route('**/*', route => route.abort());
    const result = Object.create(null);
    for (const state of request.states) result[state] = await readView(context, request.html, state);
    process.stdout.write(JSON.stringify(result));
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  console.error('原型浏览器未完成回读。' + error.message.split('\n')[0]);
  process.exitCode = 1;
});
