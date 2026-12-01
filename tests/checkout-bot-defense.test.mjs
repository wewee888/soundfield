import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, '..');

test('soundtest.html ?pay= param opens plan modal instead of auto-creating gateway orders', () => {
  const html = fs.readFileSync(path.join(rootDir, 'soundtest.html'), 'utf8');
  assert.ok(
    html.includes('openProUpgradeModal(payParam)'),
    'soundtest.html must open ProUpgradeModal on ?pay= instead of auto-calling WeChat Pay gateway'
  );
  assert.ok(
    !html.includes('openWeChatPayModal(payParam)'),
    'soundtest.html must NOT auto-call openWeChatPayModal(payParam) on page load'
  );
  assert.ok(
    html.includes('function trackCreemCheckoutIntent(plan, source)'),
    'soundtest.html must define trackCreemCheckoutIntent'
  );
  assert.ok(
    html.includes('scheduleAppVisitTelemetry'),
    'soundtest.html must report page visits to /api/track-visit'
  );
});

test('Chinese landing and use-case ?pay= links include rel="nofollow"', () => {
  const files = [
    'zh/index.html',
    'use-cases/zh/bar-street-disturbance.html',
    'use-cases/zh/construction-noise-monitoring.html',
    'use-cases/zh/neighbor-noise-evidence.html',
    'use-cases/zh/property-noise-complaint-report.html',
    'use-cases/zh/rental-dispute-evidence.html',
    'use-cases/zh/workplace-noise-inspection.html',
  ];

  for (const relPath of files) {
    const html = fs.readFileSync(path.join(rootDir, relPath), 'utf8');
    const payLinks = html.match(/<a\b[^>]*href="\/soundtest\.html\?pay=[^"]*"[^>]*>/gi) || [];
    assert.ok(payLinks.length > 0, `${relPath} should contain ?pay= links`);
    for (const tag of payLinks) {
      assert.ok(
        /\brel=["'][^"']*\bnofollow\b[^"']*["']/i.test(tag),
        `${relPath} ?pay= link must have rel="nofollow": ${tag}`
      );
    }
  }
});

test('_spider.js detects known bot IPs and headless UAs while allowing normal humans', async () => {
  const spiderPath = path.join(rootDir, 'functions/_spider.js');
  const { detectSpider } = await import(`file://${spiderPath.replace(/\\/g, '/')}`);

  const humanUa = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36';
  assert.equal(detectSpider(humanUa, '114.114.114.114'), null, 'Normal human UA + normal IP returns null');

  const gBotIp = detectSpider(humanUa, '66.249.66.96');
  assert.ok(gBotIp && gBotIp.isSpider && gBotIp.code === 'google', '66.249.* IP is classified as Google spider');

  const zzBotIp = detectSpider(humanUa, '222.141.5.44');
  assert.ok(zzBotIp && zzBotIp.isSpider && zzBotIp.code === 'generic', '222.141.5.* IP is classified as generic spider');

  const nyBotIp = detectSpider(humanUa, '2606:54c1:1:15c::b:2ac');
  assert.ok(nyBotIp && nyBotIp.isSpider && nyBotIp.code === 'generic', '2606:54c1:* IPv6 is classified as generic spider');
});

test('track-visit.js records spiders:recent with sanitized path and no TDZ ReferenceError', async () => {
  const trackPath = path.join(rootDir, 'functions/api/track-visit.js');
  const trackModule = await import(`file://${trackPath.replace(/\\/g, '/')}`);

  const kv = new Map();
  const mockEnv = {
    ab_test: {
      get: async (k) => kv.get(k) || null,
      put: async (k, v) => kv.set(k, String(v)),
    },
  };

  const req = new Request('https://soundtest.pro/api/track-visit', {
    method: 'POST',
    headers: {
      'content-type': 'application/json',
      'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130.0.0.0 Safari/537.36',
      'cf-connecting-ip': '222.141.5.44',
    },
    body: JSON.stringify({ page: '/de/auth', visitorId: 'vid_zz_bot' }),
  });

  const res = await trackModule.onRequestPost({ request: req, env: mockEnv });
  assert.equal(res.status, 200);
  const data = await res.json();
  assert.equal(data.isSpider, true);

  const recentRaw = kv.get('spiders:recent');
  assert.ok(recentRaw, 'spiders:recent must be populated without TDZ error');
  const recent = JSON.parse(recentRaw);
  assert.equal(recent[0].path, '/de/auth');
  assert.equal(recent[0].ip, '222.141.5.44');
});

test('hupijiao-create.js blocks bots with 403 and enforces per-IP rate limit (429)', async () => {
  const createPath = path.join(rootDir, 'functions/api/payment/hupijiao-create.js');
  const createModule = await import(`file://${createPath.replace(/\\/g, '/')}`);

  const kv = new Map();
  const mockEnv = {
    HUPIJIAO_APPID: '',
    HUPIJIAO_APPSECRET: '',
    ab_test: {
      get: async (k) => kv.get(k) || null,
      put: async (k, v) => kv.set(k, String(v)),
    },
  };

  for (const [ua, ip] of [
    ['Mozilla/5.0 (compatible; Baiduspider/2.0)', '180.76.15.10'],
    ['Mozilla/5.0 HeadlessChrome/130.0.0.0', '1.2.3.4'],
    ['Mozilla/5.0 Chrome/130.0.0.0', '222.141.5.44'],
    ['Mozilla/5.0 Chrome/130.0.0.0', '66.249.66.96'],
  ]) {
    const req = new Request('https://soundtest.pro/api/payment/hupijiao-create', {
      method: 'POST',
      headers: {
        'content-type': 'application/json',
        'user-agent': ua,
        'cf-connecting-ip': ip,
        'cf-ipcountry': 'CN',
      },
      body: JSON.stringify({ plan: 'single', lang: 'zh' }),
    });
    const res = await createModule.onRequestPost({ request: req, env: mockEnv });
    assert.equal(res.status, 403, `Expected 403 for UA=${ua}, IP=${ip}`);
    const body = await res.json();
    assert.equal(body.error, 'bot_blocked');
  }

  // Real CN human requests: first 6 hit unconfigured gateway (503) after incrementing rate limit, 7th hits 429
  const humanIp = '114.114.114.114';
  const humanUa = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15';
  for (let i = 0; i < 6; i++) {
    const req = new Request('https://soundtest.pro/api/payment/hupijiao-create', {
      method: 'POST',
      headers: {
        'content-type': 'application/json',
        'user-agent': humanUa,
        'cf-connecting-ip': humanIp,
        'cf-ipcountry': 'CN',
      },
      body: JSON.stringify({ plan: 'single', lang: 'zh' }),
    });
    const res = await createModule.onRequestPost({ request: req, env: mockEnv });
    assert.equal(res.status, 503, `Request #${i + 1} should pass bot/rate-limit checks`);
  }

  const blockedReq = new Request('https://soundtest.pro/api/payment/hupijiao-create', {
    method: 'POST',
    headers: {
      'content-type': 'application/json',
      'user-agent': humanUa,
      'cf-connecting-ip': humanIp,
      'cf-ipcountry': 'CN',
    },
    body: JSON.stringify({ plan: 'single', lang: 'zh' }),
  });
  const blockedRes = await createModule.onRequestPost({ request: blockedReq, env: mockEnv });
  assert.equal(blockedRes.status, 429);
  const blockedBody = await blockedRes.json();
  assert.equal(blockedBody.error, 'rate_limited');
});

test('create-checkout.js blocks spiders with 403 and maps monthly -> pro', async () => {
  const createPath = path.join(rootDir, 'functions/api/membership/create-checkout.js');
  const createModule = await import(`file://${createPath.replace(/\\/g, '/')}`);

  const kv = new Map();
  const mockEnv = {
    ab_test: {
      get: async (k) => kv.get(k) || null,
      put: async (k, v) => kv.set(k, String(v)),
    },
  };

  const botReq = new Request('https://soundtest.pro/api/membership/create-checkout', {
    method: 'POST',
    headers: {
      'content-type': 'application/json',
      'user-agent': 'Mozilla/5.0 (compatible; Googlebot/2.1)',
      'cf-connecting-ip': '66.249.66.96',
    },
    body: JSON.stringify({ plan: 'yearly', email: '' }),
  });
  const botRes = await createModule.onRequestPost({ request: botReq, env: mockEnv });
  assert.equal(botRes.status, 403);
  const botBody = await botRes.json();
  assert.equal(botBody.error, 'bot_blocked');

  const humanReq = new Request('https://soundtest.pro/api/membership/create-checkout', {
    method: 'POST',
    headers: {
      'content-type': 'application/json',
      'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36',
      'cf-connecting-ip': '8.8.8.8',
    },
    body: JSON.stringify({ plan: 'monthly', email: '' }),
  });
  const humanRes = await createModule.onRequestPost({ request: humanReq, env: mockEnv });
  assert.equal(humanRes.status, 200);
  const humanBody = await humanRes.json();
  assert.equal(humanBody.ok, true);
  assert.equal(humanBody.plan, 'pro');
  assert.ok(Array.from(kv.keys()).some(k => k.startsWith('order:creem_')));
});

test('Payment endpoints block meta-webindexer and foreign Origins with 403', async () => {
  const wxPath = path.join(rootDir, 'functions/api/payment/hupijiao-create.js');
  const creemPath = path.join(rootDir, 'functions/api/membership/create-checkout.js');
  const wxModule = await import(`file://${wxPath.replace(/\\/g, '/')}`);
  const creemModule = await import(`file://${creemPath.replace(/\\/g, '/')}`);

  const kv = new Map();
  const mockEnv = {
    ab_test: {
      get: async (k) => kv.get(k) || null,
      put: async (k, v) => kv.set(k, String(v)),
    },
  };
  const humanUa = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36';

  for (const [mod, url] of [
    [wxModule, 'https://soundtest.pro/api/payment/hupijiao-create'],
    [creemModule, 'https://soundtest.pro/api/membership/create-checkout'],
  ]) {
    const crawlerRes = await mod.onRequestPost({
      request: new Request(url, {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          'user-agent': 'Mozilla/5.0 (compatible; meta-webindexer/1.1)',
          'cf-connecting-ip': '1.2.3.4',
          'cf-ipcountry': 'CN',
        },
        body: JSON.stringify({ plan: 'single', lang: 'zh' }),
      }),
      env: mockEnv,
    });
    assert.equal(crawlerRes.status, 403);
    assert.equal((await crawlerRes.json()).error, 'bot_blocked');

    const evilOriginRes = await mod.onRequestPost({
      request: new Request(url, {
        method: 'POST',
        headers: {
          'content-type': 'application/json',
          'user-agent': humanUa,
          'origin': 'https://evil.example',
          'cf-connecting-ip': '114.114.114.114',
          'cf-ipcountry': 'CN',
        },
        body: JSON.stringify({ plan: 'single', lang: 'zh' }),
      }),
      env: mockEnv,
    });
    assert.equal(evilOriginRes.status, 403);
    assert.equal((await evilOriginRes.json()).error, 'invalid_origin');
  }
  assert.equal(kv.size, 0, 'Blocked bot and foreign-origin requests must write zero KV keys');
});

