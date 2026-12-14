// Cloudflare Pages Function: /api/stats
// Returns aggregated lifetime click count for the stats dashboard

export async function onRequestGet(context) {
  const { env } = context;
  const result = {
    updated_at: new Date().toISOString(),
    lifetime_total: 0,
  };
  if (!env.ab_test) {
    return new Response(JSON.stringify({ error: 'KV not bound' }, null, 2), {
      status: 503,
      headers: { 'Content-Type': 'application/json' },
    });
  }
  try {
    result.lifetime_total = parseInt((await env.ab_test.get('lifetime:total', { cacheTtl: 60 })) || '0', 10);
  } catch (e) {
    console.error('KV read failed', e);
    return new Response(JSON.stringify({ error: 'KV read failed', detail: String(e) }, null, 2), {
      status: 500,
      headers: { 'Content-Type': 'application/json' },
    });
  }
  return new Response(JSON.stringify(result, null, 2), {
    status: 200,
    headers: {
      'Content-Type': 'application/json',
      'Access-Control-Allow-Origin': '*',
      'Cache-Control': 'public, max-age=30, s-maxage=60',
    },
  });
}

export async function onRequestOptions() {
  return new Response(null, {
    status: 204,
    headers: {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'GET, OPTIONS',
    },
  });
}
