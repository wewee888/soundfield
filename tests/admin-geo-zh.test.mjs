import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, '..');
const require = createRequire(import.meta.url);

const geoZh = require(path.join(rootDir, 'assets/geo-zh.js'));

test('geo-zh.js translates Chinese provinces, municipalities, and cities without 中国 prefix', () => {
  assert.equal(geoZh.getCountryNameZh('CN'), '中国');
  assert.equal(geoZh.formatGeoLocationZh('CN', '', ''), '中国');
  assert.equal(geoZh.formatGeoLocationZh('CN', 'Henan', 'Zhengzhou'), '河南 郑州');
  assert.equal(geoZh.formatGeoLocationZh('CN', 'Guangdong', 'Shenzhen'), '广东 深圳');
  assert.equal(geoZh.formatGeoLocationZh('CN', 'Shanghai', 'Shanghai'), '上海');
  assert.equal(geoZh.formatGeoLocationZh('CN', 'Shanghai', 'Minhang'), '上海 闵行');
  assert.equal(geoZh.formatGeoLocationZh('CN', 'Beijing', 'Beijing'), '北京');
  assert.equal(geoZh.formatGeoLocationZh('CN', 'Shaanxi', 'Xi’an'), '陕西 西安');
  assert.equal(geoZh.formatGeoLocationZh('CN', 'Xinjiang', 'Wujiaqu'), '新疆 五家渠');
  assert.equal(geoZh.formatGeoLocationZh('CN', 'Liaoning', 'Yingkou'), '辽宁 营口');
});

test('geo-zh.js deduplicates HK/TW/SG/MX and translates US/FR/BE/JP locations', () => {
  assert.equal(geoZh.formatGeoLocationZh('HK', '', 'Hong Kong'), '中国香港');
  assert.equal(geoZh.formatGeoLocationZh('HK', '', 'Kowloon Bay'), '中国香港 · 九龙湾');
  assert.equal(geoZh.formatGeoLocationZh('SG', '', 'Singapore'), '新加坡');
  assert.equal(geoZh.formatGeoLocationZh('MX', 'Mexico City', 'Mexico City'), '墨西哥 · 墨西哥城');
  assert.equal(geoZh.formatGeoLocationZh('US', 'California', 'Los Angeles'), '美国 · 加州 洛杉矶');
  assert.equal(geoZh.formatGeoLocationZh('US', 'New York', 'New York City'), '美国 · 纽约州 纽约');
  assert.equal(geoZh.formatGeoLocationZh('FR', 'Île-de-France', 'Châtillon'), '法国 · 法兰西岛 沙蒂永');
  assert.equal(geoZh.formatGeoLocationZh('FR', 'Bourgogne-Franche-Comté', 'Mâcon'), '法国 · 勃艮第 马孔');
  assert.equal(geoZh.formatGeoLocationZh('BE', 'Brussels Capital', 'Molenbeek-Saint-Jean'), '比利时 · 布鲁塞尔 莫伦贝克');
  assert.equal(geoZh.formatGeoLocationZh('JP', 'Tokyo', 'Tokyo'), '日本 · 东京都 东京');
});

test('geo-zh.js falls back gracefully for unknown ISO codes via Intl.DisplayNames', () => {
  const ptName = geoZh.getCountryNameZh('PT');
  assert.ok(ptName && ptName !== 'PT', `Expected Chinese name for PT, got ${ptName}`);
  assert.equal(geoZh.getCountryNameZh(''), '未知地区');
  assert.equal(geoZh.formatGeoLocationZh('US', 'UnknownState', 'Smallville'), '美国 · UnknownState Smallville');
});

test('admin.html integrates /assets/geo-zh.js and passes region & city across views', () => {
  const adminHtml = fs.readFileSync(path.join(rootDir, 'admin.html'), 'utf8');
  assert.ok(adminHtml.includes('/assets/geo-zh.js'), 'admin.html loads geo-zh.js');
  assert.ok(
    adminHtml.includes('getCountryBadge(u.country, u.ip, u.region, u.city)'),
    'admin.html passes region & city to getCountryBadge for users'
  );
  assert.ok(
    adminHtml.includes('getCountryBadge(v.country, v.ip, v.region, v.city)'),
    'admin.html passes region & city to getCountryBadge for visitors'
  );
  assert.ok(
    adminHtml.includes('getCountryNameOnlyZh(c.code)'),
    'admin.html renders Chinese country names in anlCountriesBody'
  );
  assert.ok(
    adminHtml.includes('getGeoLocationLabelZh(evt.country, evt.region, evt.city)'),
    'admin.html renders Chinese geo label in user history timeline'
  );
});
