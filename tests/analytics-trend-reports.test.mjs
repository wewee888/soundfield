import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, '..');

test('analytics.js merges analytics:daily_index, fixes yesterdayPvPerUv, normalizes percentages to 100%, and isolates disguised bots', async () => {
  const anlPath = path.join(rootDir, 'functions/api/admin/analytics.js');
  const anlModule = await import(`file://${anlPath.replace(/\\/g, '/')}`);

  const todayStr = new Date().toISOString().slice(0, 10);
  const yestStr = new Date(Date.now() - 86400000).toISOString().slice(0, 10);
  const d3Str = new Date(Date.now() - 86400000 * 3).toISOString().slice(0, 10);

  const kv = new Map();
  kv.set(`analytics:pv:${todayStr}`, '80');
  kv.set(`analytics:uv:${todayStr}`, '40');
  kv.set(`analytics:ip:${todayStr}`, '30');
  kv.set(`analytics:spider:${todayStr}`, '200');

  kv.set(`analytics:pv:${yestStr}`, '250');
  kv.set(`analytics:uv:${yestStr}`, '100');
  kv.set(`analytics:ip:${yestStr}`, '80');
  kv.set(`analytics:spider:${yestStr}`, '500');

  kv.set('analytics:daily_index', JSON.stringify({
    [d3Str]: { pv: 200, uv: 90, ip: 70, spider: 300 },
  }));

  const nowIso = new Date().toISOString();
  kv.set('visitors:recent', JSON.stringify([
    {
      id: 'v1',
      visitorId: 'vid_human_1',
      ip: '114.114.114.114',
      country: 'CN',
      pricingTier: 'china_test',
      page: '/zh/',
      channel: '百度搜索',
      device: 'Android (移动端)',
      userAgent: 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Mobile Safari/537.36',
      timestamp: nowIso,
    },
    {
      id: 'v2',
      visitorId: 'vid_human_1',
      ip: '114.114.114.114',
      country: 'CN',
      pricingTier: 'china_test',
      page: '/soundtest.html',
      channel: '直接访问 (Direct)',
      device: 'Android (移动端)',
      userAgent: 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Mobile Safari/537.36',
      timestamp: new Date(Date.now() + 90000).toISOString(),
    },
    {
      id: 'v3',
      visitorId: 'vid_human_2',
      ip: '8.8.8.8',
      country: 'US',
      pricingTier: 'overseas',
      page: '/en/',
      channel: 'Google 搜索',
      device: 'Windows (PC)',
      userAgent: 'Mozilla/5.0 (Windows NT 10.0) Chrome/130.0.0.0 Safari/537.36',
      timestamp: nowIso,
    },
    {
      id: 'v_bot_legacy',
      visitorId: 'vid_zz_bot',
      ip: '222.141.5.44',
      country: 'CN',
      pricingTier: 'china_test',
      page: '/de/auth',
      channel: '直接访问 (Direct)',
      device: 'Windows (PC)',
      userAgent: 'Mozilla/5.0 (Windows NT 10.0) Chrome/130.0.0.0 Safari/537.36',
      timestamp: nowIso,
    },
  ]));

  const mockEnv = {
    ab_test: {
      get: async (k) => kv.get(k) || null,
      put: async (k, v) => kv.set(k, String(v)),
      list: async () => ({ keys: [] }),
    },
  };

  const req = new Request('https://soundtest.pro/api/admin/analytics', {
    method: 'GET',
    headers: { Authorization: 'Bearer soundtest_admin_2026' },
  });

  const res = await anlModule.onRequestGet({ request: req, env: mockEnv });
  assert.equal(res.status, 200);
  const data = await res.json();
  assert.equal(data.ok, true);

  // 1. yesterdayPvPerUv typo fixed (250 / 100 = 2.50, not 1.00)
  assert.equal(data.traffic.yesterdayPvPerUv, '2.50');

  // 2. dailySeries has 90 entries and merges historical + live today/yesterday
  assert.equal(data.dailySeries.length, 90);
  const d3Entry = data.dailySeries.find(d => d.date === d3Str);
  const yestEntry = data.dailySeries.find(d => d.date === yestStr);
  const todayEntry = data.dailySeries.find(d => d.date === todayStr);
  assert.deepEqual(d3Entry, { date: d3Str, pv: 200, uv: 90, ip: 70, spider: 300 });
  assert.deepEqual(yestEntry, { date: yestStr, pv: 250, uv: 100, ip: 80, spider: 500 });
  assert.deepEqual(todayEntry, { date: todayStr, pv: 80, uv: 40, ip: 30, spider: 200 });

  // 3. Legacy 222.141.5.44 row re-classified as spider and excluded from human sample
  const botRow = data.recentVisitors.find(v => v.id === 'v_bot_legacy');
  assert.equal(botRow.isSpider, true);
  assert.equal(data.geoAudit.chinaVisits, 2); // v1 + v2 only, not bot
  assert.equal(data.geoAudit.overseasVisits, 1);

  // 4. topPages & trafficSources percentages sum to 100% (3 human hits)
  const topPagesSum = data.topPages.reduce((s, p) => s + parseFloat(p.percentage), 0);
  const sourcesSum = data.trafficSources.reduce((s, c) => s + parseFloat(c.percentage), 0);
  assert.ok(Math.abs(topPagesSum - 100) < 0.3, `Expected topPages % sum ~100, got ${topPagesSum}`);
  assert.ok(Math.abs(sourcesSum - 100) < 0.3, `Expected trafficSources % sum ~100, got ${sourcesSum}`);

  // 5. Real engagement & hourlyToday returned + sessionPages & sessionDurationSec attached
  assert.equal(data.engagement.sampleSize, 3);
  assert.equal(data.engagement.sampleVisitors, 2);
  assert.equal(data.engagement.bounceRate, '50.0%');
  assert.equal(data.engagement.avgDuration, '00:01:30');
  assert.equal(data.hourlyToday.length, 24);

  const v1Out = data.recentVisitors.find(v => v.id === 'v1');
  const v3Out = data.recentVisitors.find(v => v.id === 'v3');
  assert.equal(v1Out.sessionPages, 2);
  assert.equal(v1Out.sessionDurationSec, 90);
  assert.equal(v3Out.sessionPages, 1);
  assert.equal(v3Out.sessionDurationSec, 0);
});

