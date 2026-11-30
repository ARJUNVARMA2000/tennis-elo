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
    pd.concat([results, other.assign(espn_id="801-2025"), other.assign(round="R16", espn_round_id="2")]).to_csv(
        path, index=False)
    before = path.read_bytes()
    fixed = upcoming.load_upcoming("wta")
    assert audit(fixed) == []
    assert len(fixed) == len(PAIRS) - finished
    assert fixed.iloc[-1]["tourney_name"] == "Angers"  # the draw-only pair survives
    assert list(results["score"]) == ["6-2 6-0", "6-1 6-4", "6-2 6-2", "7-6 6-7 6-4"][:finished]
    assert path.read_bytes() == before


def test_quito_extra_tbd_fixture_cannot_double_the_opening_round(tmp_path, monkeypatch):
    # Quito had sixteen real R32 matches plus an extra TBD v TBD with the same
    # ESPN round id. Keep the four reported results and one pending fixture here.
    eid = "1038-2026"
    pairs = [("Polona Hercog", "Lea Ma"), ("Zhibek Kulambayeva", "Martina Colmegna"),
             ("Laura Pigossi", "Valentina Vargas"), ("Carolina Alves", "Aran Teixido Garcia"),
             ("Laura Samson", "Anastasia Zolotareva")]
    comps = []
    for i in range(17):
        pair = pairs[i] if i < len(pairs) else ("TBD", "TBD")
        athletes = [{"athlete": {"displayName": n}} for n in pair]
        if i < 4:
            athletes[0]["winner"], athletes[1]["winner"] = True, False
        comps.append({"date": DATE, "round": {"id": "1", "displayName": "Round 1"},
                      "competitors": athletes, "status": {"type": {
                          "completed": i < 4, "state": "post" if i < 4 else "pre"}}})
    events = [{"id": eid, "name": "Quito Open", "groupings": [
        {"grouping": {"slug": "womens-singles"}, "competitions": comps}]}]
    results = live.parse_events(events, "womens")
    assert list(results["round"]) == ["R64"] * 4
    live.parse_upcoming(events, "womens").to_csv(tmp_path / "upcoming.csv", index=False)
    monkeypatch.setattr(upcoming, "live_dir", lambda tour: tmp_path)
    slots = [n for pair in pairs for n in pair] + [None] * 22
    draw_rows = draws._rows_from_draws({eid: {"espnId": eid, "start": DATE, "slots": slots}})
    monkeypatch.setattr(draws, "tournament_draw_upcoming_rows", lambda *args, **kwargs: draw_rows)

    class Predictor:
        elo = type("Elo", (), {"overall": dict.fromkeys(filter(None, slots), 1500)})()

        def win_prob(self, *args, **kwargs):
            return 0.5

    def schedule():
        index = {(eid, frozenset(n.lower() for n in pair)): ["R32"] for pair in pairs}
        rows = upcoming.enrich_upcoming(Predictor(), pd.DataFrame(), upcoming.load_upcoming("wta"),
                                        "wta", bracket_index=index)
        return {(r["playerA"], r["playerB"], r["round"]) for r in rows}

    # Without the ordinal, even the exact completed-results overlay cannot settle
    # R32 draw rows when its inferred label says R64.
    path = tmp_path / "live.csv"
    results.drop(columns="espn_round_id").to_csv(path, index=False)
    assert schedule() == {(*pair, "R32") for pair in pairs}
    results.to_csv(path, index=False)
    assert schedule() == {(*pairs[-1], "R32")}
