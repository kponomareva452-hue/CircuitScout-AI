"""Combine named components, project retrieval, rules and feature matching."""
import re
from direct_match import direct_match, pattern, names
from matcher import components, ai_recommend_components
from recommendation import recommend_components
from quantity import add_quantities
from feature_matcher import recommend_features
from conflict_resolver import resolve_conflicts
from intent_classifier import classify_intent
from requirements import select_requirements

PROJECT_WORDS = r"\b(build|make|design|create|robot|robotic|station|alarm|monitor|tracker|logger|system|project)\b"
NEGATIVE = re.compile(
    r"\b(?:instead of|rather than|without|skip|omit|exclude|avoid|no|not|"
    r"do not (?:want|need|use|include)|don't (?:want|need|use|include))\s+"
)
PREFIX = re.compile(r"(?:(?:the|an?|any|my|a single|\d+|one|two|three|four|five)\s+)*")
NEXT = re.compile(r"\s*(?:,\s*(?:(?:and|or)\s+)?|(?:and|or|nor)\s+)")


def split_request(text):
    text = " ".join(text.lower().replace("’", "'").split())
    excluded = set()
    chunks = []
    cursor = 0
    for cue in NEGATIVE.finditer(text):
        if cue.start() < cursor:
            continue
        pos = cue.end()
        last = None
        while True:
            start = PREFIX.match(text, pos).end()
            part = pattern.match(text, start)
            if not part:
                break
            excluded.add(names[part.group(1)])
            last = part.end()
            joiner = NEXT.match(text, last)
            if not joiner:
                break
            pos = joiner.end()
        if last is not None:
            chunks.append(text[cursor:cue.start()])
            cursor = last
    chunks.append(text[cursor:])
    return " ".join(chunks).strip(), excluded


def candidates(text, *, trace=None, excluded=None):
    excluded = set(excluded or [])
    named = direct_match(text)
    if trace is not None:
        for name in named.name:
            trace['reasons'][name] = ['Named in your request']
    project = re.search(PROJECT_WORDS, text, re.I)
    only_parts = re.search(r'\b(only|just)\b', text, re.I)
    if not named.empty and (only_parts or not project):
        return named
    suggested = ai_recommend_components(text, trace=trace)
    if suggested.empty:
        suggested = recommend_components(text, components, reasons=trace['reasons'] if trace is not None else None)
    functional = select_requirements(text, named['name'], suggested['name'], excluded, components['name'])
    if functional is not None:
        if trace is not None:
            trace['reasons'].clear()
            trace['reasons'].update({name: [reason] for name, reason in functional.items()})
        return components[components['name'].isin(functional)].copy()
    ids = set(named['id']) | set(suggested['id'])
    removed = resolve_conflicts(text, named['name'], suggested['name'])
    ids.difference_update(components.loc[components['name'].isin(removed), 'id'])
    if trace is not None:
        for name in removed:
            trace['reasons'].pop(name, None)
    selected = components[components['id'].isin(ids) & ~components['name'].isin(excluded)].copy()
    if not selected.empty:
        additional = recommend_features(text, selected['name'], excluded | removed)
        extra = components[components['name'].isin(additional)]
        ids.update(extra['id'])
        if trace is not None:
            for name in extra['name']:
                trace['reasons'].setdefault(name, []).append(additional[name])
    return components[components['id'].isin(ids)].copy()


def hybrid_recommend(text, *, trace=None):
    request, excluded = split_request(text)
    intent = classify_intent(request, has_named_parts=not direct_match(request).empty)
    if trace is not None:
        trace["intent"] = intent
    if intent in ("unsupported", "ambiguous"):
        parts = components.iloc[0:0].copy()
    else:
        parts = candidates(request, trace=trace, excluded=excluded)
    if trace is not None:
        trace['excluded'] = sorted(excluded)
        trace['request'] = request
        for name in excluded:
            trace['reasons'].pop(name, None)
        if not any('Similar project' in why for why in trace['reasons'].values()):
            trace.pop('project', None)
    return parts[~parts['name'].isin(excluded)].copy()


if __name__ == '__main__':
    text = input('Describe a project or list parts: ')
    parts = hybrid_recommend(text)
    if parts.empty:
        print('No match. Try a model number or a longer description.')
    else:
        result = add_quantities(text, parts)
        print(result[['name', 'quantity']].to_string(index=False))
