// Cloudflare Pages Function: /api/admin/daily-digest
// Unified Ops Hub SiteDigest endpoint for soundtest.pro.
// Strictly read-only, non-cacheable, Bearer OPS_DIGEST_TOKEN or existing Admin Auth protected.

import { verifyAdminRequest } from './_auth.js';

const SITE = 'soundtest.pro';
const SITE_NAME = 'SoundTest Pro';
const SITE_URL = 'https://soundtest.pro';
const ADMIN_URL = 'https://soundtest.pro/admin.html';

const PRIVATE_HEADERS = {
  'content-type': 'application/json; charset=utf-8',
  'cache-control': 'private, no-store, max-age=0',
};

function jsonResponse(body, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: PRIVATE_HEADERS });
}

function toIsoSafe(raw) {
  if (!raw) return '';
  const s = String(raw).trim();
  const normalized = s.includes('T') || s.endsWith('Z') ? s : `${s.replace(' ', 'T')}Z`;
  const d = new Date(normalized);
  return Number.isNaN(d.getTime()) ? s : d.toISOString();
}

async function batchFetchKV(kv, keys, batchSize = 25) {
  const results = [];
  for (let i = 0; i < keys.length; i += batchSize) {
    const chunk = keys.slice(i, i + batchSize);
    const chunkResults = await Promise.all(
      chunk.map(async (keyObj) => {
        try {
          const raw = await kv.get(keyObj.name);
          return { key: keyObj.name, raw };
        } catch (_) {
          return { key: keyObj.name, raw: null };
        }
      })
    );
    results.push(...chunkResults);
  }
  return results;
}

async function authorizeRequest(request, env) {
  const authHeader = request.headers.get('authorization') || '';
  const bearer = authHeader.replace(/^Bearer\s+/i, '').trim();
  const customHeader = (request.headers.get('x-admin-token') || '').trim();
  const incoming = bearer || customHeader;
  const opsToken = String(env?.OPS_DIGEST_TOKEN || '').trim();

  if (opsToken && incoming && incoming === opsToken) {
    return true;
  }

  const auth = await verifyAdminRequest(request, env);
  return Boolean(auth && auth.ok);
}

