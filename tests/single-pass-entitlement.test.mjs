import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, '..');

test('Single Pass Entitlement: Asset binding, watermark removal, delivery banner, and ladder upgrade', () => {
  const soundtestHtml = fs.readFileSync(path.join(rootDir, 'soundtest.html'), 'utf8');
  const pricingJs = fs.readFileSync(path.join(rootDir, 'assets/membership-pricing.js'), 'utf8');
  const certJs = fs.readFileSync(path.join(rootDir, 'assets/report-cert-engine.js'), 'utf8');

  // 1. Single Pass Entitlement & Persistence functions in soundtest.html
  assert.ok(soundtestHtml.includes('function isRecordUnlocked(recordOrId)'), 'isRecordUnlocked function must be defined');
  assert.ok(soundtestHtml.includes('function markRecordUnlocked(recordOrId, orderId = \'\')'), 'markRecordUnlocked function must be defined');
  assert.ok(soundtestHtml.includes('function getUnlockedRecordsCount()'), 'getUnlockedRecordsCount function must be defined');
  assert.ok(soundtestHtml.includes('function restoreOrderByOrderId('), 'restoreOrderByOrderId recovery function must be defined');

  // 2. LocalStorage persistence key sf_unlocked_records_v1
  assert.ok(soundtestHtml.includes('sf_unlocked_records_v1'), 'Must persist unlocked records to sf_unlocked_records_v1');

  // 3. Unlocked celebration banner in modal
  assert.ok(soundtestHtml.includes('id="rpmUnlockedBanner"'), 'Modal must include celebration/delivery banner rpmUnlockedBanner');

  // 4. Clean delivery and watermark removal in openReportPreviewModal
  assert.ok(soundtestHtml.includes('const isUnlocked = isPro || (typeof isRecordUnlocked === \'function\' && isRecordUnlocked(r0));'),
    'openReportPreviewModal must check isRecordUnlocked for clean export');
  assert.ok(soundtestHtml.includes('toggleCertWatermark(!isUnlocked);'),
    'toggleCertWatermark must be controlled by !isUnlocked');

  // 5. Dual download buttons export clean PDF and PNG when isUnlocked
  assert.ok(soundtestHtml.includes('const doc = buildPDF(recs, !isUnlocked);'),
    'PDF export in modal must use !isUnlocked');
  assert.ok(soundtestHtml.includes('const canvas = buildProCertificateCanvas(stats, !isUnlocked);'),
    'PNG canvas export in modal must use !isUnlocked');

  // 6. Record list rendering includes unlocked badge and clean PDF button
  assert.ok(soundtestHtml.includes('const unlocked=isRecordUnlocked(r);'),
    'renderRecs must verify isRecordUnlocked for each record');
  assert.ok(soundtestHtml.includes('★ 无水印PDF') || soundtestHtml.includes('Official PDF'),
    'renderRecs must render official PDF label for unlocked records');

  // 7. exportPDF directly exports clean PDF when record is unlocked
  assert.ok(soundtestHtml.includes('const isUnlocked = isRecordUnlocked(r);'),
    'exportPDF must check isRecordUnlocked');

  // 8. Membership-pricing.js persists pending record and unlocks target upon WeChat payment success
  assert.ok(pricingJs.includes('sf_pending_single_record_id'),
    'membership-pricing.js must save sf_pending_single_record_id to prevent loss during mobile redirect');
  assert.ok(pricingJs.includes('markRecordUnlocked(targetRec, orderId)'),
    'handleWeChatPaymentSuccess must call markRecordUnlocked');

  // 9. Report-cert-engine.js checks isRecordUnlocked in buildPDF fallback
  assert.ok(certJs.includes('typeof isRecordUnlocked === \'function\' ? isRecordUnlocked(targetRec) : false'),
    'buildPDF in report-cert-engine.js must check isRecordUnlocked');

  // 10. Settings drawer includes single pass status and order recovery input
  assert.ok(soundtestHtml.includes('id="membershipSinglePassStatus"'),
    'Settings drawer must display single pass unlocked status');
  assert.ok(soundtestHtml.includes('id="restoreOrderIdInput"'),
    'Settings drawer must include restore order ID input');

  // 11. Report preview modal pins actions as sticky footer & upgrade modal includes optional recovery email
  assert.ok(soundtestHtml.includes('class="rpm-scroll-body"'),
    'Report preview modal must separate scrollable preview from pinned action footer');
  assert.ok(soundtestHtml.includes('id="pumEmailInput"'),
    'Pro upgrade modal must include optional recovery/receipt email input');
  assert.ok(soundtestHtml.includes('id="wxPayOrderMeta"'),
    'WeChat pay modal must include order tracking & recovery notice container');
  assert.ok(certJs.includes('if (isUnlocked)'),
    'toggleCertWatermark must only clear watermark layer when report/pro is actually unlocked');
});

