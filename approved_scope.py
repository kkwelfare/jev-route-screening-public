"""Optional revision notes, never approvals. Only the host selects a root."""
import json

if __package__:
    from .verification_state import compare
    from . import decision_context, decision_feedback
else:
    from verification_state import compare
    import decision_context, decision_feedback

KEYS = ('root_id', 'version', 'artifact', 'baseline', 'candidate')
FIELDS = {k: {'type': 'string', 'minLength': 1, 'maxLength': 160} for k in KEYS}
FIELDS['version'] = {'type': 'integer', 'minimum': 1}
for name in ('change', 'preserve'):
    FIELDS[name] = {'type': 'array', 'maxItems': 32, 'items': FIELDS['artifact']}
FIELDS['basis'] = {'type': 'string', 'maxLength': 480}
FIELDS['checks'] = {'type': 'array', 'maxItems': 32, 'items': {
    'type': 'object', 'additionalProperties': False, 'required': ['part', 'result', 'evidence'],
    'properties': {'part': FIELDS['artifact'], 'result': {'type': 'string', 'enum': ['pass', 'fail', 'unknown']},
                   'evidence': {'type': 'string', 'maxLength': 480}}}}


FIELDS['checks']['items']['properties'].update(
    method=FIELDS['artifact'], limits=FIELDS['artifact'], reason=FIELDS['artifact'],
    replaces={'type': 'array', 'minItems': 1, 'maxItems': 8, 'items': FIELDS['artifact']})
FIELDS['feedback'] = {'type': 'object', 'additionalProperties': False,
    'required': ['part', 'decision', 'observed', 'cause'], 'properties': {
        'part': FIELDS['artifact'], 'decision': FIELDS['artifact'], 'observed': FIELDS['artifact'],
        'cause': {'type': 'string', 'enum': list(decision_feedback.CAUSES)}}}


def text(value, size=160):
    return isinstance(value, str) and 0 < len(value) <= size and value.strip() == value


def review(store, data, session, turn):
    if not session or not turn or not isinstance(data, dict) or set(data) - FIELDS.keys():
        raise ValueError
    rows = store._rows()
    owners = [x['identity'] for x in rows if x.get('kind') == 'source'
              and x['identity']['session_id'] == session and x['identity']['turn_id'] == turn]
    if not owners or any(x != owners[0] for x in owners):
        raise ValueError
    root = store.select_for_host(**owners[0])
    key = {k: data[k] for k in KEYS}
    if (not root or type(key['version']) is not int or key['version'] != root['version']
            or key['root_id'] != root['root_id'] or key['baseline'] == key['candidate']
            or not all(text(key[k]) for k in KEYS if k != 'version')):
        raise ValueError
    # Replay only the exact revision. A different scope starts a new comparison.
    notes = [x for x in rows if x.get('kind') == 'revision_note' and x.get('key') == key
             and all(x['identity'][k] == owners[0][k] for k in ('session_id', 'sender_id', 'platform'))]
    extra = {k: data[k] for k in data if k not in KEYS}
    if 'checks' in extra and (not isinstance(extra['checks'], list) or not extra['checks']):
        raise ValueError
    if 'feedback' in extra and len(extra) != 1:
        raise ValueError
    append = bool(extra and (not notes or notes[-1]['note'] != extra))
    result = compare([x['note'] for x in notes] + ([extra] if append else []), key)
    if 'feedback' in extra:
        decision_feedback.validate(extra['feedback'], result)
    if append:
        row = dict(kind='revision_note', identity=owners[0], key=key, note=extra)
        if 'feedback' in extra:
            row['observations'] = result['active_ids'][extra['feedback']['part']]
        if len(json.dumps(row, ensure_ascii=False).encode()) > 8192:
            raise ValueError
        store._append(row)
        rows.append(row)
    result = dict(ok=True, advisory_only=True, key=key, **result)
    result['reminders'] = decision_feedback.hints(rows, owners[0], key, result)
    result['decision_context'] = decision_context.summary(result)
    return result
