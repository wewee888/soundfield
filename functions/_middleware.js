// Cloudflare Pages Functions Global Middleware
// 1. Detect and terminate recursive crawler traps (Applebot, Googlebot, etc.)
// 2. Intercept malformed nested paths and return HTTP 410 Gone with noindex headers
// 3. Prevent infinite spider loops

const SPIDER_TRAP_PATTERNS = [
  // Repeated /use-cases/ segments (e.g. /use-cases/.../use-cases/)
  /(?:\/use-cases\/[^\/]*){2,}/i,
  // Repeated /noise-levels/ segments (e.g. /noise-levels/.../noise-levels/)
  /(?:\/noise-levels\/[^\/]*){2,}/i,
  // Nested noise-levels or top-level doc pages under use-cases (e.g. /use-cases/noise-levels/, /ko/use-cases/download.html)
  /\/use-cases\/(?:[^\/]+\/)*(?:noise-levels|download|soundtest|app|accuracy|standards|samples|about|terms|privacy|disclaimer|auth)(?:\.html)?(?:\/|$)/i,
  // Multiple language code segments (e.g. /es/.../de/ or /es/.../fr/)
  /(?:\/(?:zh|en|es|fr|de|ja|ko|vi|th)\/[^\/]*){2,}/i,
  // Consecutive duplicated segments (e.g. /use-cases/use-cases/ or /noise-levels/noise-levels/)
  /\/([a-z0-9_-]{2,})\/\1(?:\/|$)/i,
  // Retired A/B/C experiment nested subpaths (e.g. /a/use-cases/..., /b/app.html, /a/de/app.html)
  /^\/(?:a|b|c)\/(?!index\.html$).+/i,
];

const LOCALE_SEGMENTS = new Set(['en', 'zh', 'es', 'fr', 'de', 'ja', 'ko', 'vi', 'th']);
const VARIANT_SEGMENTS = new Set(['a', 'b', 'c']);

// Collapse stacked locale segments to the single-locale canonical path.
// Examples: /th/zh/auth.html -> /zh/auth.html,
// /es/es/de/fr/ja/de/index.html -> /de/index.html,
// /use-cases/en/es/en/auth.html -> /use-cases/en/auth.html.
// Runs before the spider-trap 410s so resolvable stacks land on a real page
// instead of a dead end. Each pass strictly reduces the locale-segment
// count, so chained redirects always terminate.
function stackedLocaleRedirect(url) {
  const segments = url.pathname.split('/').filter(Boolean);
  const prefix = [];
  let rest = segments;
  if (rest.length > 0 && VARIANT_SEGMENTS.has(rest[0].toLowerCase())) {
    prefix.push(rest[0]);
    rest = rest.slice(1);
  }

  let changed = false;

  // Leading run of 2+ locale segments -> keep only the last one.
  let run = 0;
  while (run < rest.length && LOCALE_SEGMENTS.has(rest[run].toLowerCase())) run += 1;
  if (run >= 2) {
    rest = [rest[run - 1], ...rest.slice(run)];
    changed = true;
  }

  // Locale run stacked right after /use-cases/ -> keep only the last one.
  const uc = rest.findIndex((s) => s.toLowerCase() === 'use-cases');
  if (uc === 0 || (uc === 1 && LOCALE_SEGMENTS.has(rest[0].toLowerCase()))) {
    let sub = uc + 1;
    while (sub < rest.length && LOCALE_SEGMENTS.has(rest[sub].toLowerCase())) sub += 1;
    if (sub - (uc + 1) >= 2) {
      rest = [...rest.slice(0, uc + 1), rest[sub - 1], ...rest.slice(sub)];
      changed = true;
    }
  }

  if (!changed) return null;

  const target = new URL(url);
  target.pathname = '/' + [...prefix, ...rest].join('/') + (url.pathname.endsWith('/') ? '/' : '');
  return new Response(null, {
    status: 301,
    headers: {
      Location: target.toString(),
      'Cache-Control': 'public, max-age=86400',
    },
  });
}

const APEX_HOST = 'soundtest.pro';
const WWW_HOST = 'www.soundtest.pro';
const NOINDEX_LEAVES = new Set([
  'auth',
  'launch-metrics',
  'monetization',
  'refund',
  'changelog',
  'camera',
]);
const LANGS = new Set(['en', 'zh', 'es', 'fr', 'de', 'ja', 'ko', 'vi', 'th']);

function hostCanonicalRedirect(request) {
  const url = new URL(request.url);
  const host = url.hostname.toLowerCase();
  const visitor = request.headers.get('CF-Visitor') || '';
  const clientHttp = /"scheme"\s*:\s*"http"/i.test(visitor);
  const isWww = host === WWW_HOST;
  const isApex = host === APEX_HOST;
  if (!isWww && !(clientHttp && isApex)) return null;
  url.hostname = APEX_HOST;
  url.protocol = 'https:';
  // request.url is already https at the worker when Cloudflare terminated TLS.
  // A CF-Visitor scheme of http still needs a 301 so the browser leaves http.
  const status = request.method === 'GET' || request.method === 'HEAD' ? 301 : 308;
  return new Response(null, {
    status,
    headers: {
      Location: url.toString(),
      'Cache-Control': 'public, max-age=86400',
    },
  });
}

