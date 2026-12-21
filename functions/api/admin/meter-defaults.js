// Cloudflare Pages Function: /api/admin/meter-defaults
// Authenticated admin endpoint to read & persist global sound meter defaults in Cloudflare KV.

import { verifyAdminRequest } from './_auth.js';

export const METER_DEFAULTS_KV_KEY = 'config:meter_defaults';
export const CURRENT_CALIBRATION_BASELINE = 'device-preset-v16';

const ALLOWED_WEIGHTINGS = new Set(['A', 'C', 'Z']);
const ALLOWED_TIME_WEIGHTS = new Set(['F', 'S']);
const ALLOWED_TEMPLATES = new Set(['complaint', 'neighbor', 'construction', 'workplace', 'general']);
const DEVICE_PRESET_KEYS = [
  'ios-browser',
  'android-browser',
  'tablet-browser',
  'desktop-browser',
  'laptop-internal-mic',
];

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      'content-type': 'application/json; charset=utf-8',
      'cache-control': 'no-store, no-cache, must-revalidate',
      'access-control-allow-origin': '*',
    },
  });
}

function clampNum(value, min, max, fallback) {
  const n = Number(value);
  if (!Number.isFinite(n)) return fallback;
  return Math.min(max, Math.max(min, Math.round(n * 10) / 10));
}

export function sanitizeMeterDefaults(input, existing = null, updatedBy = 'admin') {
  const src = input && typeof input === 'object' ? input : {};
  const prev = existing && typeof existing === 'object' ? existing : {};
  const prevPresets = prev.devicePresets && typeof prev.devicePresets === 'object' ? prev.devicePresets : {};
  const srcPresets = src.devicePresets && typeof src.devicePresets === 'object' ? src.devicePresets : {};

  const devicePresets = {
    'ios-browser': clampNum(srcPresets['ios-browser'], -35, 45, clampNum(prevPresets['ios-browser'], -35, 45, 14.5)),
    'android-browser': clampNum(srcPresets['android-browser'], -35, 45, clampNum(prevPresets['android-browser'], -35, 45, -8.5)),
    'tablet-browser': clampNum(srcPresets['tablet-browser'], -35, 45, clampNum(prevPresets['tablet-browser'], -35, 45, 4.5)),
    'desktop-browser': clampNum(srcPresets['desktop-browser'], -35, 45, clampNum(prevPresets['desktop-browser'], -35, 45, -5.5)),
    'laptop-internal-mic': clampNum(srcPresets['laptop-internal-mic'], 0, 50, clampNum(prevPresets['laptop-internal-mic'], 0, 50, 38.0)),
  };

  for (const key of DEVICE_PRESET_KEYS) {
    if (!Number.isFinite(devicePresets[key])) {
      devicePresets[key] = 0;
    }
  }

  const weighting = ALLOWED_WEIGHTINGS.has(String(src.weighting || '').toUpperCase())
    ? String(src.weighting).toUpperCase()
    : (ALLOWED_WEIGHTINGS.has(String(prev.weighting || '').toUpperCase()) ? String(prev.weighting).toUpperCase() : 'A');

  const timeWeight = ALLOWED_TIME_WEIGHTS.has(String(src.timeWeight || '').toUpperCase())
    ? String(src.timeWeight).toUpperCase()
    : (ALLOWED_TIME_WEIGHTS.has(String(prev.timeWeight || '').toUpperCase()) ? String(prev.timeWeight).toUpperCase() : 'F');

  const reportTemplate = typeof src.reportTemplate === 'string' && src.reportTemplate.trim()
    ? (ALLOWED_TEMPLATES.has(src.reportTemplate.trim()) ? src.reportTemplate.trim() : src.reportTemplate.trim().slice(0, 40))
    : (prev.reportTemplate || 'complaint');

  const rawLang = typeof src.defaultLanguage === 'string' ? src.defaultLanguage.trim().slice(0, 16) : '';
  const defaultLanguage = rawLang || prev.defaultLanguage || 'auto';

  const prevVersion = Number.isFinite(Number(prev.presetVersion)) ? Number(prev.presetVersion) : 0;

  return {
    weighting,
    timeWeight,
    calOffset: clampNum(src.calOffset, -35, 45, clampNum(prev.calOffset, -35, 45, 0.0)),
    calibrationBaseline: CURRENT_CALIBRATION_BASELINE,
    devicePresets,
    micGainDb: clampNum(src.micGainDb, 0, 36, clampNum(prev.micGainDb, 0, 36, 2)),
    smoothing: Math.round(clampNum(src.smoothing, 1, 9, clampNum(prev.smoothing, 1, 9, 1))),
    alertTh: Math.round(clampNum(src.alertTh, 20, 120, clampNum(prev.alertTh, 20, 120, 60))),
    alertsOn: typeof src.alertsOn === 'boolean' ? src.alertsOn : (typeof prev.alertsOn === 'boolean' ? prev.alertsOn : true),
    autoDayNightMode: typeof src.autoDayNightMode === 'boolean' ? src.autoDayNightMode : Boolean(prev.autoDayNightMode),
    dayThresholdDb: Math.round(clampNum(src.dayThresholdDb, 20, 120, clampNum(prev.dayThresholdDb, 20, 120, 55))),
    nightThresholdDb: Math.round(clampNum(src.nightThresholdDb, 20, 120, clampNum(prev.nightThresholdDb, 20, 120, 45))),
    sustainedAlertMinSeconds: Math.round(clampNum(src.sustainedAlertMinSeconds, 5, 600, clampNum(prev.sustainedAlertMinSeconds, 5, 600, 30))),
    defaultLanguage,
    reportTemplate,
    autoRecMinSeconds: Math.round(clampNum(src.autoRecMinSeconds, 1, 60, clampNum(prev.autoRecMinSeconds, 1, 60, 3))),
    autoRecAfterStopSeconds: Math.round(clampNum(src.autoRecAfterStopSeconds, 1, 120, clampNum(prev.autoRecAfterStopSeconds, 1, 120, 10))),
    longRunPowerSaver: typeof src.longRunPowerSaver === 'boolean' ? src.longRunPowerSaver : (typeof prev.longRunPowerSaver === 'boolean' ? prev.longRunPowerSaver : true),
    baiduKey: typeof src.baiduKey === 'string' ? src.baiduKey.trim().slice(0, 128) : (prev.baiduKey || ''),
    amapKey: typeof src.amapKey === 'string' ? src.amapKey.trim().slice(0, 128) : (prev.amapKey || ''),
    googleMapsKey: typeof src.googleMapsKey === 'string' ? src.googleMapsKey.trim().slice(0, 128) : (prev.googleMapsKey || ''),
    presetVersion: prevVersion + 1,
    updatedAt: new Date().toISOString(),
    updatedBy: String(updatedBy || 'admin').slice(0, 120),
  };
}

