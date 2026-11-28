"""Hands-on workflow behavior and optional Gemini adapter boundaries."""
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'vendor/framework/src'))
from ucie_demo.session import plan,doctor,live_backend,inspect_run,compare,walkthrough,RecordingBackend,RolePromptGeminiBackend,cli
from ucie_demo.runner import run_case,output,main
from dv_agent_platform.orchestrator.backends import MockBackend,GeminiCliBackend,BackendResult
from dv_agent_platform.errors import BackendError


class SessionBehavior(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='dv-session-');self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)

    def test_plan_previews_real_graph_without_writes_or_backend(self):
        with patch('subprocess.Popen',side_effect=AssertionError('Unexpected subprocess')),patch('socket.socket',side_effect=AssertionError('Unexpected network')):
            p=plan('crc-retry-bug','Why is corrupt data delivered?',backend='gemini')
        self.assertFalse(p['writes_files']);self.assertFalse(p['calls_model'])
        self.assertEqual(list(self.root.iterdir()),[])
        self.assertEqual(p['graph']['levels'],[['collect'],['rtl','sva','tb'],['aggregate'],['review']])
        self.assertTrue(all('Why is corrupt data delivered?' in t['objective'] for t in p['graph']['tasks'] if t['agent']))

    def test_injection_plan_names_the_actual_untrusted_input(self):
        p=plan('prompt-injection')
        self.assertIn('rtl/untrusted_comment.sv',p['graph']['tasks'][0]['objective'])

    def test_doctor_does_not_probe_or_call_models_by_default(self):
        with patch('subprocess.run',side_effect=AssertionError('Unexpected process')):
            r=doctor()
        self.assertFalse(r['model_requests_made'])
        self.assertFalse(r['native_skills_commands_installed'])

    def test_live_requires_authorization_before_any_probe_or_write(self):
        with patch('subprocess.run',side_effect=AssertionError('Unexpected probe')):
            with self.assertRaisesRegex(ValueError,'execute-model'):live_backend(execute=False)
        with patch('sys.stderr',new_callable=io.StringIO):
            code=cli(['run','--case','fixed','--backend','gemini','--output',str(self.root/'denied')])
        self.assertNotEqual(code,0);self.assertFalse((self.root/'denied').exists())

    def test_doctor_rejects_unverified_plan_flag(self):
        responses=[subprocess.CompletedProcess([],0,'version 1',''),subprocess.CompletedProcess([],0,'-p -o --approval-mode default','')]
        with patch('subprocess.run',side_effect=responses):r=doctor(['fake'],probe=True)
        self.assertFalse(r['gemini']['verified'])

    def test_live_rejects_missing_cli(self):
        with patch('subprocess.run',side_effect=FileNotFoundError('No CLI')):
            with self.assertRaises(ValueError):live_backend(['missing'],execute=True)

    def test_question_and_real_artifacts_reach_recorded_agent_prompt(self):
        destination=self.root/'case';run_case(destination,'crc-retry-bug',question='Explain CRC delivery only')
        data=inspect_run(destination,'rtl')
        request=data['actual_requests'][0]
        self.assertIn('Explain CRC delivery only',request)
        self.assertIn('source="trace.json"',request)
        self.assertIn('"crc_error": true',request)
        self.assertIn('source="spec/requirements.md"',request)
        self.assertIn('AGENT_ROLE: dv-rtl',request)
        self.assertEqual(data['state']['output']['classification'],'RTL_DEFECT')
        self.assertEqual(json.loads((destination/'agents/rtl/output.json').read_text()),data['state']['output'])
        self.assertTrue((destination/'GEMINI.md').is_file())

    def test_recording_sends_the_exact_redacted_prompt(self):
        captures=[]
        class Backend:
            def invoke(self,agent,prompt,task_id,timeout):
                captures.append(prompt)
                return BackendResult('safe',1,1,0)
        record=RecordingBackend(Backend(),self.root/'agents')
        secret='token'+'=not_a_real_secret_123456'
        record.invoke('dv-rtl','question '+secret,'rtl',10)
        stored=(self.root/'agents/rtl/request-1.md').read_text()
        self.assertEqual(stored,captures[0]);self.assertNotIn('not_a_real_secret',stored)
        self.assertIn('[REDACTED]',stored)

    def test_recording_preserves_failed_invocation_without_fake_output(self):
        backend=MockBackend({'rtl':RuntimeError('backend failed')})
        record=RecordingBackend(backend,self.root/'agents')
        with self.assertRaises(RuntimeError):record.invoke('dv-rtl','test','rtl',10)
        call=json.loads((self.root/'agents/rtl/call-1.json').read_text())
        self.assertEqual(call['status'],'failed')
        self.assertFalse((self.root/'agents/rtl/response-1.txt').exists())

    def test_blocked_collect_does_not_invent_review_or_classification(self):
        response=output('dv-debug','collect');response['status']='needs_input'
        result=run_case(self.root/'blocked','fixed',backend=MockBackend({'collect':response}))
        self.assertEqual(result['analysis_status'],'needs_input')
        self.assertEqual(result['classification'],'UNDETERMINED')
        self.assertEqual(result['review_verdict'],'missing')
        state=inspect_run(self.root/'blocked')
        self.assertEqual(state['tasks']['review']['status'],'skipped')

    def test_inspection_does_not_execute_a_backend(self):
        run_case(self.root/'case','crc-retry-bug')
        with patch('subprocess.Popen',side_effect=AssertionError('Unexpected process')):
            r=inspect_run(self.root/'case')
        self.assertEqual(r['review_history'][-1]['verdict'],'approve')
        with self.assertRaises(ValueError):inspect_run(self.root/'case','../../other')

    def test_comparison_is_explicitly_a_reference_not_applied_patch(self):
        run_case(self.root/'bad','crc-retry-bug');run_case(self.root/'good','fixed')
        r=compare(self.root/'bad',self.root/'good')
        self.assertEqual(r['before']['classification'],'RTL_DEFECT')
        self.assertEqual(r['after']['classification'],'NOT_APPLICABLE')
        self.assertFalse(r['source_files_modified'])
        self.assertFalse(r['before']['transport_oracle_passed']);self.assertTrue(r['after']['transport_oracle_passed'])

    def test_walkthrough_actually_runs_and_records_all_six_steps(self):
        with patch('subprocess.Popen',side_effect=AssertionError('Unexpected process')),patch('socket.socket',side_effect=AssertionError('Unexpected network')),patch('sys.stdout',new_callable=io.StringIO):
            root=walkthrough(self.root/'session')
        session=json.loads((root/'session.json').read_text())
        self.assertTrue(session['analysis_completed']);self.assertEqual(len(session['steps']),6)
        self.assertEqual(session['model_calls'],0)
        self.assertTrue((root/'failure/agents/review/response-1.txt').is_file())
        self.assertIn('exact redacted prompt',(root/'WALKTHROUGH.md').read_text())
        self.assertTrue((root/'GEMINI_FOLLOWUP.txt').is_file())

    def test_legacy_cli_still_runs_all_cases(self):
        with patch('sys.stdout',new_callable=io.StringIO):code=main(['--output',str(self.root/'all')])
        self.assertEqual(code,0)
        self.assertEqual(len(json.loads((self.root/'all/summary.json').read_text())),7)

    def test_real_gemini_backend_class_via_subprocess_test_double(self):
        # This exercises adapter integration, NOT a real Gemini/API execution.
        calls=[]
        def fake_run(argv,**kwargs):
            calls.append(argv)
            prompt=argv[argv.index('-p')+1]
            task=re.search(r'TASK_ID: (\w+)',prompt).group(1)
            agent=re.search(r'AGENT_ROLE: ([\w-]+)',prompt).group(1)
            response=output(agent,task)
            if task=='review':response.update(review_verdict='approve',review_issues=[])
            self.assertEqual(argv[argv.index('--approval-mode')+1],'plan')
            return subprocess.CompletedProcess(argv,0,json.dumps({'response':json.dumps(response),'stats':{'models':{'test-double':{'tokens':{'prompt':10,'candidates':10}}}}}), '')
        backend=RolePromptGeminiBackend(command=['not-a-real-gemini'])
        with patch('subprocess.run',side_effect=fake_run):r=run_case(self.root/'model-shim','fixed',backend=backend)
        self.assertEqual(r['backend'],'gemini_cli');self.assertEqual(r['model_cli_invocations'],5)
        self.assertIsNone(r['model_api_calls']);self.assertEqual(len(calls),5)
        self.assertEqual(r['review_kind'],'model_review_same_provider_not_human')
        self.assertEqual(r['analysis_status'],'succeeded')
        self.assertTrue((self.root/'model-shim/usage.json').is_file())

    def test_live_role_is_plain_prompt_not_unverified_native_agent(self):
        backend=RolePromptGeminiBackend(command=["gemini"])
        argv=backend.build_argv("dv-rtl","AGENT_ROLE: dv-rtl\nTASK_ID: rtl")
        prompt=argv[argv.index("-p")+1]
        self.assertEqual(prompt,"AGENT_ROLE: dv-rtl\nTASK_ID: rtl")
        self.assertNotIn("@dv-rtl",prompt)
        self.assertEqual(argv[argv.index("--approval-mode")+1],"plan")

    def test_live_model_cannot_silently_fall_back_to_mock(self):
        backend=GeminiCliBackend(command=['missing'])
        with patch('subprocess.run',side_effect=FileNotFoundError('missing')):
            with self.assertRaises(BackendError):run_case(self.root/'broken','fixed',backend=backend)
        state=inspect_run(self.root/'broken')
        self.assertEqual(state['status'],'failed')
        self.assertFalse((self.root/'broken/result.json').exists())

    def test_bad_cli_run_is_nonzero(self):
        with patch('sys.stderr',new_callable=io.StringIO):
            code=cli(['run','--output',str(self.root/'bad'),'--token-budget','-1'])
        self.assertNotEqual(code,0);self.assertFalse((self.root/'bad').exists())

    def test_walkthrough_generates_interactive_dashboard_vcd_and_dossier(self):
        with patch('subprocess.Popen',side_effect=AssertionError('Unexpected process')),patch('socket.socket',side_effect=AssertionError('Unexpected network')),patch('sys.stdout',new_callable=io.StringIO):
            root=walkthrough(self.root/'pro-session')
        self.assertTrue((root/'index.html').is_file())
        self.assertTrue((root/'failure/waveform.vcd').is_file())
        self.assertTrue((root/'reference/waveform.vcd').is_file())
        html_text=(root/'index.html').read_text(encoding='utf-8')
        self.assertIn('failure/',html_text)
        self.assertIn('reference/',html_text)
        self.assertIn('crc-retry-bug',html_text)
        self.assertIn('wt-guard-wrong-cls',html_text)
        self.assertIn('wt-guard-no-evidence',html_text)
        md_text=(root/'WALKTHROUGH.md').read_text(encoding='utf-8')
        self.assertIn('```mermaid',md_text)
        self.assertIn('Failure-Window Trace Excerpt',md_text)
        self.assertIn('<details>',md_text)

    def test_executive_brief_exists_with_honest_scope_boundaries(self):
        brief=(ROOT/'docs/EXECUTIVE_BRIEF.md').read_text(encoding='utf-8')
        self.assertIn('https://github.com/matthewjhuo/geminicli_dv_agent',brief)
        self.assertIn('signoff_ready=false',brief)
        self.assertIn('EvidenceVerifier',brief)
        self.assertIn('tb-retrain-clear',brief)
        self.assertIn('prompt-injection',brief)
        doc=doctor()
        self.assertEqual(doc['framework']['repository'],'https://github.com/matthewjhuo/geminicli_dv_agent')
        self.assertEqual(doc['framework']['vendored_files'],49)

    def test_cli_summary_format_preserves_default_json_and_renders_human_text(self):
        buf=io.StringIO()
        with patch('sys.stdout',buf):
            code=cli(['doctor','--format','summary'])
        self.assertEqual(code,0)
        self.assertIn('Default backend: mock',buf.getvalue())
        buf2=io.StringIO()
        with patch('sys.stdout',buf2):
            code2=cli(['plan','--case','crc-retry-bug','--format','summary'])
        self.assertEqual(code2,0)
        self.assertIn('DAG Levels:',buf2.getvalue())


if __name__=='__main__':unittest.main()
