"""Issue #239: retain the Finals scoreboard through the board's last coverage day."""

from datetime import datetime

import pandas as pd
import pytest
from test_health import _healthy_data, _oc
from test_live_parse import _completed

from tennis_model.data import event_coverage, health, live


def _finals_event():
    # Three matches from ESPN's November 22 singles scoreboard, one per played round.
    rows = [
        ("187505", "15", "Group Stage", "Alexander Zverev", [6, 6], "Rafael Jodar", [4, 4],
         "2026-11-15T13:25Z"),
        ("187527", "6", "Semifinal", "Alexander Zverev", [7, 6], "Daniil Medvedev", [6, 4],
         "2026-11-21T19:45Z"),
        ("187529", "7", "Final", "Carlos Alcaraz", [6, 7], "Alexander Zverev", [2, 6],
         "2026-11-22T17:15Z"),
    ]
    matches = []
    for mid, rid, label, winner, wsets, loser, lsets, date in rows:
        match = _completed(label, winner, wsets, loser, lsets, date)
        match["round"]["id"] = rid
        matches.append({**match, "id": mid})
    return {"id": "339-2026", "name": "Nitto ATP Finals", "date": "2026-11-15T05:00Z",
            "calendar": {"endDate": "2026-11-22T05:00Z"},
            "groupings": [{"grouping": {"slug": "mens-singles"}, "competitions": matches}]}


@pytest.mark.parametrize("build_date, retained", [
    ("2026-12-07", True), ("2026-12-10", True), ("2026-12-11", False),
])
def test_finals_scoreboard_and_coverage_expire_together(monkeypatch, build_date, retained):
    now = pd.Timestamp(build_date, tz="UTC")

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now.to_pydatetime()

    event = _finals_event()
    monkeypatch.setattr(live, "datetime", Clock)
    monkeypatch.setattr(live, "_fetch", lambda tour, day: (
        [event] if day and "20261115" <= day <= "20261122" else []))

    # Retained results establish coverage independently of the current scoreboard.
    results = live.parse_events([event], "mens").rename(columns={"tourney_date": "date"})
    manifest = event_coverage.build_event_coverage(
        results, "atp", build_date=build_date, upcoming_df=pd.DataFrame(), registry={}, draws={})

    def project(events):
        cards = []
        event_coverage.add_round_robin_cards(cards, {"witness": {"events": events}},
                                             "atp", build_date)
        coverage = event_coverage.finalize_event_coverage(manifest, cards)
        data = {**_healthy_data(), "tournaments": cards, "brackets": [], "event_coverage": coverage}
        shells = [f.entity for f in health.output_findings("atp", _oc(data=data), now)
                  if f.code == "output.event_coverage.shell_only"]
        return cards, shells

    if retained:
        _, old_shells = project(live.fetch_events("atp", days_back=14))
        assert old_shells == ["espn:339-2026"]
    events, receipt, error = live._acquire_events("atp")
    assert error is None and receipt["eventCount"] == int(retained)
    cards, shells = project(events)
    assert shells == []
    if retained:
        card, = cards
        assert card["coverageKey"] == "espn:339-2026"
        assert card["status"] == "completed" and card["drawStatus"] == "round-robin"
        assert (card["champion"], card["runnerUp"]) == ("Carlos Alcaraz", "Alexander Zverev")
        assert [m["id"] for m in card["roundRobinFixtures"]] == ["187505", "187527", "187529"]
    else:
        assert not cards and not manifest["events"]
