import json
import unittest
import test_revision_notes as fixture


class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.case = fixture.RevisionTests('test_reopen')
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.call = self.case.call
        self.fail_obs = dict(part='elbow', method='video', result='fail',
                             evidence='visible gap', limits='frames 10-20')
        self.scope = dict(change=['wrist'], preserve=['elbow'], basis='keep motion')
        self.feedback = dict(part='elbow', decision='reported smooth',
                             observed='gap confirmed', cause='method_gap')

    def context(self, text, **kw):
        host = dict(self.case.host, turn_id='next')
        host.update(kw)
        return self.case.route.host_message(user_message=text, **host)['context']

    def test_conflict_retains_original(self):
        self.call(checks=[self.fail_obs])
        self.case.check('wrist', 'pass')
        for method in ('coordinates', 'static'):
            r = self.call(checks=[dict(self.fail_obs, method=method, evidence='aligned', result='pass')])
        self.assertEqual(r['states']['elbow'], 'conflict')
        self.assertEqual(r['evidence']['elbow'][0]['method'], 'video')
        self.assertEqual(r['decision_context']['review_parts'], ['elbow'])

    def test_recheck(self):
        ref = self.call(checks=[self.fail_obs])['active_ids']['elbow'][0]
        fix = dict(self.fail_obs, result='pass', evidence='full frame video', replaces=[ref])
        self.assertFalse(self.call(checks=[fix])['ok'])
        fix['reason'] = 'overlay was on preview only'
        self.assertFalse(self.call(checks=[dict(fix, part='wrist')])['ok'])
        self.assertEqual(self.call()['states']['elbow'], 'fail')
        self.assertEqual(self.call(checks=[fix])['states']['elbow'], 'pass')
        self.assertEqual(self.call()['corrections']['elbow'][0]['replaces'], [ref])
        self.assertFalse(self.call(checks=[self.fail_obs])['ok'])
        self.assertIn('visible gap', self.case.store.path.read_text())

    def test_version(self):
        ref = self.call(checks=[self.fail_obs])['active_ids']['elbow'][0]
        self.call(candidate='v3', **self.scope, checks=[self.fail_obs])
        self.assertFalse(self.call(candidate='v3', checks=[dict(self.fail_obs, replaces=[ref], reason='test')])['ok'])
        self.assertNotIn('revision_context', self.context('clip v2 v3 比較'))

    def test_context(self):
        self.call(checks=[self.fail_obs])
        ctx = json.loads(self.context('clip v2 を再確認'))['revision_context']
        self.assertEqual(ctx['states']['elbow'], 'fail')
        self.assertNotIn('visible gap', str(ctx))
        for msg in ('clip v20 を確認', 'clip を確認', 'OK', 'clip v2', 'other v2 を修正'):
            self.assertNotIn('revision_context', self.context(msg))
        self.assertNotIn('revision_context', self.context('clip v2 を確認', sender_id='other'))
        self.assertNotIn('revision_context', self.context('clip v2 を確認', platform='slack'))

    def test_scoped_reminder(self):
        self.assertFalse(self.call(feedback=self.feedback)['ok'])
        self.call(checks=[self.fail_obs])
        self.assertTrue(self.call(feedback=self.feedback)['ok'])
        self.assertTrue(self.case.store._rows()[-1]['observations'])
        other = self.call(candidate='v3', **self.scope)
        self.assertEqual(other['reminders'][0]['part'], 'elbow')
        self.assertEqual(other['states']['elbow'], 'unknown')
        self.assertNotIn('gap confirmed', str(other))
        self.assertFalse(self.call(artifact='other', **self.scope)['reminders'])
        self.assertFalse(self.call(change=['wrist'], preserve=[], basis='remove elbow')['reminders'])

    def test_japanese_and_ambiguity(self):
        self.call(artifact='動画', **self.scope)
        self.assertIn('revision_context', self.context('「動画」v2 の確認'))
        self.call(artifact='動画', baseline='v0', **self.scope)
        self.assertNotIn('revision_context', self.context('「動画」v2 の確認'))