export async function onRequestGet(context) {
  const { request, env } = context;

  const authed = await authorizeRequest(request, env);
  if (!authed) {
    return jsonResponse({ error: 'Unauthorized' }, 401);
  }

  const url = new URL(request.url);
  const rawHours = Number(url.searchParams.get('hours') || '24');
  const hours = Math.max(1, Math.min(168, Number.isFinite(rawHours) ? Math.floor(rawHours) : 24));
  const sinceMs = Date.now() - hours * 3600 * 1000;

  if (!env || !env.ab_test) {
    return jsonResponse({
      site: SITE,
      siteName: SITE_NAME,
      siteUrl: SITE_URL,
      adminUrl: ADMIN_URL,
      status: 'error',
      error: 'KV namespace ab_test not bound',
      generatedAt: new Date().toISOString(),
      hours,
      counts: { p0: 0, p1: 0 },
      metrics: {
        pv24h: null,
        uv24h: null,
        trafficSource: 'kv_analytics',
        newUsers24h: 0,
        newQuestions24h: 0,
        newLeads24h: 0,
        pendingInbox: 0,
        pendingCorrections: 0,
        newOrders24h: 0,
        revenue24h: 0,
        currency: 'CNY',
        filteredSpam: 0,
        anomalies24h: 0,
      },
      items: [],
    }, 500);
  }

  try {
    const days = Math.max(1, Math.min(7, Math.ceil(hours / 24)));
    const dayKeys = [];
    for (let i = 0; i < days; i++) {
      dayKeys.push(new Date(Date.now() - i * 86400000).toISOString().slice(0, 10));
    }

    const [orderList, userList, dailyIndexRaw, ...trafficRaws] = await Promise.all([
      env.ab_test.list({ prefix: 'order:', limit: 1000 }),
      env.ab_test.list({ prefix: 'user:', limit: 1000 }),
      env.ab_test.get('analytics:daily_index').catch(() => null),
      ...dayKeys.flatMap((d) => [
        env.ab_test.get(`analytics:pv:${d}`).catch(() => '0'),
        env.ab_test.get(`analytics:uv:${d}`).catch(() => '0'),
      ]),
    ]);

    let dailyIndex = {};
    if (dailyIndexRaw) {
      try {
        const parsed = JSON.parse(dailyIndexRaw);
        if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) dailyIndex = parsed;
      } catch (_) {}
    }

    let pv24h = 0;
    let uv24h = 0;
    for (let i = 0; i < dayKeys.length; i++) {
      const d = dayKeys[i];
      const rawPv = parseInt(trafficRaws[i * 2] || '0', 10) || 0;
      const rawUv = parseInt(trafficRaws[i * 2 + 1] || '0', 10) || 0;
      const idxPv = Number(dailyIndex[d]?.pv || 0);
      const idxUv = Number(dailyIndex[d]?.uv || 0);
      pv24h += Math.max(rawPv, idxPv);
      uv24h += Math.max(rawUv, idxUv);
    }

    const [orderRawItems, userRawItems] = await Promise.all([
      batchFetchKV(env.ab_test, orderList.keys || []),
      batchFetchKV(env.ab_test, userList.keys || []),
    ]);

    const items = [];
    const unpaidCandidates = [];
    let newOrders24h = 0;
    let revenueCny = 0;
    let revenueUsd = 0;

    for (const entry of orderRawItems) {
      if (!entry.raw) continue;
      let o;
      try {
        o = JSON.parse(entry.raw);
      } catch (_) {
        continue;
      }

      const orderId = entry.key.replace(/^order:/, '');
      const status = String(o.status || 'pending');
      const isPaid = status === 'paid' || status === 'OD' || status === 'complete';
      const eventTimeIso = toIsoSafe(o.paid_at || o.created_at);
      const eventMs = eventTimeIso ? Date.parse(eventTimeIso) : NaN;
      if (!Number.isFinite(eventMs) || eventMs < sinceMs) continue;

      const feeNum = parseFloat(o.fee || '0') || 0;
      const currency = String(
        o.currency || (o.provider === 'creem' || o.provider === 'gumroad' ? 'USD' : 'CNY')
      ).toUpperCase();
      const symbol = currency === 'USD' ? '$' : '¥';
      const email = String(o.email || '').trim();

      if (isPaid) {
        newOrders24h += 1;
        if (currency === 'USD') revenueUsd += feeNum;
        else revenueCny += feeNum;

        items.push({
          id: `st-order-${orderId}`,
          site: SITE,
          siteName: SITE_NAME,
          level: 'P0',
          category: '付费订单',
          title: `${symbol}${feeNum.toFixed(2)} · ${o.plan || 'single'}`,
          summary: `渠道：${o.provider || (currency === 'USD' ? 'creem' : 'wechat')} · 订单 ${orderId}`,
          from: email || undefined,
          createdAt: eventTimeIso,
          actionUrl: ADMIN_URL,
        });
      } else if (email) {
        unpaidCandidates.push({
          id: `st-unpaid-${orderId}`,
          site: SITE,
          siteName: SITE_NAME,
          level: 'P1',
          category: '未支付弃单',
          title: `${symbol}${feeNum.toFixed(2)} · ${o.plan || 'single'}`,
          summary: `状态：${status} · 可视情况跟进催付`,
          from: email,
          createdAt: eventTimeIso,
          actionUrl: ADMIN_URL,
        });
      }
    }

    unpaidCandidates.sort((a, b) => (b.createdAt || '').localeCompare(a.createdAt || ''));
    items.push(...unpaidCandidates.slice(0, 10));

    let newUsers24h = 0;
    const recentUsers = [];
    for (const entry of userRawItems) {
      if (!entry.raw) continue;
      let u;
      try {
        u = JSON.parse(entry.raw);
      } catch (_) {
        continue;
      }

      const createdIso = toIsoSafe(u.createdAt);
      const createdMs = createdIso ? Date.parse(createdIso) : NaN;
      if (!Number.isFinite(createdMs) || createdMs < sinceMs) continue;

      newUsers24h += 1;
      recentUsers.push({
        id: `st-user-${u.email || entry.key}`,
        site: SITE,
        siteName: SITE_NAME,
        level: 'P1',
        category: '新注册用户',
        title: `${u.name || u.email || '新用户'}`,
        summary: [u.country, u.city, u.sourcePage].filter(Boolean).join(' · ') || '已完成注册',
        from: u.email || undefined,
        createdAt: createdIso,
        actionUrl: ADMIN_URL,
      });
    }

    recentUsers.sort((a, b) => (b.createdAt || '').localeCompare(a.createdAt || ''));
    items.push(...recentUsers.slice(0, 5));

    items.sort((a, b) => {
      if (a.level !== b.level) return a.level === 'P0' ? -1 : 1;
      return (b.createdAt || '').localeCompare(a.createdAt || '');
    });

    const p0 = items.filter((i) => i.level === 'P0').length;
    const p1 = items.filter((i) => i.level === 'P1').length;

    const useUsd = revenueUsd > 0 && revenueCny === 0;
    const currency = useUsd ? 'USD' : 'CNY';
    const revenue24h = Math.round((useUsd ? revenueUsd : revenueCny) * 100) / 100;

    return jsonResponse({
      site: SITE,
      siteName: SITE_NAME,
      siteUrl: SITE_URL,
      adminUrl: ADMIN_URL,
      status: 'ok',
      generatedAt: new Date().toISOString(),
      hours,
      counts: { p0, p1 },
      metrics: {
        pv24h,
        uv24h,
        trafficSource: 'kv_analytics',
        newUsers24h,
        newQuestions24h: 0,
        newLeads24h: unpaidCandidates.length,
        pendingInbox: 0,
        pendingCorrections: 0,
        newOrders24h,
        revenue24h,
        currency,
        filteredSpam: 0,
        anomalies24h: 0,
      },
      items,
    });
  } catch (err) {
    return jsonResponse({
      site: SITE,
      siteName: SITE_NAME,
      siteUrl: SITE_URL,
      adminUrl: ADMIN_URL,
      status: 'error',
      error: err?.message || 'Internal Server Error',
      generatedAt: new Date().toISOString(),
      hours,
      counts: { p0: 0, p1: 0 },
      metrics: {
        pv24h: null,
        uv24h: null,
        trafficSource: 'kv_analytics',
        newUsers24h: 0,
        newQuestions24h: 0,
        newLeads24h: 0,
        pendingInbox: 0,
        pendingCorrections: 0,
        newOrders24h: 0,
        revenue24h: 0,
        currency: 'CNY',
        filteredSpam: 0,
        anomalies24h: 0,
      },
      items: [],
    }, 500);
  }
}
