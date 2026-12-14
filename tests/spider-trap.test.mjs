import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, '..');

test('Spider Trap Protection: 404.html exists and is properly isolated from indexers', () => {
  const file404 = path.join(rootDir, '404.html');
  assert.ok(fs.existsSync(file404), '404.html must exist at root to prevent Cloudflare Pages SPA 200 OK fallback');

  const html = fs.readFileSync(file404, 'utf8');
  assert.match(html, /<meta[^>]+name=["']robots["'][^>]+content=["'][^"']*noindex/i, '404.html must contain noindex');
  assert.match(html, /<title>[^<]+<\/title>/i, '404.html must have a valid title');
  assert.match(html, /<meta[^>]+name=["']description["']/i, '404.html must have a meta description');
});

test('Spider Trap Protection: functions/_middleware.js detects and blocks recursive crawler loops', async () => {
  const mwPath = path.join(rootDir, 'functions', '_middleware.js');
  assert.ok(fs.existsSync(mwPath), 'functions/_middleware.js must exist');

  const mwModule = await import(`file://${mwPath.replace(/\\/g, '/')}`);
  assert.equal(typeof mwModule.onRequest, 'function', 'functions/_middleware.js must export onRequest');

  // Test real-world spider trap URLs captured from Applebot logs
  const trappedUrls = [
    'https://soundtest.pro/use-cases/noise-levels/es/use-cases/de/fr/es/index.html',
    'https://soundtest.pro/use-cases/noise-levels/use-cases/noise-levels/th/es/use-cases/use-cases/bar-street-disturbance.html',
    'https://soundtest.pro/use-cases/use-cases/fr/noise-levels/noise-levels/es/en/use-cases/property-noise-complaint-report.html',
    'https://soundtest.pro/use-cases/use-cases/index.html',
  ];

  for (const trapUrl of trappedUrls) {
    let nextCalled = false;
    const response = await mwModule.onRequest({
      request: new Request(trapUrl),
      next: () => {
        nextCalled = true;
        return new Response('ok');
      },
    });

    assert.equal(nextCalled, false, `Crawler trap ${trapUrl} must be intercepted, not passed to next()`);
    assert.equal(response.status, 410, `Crawler trap ${trapUrl} must return HTTP 410`);
    assert.match(response.headers.get('X-Robots-Tag') || '', /noindex/i, 'Response must have X-Robots-Tag: noindex');
  }

  // A stack of locale prefixes collapses to the last locale instead of 410.
  const stacked = await mwModule.onRequest({
    request: new Request('https://soundtest.pro/es/de/fr/noise-levels.html'),
    next: () => {
      throw new Error('stacked locales must redirect');
    },
  });
  assert.equal(stacked.status, 301);
  assert.equal(new URL(stacked.headers.get('Location')).pathname, '/fr/noise-levels.html');

  // Legitimate routes must pass through
  const normalUrls = [
    'https://soundtest.pro/',
    'https://soundtest.pro/index.html',
    'https://soundtest.pro/soundtest.html',
    'https://soundtest.pro/es/',
    'https://soundtest.pro/es/noise-levels.html',
    'https://soundtest.pro/use-cases/',
    'https://soundtest.pro/use-cases/bar-street-disturbance.html',
    'https://soundtest.pro/use-cases/es/bar-street-disturbance.html',
    'https://soundtest.pro/assets/images/samples/es/sample_report_pro_official.png',
  ];

  for (const normalUrl of normalUrls) {
    let nextCalled = false;
    const response = await mwModule.onRequest({
      request: new Request(normalUrl),
      next: () => {
        nextCalled = true;
        return new Response('passed');
      },
    });

    assert.equal(nextCalled, true, `Normal URL ${normalUrl} must pass through`);
    assert.equal(await response.text(), 'passed');
  }
});

test('Host canonicalization: www and plain http redirect once to https://soundtest.pro', async () => {
  const mwModule = await import(`file://${path.join(rootDir, 'functions', '_middleware.js').replace(/\\/g, '/')}`);

  const www = await mwModule.onRequest({
    request: new Request('https://www.soundtest.pro/noise-levels/?q=1'),
    next: () => {
      throw new Error('www must not be rendered');
    },
  });
  assert.equal(www.status, 301);
  assert.equal(www.headers.get('Location'), 'https://soundtest.pro/noise-levels/?q=1');

  const insecure = await mwModule.onRequest({
    request: new Request('https://soundtest.pro/accuracy', {
      headers: { 'CF-Visitor': '{"scheme":"http"}' },
    }),
    next: () => {
      throw new Error('http must not be rendered');
    },
  });
  assert.equal(insecure.status, 301);
  assert.equal(insecure.headers.get('Location'), 'https://soundtest.pro/accuracy');

  const post = await mwModule.onRequest({
    request: new Request('https://www.soundtest.pro/api/membership/lookup', { method: 'POST' }),
    next: () => {
      throw new Error('www POST must not be rendered');
    },
  });
  assert.equal(post.status, 308);
  assert.equal(post.headers.get('Location'), 'https://soundtest.pro/api/membership/lookup');
});

test('Noindex header is attached to login, billing, changelog, refund, and camera responses', async () => {
  const mwModule = await import(`file://${path.join(rootDir, 'functions', '_middleware.js').replace(/\\/g, '/')}`);
  for (const url of [
    'https://soundtest.pro/auth',
    'https://soundtest.pro/zh/refund/',
    'https://soundtest.pro/camera.html',
    'https://soundtest.pro/launch-metrics',
  ]) {
    const response = await mwModule.onRequest({
      request: new Request(url),
      next: () => new Response('page', { headers: { 'Content-Type': 'text/html' } }),
    });
    assert.equal(response.status, 200, url);
    assert.match(response.headers.get('X-Robots-Tag') || '', /noindex/i, url);
    assert.equal(await response.text(), 'page');
  }

  const home = await mwModule.onRequest({
    request: new Request('https://soundtest.pro/accuracy'),
    next: () => new Response('guide'),
  });
  assert.equal(home.headers.get('X-Robots-Tag'), null);
  assert.equal(await home.text(), 'guide');
});

test('Spider Trap Protection: Zero relative href attributes in all public HTML files', () => {
  const skipDirs = new Set(['.git', 'node_modules', '_temp', 'test-results']);
  const violations = [];

  function scan(dir) {
    for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, ent.name);
      const rel = path.relative(rootDir, full).replace(/\\/g, '/');
      if (ent.isDirectory()) {
        if (!skipDirs.has(ent.name)) scan(full);
      } else if (ent.isFile() && ent.name.endsWith('.html')) {
        const content = fs.readFileSync(full, 'utf8');
        const re = /href=["']([^"']+)["']/g;
        let match;
        while ((match = re.exec(content)) !== null) {
          const h = match[1].trim();
          if (!h.startsWith('/') && !h.startsWith('http://') && !h.startsWith('https://') &&
              !h.startsWith('#') && !h.startsWith('mailto:') && !h.startsWith('tel:') &&
              !h.startsWith('javascript:') && !h.startsWith('${')) {
            violations.append ? violations.append(`${rel} -> ${h}`) : violations.push(`${rel} -> ${h}`);
          }
        }
      }
    }
  }

  scan(rootDir);
  assert.deepEqual(violations, [], `Found ${violations.length} relative href links that could trigger spider traps:\n${violations.join('\n')}`);
});

test('Spider Trap Protection: site-experience.js does not contain relative fallback paths', () => {
  const jsContent = fs.readFileSync(path.join(rootDir, 'assets', 'site-experience.js'), 'utf8');
  assert.doesNotMatch(jsContent, /\.\.\/use-cases\//, 'site-experience.js must not contain ../use-cases/');
  assert.doesNotMatch(jsContent, /basePrefix\s*\+\s*['"]use-cases\//, 'site-experience.js must not build unslashed use-cases links');
});

test('GSC 5XX & 404 Regression: 304 Not Modified on noindex pages does not throw; legacy /a /b & inverted use-cases handled', async () => {
  const mwModule = await import(`file://${path.join(rootDir, 'functions', '_middleware.js').replace(/\\/g, '/')}`);

  // 304 Not Modified on /camera must not throw TypeError (was causing 5XX in Workers)
  const notModified = await mwModule.onRequest({
    request: new Request('https://soundtest.pro/camera'),
    next: () => new Response(null, { status: 304, headers: { ETag: '"abc"' } }),
  });
  assert.equal(notModified.status, 304);
  assert.match(notModified.headers.get('X-Robots-Tag') || '', /noindex/i);

  // Retired experiment subpaths & bogus use-cases/download -> 410 Gone
  for (const goneUrl of [
    'https://soundtest.pro/a/use-cases/construction-noise-monitoring.html',
    'https://soundtest.pro/b/app.html',
    'https://soundtest.pro/ko/use-cases/download.html',
  ]) {
    const res = await mwModule.onRequest({
      request: new Request(goneUrl),
      next: () => new Response('should not reach'),
    });
    assert.equal(res.status, 410, goneUrl);
  }

  // Inverted /<lang>/use-cases/<slug> -> 301 /use-cases/<lang>/<slug>
  const inverted = await mwModule.onRequest({
    request: new Request('https://soundtest.pro/fr/use-cases/neighbor-noise-evidence.html'),
    next: () => new Response('should not reach'),
  });
  assert.equal(inverted.status, 301);
  assert.equal(new URL(inverted.headers.get('Location')).pathname, '/use-cases/fr/neighbor-noise-evidence');

  // _routes.json must exclude /assets/* so static CSS/images never burn Pages Functions quota
  const routes = JSON.parse(fs.readFileSync(path.join(rootDir, '_routes.json'), 'utf8'));
  assert.ok(routes.exclude.includes('/assets/*'), '_routes.json must exclude /assets/*');
});

test('Canonical Consolidation: All 10 /en/ page groups 301 directly to root preserving query strings', async () => {
  const mwModule = await import(`file://${path.join(rootDir, 'functions', '_middleware.js').replace(/\\/g, '/')}`);

  const cases = [
    ['/en/', '/'],
    ['/en', '/'],
    ['/en/index.html', '/'],
    ['/en/about', '/about'],
    ['/en/about/', '/about'],
    ['/en/about.html', '/about'],
    ['/en/accuracy', '/accuracy'],
    ['/en/disclaimer', '/disclaimer'],
    ['/en/download', '/download'],
    ['/en/noise-levels', '/noise-levels'],
    ['/en/privacy', '/privacy'],
    ['/en/samples', '/samples'],
    ['/en/standards', '/standards'],
    ['/en/terms', '/terms'],
    ['/en/compliance.html', '/terms'],
    ['/en/app.html', '/soundtest'],
    ['/en/use-cases/neighbor-noise-evidence.html', '/use-cases/neighbor-noise-evidence'],
  ];

  for (const [fromPath, expectedPath] of cases) {
    const res = await mwModule.onRequest({
      request: new Request(`https://soundtest.pro${fromPath}?pay=creem&checkout_id=chk_123`),
      next: () => new Response('should not reach'),
    });
    assert.equal(res.status, 301, `${fromPath} must return 301`);
    const loc = new URL(res.headers.get('Location'));
    assert.equal(loc.pathname, expectedPath, `${fromPath} must redirect to ${expectedPath}`);
    assert.equal(loc.search, '?pay=creem&checkout_id=chk_123', `${fromPath} must preserve query params`);
  }

  // /en/assets/* must pass through to _redirects without redirecting to /assets via enMatch
  let assetsPassed = false;
  const assetRes = await mwModule.onRequest({
    request: new Request('https://soundtest.pro/en/assets/site.css'),
    next: () => {
      assetsPassed = true;
      return new Response('ok', { status: 200 });
    },
  });
  assert.equal(assetsPassed, true, '/en/assets/* must pass through middleware');
  assert.equal(assetRes.status, 200);
});

test('Single-hop 410 for stacked-locale traps and disallowed scraper isolation', async () => {
  const mwModule = await import(`file://${path.join(rootDir, 'functions', '_middleware.js').replace(/\\/g, '/')}`);

  // 1. Live-observed stacked-locale trap URLs must return 410 immediately in 1 hop (no 301 bounce)
  const singleHopTraps = [
    'https://soundtest.pro/use-cases/th/en/fr/zh/th/de/zh/es/compliance.html',
    'https://soundtest.pro/use-cases/es/compliance.html',
    'https://soundtest.pro/use-cases/en/zh/ja/fr/vi/use-cases/es/index.html',
    'https://soundtest.pro/use-cases/ko/de/ja/zh/zh/vi/en/samples.html',
    'https://soundtest.pro/use-cases/noise-levels/',
  ];
  for (const trapUrl of singleHopTraps) {
    const res = await mwModule.onRequest({
      request: new Request(trapUrl),
      next: () => {
        throw new Error(`Trap URL ${trapUrl} must not fall through to next()`);
      },
    });
    assert.equal(res.status, 410, `${trapUrl} must return 410 immediately`);
  }

  // Resolvable stacked-locale path with valid slug still collapses via 301
  const validStacked = await mwModule.onRequest({
    request: new Request('https://soundtest.pro/use-cases/en/es/en/neighbor-noise-evidence.html'),
    next: () => {
      throw new Error('stacked locale must redirect');
    },
  });
  assert.equal(validStacked.status, 301);
  assert.equal(new URL(validStacked.headers.get('Location')).pathname, '/use-cases/en/neighbor-noise-evidence.html');

  // 2. Disallowed scrapers return 403 while search & AI answer bots pass through
  for (const badUa of [
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36 (compatible; meta-webindexer/1.1 (+https://developers.facebook.com/docs/sharing/webmasters/crawler))',
    'Mozilla/5.0 (compatible; GPTBot/1.0; +https://openai.com/gptbot)',
    'Mozilla/5.0 (compatible; ClaudeBot/1.0; +claudebot@anthropic.com)',
    'Mozilla/5.0 (compatible; Bytespider; https://zhanzhang.toutiao.com/)',
    'Mozilla/5.0 (compatible; AhrefsBot/7.0; +http://ahrefs.com/robot/)',
  ]) {
    const res = await mwModule.onRequest({
      request: new Request('https://soundtest.pro/use-cases/es/', { headers: { 'user-agent': badUa } }),
      next: () => {
        throw new Error(`Disallowed scraper ${badUa} must not reach next()`);
      },
    });
    assert.equal(res.status, 403, `Expected 403 for ${badUa}`);
  }

  for (const allowedUa of [
    'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)',
    'GoogleOther',
    'Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)',
    'Mozilla/5.0 (compatible; Baiduspider-render/2.0; +http://www.baidu.com/search/spider.html)',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_5) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/13.1.1 Safari/605.1.15 (Applebot/0.1)',
    'Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0',
    'Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0',
    'Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; PerplexityBot/1.0',
    'Claude-SearchBot/1.0',
    'Claude-User/1.0',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
  ]) {
    let passed = false;
    const res = await mwModule.onRequest({
      request: new Request('https://soundtest.pro/use-cases/es/', { headers: { 'user-agent': allowedUa } }),
      next: () => {
        passed = true;
        return new Response('ok', { status: 200 });
      },
    });
    assert.equal(passed, true, `Allowed UA must pass through: ${allowedUa}`);
    assert.equal(res.status, 200);
  }

  // 3. _headers enables edge caching + Early Hints Link for /use-cases/* and keeps /auth* uncached
  const headersText = fs.readFileSync(path.join(rootDir, '_headers'), 'utf8');
  assert.match(headersText, /\/use-cases\/\*\r?\n\s+!\s*Cache-Control\r?\n\s+Cache-Control:\s*public,[^\r\n]*s-maxage=3600/i);
  assert.match(headersText, /\/use-cases\/\*[\s\S]*?Link:\s*<\/assets\/site\.css\?v=20261203b>;\s*rel=preload;\s*as=style/i);
  assert.match(headersText, /\/\*\/auth\r?\n\s+!\s*Cache-Control\r?\n\s+Cache-Control:\s*private,\s*no-store/i);
});
