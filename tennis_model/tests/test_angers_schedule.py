"""Opening-day replays reconstructed from #230–233 and the November 30 ESPN singles feed."""
import json
from datetime import UTC, datetime

import pandas as pd
import pytest
from tennis_model.model import upcoming

from tennis_model.data import draws, health, live, source_audit

EID = "801-2026"
DATE = "2026-11-30"
NAME = "Open Angers Loire Trélazé"
# First four results in observation order, then the remaining real R32 pairings.
PAIRS = [
    ("Valentina Ryser", "Elena Pridankina"), ("Jenny Lim", "Sarah Iliev"),
    ("Zhang Shuai", "Darya Astakhova"), ("Lisa Pigato", "Anna-Lena Friedsam"),
    ("Jessika Ponchet", "Darya Khamutsianskaya"), ("Barbora Palicova", "Sonay Kartal"),
    ("Teodora Kostovic", "Manon Leonard"), ("Diana Martynov", "Katarina Zavatska"),
    ("Oceane Dodin", "Alice Tubello"), ("Mina Hodzic", "Samira De Stefano"),
    ("Greet Minnen", "Lidia Encheva"), ("Clara Burel", "Clervie Ngounoue"),
    ("Mariam Bolkvadze", "Veronika Podrez"), ("Liv Boulard", "Elsa Jacquemot"),
    ("Alice Soulie", "Aliona Falei"), ("Weronika Falkowska", "Rositsa Dencheva"),
]
RESULTS = [
    (1, [2, 0], [6, 6]), (1, [1, 4], [6, 6]), (0, [6, 6], [2, 2]),
    (0, [7, 6, 6], [6, 7, 4]),
]


@pytest.mark.parametrize("finished", [2, 4])
def test_angers_opening_draw_does_not_reschedule_results(tmp_path, monkeypatch, finished):
    class OpeningDay(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 11, 30, 17, tzinfo=UTC)

    monkeypatch.setattr(draws, "datetime", OpeningDay)
    for module in (draws, upcoming):
        monkeypatch.setattr(module, "live_dir", lambda tour: tmp_path)

    comps = []
    for i, pair in enumerate(PAIRS):
        athletes = [{"athlete": {"displayName": n}} for n in pair]
        if i < finished:
            winner, *sets = RESULTS[i]
            for side, athlete in enumerate(athletes):
                athlete.update(winner=side == winner, linescores=[{"value": g} for g in sets[side]])
        # ESPN hasn't named the last pair yet. Only the released draw can supply it.
        if i == len(PAIRS) - 1:
            athletes = []
        comps.append({"date": DATE, "round": {"id": "1", "displayName": "Round 1"},
                      "competitors": athletes, "status": {"type": {
                          "completed": i < finished, "state": "post" if i < finished else "pre"}}})
    events = [{"id": EID, "name": NAME, "date": DATE, "endDate": "2026-12-06",
               "groupings": [{"grouping": {"slug": "womens-singles"}, "competitions": comps}]}]
    observed = DATE + "T17:37:36Z"
    raw, proof = source_audit.capture_source("wta", events, observed)
    (tmp_path / "source_audit.json").write_bytes(raw)
    (tmp_path / "espn_acquisition.json").write_text(json.dumps({
        "tour": "wta", "eventCount": 1, "completedAt": observed, "sourceAudit": proof}))
    source = source_audit.read_source(tmp_path, "wta")
    slots = [n for pair in PAIRS for n in reversed(pair)]
    slots[slots.index("Zhang Shuai")] = "Shuai Zhang"
    slots[slots.index("Anna-Lena Friedsam")] = "Anna Lena Friedsam"
    (tmp_path / draws.CACHE_FILE).write_text(json.dumps({EID: {
        "espnId": EID, "source": "wta", "name": "Angers", "start": DATE, "slots": slots}}))
    live.parse_upcoming(events, "womens").to_csv(tmp_path / "upcoming.csv", index=False)

    def audit(frame):
        schedule = frame.rename(columns={"espn_id": "espnId"}).to_dict("records")
        collector = health._FindingCollector("output", "wta")
        source_audit.check_source(collector, "wta", source, {
            "meta": {"modelPlayerNames": slots, "tournamentSourceAudit": proof},
            "tournaments": [{"espnId": EID, "status": "live"}], "upcoming": schedule,
        }, {}, pd.Timestamp(observed))
        return collector.findings

    # Without completed-result evidence the old merge revives every finished pair.
    broken = audit(upcoming.load_upcoming("wta"))
    assert len(broken) == finished
    assert all(f.code == "output.source_audit.completed_match_scheduled" and health._gate_blocks(f)
               for f in broken)

    results = live.parse_events(events, "womens")
    path = tmp_path / "live.csv"
    # Even a completed match between the same players cannot settle the draw-only
    # fixture if it belongs to a different event edition or a different round.
    other = results.iloc[[0]].assign(winner_name=PAIRS[-1][0], loser_name=PAIRS[-1][1])
    pd.concat([results, other.assign(espn_id="801-2025"), other.assign(round="R16")]).to_csv(
        path, index=False)
    before = path.read_bytes()
    fixed = upcoming.load_upcoming("wta")
    assert audit(fixed) == []
    assert len(fixed) == len(PAIRS) - finished
    assert fixed.iloc[-1]["tourney_name"] == "Angers"  # the draw-only pair survives
    assert list(results["score"]) == ["6-2 6-0", "6-1 6-4", "6-2 6-2", "7-6 6-7 6-4"][:finished]
    assert path.read_bytes() == before
