// Cloudflare Pages Function: /api/config/meter-defaults
// Public read-only endpoint serving sanitized global meter defaults from Cloudflare KV.

import { METER_DEFAULTS_KV_KEY, stripPrivateMeterDefaults } from '../admin/meter-defaults.js';

function json(data, status = 200, cacheHeader = 'public, max-age=30, s-maxage=60') {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      'content-type': 'application/json; charset=utf-8',
      'cache-control': cacheHeader,
      'access-control-allow-origin': '*',
    },
  });
}

export async function onRequestGet(context) {
  const { env } = context;
  if (!env || !env.ab_test) {
    return json({ ok: true, source: 'default', config: null }, 200, 'no-store');
  }

  try {
    const raw = await env.ab_test.get(METER_DEFAULTS_KV_KEY, { cacheTtl: 60 });
    if (!raw) {
      return json({ ok: true, source: 'default', config: null });
    }
    const parsed = JSON.parse(raw);
    return json({
      ok: true,
      source: 'kv',
      config: stripPrivateMeterDefaults(parsed),
    });
  } catch (err) {
    return json({ ok: true, source: 'fallback', config: null }, 200, 'no-store');
  }
}

export function onRequestOptions() {
  return new Response(null, {
    status: 204,
    headers: {
      'access-control-allow-origin': '*',
      'access-control-allow-methods': 'GET, OPTIONS',
    },
  });
}
