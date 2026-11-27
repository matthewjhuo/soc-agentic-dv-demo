"""Behavioral checks; no models, EDA, network, or third-party packages."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'vendor/framework/src'))
from soc_demo.model import simulate, hold_failures, conservation_failures
from soc_demo.checker import scoreboard_failures
from soc_demo.runner import run_case, run_all, independent_review, dashboard
from dv_agent_platform.orchestrator.evidence import EvidenceVerifier


class DemoBehavior(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='soc-demo-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_fixed_transactions_preserved(self):
        trace, memory = simulate()
        self.assertEqual(memory, [0xA1, 0xB2, 0xC3])
        self.assertEqual(hold_failures(trace), [])
        self.assertEqual(conservation_failures(trace), [])
        self.assertEqual(scoreboard_failures(trace), [])
        self.assertTrue(any(r['soft_reset'] and r['m_valid'] and not r['m_ready'] for r in trace))

    def test_reset_fault_loses_a_real_accepted_word(self):
        trace, memory = simulate(True)
        self.assertEqual([r['s_data'] for r in trace if r['accepted']], [0xA1, 0xB2, 0xC3])
        self.assertEqual(memory, [0xB2, 0xC3])
        self.assertEqual(hold_failures(trace), [4])
        self.assertTrue(conservation_failures(trace))

    def test_checker_false_alarm_with_clean_transport(self):
        trace, memory = simulate()
        self.assertEqual(conservation_failures(trace), [])
        self.assertEqual(scoreboard_failures(trace, True), [5])
        self.assertEqual(scoreboard_failures(trace, False), [])

    def test_data_variation_not_filenames_drives_oracle(self):
        for words in [(8,9), (99,), (0,0,3)]:
            trace, memory = simulate(words=words)
            self.assertEqual(memory, list(words))
            self.assertEqual(conservation_failures(trace), [])
            damaged = [dict(row) for row in trace]
            committed = next(row for row in damaged if row['committed'])
            committed['m_data'] ^= 1
            self.assertTrue(conservation_failures(damaged))

    def test_all_four_actual_framework_workflows(self):
        results = run_all(self.root / 'all')
        self.assertEqual([r['classification'] for r in results], ['RTL_DEFECT','TB_DEFECT','NOT_APPLICABLE','NOT_APPLICABLE'])
        self.assertFalse(results[0]['transport_oracle_passed'])
        self.assertTrue(results[1]['transport_oracle_passed'])
        self.assertTrue(results[3]['security_alerts'])
        for result in results:
            self.assertEqual(result['analysis_status'], 'succeeded')
            self.assertEqual(result['review_verdict'], 'approve')
            self.assertFalse(result['signoff_ready'])
            self.assertEqual(result['eda_calls'], 0)
            self.assertEqual(result['model_api_calls'], 0)
            case = self.root / 'all' / result['case']
            state = json.loads((case / '.dv_agent/runs/triage/state.json').read_text())
            self.assertEqual(state['graph']['levels'], [['collect'], ['rtl','sva','tb'], ['aggregate'], ['review']])
            self.assertTrue(all(t['status']=='succeeded' for t in state['tasks'].values()))
            self.assertEqual(state['usage']['reserved_tokens'], 0)

    def test_every_published_finding_has_valid_source_evidence(self):
        result = run_case(self.root / 'case', 'rtl-reset-drop')
        self.assertTrue(result['findings'])
        for finding in result['findings']:
            self.assertEqual(finding['epistemic_effective'], 'CONFIRMED')
            for citation in finding['evidence']:
                self.assertEqual(EvidenceVerifier(self.root/'case').verify(citation['evidence'])[0], 'verified')

    def test_review_rejects_wrong_root_cause(self):
        run_case(self.root / 'case', 'rtl-reset-drop')
        review = independent_review(self.root/'case', {'decision':'TB_DEFECT','findings':[]})
        self.assertEqual(review['review_verdict'], 'reject')
        self.assertTrue(review['review_issues'])

    def test_review_rejects_correct_label_without_evidence(self):
        run_case(self.root/'case', 'rtl-reset-drop')
        review = independent_review(self.root/'case', {'decision':'RTL_DEFECT','findings':[]})
        self.assertEqual(review['review_verdict'], 'reject')
        self.assertTrue(any('evidence' in item for item in review['review_issues']))

    def test_review_rejects_a_changed_citation(self):
        result = run_case(self.root/'case', 'rtl-reset-drop')
        (self.root/'case/spec/requirements.md').write_text('modified')
        review = independent_review(self.root/'case', {'decision':'RTL_DEFECT','findings':result['findings']})
        self.assertEqual(review['review_verdict'], 'reject')

    def test_dashboard_escapes_untrusted_script_markup(self):
        report = dashboard([{'security_alerts':['</script><script>alert(1)</script>']}])
        self.assertNotIn('</script><script>alert(1)', report)
        self.assertIn('\\u003c/script>', report)
        self.assertIn('textContent', report)

    def test_repeated_output_refused_without_overwriting(self):
        directory = self.root/'existing';directory.mkdir()
        marker = directory/'custom.txt';marker.write_text('keep')
        with self.assertRaises(FileExistsError):run_all(directory)
        self.assertEqual(marker.read_text(), 'keep')

    def test_vendored_framework_matches_pinned_source_hashes(self):
        doc = json.loads((ROOT/'VENDOR_MANIFEST.json').read_text())
        self.assertTrue(doc['commit'])
        self.assertGreater(len(doc['files']), 20)
        for name,digest in doc['files'].items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(), digest, name)

    def test_demo_never_invokes_subprocess_or_network(self):
        from unittest.mock import patch
        with patch("subprocess.Popen", side_effect=AssertionError("Unexpected subprocess")), patch("socket.socket", side_effect=AssertionError("Unexpected network")):
            result = run_case(self.root/'offline', 'prompt-injection')
        self.assertEqual(result['analysis_status'], 'succeeded')
        self.assertTrue(result['security_alerts'])

    def test_clean_case_is_not_an_eda_signoff(self):
        result = run_case(self.root/'clean', 'fixed')
        self.assertEqual(result['classification'], 'NOT_APPLICABLE')
        self.assertFalse(result['signoff_ready'])
        self.assertIn('No LLM/API', result['limitations'])


if __name__ == '__main__': unittest.main()