test('site-auth.js requires explicit #authPayConfirmBtn click before creating orders and soundtest.html checks webdriver', () => {
  const authJs = fs.readFileSync(path.join(rootDir, 'assets/site-auth.js'), 'utf8');
  const html = fs.readFileSync(path.join(rootDir, 'soundtest.html'), 'utf8');

  assert.ok(html.includes('navigator.webdriver'), 'soundtest.html must guard ?pay= against automated webdriver');
  assert.ok(authJs.includes('id="authPayConfirmBtn"'), 'site-auth.js must render explicit confirm button');
  assert.ok(authJs.includes("overlay.querySelector('#authPayConfirmBtn')?.addEventListener('click'"), 'site-auth.js must trigger loadPaymentOrder only on confirm click');

  const renderMatch = authJs.match(/function renderModalContent\(\)[\s\S]*?function attachModalEvents\(\)/);
  assert.ok(renderMatch && !renderMatch[0].includes('loadPaymentOrder('), 'renderModalContent must NOT auto-call loadPaymentOrder');

  const attachMatch = authJs.match(/function attachModalEvents\(\)[\s\S]*?overlay\.addEventListener\('click'/);
  assert.ok(attachMatch, 'attachModalEvents block must exist');
  const planLoop = attachMatch[0].split("overlay.querySelector('#authPayConfirmBtn')")[0];
  assert.ok(!planLoop.includes('loadPaymentOrder('), 'Switching plan tabs must NOT auto-call loadPaymentOrder');
});

test('robots.txt disallows ?pay= query URLs for all search crawlers', () => {
  const robots = fs.readFileSync(path.join(rootDir, 'robots.txt'), 'utf8');
  const matches = robots.match(/Disallow:\s*\/\*\?pay=\*/g) || [];
  assert.ok(matches.length >= 5, 'robots.txt must disallow /*?pay=* under * and major search engine bots');
});
