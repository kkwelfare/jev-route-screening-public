"""Project evidence by part, preserving disagreements for human/agent review."""


def compare(notes):
    from_scope = next((i for i in reversed(range(len(notes))) if 'change' in notes[i]), None)
    if from_scope is None:
        raise ValueError
    scope = notes[from_scope]
    if set(scope) - {'basis', 'change', 'preserve', 'checks'}:
        raise ValueError
    def valid(s, limit):
        return isinstance(s, str) and 0 < len(s) <= limit and s.strip() == s
    if not valid(scope['basis'], 480) or not scope['change']:
        raise ValueError
    for group in (scope['change'], scope['preserve']):
        if not isinstance(group, list) or len(group) > 32 or not all(valid(x, 160) for x in group):
            raise ValueError
    parts = scope['change'] + scope['preserve']
    evidence = {k: [] for k in parts}
    if len(parts) != len(evidence):
        raise ValueError
    for i, note in enumerate(notes[from_scope:]):
        if i and set(note) != {'checks'}:
            raise ValueError
        checks = note.get('checks', [])
        if len(checks) > 32:
            raise ValueError
        for check in checks:
            if (not isinstance(check, dict) or set(check) != {'part', 'result', 'evidence'}
                    or check['result'] not in ('pass', 'fail', 'unknown')
                    or not valid(check['evidence'], 480)):
                raise ValueError
            bucket = evidence[check['part']]
            if check not in bucket:
                bucket.append(check)
    states = {}
    for part, history in evidence.items():
        results = {x['result'] for x in history}
        states[part] = ('conflict' if {'pass', 'fail'} <= results else 'fail' if 'fail' in results
                        else 'pass' if results == {'pass'} else 'unknown')
    return dict(scope={k: scope[k] for k in ('basis', 'change', 'preserve')}, states=states,
                evidence={k: v[-2:] for k, v in evidence.items()})