export function stripPrivateMeterDefaults(cfg) {
  if (!cfg || typeof cfg !== 'object') return null;
  const {
    amapKey: _amap,
    googleMapsKey: _google,
    updatedBy: _updatedBy,
    ...publicCfg
  } = cfg;
  return publicCfg;
}

export async function onRequestGet(context) {
  const { request, env } = context;
  const auth = await verifyAdminRequest(request, env);
  if (!auth.ok) {
    return json({ ok: false, error: 'unauthorized', message: 'Admin authentication required' }, 401);
  }

  if (!env || !env.ab_test) {
    return json({ ok: false, error: 'kv_unavailable', message: 'KV binding not available' }, 503);
  }

  try {
    const raw = await env.ab_test.get(METER_DEFAULTS_KV_KEY);
    const config = raw ? JSON.parse(raw) : null;
    return json({ ok: true, source: config ? 'kv' : 'default', config });
  } catch (err) {
    return json({ ok: false, error: 'read_failed', message: String(err?.message || err) }, 500);
  }
}

export async function onRequestPost(context) {
  const { request, env } = context;
  const auth = await verifyAdminRequest(request, env);
  if (!auth.ok) {
    return json({ ok: false, error: 'unauthorized', message: 'Admin authentication required' }, 401);
  }

  if (!env || !env.ab_test) {
    return json({ ok: false, error: 'kv_unavailable', message: 'KV binding not available' }, 503);
  }

  let body;
  try {
    body = await request.json();
  } catch (_) {
    return json({ ok: false, error: 'invalid_json', message: 'Request body must be valid JSON' }, 400);
  }

  try {
    const prevRaw = await env.ab_test.get(METER_DEFAULTS_KV_KEY);
    let existing = null;
    if (prevRaw) {
      try { existing = JSON.parse(prevRaw); } catch (_) {}
    }

    const cleanConfig = sanitizeMeterDefaults(body, existing, auth.email || 'admin');
    await env.ab_test.put(METER_DEFAULTS_KV_KEY, JSON.stringify(cleanConfig));
    return json({ ok: true, source: 'kv', config: cleanConfig });
  } catch (err) {
    return json({ ok: false, error: 'write_failed', message: String(err?.message || err) }, 500);
  }
}

export function onRequestOptions() {
  return new Response(null, {
    status: 204,
    headers: {
      'access-control-allow-origin': '*',
      'access-control-allow-methods': 'GET, POST, OPTIONS',
      'access-control-allow-headers': 'content-type, authorization, x-admin-token, x-admin-email, x-session-token',
    },
  });
}
