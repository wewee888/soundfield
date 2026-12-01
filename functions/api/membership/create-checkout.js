import { detectSpider } from '../../_spider.js';

function isAllowedOrigin(originHeader) {
  if (!originHeader) return true;
  try {
    const hostname = new URL(originHeader).hostname.toLowerCase();
    return (
      hostname === 'soundtest.pro' ||
      hostname === 'www.soundtest.pro' ||
      hostname === 'localhost' ||
      hostname === '127.0.0.1' ||
      hostname.endsWith('.soundtest.pro') ||
      hostname.endsWith('.soundtest-pro.pages.dev')
    );
  } catch (_) {
    return false;
  }
}

// Creem.io checkout URL builder. Redirects to Creem checkout pages with buyer email and tracking.
const PLAN_URL_ENV = {
  single: 'CREEM_URL_SINGLE',
  pro: 'CREEM_URL_PRO_MONTHLY',
  team: 'CREEM_URL_PRO_YEARLY',
  lifetime: 'CREEM_URL_LIFETIME',
};

const DEFAULT_URLS = {
  single: 'https://www.creem.io/payment/prod_2Xc2ichF1Xk2mmzrhBxyYC',
  pro: 'https://www.creem.io/payment/prod_4jTdMPIau4Pzn1HKHPW9NQ',
  team: 'https://www.creem.io/payment/prod_18imyd506sx0xFOcMiqB2c',
  lifetime: 'https://www.creem.io/payment/prod_18nHbuAQNpc4n334rM9hGV',
};

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      'content-type': 'application/json; charset=utf-8',
      'cache-control': 'no-store',
    },
  });
}

async function readBody(request) {
  try {
    return await request.json();
  } catch (e) {
    return {};
  }
}

export async function onRequestPost(context) {
  const { request, env } = context;
  const userAgent = request.headers.get('user-agent') || '';
  const clientIp =
    request.headers.get('cf-connecting-ip') ||
    request.headers.get('x-real-ip') ||
    request.headers.get('x-forwarded-for')?.split(',')[0]?.trim() ||
    '';

  if (detectSpider(userAgent, clientIp)) {
    return json({ ok: false, error: 'bot_blocked' }, 403);
  }

  const originHeader = request.headers.get('origin');
  if (originHeader && !isAllowedOrigin(originHeader)) {
    return json({ ok: false, error: 'invalid_origin', message: 'Forbidden origin.' }, 403);
  }

  const body = await readBody(request);
  let plan = String(body.plan || '').toLowerCase();
  if (plan === 'yearly') plan = 'team';
  if (plan === 'monthly') plan = 'pro';
  const email = String(body.email || '').trim().toLowerCase();
  const source = String(body.source || 'soundtest-pro-web');

  if (!['single', 'pro', 'team', 'lifetime'].includes(plan)) {
    return json({ error: 'invalid_plan' }, 400);
  }
  if (email && !email.includes('@')) {
    return json({ error: 'invalid_email' }, 400);
  }

  const envKey = PLAN_URL_ENV[plan];
  const baseUrl = String(
    env[envKey] ||
    (plan === 'pro' && env.GUMROAD_URL_PRO_MONTHLY) ||
    (plan === 'team' && env.GUMROAD_URL_PRO_YEARLY) ||
    (plan === 'lifetime' && env.GUMROAD_URL_LIFETIME) ||
    DEFAULT_URLS[plan] || ''
  );
  if (!baseUrl) {
    return json({ error: 'billing_not_configured' }, 503);
  }

  // Append buyer email + tracking params (Gumroad will prefill checkout)
  let checkoutUrl = baseUrl;
  try {
    const u = new URL(baseUrl);
    if (email) u.searchParams.set('email', email);
    u.searchParams.set('source', source);
    u.searchParams.set('plan', plan);
    checkoutUrl = u.toString();
  } catch (e) {
    // Bad URL in env — fall back to plain baseUrl
  }

  // Record order checkout creation in KV for funnel tracking
  if (env.ab_test) {
    const creemOrderId = `creem_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
    const planFees = { single: '1.99', pro: '4.99', team: '24.99', lifetime: '79.99' };
    try {
      await env.ab_test.put(
        `order:${creemOrderId}`,
        JSON.stringify({
          order_id: creemOrderId,
          plan,
          fee: planFees[plan] || '4.99',
          currency: 'USD',
          provider: 'creem',
          status: 'pending',
          email,
          checkout_url: checkoutUrl,
          created_at: new Date().toISOString(),
        }),
        { expirationTtl: 86400 * 30 }
      );

      // Record event in user's browsing journey
      if (email && email.includes('@')) {
        try {
          const rawHistory = await env.ab_test.get(`history:${email}`);
          let history = [];
          if (rawHistory) {
            try { history = JSON.parse(rawHistory); } catch (_) {}
          }
          if (!Array.isArray(history)) history = [];
          history.unshift({
            timestamp: new Date().toISOString(),
            action: 'checkout_open',
            actionLabel: `发起 ${plan.toUpperCase()} 订单支付`,
            page: '/checkout',
            title: `跳转 Creem 收银台 ($${planFees[plan] || '4.99'})`,
            orderId: creemOrderId,
            plan,
            ip: request.headers.get('cf-connecting-ip') || request.headers.get('x-real-ip') || 'Unknown',
            country: request.cf?.country || 'US',
          });
          if (history.length > 50) history = history.slice(0, 50);
          await env.ab_test.put(`history:${email}`, JSON.stringify(history), { expirationTtl: 90 * 86400 });
        } catch (_) {}
      }
    } catch (_) {}
  }

  return json({ ok: true, plan, order_id: `creem_${Date.now()}`, checkoutUrl });
}

export function onRequestGet() {
  return new Response(
    JSON.stringify({ error: 'method_not_allowed', message: 'POST {plan,email} only' }),
    {
      status: 405,
      headers: {
        'content-type': 'application/json; charset=utf-8',
        'cache-control': 'no-store',
        allow: 'POST',
      },
    },
  );
}

export function onRequestOptions() {
  return new Response(null, {
    status: 204,
    headers: {
      'access-control-allow-origin': '*',
      'access-control-allow-methods': 'POST, OPTIONS',
      'access-control-allow-headers': 'content-type',
    },
  });
}