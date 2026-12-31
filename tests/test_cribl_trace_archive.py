"""Run the raw trace archive's pipelines and path expression as Cribl evaluates them."""
import json
import subprocess
import unittest

from jinja2 import Environment
import yaml

from test_cribl_litellm_trace_contract import ROLE, render

NODE = r"""
const { pipeline, output, events } = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const C = { os: { hostname: () => 'stream01' }, Time: { strftime: (t, f) => {
  const iso = new Date(t * 1000).toISOString();
  return f.replace('%Y', iso.slice(0, 4)).replace('%m', iso.slice(5, 7))
    .replace('%d', iso.slice(8, 10)).replace('%H', iso.slice(11, 13));
} } };
// A field the event lacks reads as undefined, as it does in Cribl.
const run = (code, event) => new Function('C', 'scope', 'with (scope) { return (' + code + '); }')(C,
  new Proxy(event, {
    has: (t, k) => k in t || !(k in globalThis || k === 'C'),
    get: (t, k) => k === '__e' ? t : t[k],
  }));
process.stdout.write(JSON.stringify(events.map(event => {
  for (const step of pipeline.functions) {
    if (!run(step.filter, event)) continue;
    if (step.id === 'drop') return null;
    if (step.id === 'code') new Function('__e', step.conf.code)(event);
    if (step.id === 'eval') for (const entry of step.conf.add) event[entry.name] = run(entry.value, event);
  }
  const path = run(output.partitionExpr, event) + '/' + run(output.baseFileName, event);
  return [path, event.attributes];
})));
"""


def archive(pipeline, *events):
    template = (ROLE / 'templates/outputs/s3_archive_path.yml.j2').read_text()
    output = yaml.safe_load(Environment().from_string(template).render())
    result = subprocess.run(['node', '-e', NODE], text=True, capture_output=True, check=True, input=json.dumps(
        {'pipeline': render(pipeline), 'output': output, 'events': events}))
    return json.loads(result.stdout)


def paths(pipeline, *events):
    return [stored and stored[0] for stored in archive(pipeline, *events)]


COLD = {
    'cribl_stream_trace_archive_cold_dir': '/etc/cribl-trace-archive',
    'cribl_stream_trace_archive_cold_user': 'cribl-trace-archive',
    'cribl_stream_trace_archive_cold_agent_service': 'openbao-cribl-trace-archive.service',
}


def render_cold_template(relative_path, **values):
    template = (ROLE / 'templates' / relative_path).read_text()
    environment = Environment()
    environment.filters['bool'] = bool
    environment.filters['comment'] = lambda value: '# ' + str(value)
    return environment.from_string(template).render(**values)


def span(resource, **attributes):
    """A span that arrives two days after it started."""
    return {'__otlp': {'type': 'traces'}, '_time': 1798033005, 'start_time_unix_nano': '1797856605000000000',
            'resource': {'attributes': resource}, 'attributes': attributes}


