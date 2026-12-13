import json
import tempfile
import unittest
from pathlib import Path
from test_registered_route import FakeContext
from request_goals import RequestGoalStore, register_request_goal_route


class RevisionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = RequestGoalStore(Path(tmp.name) / 'events.jsonl')
        self.ctx = FakeContext()
        self.route = register_request_goal_route(self.ctx, self.store)
        self.host = dict(session_id='s', turn_id='t', sender_id='u', platform='discord')
        self.route.host_message(user_message='new request: revise demo', **self.host)
        root = self.store.select_for_host(**self.host)
        assert root is not None
        self.key = dict(root_id=root['root_id'], version=1, artifact='clip', baseline='v1', candidate='v2')
        self.assertTrue(self.call(change=['wrist'], preserve=['elbow'], basis='user chose v1 motion')['ok'])

    def call(self, **args):
        return json.loads(self.ctx.tools['request_goal_revision'][1](
            {**self.key, **args}, session_id='s', turn_id=self.host['turn_id']))

    def check(self, part, result):
        return self.call(checks=[dict(part=part, result=result, evidence='frame 20')])

    def test_isolation(self):
        for kw in [dict(artifact='other'), dict(candidate='v3'), dict(baseline='v0'),
                   dict(version=2), dict(root_id='other'), dict(candidate='v1')]:
            self.assertFalse(self.call(**kw)['ok'])
        self.assertFalse(self.check('unrelated', 'fail')['ok'])
        self.assertFalse(self.call(turn_id='forged')['ok'])

    def test_owner(self):
        for field in ('sender_id', 'platform'):
            self.host['turn_id'] = field
            self.route.host_message(user_message='continue', **{**self.host, field: 'other'})
            self.assertFalse(self.call()['ok'])
        self.host['turn_id'] = 'missing'
        self.assertFalse(self.call()['ok'])

    def test_no_cross_part_clear(self):
        self.check('elbow', 'fail')
        self.assertEqual(self.check('wrist', 'pass')['states'], {'wrist': 'pass', 'elbow': 'fail'})
        self.assertEqual(self.check('elbow', 'pass')['states']['elbow'], 'conflict')

    def test_changed_scope(self):
        self.check('wrist', 'pass')
        self.assertFalse(self.call(preserve=[])['ok'])
        self.call(change=['wrist'], preserve=[], basis='user removed second requirement')
        self.assertEqual(self.call()['states'], {'wrist': 'unknown'})

    def test_reopen(self):
        self.check('elbow', 'pass')
        self.check('wrist', 'pass')
        register_request_goal_route(self.ctx, RequestGoalStore(self.store.path))
        self.host['turn_id'] = 'next'
        self.route.host_message(user_message='continue', **self.host)
        result = self.call()
        self.assertTrue(result['advisory_only'])
        self.assertEqual(result['states'], {'elbow': 'pass', 'wrist': 'pass'})
        self.assertNotIn('approved', result)
        root = self.store.select_for_host(**self.host)
        assert root is not None
        self.assertEqual(root['version'], 1)
