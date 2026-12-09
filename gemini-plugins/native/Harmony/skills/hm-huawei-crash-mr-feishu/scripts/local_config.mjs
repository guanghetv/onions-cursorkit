import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

function parseValue(raw) {
  const value = raw.trim();
  if (value.length >= 2 && value.startsWith("'") && value.endsWith("'")) {
    return value.slice(1, -1);
  }
  if (value.length >= 2 && value.startsWith('"') && value.endsWith('"')) {
    return value
      .slice(1, -1)
      .replace(/\\n/g, '\n')
      .replace(/\\r/g, '\r')
      .replace(/\\t/g, '\t')
      .replace(/\\"/g, '"')
      .replace(/\\\\/g, '\\');
  }
  return value;
}

export function loadLocalConfig() {
  const configFile =
    process.env.HUAWEI_CRASH_CONFIG ||
    path.join(os.homedir(), '.config/ycmath-harmony/huawei-crash.env');
  if (!fs.existsSync(configFile)) return null;

  const mode = fs.statSync(configFile).mode & 0o777;
  if ((mode & 0o077) !== 0) {
    throw new Error(
      `credential file must not be accessible by group/others: ${configFile} (mode ${mode.toString(8)})`,
    );
  }

  const content = fs.readFileSync(configFile, 'utf-8');
  for (const line of content.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith('#')) continue;
    const index = trimmed.indexOf('=');
    if (index <= 0) continue;
    const key = trimmed.slice(0, index).trim();
    if (!/^[A-Z_][A-Z0-9_]*$/.test(key)) continue;
    if (process.env[key]) continue;
    process.env[key] = parseValue(trimmed.slice(index + 1));
  }
  return configFile;
}