test('Functional unit simulation of single pass lifecycle', () => {
  // Simulate mock storage
  const mockStorage = {};
  const localStorage = {
    getItem: (k) => mockStorage[k] || null,
    setItem: (k, v) => { mockStorage[k] = String(v); },
    removeItem: (k) => { delete mockStorage[k]; }
  };

  let membershipState = { active: false, plan: 'free' };
  const isProActive = () => ['pro', 'team', 'lifetime', 'yearly'].includes(membershipState.plan);

  function isRecordUnlocked(recordOrId) {
    if (!recordOrId) return false;
    if (isProActive()) return true;
    if (typeof recordOrId === 'object' && recordOrId.unlocked) return true;
    const id = typeof recordOrId === 'object' ? (recordOrId.id != null ? String(recordOrId.id) : null) : String(recordOrId);
    const evId = typeof recordOrId === 'object' ? (recordOrId.evidenceId || null) : null;
    const raw = localStorage.getItem('sf_unlocked_records_v1');
    if (raw) {
      const map = JSON.parse(raw);
      if (id && map[id]) return true;
      if (evId && map[evId]) return true;
    }
    return false;
  }

  function markRecordUnlocked(recordOrId, orderId = '') {
    const id = typeof recordOrId === 'object' ? recordOrId.id : recordOrId;
    const evId = typeof recordOrId === 'object' ? recordOrId.evidenceId : null;
    const now = new Date().toISOString();
    if (typeof recordOrId === 'object') {
      recordOrId.unlocked = true;
      recordOrId.unlockOrderId = orderId;
      recordOrId.unlockedAt = now;
    }
    const raw = localStorage.getItem('sf_unlocked_records_v1') || '{}';
    const map = JSON.parse(raw);
    if (id != null) map[String(id)] = { orderId, unlockedAt: now, evidenceId: evId };
    if (evId) map[evId] = { orderId, unlockedAt: now, id };
    localStorage.setItem('sf_unlocked_records_v1', JSON.stringify(map));
  }

  // Case 1: Brand new record is NOT unlocked initially
  const record1 = { id: 101, evidenceId: 'DOC-101', avgDb: 62.5 };
  assert.equal(isRecordUnlocked(record1), false, 'Initial record must be locked');

  // Case 2: Payment succeeds for record 1
  markRecordUnlocked(record1, 'sf_test_order_001');
  assert.equal(isRecordUnlocked(record1), true, 'Record 1 must be unlocked after payment');
  assert.equal(record1.unlocked, true, 'Record 1 in-memory property must be true');

  // Case 3: Page reloads (simulated by creating a new object with same id/evidenceId)
  const reloadedRecord1 = { id: 101, evidenceId: 'DOC-101', avgDb: 62.5 };
  assert.equal(isRecordUnlocked(reloadedRecord1), true, 'Reloaded record 1 must remain unlocked via localStorage');

  // Case 4: Record 2 created later on next day is NOT unlocked (single pass was consumed on record 1)
  const record2 = { id: 102, evidenceId: 'DOC-102', avgDb: 71.2 };
  assert.equal(isRecordUnlocked(record2), false, 'Subsequent record 2 must NOT be unlocked');

  // Case 5: When upgraded to PRO, all records are unlocked
  membershipState = { active: true, plan: 'yearly' };
  assert.equal(isRecordUnlocked(record2), true, 'All records must be unlocked when user has active PRO subscription');
});
