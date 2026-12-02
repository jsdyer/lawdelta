"""A static comparison chart for the saved Justice Canada editions."""
from datetime import date
from html import escape
from urllib.parse import urlencode


def when(edition):
    stamp = edition.get('from') or edition['current_to']
    day = date.fromisoformat(stamp)
    return f'{day.day} {day:%b %Y}'


def wording(archive, edition, section):
    return [text for _, text in archive['texts'][edition['sections'][section]]]


def pair_anchor(earlier, later):
    return f'editions-{earlier["id"]}--{later["id"]}'


def edition_chart(archive, prefix='./'):
    sections = archive['sections']
    editions = archive['editions']
    pairs = list(zip(editions, editions[1:]))
    if not pairs:
        return '<p>A second saved edition is needed to compare section wording.</p>'
    records = []
    for i, (earlier, later) in enumerate(pairs):
        marks, findings = [], []
        for number in sections:
            before, after = wording(archive, earlier, number), wording(archive, later, number)
            changed = before != after
            name = 'changed' if changed else 'same'
            marks.append(f'<span class="edition-mark {name}">{escape(number)}</span>')
            if changed:
                query = urlencode({'from': earlier['id'], 'to': later['id']})
                link = f'{prefix}section-{escape(number)}/?{escape(query, quote=True)}#{escape(pair_anchor(earlier, later))}'
                heading = after[0] if after else f'Section {number}'
                findings.append(f'<li><a href="{link}">Section {escape(number)} · {escape(heading)}</a></li>')
        from_text, to_text = escape(when(earlier)), escape(when(later))
        count = len(findings)
        message = f'{count} of {len(sections)} changed'
        if count:
            links = '<ul>' + ''.join(findings) + '</ul>'
        else:
            links = '<p>The saved wording matches in each of the selected sections.</p>'
        summary = (f'<span class="edition-range">{from_text} <span aria-hidden="true">→</span><span class="visually-hidden">to</span> {to_text}</span>'
                   f'<span class="edition-marks" aria-hidden="true">{"".join(marks)}</span><span class="edition-count">{message}</span>')
        sources = (f'<a href="{escape(earlier["source"], quote=True)}">Earlier source</a> · '
                   f'<a href="{escape(later["source"], quote=True)}">Later source</a>')
        # Each disclosure has an independent keyboard/touch target and works offline.
        records.append(f'<details class="edition-row" name="edition-pair"{" open" if i == 0 else ""}><summary>{summary}</summary>'
                       f'<div class="edition-findings">{links}<p>Justice Canada editions · {sources}</p></div></details>')
    return (f'<section class="edition-chart" id="edition-chart" aria-labelledby="edition-title"><h2 id="edition-title">Privacy Act wording by edition</h2>'
            f'<p>Open a pair of saved editions to see which of the {len(sections)} sections changed. Each numbered square represents one section.</p>'
            '<div class="edition-key"><span><i class="edition-mark changed" aria-hidden="true"></i>Wording changed</span>'
            '<span><i class="edition-mark same" aria-hidden="true"></i>Same wording</span></div>'
            + ''.join(records) +
            '<p class="edition-note">Dates are the starts of selected historical editions or the current-to date of a saved consolidation. Other versions can fall between them.</p></section>')
