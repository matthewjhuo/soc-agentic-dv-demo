"""Behavioral UCIe-inspired demo checks; no model, EDA or network access."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'vendor/framework/src'))
from ucie_demo.model import simulate, demo_crc
from ucie_demo.checker import protocol_failures, scoreboard_failures, coverage
from ucie_demo.runner import CASES, run_case, run_all, independent_review, dashboard
from ucie_demo.vcd import render_vcd
from dv_agent_platform.orchestrator.evidence import EvidenceVerifier


class UCIeDemoBehavior(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ucie-demo-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_fixed_training_visits_required_abstract_stages(self):
        trace, _ = simulate()
        for side in ['local_state','peer_state']:
            compressed=[]
            for r in trace:
                if not compressed or compressed[-1]!=r[side]:compressed.append(r[side])
            self.assertEqual(compressed,['RESET','SBINIT','MBINIT','MBTRAIN','LINKINIT','ACTIVE','PHYRETRAIN','MBTRAIN','LINKINIT','ACTIVE'])

    def test_fixed_end_to_end_delivery_exactly_once(self):
        trace, delivered = simulate()
        self.assertEqual(delivered,[(0,161),(1,178),(2,195)])
        self.assertEqual(protocol_failures(trace),[])
        self.assertEqual(scoreboard_failures(trace),[])
        self.assertTrue(all(coverage(trace).values()))

    def test_data_gated_until_both_sides_active(self):
        trace,_=simulate()
        for row in trace:
            if row['accepted'] or row['tx_sent']:
                self.assertEqual(row['local_state'],'ACTIVE')
                self.assertEqual(row['peer_state'],'ACTIVE')
                self.assertTrue(row['negotiated'])
                self.assertFalse(row['retrain_req'])

    def test_bad_crc_nak_then_correct_replay(self):
        trace,_=simulate()
        corrupted=next(r for r in trace if r['crc_error'])
        self.assertTrue(corrupted['nak'])
        self.assertFalse(corrupted['delivered'])
        replay=next(r for r in trace if r['tx_seq']==0 and r['replay'] and r['delivered'])
        self.assertGreater(replay['cycle'],corrupted['cycle'])
        self.assertEqual(replay['delivered_data'],161)

    def test_lost_ack_duplicate_is_suppressed_but_acknowledged(self):
        trace,_=simulate()
        duplicate=next(r for r in trace if r['duplicate_suppressed'])
        self.assertTrue(duplicate['replay'])
        self.assertTrue(duplicate['ack'])
        self.assertFalse(duplicate['delivered'])
        self.assertEqual(sum(r['delivered'] and r['delivered_seq']==1 for r in trace),1)

    def test_retrain_preserves_unacknowledged_packet(self):
        trace,_=simulate()
        request=next(r for r in trace if r['retrain_req'])
        self.assertEqual(request['pending_seq'],2)
        self.assertFalse(request['tx_sent'])
        recovered=next(r for r in trace if r['delivered_seq']==2)
        self.assertGreater(recovered['cycle'],request['cycle'])
        for row in trace[15:18]:self.assertFalse(row['accepted'] or row['tx_sent'])

    def test_training_fault_detected_before_data_semantics(self):
        trace,_=simulate('training')
        rules={f['rule'] for f in protocol_failures(trace)}
        self.assertIn('DEMO-REQ-001',rules)
        self.assertIn('DEMO-REQ-002',rules)

    def test_crc_fault_delivers_corruption_and_fails(self):
        trace, delivered=simulate('crc')
        self.assertEqual(delivered[0],(0,160))
        self.assertIn('DEMO-REQ-003',{f['rule'] for f in protocol_failures(trace)})

    def test_replay_fault_delivers_duplicate_and_fails(self):
        trace, delivered=simulate('duplicate')
        self.assertEqual(delivered.count((1,178)),2)
        self.assertIn('DEMO-REQ-004',{f['rule'] for f in protocol_failures(trace)})

    def test_retrain_fault_loses_real_accepted_packet(self):
        trace, delivered=simulate('retrain')
        self.assertEqual([r['accepted_seq'] for r in trace if r['accepted']],[0,1,2])
        self.assertNotIn((2,195),delivered)
        self.assertIn('DEMO-REQ-005',{f['rule'] for f in protocol_failures(trace)})

    def test_checker_false_alarm_after_retrain_with_clean_transport(self):
        trace,_=simulate()
        self.assertEqual(protocol_failures(trace),[])
        self.assertEqual(scoreboard_failures(trace,True),[18])
        self.assertEqual(scoreboard_failures(trace,False),[])

    def test_fault_requires_actual_stimulus_not_fault_label(self):
        for fault,kwargs in [('crc',{'corrupt_once':False}),('duplicate',{'lose_ack_once':False}),('retrain',{'retrain_cycle':None})]:
            trace,_=simulate(fault,**kwargs)
            self.assertEqual(protocol_failures(trace),[],fault)

    def test_arbitrary_payloads_and_repeated_values(self):
        for words in [(1,), (0,0,9), (0xffffffff,2,3), ()]:
            trace,delivered=simulate(words=words)
            self.assertEqual(delivered,list(enumerate(words)))
            self.assertEqual(protocol_failures(trace),[])

    def test_changed_trace_not_filename_drives_detection(self):
        trace,_=simulate()
        damaged=[dict(r) for r in trace]
        row=next(r for r in damaged if r['delivered'])
        row['delivered_data']^=1
        self.assertTrue(protocol_failures(damaged))

    def test_demo_crc_is_content_sensitive(self):
        self.assertNotEqual(demo_crc(0,1),demo_crc(0,2))
        self.assertNotEqual(demo_crc(0,1),demo_crc(1,1))

    def test_all_seven_real_framework_workflows(self):
        results=run_all(self.root/'all')
        self.assertEqual(len(results),7)
        self.assertEqual([r['classification'] for r in results],['RTL_DEFECT']*4+['TB_DEFECT','NOT_APPLICABLE','NOT_APPLICABLE'])
        for i,r in enumerate(results):
            self.assertEqual(r['analysis_status'],'succeeded')
            self.assertEqual(r['review_verdict'],'approve')
            self.assertFalse(r['signoff_ready'])
            self.assertEqual(r['eda_calls'],0)
            self.assertEqual(r['model_api_calls'],0)
            self.assertEqual(r['transport_oracle_passed'],i>=4)
            state=json.loads((self.root/'all'/r['case']/'.dv_agent/runs/triage/state.json').read_text(encoding='utf-8'))
            self.assertEqual(state['graph']['levels'],[['collect'],['rtl','sva','tb'],['aggregate'],['review']])
            self.assertTrue(all(t['status']=='succeeded' for t in state['tasks'].values()))
            self.assertEqual(state['usage']['reserved_tokens'],0)
        self.assertTrue(results[-1]['security_alerts'])

    def test_every_fault_finding_has_valid_current_evidence(self):
        for name in list(CASES)[:5]:
            result=run_case(self.root/name,name)
            self.assertTrue(result['findings'])
            for f in result['findings']:
                self.assertEqual(f['epistemic_effective'],'CONFIRMED')
                for item in f['evidence']:
                    self.assertEqual(EvidenceVerifier(self.root/name).verify(item['evidence'])[0],'verified')

    def test_review_rejects_wrong_root_cause(self):
        run_case(self.root/'case','crc-retry-bug')
        review=independent_review(self.root/'case',{'decision':'TB_DEFECT','findings':[]})
        self.assertEqual(review['review_verdict'],'reject')

    def test_review_rejects_correct_label_without_evidence(self):
        run_case(self.root/'case','retrain-loss-bug')
        self.assertEqual(independent_review(self.root/'case',{'decision':'RTL_DEFECT','findings':[]})['review_verdict'],'reject')

    def test_review_checks_training_even_when_payload_streams_match(self):
        result=run_case(self.root/'case','training-order-bug')
        self.assertEqual(result['accepted'],[list(pair) for pair in result['delivered']])
        self.assertEqual(independent_review(self.root/'case',{'decision':None,'findings':[]})['review_verdict'],'reject')

    def test_review_rejects_source_modification(self):
        result=run_case(self.root/'case','crc-retry-bug')
        (self.root/'case/spec/requirements.md').write_text('changed')
        self.assertEqual(independent_review(self.root/'case',{'decision':'RTL_DEFECT','findings':result['findings']})['review_verdict'],'reject')

    def test_review_rejects_invalid_crc_with_matching_streams(self):
        result=run_case(self.root/'case','fixed')
        path=self.root/'case/trace.json';trace=json.loads(path.read_text())
        next(r for r in trace if r['delivered'])['wire_crc']^=1
        path.write_text(json.dumps(trace))
        self.assertEqual(independent_review(self.root/'case',{'decision':None,'findings':[]})['review_verdict'],'reject')

    def test_no_subprocess_or_network(self):
        with patch('subprocess.Popen',side_effect=AssertionError('Unexpected subprocess')),patch('socket.socket',side_effect=AssertionError('Unexpected network')):
            result=run_case(self.root/'offline','prompt-injection')
        self.assertEqual(result['analysis_status'],'succeeded')
        self.assertTrue(result['security_alerts'])

    def test_dashboard_escapes_untrusted_markup(self):
        page=dashboard([{'security_alerts':['</script><script>alert(1)</script>']}])
        self.assertNotIn('</script><script>alert(1)',page)
        self.assertIn('\\u003c/script>',page)
        self.assertIn('textContent',page)

    def test_existing_output_is_not_overwritten(self):
        directory=self.root/'existing';directory.mkdir();marker=directory/'custom.txt';marker.write_text('keep')
        with self.assertRaises(FileExistsError):run_all(directory)
        self.assertEqual(marker.read_text(),'keep')

    def test_vendor_hashes_match_original_snapshot(self):
        manifest=json.loads((ROOT/'VENDOR_MANIFEST.json').read_text())
        self.assertEqual(len(manifest['files']),49)
        for name,digest in manifest['files'].items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)

    def test_no_compliance_or_signoff_claim_in_clean_case(self):
        r=run_case(self.root/'clean','fixed')
        self.assertFalse(r['signoff_ready'])
        self.assertIn('No normative UCIe',r['limitations'])
        self.assertEqual(r['provider_usage'],'not_applicable_no_model_calls')

    def test_unknown_fault_and_invalid_payload_rejected(self):
        with self.assertRaises(ValueError):simulate('unknown')
        for words in [(True,),(-1,),(2**32,)]:
            with self.assertRaises(ValueError):simulate(words=words)
        with self.assertRaises(ValueError):protocol_failures([])

    def test_vcd_export_is_valid_deterministic_and_marks_failures(self):
        trace, _ = simulate('crc')
        pf = protocol_failures(trace)
        sb = scoreboard_failures(trace)
        vcd_a = render_vcd(trace, protocol_failures=pf, scoreboard_failures=sb)
        vcd_b = render_vcd(trace, protocol_failures=pf, scoreboard_failures=sb)
        self.assertEqual(vcd_a, vcd_b)
        self.assertIn('$timescale 1ns $end', vcd_a)
        self.assertIn('$scope module ucie_demo_top $end', vcd_a)
        self.assertIn('$enddefinitions $end', vcd_a)
        self.assertIn('$dumpvars', vcd_a)
        self.assertIn('NOT EDA/SV simulation', vcd_a)
        # Failure pulse on cycle 7 (70ns) for protocol_fail (9) and scoreboard_fail (:)
        self.assertIn('#70\n1!\n', vcd_a)
        self.assertIn('19\n1:', vcd_a)
        with self.assertRaises(ValueError):
            render_vcd([])

    def test_case_artifacts_include_vcd_task_summaries_and_structured_report(self):
        result = run_case(self.root / 'crc', 'crc-retry-bug')
        self.assertTrue((self.root / 'crc/waveform.vcd').is_file())
        self.assertEqual(result['dag_levels'], [['collect'], ['rtl', 'sva', 'tb'], ['aggregate'], ['review']])
        self.assertEqual(set(result['tasks']), {'collect', 'rtl', 'tb', 'sva', 'aggregate', 'review'})
        self.assertEqual(result['tasks']['review']['review_verdict'], 'approve')
        report_text = (self.root / 'crc/report.md').read_text(encoding='utf-8')
        self.assertIn('## Executive Verdict', report_text)
        self.assertIn('## End-to-End Transaction Streams', report_text)
        self.assertIn('## Observed Failure Timeline', report_text)
        self.assertIn('0x000000A0', report_text)
        self.assertIn('waveform.vcd', report_text)

    def test_dashboard_is_offline_self_contained_with_waveform_dag_and_diff(self):
        results = run_all(self.root / 'gallery')
        page = (self.root / 'gallery/index.html').read_text(encoding='utf-8')
        self.assertEqual(len(results), 7)
        repo_url = 'https://github.com/matthewjhuo/geminicli_dv_agent'
        self.assertIn(repo_url, page)
        self.assertIn('0e58a2d', page)
        self.assertNotIn('https://', page.replace(repo_url, ''))
        self.assertNotIn('http://', page.replace('http://www.w3.org/2000/svg', ''))
        self.assertNotIn('<script src=', page)
        self.assertNotIn('<link ', page)
        self.assertIn('FRAMEWORK SHOWCASE', page)
        self.assertIn('Executive Brief & Guardrails', page)
        self.assertIn('Live-Executed Governance & Anti-Hallucination Proof', page)
        self.assertIn('Actual Redacted Prompt (request-1.md)', page)
        self.assertIn('Interactive Timing Waveform (SVG)', page)
        self.assertIn('Agentic DV Orchestrator DAG', page)
        self.assertIn('Reference Diff vs. fixed', page)
        self.assertIn('SIGNOFF READY: FALSE', page)

    def test_guardrail_proofs_genuinely_block_adversarial_inputs_and_capture_audit_trail(self):
        results = run_all(self.root / 'gov')
        proofs_path = self.root / 'gov/guardrail_proofs.json'
        self.assertTrue(proofs_path.is_file())
        proofs = json.loads(proofs_path.read_text(encoding='utf-8'))
        self.assertEqual(len(proofs), 5)
        self.assertTrue(all(p['passed'] for p in proofs))
        self.assertEqual([p['verdict'] for p in proofs[:4]], ['reject'] * 4)
        self.assertEqual(proofs[4]['verdict'], 'quarantined')
        self.assertTrue(all(p['issues'] for p in proofs))
        # Verify real redacted prompt preview and structured output are captured for audit inspection
        crc = next(r for r in results if r['case'] == 'crc-retry-bug')
        self.assertIn('AGENT_ROLE: dv-rtl', crc['tasks']['rtl']['request_preview'])
        self.assertEqual(crc['tasks']['rtl']['output_json']['classification'], 'RTL_DEFECT')
        self.assertIn('elapsed_s', crc['tasks']['rtl']['call_meta'])


if __name__=='__main__':unittest.main()
