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


if __name__=='__main__':unittest.main()
