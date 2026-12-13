import tempfile, unittest, json
from pathlib import Path
from request_goals import RequestGoalStore, RequestGoalRoute

class GoalHostDelivery(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.store = RequestGoalStore(Path(d.name)/'events.jsonl')
        self.route = RequestGoalRoute(self.store)
        self.q = 'この方針で進めますか？'
        self.host('1', '[master] 相談')
        self.host('2', '[master] 設計に進む')

    def host(self, turn, text, sender='u', platform='discord'):
        return self.route.host_message(session_id='s', turn_id=turn, user_message=text,
                                      sender_id=sender, platform=platform)

    def offer(self, turn='2', delivered=True):
        src = self.store._rows()[-1]['source_id']
        r = json.loads(self.route.offer_initial_tool(dict(source_id=src, outcome='trial', question=self.q),
                                                     session_id='s', turn_id=turn))
        self.assertTrue(r['ok'], r)
        self.route.post_llm_call(session_id='s', turn_id=turn, assistant_response=self.q if delivered else '別の回答')
        self.assertIsNone(self.store.select_for_session('s'))

    def test_prefixed_exact(self):
        self.offer()
        self.host('2', '[master] OK')
        self.host('3', '[master] OK', sender='other')
        self.host('4', '[master] OK', platform='slack')
        self.assertIsNone(self.store.select_for_session('s'))
        self.host('5', '[master] OK')
        root = self.store.select_for_session('s')
        assert root is not None
        self.assertEqual(root['outcome'], 'trial')
        self.assertEqual(self.store._rows()[-2]['kind'], 'root')

    def test_topic_change(self):
        self.offer()
        self.host('3', '[master] 別の依頼です')
        self.host('4', '[master] OK')
        self.assertIsNone(self.store.select_for_session('s'))
        self.offer('4')

    def test_not_delivered(self):
        self.offer(delivered=False)
        self.host('3', '[master] OK')
        self.assertIsNone(self.store.select_for_session('s'))
        self.offer('3')

    def test_not_exact(self):
        self.offer()
        self.host('3', '[master] OK？')
        self.assertIsNone(self.store.select_for_session('s'))
        self.offer('3')
        self.host('4', '[master] OK ただし変更あり')
        self.assertIsNone(self.store.select_for_session('s'))

    def test_no_context(self):
        src = self.store._rows()[-1]['source_id']
        r = json.loads(self.route.offer_initial_tool(dict(source_id=src, outcome='trial', question=self.q,
                                                          turn_id='2'),session_id='s'))
        self.assertFalse(r['ok'])
