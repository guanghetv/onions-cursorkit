import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const ALLOWED_KEYS = new Set([
  'FEISHU_ITERATION_BUG_WEBHOOK',
  'GITLAB_TOKEN',
  'GITLAB_HOST',
  'GITLAB_SCHEME',
  'ITERATION_BUG_VERIFY_COMMAND',
]);

export function loadLocalConfig(
  file = process.env.ITERATION_BUG_CONFIG ||
    path.join(os.homedir(), '.config', 'ycmath-harmony', 'iteration-bug-fix.env'),
) {
  if (!fs.existsSync(file)) return {};
  const mode = fs.statSync(file).mode & 0o777;
  if ((mode & 0o077) !== 0) {
    throw new Error(`credential file must use mode 600: ${file}`);
  }
  const loaded = {};
  for (const sourceLine of fs.readFileSync(file, 'utf8').split(/\r?\n/)) {
    const line = sourceLine.trim();
    if (!line || line.startsWith('#') || !line.includes('=')) continue;
    const separator = line.indexOf('=');
    const key = line.slice(0, separator).trim();
    if (!ALLOWED_KEYS.has(key)) continue;
    let value = line.slice(separator + 1).trim();
    if (
      value.length >= 2 &&
      ((value.startsWith('"') && value.endsWith('"')) ||
        (value.startsWith("'") && value.endsWith("'")))
    ) {
      value = value.slice(1, -1);
    }
    loaded[key] = value;
    if (!process.env[key]) process.env[key] = value;
  }
  return loaded;
}
