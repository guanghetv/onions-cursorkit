#!/usr/bin/env node

import { execFileSync } from 'node:child_process';
import process from 'node:process';
import { loadLocalConfig } from './local_config.mjs';

loadLocalConfig();
const APP_ID = process.env.AGC_APP_ID || '5765880207854782639';
const API_ORIGIN = process.env.AGC_API_ORIGIN || 'https://connect-api.cloud.huawei.com';

function keychain(service) {
  try {
    const args = ['find-generic-password', '-s', service];
    if (process.env.USER) args.push('-a', process.env.USER);
    args.push('-w');
    return execFileSync('security', args, {
      encoding: 'utf-8',
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim();
  } catch (_) {
    return '';
  }
}

async function requestJson(label, url, options) {
  const response = await fetch(url, options);
  const text = await response.text();
  let body;
  try {
    body = JSON.parse(text);
  } catch (_) {
    const contentType = response.headers.get('content-type') || 'unknown';
    const requestId =
      response.headers.get('x-request-id') ||
      response.headers.get('x-huawei-request-id') ||
      response.headers.get('trace-id') ||
      'unavailable';
    const preview = text
      .slice(0, 300)
      .replace(/[A-Za-z0-9._~-]{16,}/g, '<redacted>')
      .replace(/\s+/g, ' ')
      .trim();
    throw new Error(
      `${label} returned non-JSON response (HTTP ${response.status}, content-type ${contentType}, request-id ${requestId}, body ${preview || '<empty>'})`,
    );
  }
  if (!response.ok) {
    throw new Error(`${label} failed (HTTP ${response.status}): ${body?.ret?.msg || body?.message || 'unknown error'}`);
  }
  return body;
}

async function main() {
  const clientId = process.env.AGC_CLIENT_ID || keychain('YCMathHarmony AGC Client ID');
  const clientSecret = process.env.AGC_CLIENT_SECRET || keychain('YCMathHarmony AGC Client Secret');
  if (!clientId || !clientSecret) {
    throw new Error(
      "Configure AGC_CLIENT_ID/AGC_CLIENT_SECRET or Keychain services 'YCMathHarmony AGC Client ID' and 'YCMathHarmony AGC Client Secret'",
    );
  }
  const tokenBody = await requestJson('AGC token API', `${API_ORIGIN}/api/oauth2/v1/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      grant_type: 'client_credentials',
      client_id: clientId,
      client_secret: clientSecret,
    }),
  });
  const token = tokenBody.access_token;
  if (!token) throw new Error('AGC token response has no access_token');

  const appInfoBody = await requestJson(
    'AGC app-info API',
    `${API_ORIGIN}/api/publish/v3/app-info?appId=${encodeURIComponent(APP_ID)}&releaseType=1`,
    {
      method: 'GET',
      headers: {
        Authorization: `Bearer ${token}`,
        client_id: clientId,
      },
    },
  );

  if (appInfoBody?.ret?.code !== 0 || !appInfoBody.appInfo) {
    throw new Error(`AGC app-info API returned invalid payload: ${appInfoBody?.ret?.msg || 'unknown error'}`);
  }

  const latest = {
    versionName: appInfoBody.appInfo.onShelfVersionNumber,
    versionCode: Number(appInfoBody.appInfo.onShelfVersionCode || 0),
    versionId: appInfoBody.appInfo.onShelfVersionId,
  };
  if (!latest.versionName) {
    throw new Error('AGC app-info API returned no on-shelf commercial version');
  }

  process.stdout.write(
    JSON.stringify(
      {
        appId: APP_ID,
        versionName: latest.versionName,
        versionCode: latest.versionCode,
        versionId: latest.versionId,
      },
      null,
      2,
    ),
  );
}

main().catch((error) => {
  console.error(`ERROR: ${error.message}`);
  process.exit(1);
});
