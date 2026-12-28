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


def archive_output(output_id):
    output_template = (ROLE / 'templates/outputs/trace_archive.yml.j2').read_text()
    path_template = (ROLE / 'templates/outputs/s3_archive_path.yml.j2').read_text()
    environment = Environment()
    environment.globals['lookup'] = lambda *_args: Environment().from_string(path_template).render()
    rendered = environment.from_string(output_template).render(
        cribl_stream_trace_archive_output_id=output_id,
        cribl_stream_trace_archive_endpoint='http://127.0.0.1:9000',
        cribl_stream_trace_archive_region='test-region',
        cribl_stream_trace_archive_bucket='fixture',
        cribl_stream_trace_archive_access_key_id='fixture',
        cribl_stream_trace_archive_secret_access_key='fixture',
        cribl_stream_trace_archive_file_mb=1024,
        cribl_stream_trace_archive_file_seconds=86400 if output_id == 'trace_archive_cold' else 3600,
        cribl_stream_trace_archive_open_files=1000,
        cribl_stream_role_dir=str(ROLE))
    return yaml.safe_load(rendered)[output_id]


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
    def test_both_outputs_share_the_same_path_expression(self):
        standard = archive_output('trace_archive')
        cold = archive_output('trace_archive_cold')
        self.assertEqual(standard['partitionExpr'], cold['partitionExpr'])
        self.assertIn("instance=${String(__archive_instance || 'all')", standard['partitionExpr'])

    def test_cold_output_keeps_failed_files_staged(self):
        cold = archive_output('trace_archive_cold')
        self.assertEqual(cold['maxFileOpenTimeSec'], 86400)
        self.assertEqual(cold['maxFileIdleTimeSec'], 86400)
        self.assertEqual(cold['maxFileSizeMB'], 1024)
        self.assertEqual(cold['compressionLevel'], 'Best Compression')
        self.assertEqual(cold['maxConcurrentFileParts'], 1)
        self.assertEqual(cold['onBackpressure'], 'block')
        self.assertEqual(cold['onDiskFullBackpressure'], 'block')
        self.assertFalse(cold['deadletterEnabled'])

    def test_cold_relay_unit_is_hardened_and_loopback_only(self):
        unit = render_cold_template(
            'collectors/trace_archive_cold/rclone.service.j2',
            cribl_stream_user='cribl', cribl_stream_group='cribl',
            cribl_stream_github_actions_agent_service='openbao-cribl-stream-agent.service')
        self.assertIn('User=cribl', unit)
        self.assertIn('--addr 127.0.0.1:9000', unit)
        self.assertIn('--vfs-cache-mode off', unit)
        self.assertIn('Restart=on-failure', unit)
        self.assertIn('ProtectSystem=strict', unit)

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
        task = next(item for item in tasks if item['name'] == 'Write the relay authentication key pair')
        copy = task['ansible.builtin.copy']
        content = Environment().from_string(copy['content']).render(
            cribl_stream_trace_archive_cold_relay_access_key_id='A' * 20,
            cribl_stream_trace_archive_cold_relay_secret_access_key='s' * 40)
        self.assertEqual(content, 'RCLONE_AUTH_KEY=\'"' + 'A' * 20 + ',' + 's' * 40 + '"\'')
        self.assertEqual(copy['mode'], '0600')
        self.assertTrue(task['no_log'])

    def test_openbao_session_renewal_restarts_the_relay(self):
        agent = render_cold_template(
            'collectors/github_actions/openbao-agent.hcl.j2',
            cribl_stream_github_actions_enabled=False,
            cribl_stream_github_actions_openbao_addr='http://127.0.0.1:8200',
            cribl_stream_github_actions_approle_dir='/etc/cribl/openbao-approle',
            cribl_stream_user='cribl',
            cribl_stream_group='cribl',
            cribl_stream_trace_archive_cold_enabled=True,
            cribl_stream_trace_archive_cold_openbao_role_path='aws/creds/archive-test',
            ansible_managed='test config')
        self.assertIn('perms = "0400"', agent)
        self.assertIn('user = "cribl"', agent)
        self.assertIn('group = "cribl"', agent)
        self.assertIn('with secret "aws/creds/archive-test"', agent)
        self.assertIn('AWS_SESSION_TOKEN={{ .Data.session_token | toJSON }}', agent)
        self.assertIn('"systemctl", "restart", "rclone-trace-archive-cold.service"', agent)

    def test_cold_settings_are_ready_before_the_shared_agent_starts(self):
        main_names = [task.get('name') for task in yaml.safe_load((ROLE / 'tasks/main.yml').read_text())]
        cold_names = [task.get('name') for task in yaml.safe_load((ROLE / 'tasks/trace_archive_cold.yml').read_text())]
        setup = main_names.index('Configure cold archive')
        agent = main_names.index('Deploy GitHub Actions telemetry collectors and OpenBao agent proxy')
        validate = cold_names.index('Validate cold trace archive settings')
        directory = cold_names.index('Create the cold trace archive configuration directory')
        agent_start = cold_names.index('Start the shared OpenBao Agent for the cold archive')
        relay = cold_names.index('Start or restart the cold trace archive relay')
        self.assertLess(setup, agent)
        self.assertLess(validate, agent_start)
        self.assertLess(directory, agent_start)
        self.assertGreater(relay, agent_start)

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
            paths('trace_archive_spans', span({'service.name': 'service'},
                                             **{'langfuse.trace.metadata.profile': 'profile'})),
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