class TraceArchivePath(unittest.TestCase):
    def test_cold_relay_runs_hardened_on_loopback_under_its_own_user(self):
        unit = render_cold_template(
            'collectors/trace_archive_cold/rclone.service.j2', **COLD, cribl_stream_trace_archive_cold_relay_port=19000)
        for line in ('User=cribl-trace-archive', 'Group=cribl-trace-archive', 'Restart=on-failure', 'ProtectSystem=strict',
                     'Environment=AWS_CONFIG_FILE=/etc/cribl-trace-archive/aws-config'):
            self.assertIn(line + '\n', unit)
        self.assertIn('--addr 127.0.0.1:19000 --vfs-cache-mode off', unit)

    def test_cold_relay_remotes_encrypt_for_deep_archive(self):
        remotes = render_cold_template(
            'collectors/trace_archive_cold/rclone.conf.j2',
            cribl_stream_trace_archive_cold_region='test-region',
            cribl_stream_trace_archive_cold_crypt_password='obscured-test-password',
            cribl_stream_trace_archive_cold_crypt_salt='obscured-test-salt')
        self.assertIn('provider = AWS', remotes)
        self.assertIn('storage_class = DEEP_ARCHIVE', remotes)
        self.assertIn('no_check_bucket = true', remotes)
        self.assertIn('remote = s3:', remotes)
        self.assertIn('filename_encryption = off', remotes)

    def test_cold_relay_auth_file_uses_rclone_key_pair_syntax(self):
        tasks = yaml.safe_load((ROLE / 'tasks/trace_archive_cold.yml').read_text())
        files = next(item for item in tasks if 'block' in item)['block']
        task = next(item for item in files if item['name'] == 'Deploy the logins of the relay')
        value = next(item['value'] for item in task['loop'] if item['name'] == 'relay.env')
        content = Environment().from_string(value).render(
            cribl_stream_trace_archive_cold_relay_access_key_id='A' * 20,
            cribl_stream_trace_archive_cold_relay_secret_access_key='s' * 40)
        self.assertEqual(content, 'RCLONE_AUTH_KEY=\'"' + 'A' * 20 + ',' + 's' * 40 + '"\'')
        self.assertEqual(task['ansible.builtin.copy']['mode'], '0600')
        self.assertTrue(task['no_log'])

    def test_the_relay_reads_its_aws_session_through_its_own_login_only(self):
        agent = render_cold_template(
            'collectors/trace_archive_cold/openbao-agent.hcl.j2', **COLD,
            cribl_stream_github_actions_openbao_addr='http://127.0.0.1:8200',
            cribl_stream_trace_archive_cold_openbao_role_path='aws/creds/archive-test', ansible_managed='test config')
        for text in ('"/etc/cribl-trace-archive/role_id"', '"/etc/cribl-trace-archive/secret_id"', 'perms = "0440"',
                     'group = "cribl-trace-archive"', 'with secret "aws/creds/archive-test"',
                     '"SessionToken": {{ .Data.session_token | toJSON }}', '"Expiration"'):
            self.assertIn(text, agent)
        for text in ('api_proxy', 'listener', 'exec {'):
            self.assertNotIn(text, agent)
        config = render_cold_template('collectors/trace_archive_cold/aws-config.j2', **COLD,
                                      cribl_stream_trace_archive_cold_region='test-region')
        self.assertIn('credential_process = /usr/bin/cat "/etc/cribl-trace-archive/aws-session.json"', config)

    def test_settings_are_checked_before_any_file_is_written(self):
        tasks = yaml.safe_load((ROLE / 'tasks/main.yml').read_text())
        names = [task['name'] for task in tasks]
        check = tasks[names.index('Check the settings of the optional parts before any file is written')]
        self.assertIn('ansible.builtin.import_tasks', check)
        self.assertIn('always', check['tags'])
        for later in ('Install required packages', 'Deploy Cribl Stream inputs configuration',
                      'Reconcile Cribl Stream outputs configuration'):
            self.assertLess(names.index(check['name']), names.index(later))

    def test_the_cold_alert_exists_only_with_the_switch(self):
        rules = ROLE.parent / 'grafana_stack/templates/alerting/rules-ai-telemetry.yml.j2'
        for enabled in (False, True):
            groups = yaml.safe_load(Environment().from_string(rules.read_text()).render(
                grafana_stack_alert_folder='Alerting', grafana_stack_alert_eval_interval='1m',
                cribl_stream_trace_archive_cold_enabled=enabled))['groups']
            found = [rule for group in groups for rule in group['rules'] if rule['uid'] == 'trace-archive-cold-failing']
            self.assertEqual(len(found), int(enabled))
        expression = found[0]['data'][0]['model']['expr']
        self.assertIn('cribl_logstream_total_dropped_events{output="s3:trace_archive_cold"}', expression)
        self.assertIn('cribl_logstream_health_outputs{output="s3:trace_archive_cold"}', expression)

    def test_a_span_lands_under_its_labels_and_its_own_start_time(self):
        self.assertEqual(
            paths('trace_archive_spans', span({'service.name': 'litellm', 'host.name': 'router01'}, agent='clerk')),
            ['year=2026/month=12/kind=trace/source=litellm/instance=clerk/day=21/router01-stream01'])

    def test_path_like_service_names_use_only_the_last_component(self):
        self.assertEqual(
            paths('trace_archive_spans', span({'service.name': 'runtime/worker', 'host.name': 'host'}, agent='clerk')),
            ['year=2026/month=12/kind=trace/source=worker/instance=clerk/day=21/host-stream01'])

    def test_profile_is_the_instance_fallback(self):
        self.assertEqual(
            paths('trace_archive_spans',
                  span({'service.name': 'service'}, **{'langfuse.trace.metadata.profile': 'profile'})),
            ['year=2026/month=12/kind=trace/source=service/instance=profile/day=21/unknown-stream01'])

    def test_span_without_an_agent_uses_all_as_instance(self):
        self.assertEqual(
            paths('trace_archive_spans', span({'service.name': 'service'})),
            ['year=2026/month=12/kind=trace/source=service/instance=all/day=21/unknown-stream01'])

    def test_every_source_has_six_folders_whatever_its_labels_hold(self):
        found = paths('trace_archive_spans', span({}), span({'service.name': ''}),
                      span({'service.name': 'a/b', 'host.name': '../x'}, agent='c/d e'))
        inputs = yaml.safe_load((ROLE / 'defaults/main/45-trace-archive.yml').read_text())[
            'cribl_stream_trace_archive_session_inputs']
        found += paths('trace_archive_sessions',
                       *({'__inputId': f'tcpjson:in_ai_{name}', '_time': 1, 'host': 'h'} for name in inputs),
                       {'__inputId': 'tcpjson:in_ai_agy_cli', '_time': 1, 'datatype': 'gemini-cli-chat'},
                       {'__inputId': 'tcpjson:in_cribl_s2s', '_time': 1, 'sourcetype': 'zcode:cli', 'host': 'h/i'})
        for path in found:
            with self.subTest(path=path):
                self.assertRegex(path, r'^year=\d{4}/month=\d\d/kind=[^/]+/source=[^/]+/instance=[^/]+/day=\d\d/[^/]+-stream01$')

    def test_the_routers_text_is_stored_once_and_never_lost(self):
        copies = {'input.value': 'Q', 'llm.input_messages.0.message.content': 'Q',
                  'langfuse.observation.input': '[Q]', 'langfuse.observation.output': '[A]',
                  'output.value': 'A', 'llm.output_messages.0.message.content': 'A', 'llm.is_streaming': True}
        router = {'service.name': 'litellm'}
        both, question_only, other = (stored[1] for stored in archive(
            'trace_archive_spans',
            span(router, **copies, **{'gen_ai.input.messages': '[Q]', 'gen_ai.output.messages': '[A]'}),
            span(router, **copies, **{'gen_ai.input.messages': '[Q]'}),
            span({'service.name': 'other'}, **copies)))
        self.assertEqual(both, {'gen_ai.input.messages': '[Q]', 'gen_ai.output.messages': '[A]',
                                'llm.is_streaming': True})
        self.assertEqual(question_only['output.value'], 'A')
        self.assertNotIn('input.value', question_only)
        self.assertEqual(other, copies)

    def test_only_zcode_sessions_leave_the_shared_input(self):
        self.assertEqual(paths('trace_archive_sessions', {'__inputId': 'tcpjson:in_cribl_s2s', '_time': 1,
                                                          'sourcetype': 'syslog'}), [None])


if __name__ == '__main__':
    unittest.main(verbosity=2)
