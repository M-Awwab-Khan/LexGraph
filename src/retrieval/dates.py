"""Bounded deterministic date extraction; never invent an instrument date."""
from datetime import date, datetime, timedelta, timezone
import re
from src.graph.store import canonical_day

VERSION = 'date-resolution-v1'
MONTHS = {name: i for i, name in enumerate(('january','february','march','april','may','june','july','august','september','october','november','december'), 1)}
MONTHS.update({name[:3]: number for name, number in list(MONTHS.items())})
ORDINALS = {'eighteenth':'18', 'nineteenth':'19', 'twenty-first':'21', 'twenty-third':'23', 'twenty-seventh':'27'}
MONTH_PATTERN = '(?:' + '|'.join(sorted(MONTHS, key=len, reverse=True)) + ')'


def resolve_date(question, instruments, *, as_of=None, today=None):
    if not isinstance(question, str) or not question.strip() or len(question) > 20000:
        raise ValueError('Question must be a nonempty string of at most 20000 characters')
    clock = canonical_day(today or datetime.now(timezone.utc).date().isoformat())
    text = question.lower().replace('–', '-').replace('—', '-')
    anchors = []; warnings = []; unsupported = []
    for match in re.finditer(r'\b\d{4}-\d{2}-\d{2}\b', text):
        try: day = canonical_day(match.group())
        except ValueError:
            if as_of is None: raise ValueError('Invalid calendar date in question')
            warnings.append('Invalid question date ignored in favor of explicit as_of'); continue
        anchors.append({'as_of': day, 'resolution': 'calendar-date', 'phrase': match.group()})
    for pattern, order in [(r'\b(\d{1,2})(?:st|nd|rd|th)?\s+(' + MONTH_PATTERN + r')\s*,?\s*(\d{4})\b', 'day-first'), (r'\b(' + MONTH_PATTERN + r')\s+(\d{1,2})(?:st|nd|rd|th)?\s*,?\s*(\d{4})\b', 'month-first')]:
        for match in re.finditer(pattern, text):
            day, month, year = match.groups() if order == 'day-first' else (match[2], match[1], match[3])
            try: value = date(int(year), MONTHS[month], int(day)).isoformat()
            except ValueError:
                if as_of is None: raise ValueError('Invalid calendar date in question')
                warnings.append('Invalid question date ignored in favor of explicit as_of'); continue
            anchors.append({'as_of': value, 'resolution': 'calendar-date', 'phrase': match.group()})
    numbered = text
    for word, number in ORDINALS.items(): numbered = numbered.replace(word, number + 'th')
    for match in re.finditer(r'\b(before|after)\s+(?:the\s+)?(\d+)(?:st|nd|rd|th)?\s+(?:constitutional\s+)?amendment\b', numbered):
        side, number = match.groups(); instrument = instruments.get(number)
        if instrument is None:
            unsupported.append('No sourced date for amendment ' + number); continue
        field = 'assent_on' if re.match(r"(?:'s)?\s+(?:assent|enactment)\b", numbered[match.end():]) else 'effective_on'
        boundary = canonical_day(instrument[field])
        value = (date.fromisoformat(boundary) - timedelta(days=1)).isoformat() if side == 'before' else boundary
        anchors.append({'as_of': value, 'resolution': 'amendment-assent' if field == 'assent_on' else 'amendment-effect',
                        'instrument_id': number, 'boundary_field': field, 'boundary': boundary, 'side': side,
                        'sources': instrument['sources']})
        if field == 'effective_on' and instrument['effective_on'] != instrument['assent_on']:
            warnings.append('Uses deemed text effect, which differs from assent; not knowledge-at-time or legal-force certification')
    if re.search(r'\b(currently|current|today|now)\b', text):
        anchors.append({'as_of': clock, 'resolution': 'current'})
    years = sorted({int(x) for x in re.findall(r'\b(?:in|during|between|from|year|as of)\s+(?:the year\s+)?(\d{4})\b', text)})
    for match in re.finditer(r'\b(\d{4})\s*(?:to|and|through|-)\s*(\d{4})\b', text): years.extend(map(int, match.groups()))
    years = sorted(set(years))
    candidate_range = {'from': f'{min(years):04d}-01-01', 'until': f'{max(years)+1:04d}-01-01'} if years and max(years) < 9999 and min(years) > 0 else None
    relative = bool(re.search(r'\b(yesterday|tomorrow|last year|last month|next year|previous year)\b', text))
    if relative: unsupported.append('Unsupported relative date phrase')
    if as_of is not None:
        chosen = canonical_day(as_of)
        if any(a['as_of'] != chosen for a in anchors) or unsupported or years:
            warnings.append('Explicit as_of overrides question date hints')
        kind = 'explicit'; assumed = False
    elif unsupported:
        chosen = clock; kind = 'unsupported-today'; assumed = True; warnings.extend(unsupported)
    elif len({a['as_of'] for a in anchors}) > 1 or (anchors and years and any(int(a['as_of'][:4]) not in years for a in anchors)):
        chosen = clock; kind = 'ambiguous-today'; assumed = True; warnings.append('Conflicting date anchors; defaulted to UTC today')
    elif anchors:
        chosen = anchors[0]['as_of']; kind = anchors[0]['resolution']; assumed = False
    elif years:
        chosen = clock; kind = 'ambiguous-today'; assumed = True; warnings.append('Year/range does not identify a unique day; defaulted to UTC today')
    else:
        chosen = clock; kind = 'default-today'; assumed = True
    return {'version': VERSION, 'as_of': chosen, 'assumed_date': assumed, 'resolution': kind,
            'anchors': anchors, 'candidate_range': candidate_range, 'warnings': list(dict.fromkeys(warnings)),
            'timeline_kind': 'reviewed amended text; operational legal force not certified'}
