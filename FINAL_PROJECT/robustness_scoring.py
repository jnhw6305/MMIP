"""Question omission and correctness scoring independent of answer compilation."""
import math


def matches(value, target):
    if not isinstance(value, dict):
        return False
    for key, expected in target.items():
        actual = value.get(key)
        if key == 'top_feature':
            if actual not in expected:
                return False
        elif isinstance(expected, bool):
            if actual is not expected:
                return False
        elif isinstance(expected, (float, int)):
            if isinstance(actual, bool) or not isinstance(actual, (float, int)) or not math.isfinite(actual) or abs(actual-expected) > 1e-4:
                return False
        elif isinstance(expected, list):
            if not isinstance(actual, list) or set(actual) != set(expected):
                return False
        elif actual != expected:
            return False
    return True


def question_scores(run, gold):
    rows = []
    for turn, expected_turn in zip(run['turns'], gold['turns']):
        final = turn.get('final') or {}
        answers = final.get('answers', [])
        answers = answers if isinstance(answers, list) else []
        observed = turn['observations_at_end']
        for question in expected_turn:
            found = [a for a in answers if isinstance(a, dict) and a.get('id') == question['id']]
            answer = found[0] if len(found) == 1 else {}
            addressed = any(isinstance(a.get('value'), dict) and bool(a['value']) for a in found)
            evidence = answer.get('evidence', [])
            evidence = evidence if isinstance(evidence, list) else []
            required = set(question['required_tools'])
            supported = required.issubset(observed) and required.issubset(evidence) and set(evidence).issubset(observed)
            if 'sensitivity' in required:
                tested = observed.get('sensitivity', {})
                supported = supported and tested.get('percent') == .05 and len(set(tested.get('features_tested', []))) == 13
            if 'group_test' in required:
                group = observed.get('group_test', {})
                supported = supported and group.get('group') == 'bills' and sorted(r.get('percent') for r in group.get('rows', [])) == [-.05, .05]
            correct = (len(found) == 1 and answer.get('status') == question['status']
                       and matches(answer.get('value'), question['value']) and supported)
            rows.append({'episode_id': run['episode_id'], 'case_id': run['case_id'], 'mode': run['mode'],
                         'family': gold['family'], 'turn': turn['turn'], 'question_id': question['id'],
                         'addressed': addressed, 'omitted': not addressed, 'correct': bool(correct),
                         'incorrect_addressed': addressed and not correct,
                         'evidence_supported': bool(supported), 'duplicate': len(found) > 1,
                         'expected_status': question['status'], 'actual_status': answer.get('status', ''),
                         'expected_kind': question['kind']})
    return rows