function isNoindexPath(pathname) {
  let path = pathname.split('?')[0];
  if (path.endsWith('.html')) path = path.slice(0, -5);
  if (path.length > 1 && path.endsWith('/')) path = path.slice(0, -1);
  const parts = path.split('/').filter(Boolean);
  if (parts.length === 0 || parts.length > 2) return false;
  const leaf = parts[parts.length - 1];
  if (!NOINDEX_LEAVES.has(leaf)) return false;
  if (parts.length === 2 && !LANGS.has(parts[0])) return false;
  return true;
}

export async function onRequest(context) {
  const url = new URL(context.request.url);
  const pathname = url.pathname;

  // 0. Redirect stacked-locale paths to their single-locale canonical form
  const localeRedirect = stackedLocaleRedirect(url);
  if (localeRedirect) return localeRedirect;

  // 0b. One hop to https://soundtest.pro. Cloudflare "Always Use HTTPS" already
  // 301s plain http at the edge; this covers www and a missing edge rule.
  const hostRedirect = hostCanonicalRedirect(context.request);
  if (hostRedirect) return hostRedirect;

  // 1. Check for spider trap / crawler loop patterns
  for (const pattern of SPIDER_TRAP_PATTERNS) {
    if (pattern.test(pathname)) {
      return new Response('410 Gone - Invalid Recursive URL Trajectory', {
        status: 410,
        headers: {
          'Content-Type': 'text/plain; charset=utf-8',
          'X-Robots-Tag': 'noindex, nofollow, noarchive',
          'Cache-Control': 'public, max-age=86400, s-maxage=86400',
        },
      });
    }
  }

  // 1b. Rewrite inverted /<lang>/use-cases/<page> to canonical /use-cases/<lang>/<page> (or root for en)
  // (Prevents 404s when stacked-locale collapse lands on /fr/use-cases/neighbor-noise-evidence.html)
  const invertedUseCase = pathname.match(/^\/(en|zh|es|fr|de|ja|ko|vi|th)\/use-cases\/([^\/]+?)(?:\.html)?\/?$/i);
  if (invertedUseCase) {
    const lang = invertedUseCase[1].toLowerCase();
    const slug = invertedUseCase[2];
    const target = new URL(url);
    target.pathname = slug === 'index'
      ? (lang === 'en' ? '/use-cases/' : `/use-cases/${lang}/`)
      : (lang === 'en' ? `/use-cases/${slug}` : `/use-cases/${lang}/${slug}`);
    return new Response(null, {
      status: 301,
      headers: {
        Location: target.toString(),
        'Cache-Control': 'public, max-age=86400',
      },
    });
  }

  // 1c. Consolidate /en/ and /en/<page> onto root English canonical pages (single-hop 301, preserving query params)
  if (!/^\/en\/assets\//i.test(pathname)) {
    const enMatch = pathname.match(/^\/en(?:\/(?:([^\/]+?)(?:\.html)?\/?)?)?$/i);
    if (enMatch) {
      const rawSlug = enMatch[1] || '';
      const lowerSlug = rawSlug.toLowerCase();
      let targetPath = '/';
      if (!lowerSlug || lowerSlug === 'index') {
        targetPath = '/';
      } else if (lowerSlug === 'compliance') {
        targetPath = '/terms';
      } else if (lowerSlug === 'app' || lowerSlug === 'soundtest') {
        targetPath = '/soundtest';
      } else if (lowerSlug === 'use-cases') {
        targetPath = '/use-cases/';
      } else {
        targetPath = `/${rawSlug}`;
      }
      const target = new URL(url);
      target.pathname = targetPath;
      return new Response(null, {
        status: 301,
        headers: {
          Location: target.toString(),
          'Cache-Control': 'public, max-age=86400',
        },
      });
    }
  }

  // 2. Check for excessive depth of nested subdirectories on non-API/non-asset routes
  // (All legitimate page routes on soundtest.pro have at most 3 segments; /assets/ holds nested static assets)
  if (!pathname.startsWith('/api/') && !pathname.startsWith('/assets/')) {
    const segments = pathname.split('/').filter(Boolean);
    if (segments.length > 4) {
      return new Response('410 Gone - Excessive Path Depth', {
        status: 410,
        headers: {
          'Content-Type': 'text/plain; charset=utf-8',
          'X-Robots-Tag': 'noindex, nofollow, noarchive',
          'Cache-Control': 'public, max-age=86400, s-maxage=86400',
        },
      });
    }
  }

  const response = await context.next();
  if (!isNoindexPath(pathname)) return response;

  const headers = new Headers(response.headers);
  headers.set('X-Robots-Tag', 'noindex, follow');
  // Null-body statuses (204, 205, 304 Not Modified) throw TypeError if passed a non-null body in Workers.
  const isNullBodyStatus = response.status === 204 || response.status === 205 || response.status === 304;
  return new Response(isNullBodyStatus ? null : response.body, {
    status: response.status,
    statusText: response.statusText,
    headers,
  });
}