test('track-visit.js action:duration updates stay duration without inflating PV/UV/IP', async () => {
  const trackPath = path.join(rootDir, 'functions/api/track-visit.js');
  const trackModule = await import(`file://${trackPath.replace(/\\/g, '/')}`);

  const todayStr = new Date().toISOString().slice(0, 10);
  const kv = new Map();
  const mockEnv = {
    ab_test: {
      get: async (k) => kv.get(k) || null,
      put: async (k, v) => kv.set(k, String(v)),
    },
  };

  // Initial pageview
  await trackModule.onRequestPost({
    request: new Request('https://soundtest.pro/api/track-visit', {
      method: 'POST',
      headers: {
        'content-type': 'application/json',
        'user-agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X)',
        'cf-connecting-ip': '115.153.175.147',
      },
      body: JSON.stringify({ visitorId: 'vid_stay_test', page: '/soundtest?lang=zh' }),
    }),
    env: mockEnv,
  });

  assert.equal(kv.get(`analytics:pv:${todayStr}`), '1');
  assert.equal(kv.get(`analytics:uv:${todayStr}`), '1');
  assert.equal(kv.get(`analytics:ip:${todayStr}`), '1');

  // Duration beacon upon page hide
  const durRes = await trackModule.onRequestPost({
    request: new Request('https://soundtest.pro/api/track-visit', {
      method: 'POST',
      headers: {
        'content-type': 'application/json',
        'user-agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X)',
        'cf-connecting-ip': '115.153.175.147',
      },
      body: JSON.stringify({ action: 'duration', visitorId: 'vid_stay_test', page: '/soundtest?lang=zh', durationSec: 75 }),
    }),
    env: mockEnv,
  });

  assert.equal(durRes.status, 200);
  const durBody = await durRes.json();
  assert.equal(durBody.durationSec, 75);

  // PV, UV, IP remain 1 and recentVisitors retains 1 entry with durationSec=75
  assert.equal(kv.get(`analytics:pv:${todayStr}`), '1');
  assert.equal(kv.get(`analytics:uv:${todayStr}`), '1');
  assert.equal(kv.get(`analytics:ip:${todayStr}`), '1');
  const recent = JSON.parse(kv.get('visitors:recent'));
  assert.equal(recent.length, 1);
  assert.equal(recent[0].durationSec, 75);
});

test('admin.html uses real dailySeries & filter multipliers without fake sine-wave fabrication', () => {
  const adminHtml = fs.readFileSync(path.join(rootDir, 'admin.html'), 'utf8');
  assert.ok(!adminHtml.includes('Math.sin'), 'admin.html must NOT fabricate chart data with Math.sin');
  assert.ok(!adminHtml.includes('2026-10-11 ~ 2026-11-09'), 'admin.html must NOT have hardcoded stale date range');
  assert.ok(adminHtml.includes('function getFilteredTrendData()'), 'admin.html implements getFilteredTrendData');
  assert.ok(adminHtml.includes('function renderTrendOverviewCards(summary)'), 'admin.html updates all 7 overview cards dynamically');
  assert.ok(adminHtml.includes('updateTrendDateRangeLabel(currentTrendRange)'), 'admin.html updates date range label on analytics render');
  assert.ok(adminHtml.includes('currentTrendDevice') && adminHtml.includes('currentTrendSource') && adminHtml.includes('currentTrendVisitorType'), 'admin.html applies device, source, and visitor type filters');
  assert.ok(adminHtml.includes('<th>访问时长</th>'), 'admin.html visitor tables include 访问时长 column');
  assert.ok(adminHtml.includes('<th>访问页数</th>'), 'admin.html visitor tables include 访问页数 column');
  assert.ok(adminHtml.includes('function formatStayDurationZh(sec)'), 'admin.html implements formatStayDurationZh helper');
});
