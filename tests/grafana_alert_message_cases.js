// Runs the rendered formatter against sample notifications. Usage: node grafana_alert_message_cases.js <formatter.js>
const fs = require('fs');
const assert = require('assert');

const code = fs.readFileSync(process.argv[2], 'utf8');
const run = (raw) => {
  const event = { _raw: typeof raw === 'string' ? raw : JSON.stringify(raw) };
  new Function('__e', code)(event);
  delete event._raw;
  return event;
};
const alert = (over) => Object.assign({
  status: 'firing', startsAt: '2026-12-23T06:45:10Z', endsAt: '0001-01-01T00:00:00Z',
  labels: { alertname: 'Spend above 50 cents', severity: 'warning' },
  annotations: { summary: 'Router spend is above the line' }, values: { A: 2.03595459 },
  generatorURL: 'https://grafana.example.test/alerting/grafana/spend/view?orgId=1',
}, over);

const one = run({ status: 'firing', alerts: [alert()] });
assert.equal(one.title, 'Spend above 50 cents');
assert.equal(one.topic, 'alert');
assert.equal(one.message, '🔴 1 firing, warning, since 2026-12-23 06:45 UTC\n• Router spend is above the line (2)');
assert.deepEqual([one.priority, one.tags, one.click],
  [3, ['warning', 'observability', 'no-zammad'], 'https://grafana.example.test/alerting/grafana/spend/view?orgId=1']);

const back = run({ status: 'resolved', alerts: [alert({ status: 'resolved', endsAt: '2026-12-23T07:00:20Z' })] });
assert.equal(back.title, one.title);
assert.deepEqual([back.message, back.tags, back.priority],
  ['🟢 recovered at 2026-12-23 07:00 UTC', ['white_check_mark', 'observability', 'no-zammad'], 3]);

const disk = { alertname: 'Disk full soon', severity: 'critical' };
const mixed = run({ status: 'firing', alerts: [
  alert({ status: 'resolved', labels: { ...disk, instance: 'c:9100' } }),
  ...['a', 'b', 'd', 'e', 'f', 'g'].map((host) => alert({
    labels: { ...disk, instance: host + ':9100', mountpoint: '/tank' },
    annotations: { summary: 'Full in 3 days & < 1 TB', runbook_url: 'https://docs.example.test/disk' },
  }))] });
assert.deepEqual([mixed.tags, mixed.priority], [['warning', 'observability'], 4]);
assert.equal(mixed.message.split('\n').length, 8);
assert.ok(mixed.message.startsWith('🔴 6 firing, 1 recovered, critical'));
assert.ok(mixed.message.includes('• a:9100, /tank: Full in 3 days &amp; &lt; 1 TB'));
assert.ok(mixed.message.includes('+1 more\nWhat to do: https://docs.example.test/disk'));

const failed = run({ status: 'firing', alerts: [alert({
  labels: { alertname: 'DatasourceError', grafana_folder: 'Router', rulename: 'Fallback rate high', ref_id: 'A' },
  annotations: { summary: 'Model group [no value] fallback rate [no value]/s' },
})] });
assert.equal(failed.title, 'Grafana check failed in Router');
assert.ok(failed.message.endsWith('• Fallback rate high'));

const long = run({ alerts: [alert({
  annotations: { summary: 'x'.repeat(900) }, generatorURL: 'https://grafana.example.test/' + 'y'.repeat(200),
})] });
assert.ok(long.message.length < 280 && long.message.endsWith('… (2)'));
assert.equal(long.click, 'https://logs.example.test/search');

const symbols = run({ alerts: [alert({ annotations: { summary: '&'.repeat(200) } })] });
assert.ok(symbols.message.length < 280 && symbols.message.includes('&amp;…'));

const levels = run({ alerts: [alert(), alert({ labels: { alertname: 'Spend above 50 cents', severity: 'critical' } })] });
assert.equal(levels.priority, 4);
assert.ok(levels.message.startsWith('🔴 2 firing, critical'));

