#!/usr/bin/env node
// Check the alert pipeline and what the rendered webhook sends.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const root = `${__dirname}/..`;
const role = require('./collection_roles.cjs').observabilityRole('cribl_stream');
const pipelinePath = `${role}/templates/pipelines/grafana_alerts_ntfy/conf.yml.j2`;
const pipeline = fs.readFileSync(pipelinePath, 'utf8');

const pipelineTemplatesDirectory = `${role}/templates/pipelines`;
const pipelineTemplates = fs.readdirSync(pipelineTemplatesDirectory, { withFileTypes: true })
  .filter((entry) => entry.isDirectory())
  .map((entry) => `${pipelineTemplatesDirectory}/${entry.name}/conf.yml.j2`)
  .filter((path) => fs.existsSync(path));
assert.ok(pipelineTemplates.length > 0, 'Cribl pipeline templates exist');
for (const templatePath of pipelineTemplates) {
  const template = fs.readFileSync(templatePath, 'utf8');
  const functions = template.split(/^  - id: /m).slice(1);
  for (const block of functions) {
    const [id, ...bodyLines] = block.split('\n');
    const body = bodyLines.join('\n');
    assert.notEqual(id, 'parser', `${templatePath} uses the serde id, not parser`);
    if (id === 'unroll') {
      assert.match(body, /^      srcExpr: /m, `${templatePath} Unroll has srcExpr`);
      assert.match(body, /^      dstField: /m, `${templatePath} Unroll has dstField`);
      assert.doesNotMatch(body, /^      (?:srcField|destField): /m,
        `${templatePath} Unroll has no Parser field keys`);
    }
    if (id === 'serde') {
      assert.match(body, /^      srcField: /m, `${templatePath} serde has srcField`);
      assert.match(body, /^      dstField: /m, `${templatePath} serde has dstField`);
      assert.doesNotMatch(body, /^      destField: /m,
        `${templatePath} serde has no destField key`);
    }
  }
}

assert.match(pipeline, /sourcetype === 'grafana:alert:canary'/);
assert.match(pipeline, /sourcetype === 'nautobot:drift'/);
assert.match(pipeline, /severity === 'critical'/);
assert.match(pipeline, /levels\.includes\('critical'\)/);
assert.match(pipeline, /topic: 'critical'/);
assert.match(pipeline, /topic: 'alert'/);

const inputTemplate = fs.readFileSync(`${role}/templates/inputs.yml.j2`, 'utf8');
assert.match(inputTemplate, /output: ntfy_grafana_alerts[\s\S]*?pipeline: grafana_alerts_ntfy/);
assert.equal((inputTemplate.match(/output: ntfy_grafana_alerts/g) || []).length, 1,
  'the input connects the notification hub exactly once');
assert.match(fs.readFileSync(`${role}/templates/outputs.yml.j2`, 'utf8'),
  /typeof topic === 'string'[\s\S]*?typeof message === 'string'[\s\S]*?typeof priority === 'number'[\s\S]*?: null/,
  'the webhook validates the event topic and formatted message fields');
const roleTasks = fs.readFileSync(`${role}/tasks/main.yml`, 'utf8');
assert.match(roleTasks, /Require the ntfy destination for Grafana alert delivery/);
assert.match(roleTasks, /cribl_stream_alerts_ntfy_publish_url/,
  'Grafana alert delivery requires both ntfy endpoint URLs');

const outputTemplate = fs.readFileSync(`${role}/templates/outputs.yml.j2`, 'utf8');
const section = outputTemplate.match(
  /  ntfy_grafana_alerts:\n([\s\S]*?)(?=\n  [a-zA-Z0-9_]+:|$)/,
);
assert.ok(section, 'the ntfy output exists');
assert.match(section[1], /^    customPayloadExpression: "`\$\{events\}`"$/m,
  'the webhook uses the Cribl batch payload expression');
assert.match(section[1], /^    customEventDelimiter: "\\n"$/m,
  'the webhook uses the newline event delimiter');
const expressionLines = section[1].match(/^    customSourceExpression: >-\n((?:      .*\n)+)/m)?.[1];
assert.ok(expressionLines, 'the custom webhook expression exists');
const customSourceExpression = expressionLines.split('\n').filter(Boolean).map((line) => line.trim()).join(' ');
const webhookEvent = {
  topic: 'critical',
  message: 'compact alert summary',
  title: 'Alert',
  priority: 4,
  tags: ['warning'],
  click: 'https://splunk.example.test/search',
  _raw: '{"alerts":["full event remains in Splunk"]}',
  secret: 'must not be serialized',
};
const webhookBody = vm.runInNewContext(customSourceExpression, webhookEvent);
assert.deepEqual(JSON.parse(webhookBody), {
  topic: 'critical',
  message: 'compact alert summary',
  title: 'Alert',
  priority: 4,
  tags: ['warning'],
  click: 'https://splunk.example.test/search',
}, 'the webhook serializes only its message fields');
for (const topic of ['critical', 'alert', 'info']) {
  assert.equal(JSON.parse(vm.runInNewContext(customSourceExpression, { ...webhookEvent, topic })).topic, topic);
}
for (const topic of ['unknown', null]) {
  assert.equal(vm.runInNewContext(customSourceExpression, { ...webhookEvent, topic }), null);
}
const withoutTopic = { ...webhookEvent };
delete withoutTopic.topic;
assert.equal(vm.runInNewContext(customSourceExpression, withoutTopic), null,
  'events without an allowed topic are dropped');
assert.equal(vm.runInNewContext(customSourceExpression, { ...webhookEvent, message: '' }), null,
  'empty summaries are dropped instead of emitting a topic-only payload');
assert.equal(vm.runInNewContext(customSourceExpression, { ...webhookEvent, message: null }), null,
  'invalid summaries are dropped instead of emitting raw-event fallbacks');

process.stdout.write('Grafana alert routing and webhook checks passed.\n');
