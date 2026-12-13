"""Project evidence by part, preserving disagreements for human/agent review."""


def compare(notes, key=None):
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
    history = {k: [] for k in parts}
    for i, note in enumerate(notes[from_scope:]):
        if i and set(note) - {'checks', 'feedback'}:
            raise ValueError
        checks = note.get('checks', [])
        if len(checks) > 32:
            raise ValueError
        for check in checks:
            fields = {'part', 'result', 'evidence'}
            if (not isinstance(check, dict) or not fields <= check.keys()
                    or check.keys() - fields - {'method', 'limits', 'replaces', 'reason'}
                    or check['result'] not in ('pass', 'fail', 'unknown')
                    or not valid(check['evidence'], 480)
                    or any(not valid(check[k], 160) for k in ('method', 'limits', 'reason') if k in check)):
                raise ValueError
            part = check['part']
            bucket = evidence[part]
            ref = identifier(scope, check, key, from_scope)
            if any(x['id'] == ref for x in bucket):
                continue
            if any(x['id'] == ref for x in history[part]):
                raise ValueError  # previously replaced; provide a fresh observation
            if 'replaces' in check or 'reason' in check:
                targets = check.get('replaces')
                if (not isinstance(targets, list) or not 1 <= len(targets) <= 8
                        or 'reason' not in check or 'method' not in check
                        or not set(targets) <= {x['id'] for x in bucket}):
                    raise ValueError
                bucket[:] = [x for x in bucket if x['id'] not in targets]
            item = dict(check, id=ref)
            bucket.append(item)
            history[part].append(item)
    states, samples = {}, {}
    for part, bucket in evidence.items():
        results = {x['result'] for x in bucket}
        states[part] = ('conflict' if {'pass', 'fail'} <= results else 'fail' if 'fail' in results
                        else 'pass' if results == {'pass'} else 'unknown')
        # Never hide the failing side behind two later passes.
        samples[part] = [next(x for x in reversed(bucket) if x['result'] == result)
                         for result in ('fail', 'unknown', 'pass') if result in results]
    return dict(scope={k: scope[k] for k in ('basis', 'change', 'preserve')}, states=states,
                evidence=samples, active_ids={k: [x['id'] for x in b] for k, b in evidence.items()},
                corrections={k: [x for x in b if 'replaces' in x][-2:]
                             for k, b in history.items() if any('replaces' in x for x in b)})


def identifier(scope, check, key, epoch):
    import hashlib
    import json
    payload = [key, epoch, {k: scope[k] for k in ('basis', 'change', 'preserve')}, check]
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:20]
