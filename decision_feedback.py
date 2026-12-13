"""Local, advisory retrospective. Never infer a user correction or approval."""
CAUSES = {
    'partial': 'Check the affected preserved parts, not just the edited part.',
    'wrong_version': 'Verify the actual candidate ID before comparing.',
    'method_gap': 'Check the intended experience directly; proxy measures may miss it.',
    'intent': 'Compare the specific user decision with the proposed scope.',
}


def validate(value, result):
    if (not isinstance(value, dict) or set(value) != {'part', 'decision', 'observed', 'cause'}
            or value['cause'] not in CAUSES or value['part'] not in result['states']
            or not result['active_ids'][value['part']]
            or not all(isinstance(value[k], str) and 0 < len(value[k].strip()) <= 160
                       for k in ('decision', 'observed'))):
        raise ValueError


def hints(rows, owner, key, result):
    # Only fixed reminders cross candidates, never raw notes or old verdicts.
    found = []
    for row in reversed(rows):
        if row.get('kind') != 'revision_note':
            continue
        if any(row['identity'][k] != owner[k] for k in ('sender_id', 'platform', 'session_id')):
            continue
        if any(row['key'][k] != key[k] for k in ('root_id', 'version', 'artifact')):
            continue
        fb = row['note'].get('feedback')
        if fb and fb['part'] in result['states'] and fb['cause'] in CAUSES:
            item = (fb['part'], fb['cause'])
            if item not in found:
                found.append(item)
            if len(found) == 3:
                break
    return [dict(part=part, reminder=CAUSES[cause]) for part, cause in found]
