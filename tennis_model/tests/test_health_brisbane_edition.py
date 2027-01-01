"""Brisbane 2027: the ESPN calendar opened in the previous year on both tours."""
import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest
from tennis_model.data.health_checks.common import _FindingCollector
from tennis_model.eval import track
from tennis_model.model import upcoming
from tennis_model.model.export import build_brackets_payload
from tennis_model.sim import tournaments
from test_tournament_status import _Pred

from tennis_model.data import draws, draws_official, draws_wiki, events, health, live, source_audit

# Jan 1 scoreboard rows (round, time, athletes) through the last seeded byes,
# and the date and ordered slots from ATP 339 / WTA 800 main draw PDFs.
CAPTURE = json.loads((Path(__file__).parent / 'fixtures/brisbane_20270101.json').read_text())
NOW = '2027-01-01T17:29:00Z'
NAME = 'Brisbane International presented by ANZ'
EID = '970-2027'


class Clock(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime.fromisoformat(NOW).astimezone(tz)


def _scoreboard(tour):
    comps = [{
        'round': {'id': rid, 'displayName': f'Round {rid}'}, 'date': day,
        'status': {'type': {'state': 'pre', 'completed': False}},
        'competitors': [{'athlete': {'displayName': p}} for p in (a, b)],
    } for rid, day, a, b in CAPTURE[tour]['espn']]
    return [{'id': EID, 'name': NAME, 'date': '2026-12-31T05:00Z', 'endDate': '2027-01-11T04:59Z',
             'venue': {'displayName': 'Brisbane, Australia'}, 'season': {'year': 2027},
             'groupings': [{'grouping': {'slug': f'{live._gender(tour)}-singles'},
                            'competitions': comps}]}]


@pytest.mark.parametrize('tour,provider,named,entrants,width,pairs', [
    ('atp', '339', 26, 32, 32, 11),
    ('wta', '800', 42, 48, 64, 10),
])
def test_cross_year_draw_discovery_and_source_gate(
        monkeypatch, tmp_path, tour, provider, named, entrants, width, pairs):
    for module in (draws, events, draws_official, tournaments, upcoming):
        monkeypatch.setattr(module, 'live_dir', lambda t: tmp_path)
    for module in (draws, events, draws_official):
        monkeypatch.setattr(module, 'datetime', Clock)
    monkeypatch.setattr(track, 'FORECAST_DIR', tmp_path / 'forecasts')
    monkeypatch.setattr(draws_wiki, '_download_wiki_meta', lambda *a: None)
    monkeypatch.setattr(draws_wiki, 'fetch_draw', lambda *a: None)
    monkeypatch.setattr(tournaments, 'resolve_surface_info', lambda *a, **kw: ('Hard', 'wikipedia'))
    monkeypatch.setattr(tournaments, 'resolve_level', lambda *a, **kw: 'ATP 250' if tour == 'atp' else 'WTA 500')
    # The latest ATP archive stamp moved from December to January between editions.
    monkeypatch.setattr(draws_official, '_atp_archive_catalog', lambda year: ({
        'id': '339', 'name': 'Brisbane', 'edition': year - 1,
        'date': '2026-01-11' if year == 2027 else '2024-12-29'},))
    monkeypatch.setattr(draws_official, 'wta_catalog', lambda year: ({
        'id': '800', 'name': 'BRISBANE', 'start': f'{year}-01-03', 'end': f'{year}-01-10'},))
    url = draws_official.official_pdf_url(tour, 2027, provider)
    monkeypatch.setattr(draws_official, '_download', lambda u, path: b'pdf' if u == url else None)
    observed = _scoreboard(tour)
    fields = live.parse_fields(observed, live._gender(tour))
    names = fields[NAME]['field']
    schedule = live.parse_upcoming(observed, live._gender(tour))
    assert len(names) == named and len(schedule) == pairs
    (tmp_path / 'fields.json').write_text(json.dumps(fields))
    schedule.to_csv(tmp_path / 'upcoming.csv', index=False)
    raw, proof = source_audit.capture_source(tour, observed, NOW)
    frame = pd.DataFrame(columns=['date', 'tourney_name', 'winner_name', 'loser_name',
                                  'round', 'surface_b', 'best_of', 'tourney_level'])
    frame['date'] = pd.to_datetime(frame['date'])

    def refresh(text):
        monkeypatch.setattr(draws_official, 'extract_pdf_text', lambda body: text)
        draws.download_tournament_draws([tour], events_by_tour={tour: observed})
        cache = draws.load_tournament_draws(tour)
        cards = tournaments.build_tournaments(_Pred(dict.fromkeys(names, 1500)), frame, tour,
                                               build_date=NOW[:10], n_sims=100)
        data = {'meta': {'modelPlayerNames': names, 'tournamentSourceAudit': proof},
                'tournaments': cards, 'brackets': build_brackets_payload(cards),
                'upcoming': [{'espnId': r.espn_id, 'round': r.round, 'playerA': r.playerA,
                              'playerB': r.playerB, 'pA': .5} for r in upcoming.load_upcoming(tour).itertuples()]}
        out = _FindingCollector('output', tour)
        source_audit.check_source(out, tour,
                                  {'state': 'valid', 'witness': json.loads(raw), 'proof': proof},
                                  data, cache, NOW)
        assert all(health._gate_blocks(f) for f in out.findings)
        return data, out.findings

    text = '\n'.join(CAPTURE[tour]['official'])
    # A wrong edition must still fail, even with the entire correct field.
    broken, findings = refresh(text.replace('2027', '2026'))
    assert not broken['tournaments']
    assert [(f.code, f.entity) for f in findings] == [('output.source_audit.event_missing', 'espn:' + EID)]
    for _ in range(2):  # discovery, then unsettled refresh via the saved provider id
        data, findings = refresh(text)
        assert not findings, [(f.code, f.evidence) for f in findings]
        assert len(data['upcoming']) == pairs
        card, = data['tournaments']
        bracket, = data['brackets']
        assert card['espnId'] == bracket['espnId'] == EID
        assert (card['start'], card['end']) == ('2026-12-31', '2027-01-11')
        assert card['status'] == 'upcoming' and card['mainDrawMatchCount'] == 0
        assert card['drawStatus'] == 'real' and card['projection']
        assert (card['drawSize'], bracket['bracketSize']) == (entrants, width)
        assert bracket['drawSourceUrl'] == url
        assert (bracket['drawSourceStart'], bracket['drawSourceEnd']) == ('2027-01-03', '2027-01-10')
        assert bracket['drawEvidencePlayers'] == bracket['drawEvidenceFieldPlayers'] == named
        assert events.load_registry(tour)['events'][EID]['sourceIds'][tour] == provider