for (const bad of ['not json', '{}', { alerts: [] }, { alerts: [null] }]) {
  const event = run(bad);
  assert.deepEqual([event.title, event.priority, event.tags], ['Grafana alert could not be read', 4, ['warning', 'observability']]);
}
const partly = run({ status: 'resolved', alerts: [null, alert({ status: 'resolved' })] });
assert.deepEqual([partly.tags, partly.message.split('\n').pop()], [['warning', 'observability', 'no-zammad'], '1 entries could not be read']);
for (const bad of ['{"alerts":[', { alerts: [null] }]) {
  const event = run(bad);
  assert.equal(event.click, 'https://logs.example.test/search');
  assert.ok(!event.message.includes('alerts'));
}

// The hub cuts off a message above 4096 bytes; the title counts too.
const bytes = (event) => Buffer.byteLength(event.message + event.title, 'utf8');
const many = run({ alerts: Array.from({ length: 14 }, (_, index) => alert({
  labels: { alertname: 'Many', severity: 'warning', instance: 'entity-' + index },
  annotations: { summary: 'finding-' + index + '-' + 'b'.repeat(2700) },
})) });
assert.ok(bytes(many) <= 3500 && many.message.includes('• entity-4: finding-4-') && many.message.endsWith('+9 more'));
const unicode = run({ alerts: [alert({ annotations: { summary: '火🔥é'.repeat(1600) } })] });
assert.ok(bytes(unicode) <= 3500 && unicode.message.includes('…') && !/\uFFFD|[\uD800-\uDBFF](?![\uDC00-\uDFFF])/.test(unicode.message));

const wide = run({ alerts: Array.from({ length: 5 }, (_, index) => alert({
  labels: { alertname: '火'.repeat(200), severity: 'critical', guest: index + '火'.repeat(90), host: index + '水'.repeat(90),
    service: index + '木'.repeat(90) },
  annotations: { summary: '金'.repeat(300), runbook_url: 'https://docs.example.test/' + '土'.repeat(200) },
})) });
assert.ok(bytes(wide) <= 3500 && wide.message.split('\n').length === 7);

for (const char of ['x', 'é', '金', '🔥']) {
  const cut = run({ alerts: [alert({ annotations: { summary: char.repeat(300) }, values: {} })] }).message.split('• ')[1];
  assert.ok(Buffer.byteLength(cut) <= 200 && Buffer.byteLength(cut) > 195, char);
}

const critical = { alertname: 'Recovered', severity: 'critical' };
const over = run({ status: 'resolved', alerts: [alert({ status: 'resolved', labels: critical })] });
assert.deepEqual([over.topic, over.message.split('\n')[0].startsWith('🟢 recovered'), over.tags, over.priority],
  ['critical', true, ['white_check_mark', 'observability'], 3]);

const noData = run({ status: 'firing', alerts: [alert({
  labels: { alertname: 'DatasourceNoData', severity: 'critical', rulename: 'Router spend' }, annotations: {} })] });
assert.deepEqual([noData.title, noData.priority], ['Grafana check without data', 4]);
assert.ok(noData.message.endsWith('• Router spend'));

for (const generatorURL of [undefined, 'javascript:alert(1)', 'https://grafana.example.test/<@everyone>',
  'https://grafana.example.test/a b']) {
  assert.equal(run({ alerts: [alert({ generatorURL })] }).click, 'https://logs.example.test/search');
}
assert.ok(run({ alerts: [alert({ annotations: { summary: 'for <@everyone>' } })] }).message.includes('for &lt;@everyone&gt;'));

for (const [severity, priority] of [[undefined, 4], ['info', 3]]) {
  assert.equal(run({ alerts: [alert({ labels: { alertname: 'Level', severity } })] }).priority, priority);
}
console.log('all cases pass');
