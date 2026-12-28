#!/usr/bin/env node
// Execute the shared span-drop filters and check every connection on in_otel.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const role = require('./collection_roles.cjs').observabilityRole('cribl_stream');
const defaultsPath = `${role}/defaults/main/40-otel-langfuse-pipeline.yml`;
const sourcePath = `${role}/templates/inputs/open_telemetry.yml.j2`;
const plumbingPath = `${role}/templates/pipelines/plumbing_drop.yml.j2`;
const routerTextPath = `${role}/templates/pipelines/router_text_cut.yml.j2`;
const plumbingIncludeLine = `{{ lookup('ansible.builtin.template', cribl_stream_role_dir ~ '/templates/pipelines/plumbing_drop.yml.j2') }}`;
const plumbing = fs.readFileSync(plumbingPath, 'utf8');
const defaults = fs.readFileSync(defaultsPath, 'utf8');

function readList(name) {
  const match = defaults.match(new RegExp(`^${name}:\\n((?:[ \\t]+- [^\\n]*\\n)+)`, 'm'));
  assert.ok(match, `${name} is a YAML list in the defaults`);
  return [...match[1].matchAll(/^[ \t]+- ([^\n]+)$/gm)]
    .map((item) => item[1].trim().replace(/^['"]|['"]$/g, ''));
}

function quotedFilter(template, label) {
  const match = template.match(/^ *filter: "([^"]+)"$/m);
  assert.ok(match, `${label} has one double-quoted filter`);
  return match[1];
}

const dropNames = readList('cribl_stream_otel_drop_span_names');
const dropPrefixes = readList('cribl_stream_otel_drop_span_prefixes');
const noiseAttributes = readList('cribl_stream_otel_noise_attributes');
const dropAttributes = readList('cribl_stream_otel_drop_attributes');
const redactionFields = readList('cribl_stream_otel_redaction_fields');

function compilePlumbingFilter(template, emptyPrefixes = false) {
  const line = template.match(/^ *filter: '\{\{ cribl_stream_otel_drop_span_names \| to_json \}\}.*'$/m);
  assert.ok(line, 'the plumbing drop filter is one single-quoted line');
  const rendered = line[0]
    .replace(/^ *filter: '/, '')
    .replace(/'$/, '')
    .replace('{{ cribl_stream_otel_drop_span_names | to_json }}', () => JSON.stringify(dropNames))
    .replace('{% for _prefix in cribl_stream_otel_drop_span_prefixes %} || String(name).startsWith({{ _prefix | to_json }}){% endfor %}',
      () => (emptyPrefixes ? [] : dropPrefixes).map((prefix) => ` || String(name).startsWith(${JSON.stringify(prefix)})`).join(''));
  assert.ok(!rendered.includes('{{'), 'default values resolve every plumbing template expression');
  assert.ok(!/=>|\bfunction\b|\b(?:let|const|var)\s/.test(rendered), 'the plumbing filter declares nothing');
  return rendered;
}

const plumbingFilter = compilePlumbingFilter(plumbing);
const plumbingFilterWithoutPrefixes = compilePlumbingFilter(plumbing, true);

function dropsPlumbing(name) {
  return vm.runInNewContext(plumbingFilter, { name });
}

for (const name of ['redis.mget router_budgets', 'cache.set llm_response',
  'dispatch_tool_call_with_state', 'auth /metrics/', 'auth', 'transport_worker']) {
  assert.equal(dropsPlumbing(name), true, `drops "${name}"`);
}
for (const name of ['litellm_request', 'redis', 'my.redis.get']) {
  assert.equal(dropsPlumbing(name), false, `keeps "${name}"`);
}
assert.equal(dropsPlumbing(undefined), false, 'keeps spans with no name');
assert.equal(vm.runInNewContext(plumbingFilterWithoutPrefixes, { name: 'redis.get auth_objects' }), false,
  'an empty prefix list drops nothing extra');

// Extract spans emits one event per span; Cribl's trace example exposes scope.name at the event root.
const source = fs.readFileSync(sourcePath, 'utf8');
const connections = source.match(/^    connections:\n([\s\S]*?)\n    pqEnabled:/m);
assert.ok(connections, 'the OpenTelemetry input has a connections list');
const pipelineNames = [...new Set([...connections[1].matchAll(/^\s+pipeline: ([^\s]+)$/gm)]
  .map((match) => match[1]))];
assert.ok(pipelineNames.includes('otel_traces'), 'the Langfuse pipeline is connected');
assert.equal(pipelineNames.length, 10, 'all regular and optional source connections are covered');

const sdkSpan = {
  __otlp: { type: 'traces', extracted: true },
  scope: { name: 'langfuse-sdk' },
  name: 'Claude Code - Turn 1',
  attributes: { 'langfuse.observation.input': 'private prompt text' },
};
const otherSpan = { ...sdkSpan, scope: { name: 'other-sdk' } };

for (const pipeline of pipelineNames) {
  const template = fs.readFileSync(`${role}/templates/pipelines/${pipeline}/conf.yml.j2`, 'utf8');
  // The type gate decides which signals reach the pipeline's output.
  const gate = template.match(/^ *filter: "(!(?:__e\.)?__otlp \|\| [^"]*__otlp\.type !== '(?:logs|metrics|traces)'[^"]*)"$/m);
  assert.ok(gate, `${pipeline}: has a type gate`);
  const drops = (event) => vm.runInNewContext(gate[1], { ...event, __e: event });
  // Langfuse gets the spans; the raw archive is their only second copy.
  const keeps = pipeline === 'otel_traces' || pipeline === 'trace_archive_spans';
  assert.equal(drops(sdkSpan), !keeps, `${pipeline}: ${keeps ? 'keeps' : 'drops'} a Langfuse SDK span`);
  if (gate[1].includes("'traces'")) {
    assert.equal(drops(otherSpan), false, `${pipeline}: keeps a span from another scope`);
  }
}

for (const pipeline of ['otel_traces', 'otel_traces_phoenix', 'otel_traces_to_splunk']) {
  const templatePath = `${role}/templates/pipelines/${pipeline}/conf.yml.j2`;
  const template = fs.readFileSync(templatePath, 'utf8');
  assert.equal(template.split(plumbingIncludeLine).length - 1, 1,
    `${pipeline}: uses the shared plumbing span-drop include exactly once`);
  const copiedFilters = template.match(/^ *filter: [^\n]*cribl_stream_otel_drop_span_names[^\n]*$/gm) || [];
  assert.deepEqual(copiedFilters, [], `${pipeline}: does not copy the plumbing span-drop filter`);
}

// The documented hook span names must not collide with existing plumbing drops.
// Names shown in https://langfuse.com/integrations/developer-tools/claude-code.
for (const name of ['Claude Code - Turn 1', 'Claude Generation 1', 'Tool: Read']) {
  assert.equal(dropsPlumbing(name), false, `keeps Langfuse hook span "${name}"`);
}
for (const attribute of ['langfuse.observation.input', 'langfuse.observation.output']) {
  assert.ok(!noiseAttributes.includes(attribute), `${attribute} is not in the noise list`);
  assert.ok(!dropAttributes.includes(attribute), `${attribute} is not in the drop list`);
  assert.ok(redactionFields.includes('attributes.*'), `${attribute} is covered by attribute redaction`);
}

const routerTextFilter = quotedFilter(fs.readFileSync(routerTextPath, 'utf8'), 'the router text cut');
const renderedRouterTextFilter = routerTextFilter.replace('{{ cribl_stream_router_service_name }}', 'litellm');
assert.equal(vm.runInNewContext(renderedRouterTextFilter, {
  __e: { resource: { attributes: { 'service.name': 'litellm' } }, scope: { name: 'langfuse-sdk' } },
}), false, 'the router text cut preserves hook content even if service.name is litellm');

const langfusePipeline = fs.readFileSync(`${role}/templates/pipelines/otel_traces/conf.yml.j2`, 'utf8');
assert.match(langfusePipeline,
  /# 8\. Credential redaction[\s\S]*?fields:\n\{% for field in cribl_stream_otel_redaction_fields %\}\n        - '\{\{ field \}\}'/,
  'the Langfuse leg applies every configured redaction field');

// The Langfuse leg alone drops database calls and proxy housekeeping.
const housekeeping = langfusePipeline.match(/^ *filter: '(!\(attributes && attributes\["gen_ai[^\n]*)'$/m);
assert.ok(housekeeping, 'the Langfuse leg has the housekeeping drop');
const housekeepingFilter = housekeeping[1].replace(/\{% for _prefix in cribl_stream_langfuse_drop_span_prefixes %\}[\s\S]*\{% endfor %\}/,
  () => readList('cribl_stream_langfuse_drop_span_prefixes')
    .map((prefix) => ` || String(name).startsWith(${JSON.stringify(prefix)})`).join(''));
for (const [event, dropped] of [
  [{ name: 'SELECT app', attributes: { 'db.system': 'postgresql' } }, true],
  [{ name: 'github-actions/live', attributes: { 'db.system.name': 'redis' } }, true],
  [{ name: 'litellm.background.update_spend', attributes: {} }, true],
  [{ name: 'auth /v1/chat/completions', attributes: {} }, true],
  [{ name: 'litellm_request', attributes: { 'gen_ai.request.model': 'm' } }, false],
  [{ name: 'SELECT app', attributes: { 'db.system': 'postgresql', 'gen_ai.request.model': 'm' } }, false],
  [{ name: undefined, attributes: undefined }, false],
]) {
  assert.equal(vm.runInNewContext(housekeepingFilter, event), dropped, `${event.name}: dropped is ${dropped}`);
}

// The hour bucket rewrites trace ids; SDK spans keep the traces the hook made.
const bucketFilter = langfusePipeline.match(/^ *filter: "(attributes\.agent === 'unknown'[^"]*)"$/m);
assert.equal(vm.runInNewContext(bucketFilter[1], {
  attributes: { agent: 'unknown' }, __e: { scope: { name: 'langfuse-sdk' } },
}), false, 'the hour bucket skips a Langfuse SDK span');

console.log(`Cribl span-drop filter tests passed for all ${pipelineNames.length} in_otel connections.`);
