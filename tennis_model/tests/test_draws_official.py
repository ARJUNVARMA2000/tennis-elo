"""Official ATP/WTA draw parsing and evidence selection, fully offline."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tennis_model.data import draws_official as official


def _text(title="Test Open", dates="27 July — 1 August 2026", names=None):
    names = names or [f"Player {i}" for i in range(1, 33)]
    lines = [title, "TEST CITY", dates, "Main Draw Singles"]
    for i, name in enumerate(names, 1):
        if name is None:
            lines.append(f" {i}       Bye")
        else:
            given, surname = name.split(" ", 1)
            seed = "1   " if i == 1 else ""
            lines.append(f" {i}   {seed}{surname.upper()}, {given}          USA")
    return "\n".join(lines)


def test_parse_official_text_separates_entrants_from_bracket_width():
    names = [f"Player {i}" for i in range(1, 29)] + [None] * 4
    draw = official.parse_official_text(_text(names=names))
    assert draw is not None
    assert draw["drawSize"] == 28 and draw["bracketSize"] == 32
    assert draw["slots"][28:] == [None, None, None, None]
    assert draw["seeds"] == {"Player 1": 1}


def test_parse_official_text_numbers_repeated_unresolved_qualifier_slots():
    """Toronto's early 96-player PDF names every open qualifying seat `Qualifier`.

    Those seats are distinct entrants. Leaving the provider label duplicated makes the
    projector's set-backed field collapse them into one player (96 entrants -> 81), which
    produces an internally inconsistent bracket and blocks the deployment integrity gate.
    """
    lines = ["National Bank Open", "2 August — 14 August 2026", "Main Draw Singles"]
    for i in range(1, 129):
        if i <= 80:
            lines.append(f" {i}   PLAYER {i}, Test          USA")
        elif i <= 96:
            lines.append(f" {i}   Q   Qualifier")
        else:
            lines.append(f" {i}       Bye")

    draw = official.parse_official_text("\n".join(lines))

    assert draw is not None
    assert draw["drawSize"] == 96 and draw["bracketSize"] == 128
    assert draw["slots"][80:96] == [f"Qualifier {i}" for i in range(1, 17)]
    assert len(set(slot for slot in draw["slots"] if slot is not None)) == 96


def test_parse_current_wta_glued_qll_ligature_as_distinct_unresolved_slots():
    """Cincinnati 2026 uses `3Q/LL Qualiﬁer/LL` with a glued entry code and ﬁ ligature."""
    lines = ["Cincinnati Open", "August 13-23 2026", "Main Draw Singles"]
    for i in range(1, 9):
        if i in (3, 6):
            lines.append(f"{i}Q/LL   Qualiﬁer/LL")
        else:
            lines.append(f" {i}       PLAYER {i}, Test          USA")

    draw = official.parse_official_text("\n".join(lines))

    assert draw is not None
    assert draw["slots"][2] == "Qualifier/Unresolved 1"
    assert draw["slots"][5] == "Qualifier/Unresolved 2"
    assert len(set(draw["slots"])) == 8


def test_parse_current_atp_spaced_qualifier_lucky_loser_as_distinct_seats():
    """Cincinnati 2026 repeats `Qualifier / Lucky Loser` for unresolved main-draw seats."""
    lines = ["Cincinnati Open", "13 August — 23 August 2026", "Main Draw Singles"]
    for i in range(1, 9):
        player = "Qualifier / Lucky Loser" if i in (3, 6) else f"PLAYER {i}, Test"
        lines.append(f" {i}       {player}          USA")

    draw = official.parse_official_text("\n".join(lines))

    assert draw is not None
    assert draw["slots"][2] == "Qualifier/Unresolved 1"
    assert draw["slots"][5] == "Qualifier/Unresolved 2"
    assert len(set(draw["slots"])) == 8


def test_parse_official_text_preserves_unresolved_entry_roles():
    lines = ["Test Open", "August 1-7 2026", "Main Draw Singles"]
    roles = (
        "Q   Qualifier",
        "LL   Lucky Loser",
        "WC   Wildcard",
        "ALT   Alternate",
        "Q/LL   Qualifier / Lucky Loser",
        "TBD",
    )
    for index, role in enumerate(roles, 1):
        lines.append(f" {index}   {role}")
    lines.extend((
        " 7       PLAYER 7, Test          USA",
        " 8       PLAYER 8, Test          USA",
    ))

    draw = official.parse_official_text("\n".join(lines))

    assert draw is not None
    assert draw["slots"] == [
        "Qualifier 1", "Lucky Loser 1", "Qualifier/Wildcard 1",
        "Qualifier/Alternate 1", "Qualifier/Unresolved 1",
        "Qualifier/Unresolved 2", "Test Player 7", "Test Player 8",
    ]


def test_clipped_surname_without_comma_is_a_slot_and_reconciles_to_live_field():
    assert official._slot_line(" 17       6   VAN DE ZANDSCHULP…           NED") == (
        17, "Van De Zandschulp…", 6)
    slots, seeds, shared = official._reconcile_slots(
        ["Van De Zandschulp…", "Francis… Cerundolo"],
        {"Van De Zandschulp…": 6},
        ["Botic Van De Zandschulp", "Francisco Cerundolo"],
    )
    assert slots == ["Botic Van De Zandschulp", "Francisco Cerundolo"]
    assert seeds == {"Botic Van De Zandschulp": 6} and shared == 2


def test_official_slot_reconciles_family_name_first_to_canonical_live_identity():
    """Verified aliases canonicalize the ESPN field before official draw attachment.
    Token evidence must still map the provider's family-name-first spelling to it."""
    slots, seeds, shared = official._reconcile_slots(
        ["Wang Xiyu", "Zhang Shuai"], {}, ["Xiyu Wang", "Shuai Zhang"])
    assert slots == ["Xiyu Wang", "Shuai Zhang"]
    assert seeds == {} and shared == 2


def test_slot_line_accepts_glued_provider_entry_code():
    """Toronto's published WTA draw glues slot 124 to its wildcard marker (`124WC`)."""
    assert official._slot_line("124WC    CROSS, Kayla                        CAN") == (
        124, "Kayla Cross", None)


def test_provider_date_parser_handles_both_dialects_and_implicit_cross_month():
    assert official.parse_date_span("Mifel\n27 July — 1 August 2026", 2026)[1].isoformat() == "2026-08-01"
    assert official.parse_date_span("VanOpen\nJuly 26-1 2026 | Hard", 2026)[1].isoformat() == "2026-08-01"
    assert official.parse_date_span("DC\nJuly 27- August 2, 2026", 2026)[0].isoformat() == "2026-07-27"


def test_official_dates_require_substantial_overlap_not_adjacent_boundary():
    assert official.official_dates_match("2026-08-01", "2026-08-14",
                                         "2026-08-01", "2026-08-13")
    assert official.official_dates_match("2026-08-11", "2026-08-24",
                                         "2026-08-13", "2026-08-23")
    assert not official.official_dates_match("2026-08-11", "2026-08-24",
                                             "2026-08-01", "2026-08-13")


def test_candidate_selection_rejects_adjacent_event_with_only_a_few_shared_players(monkeypatch, tmp_path):
    field = [f"Player {i}" for i in range(1, 29)]
    wrong = [*field[:5], *[f"Wrong {i}" for i in range(6, 33)]]
    right = [*field, None, None, None, None]
    texts = {"wrong": _text("Adjacent Open", names=wrong),
             "right": _text("Target Open", names=right)}
    monkeypatch.setattr(official, "wta_candidate_ids", lambda *args: [
        {"id": "wrong"}, {"id": "right"},
    ])
    monkeypatch.setattr(official, "live_dir", lambda tour: tmp_path)
    monkeypatch.setattr(official, "_download", lambda url, cache: url.encode())
    monkeypatch.setattr(official, "extract_pdf_text",
                        lambda body: texts["wrong" if b"wrong" in body else "right"])
    draw, rejected = official.fetch_official_draw(
        "wta", 2026,
        {"name": "Target", "espnId": "1-2026", "start": "2026-07-25", "end": "2026-08-03"},
        {}, field,
    )
    assert draw and draw["sourceId"] == "right"
    assert draw["evidencePlayers"] == 28 and draw["evidenceFieldPlayers"] == 28
    assert any("matches 5/28" in reason for reason in rejected)


def test_candidate_selection_rejects_adjacent_event_despite_shared_player_field(monkeypatch, tmp_path):
    """Toronto/Cincinnati share most entrants; a three-day boundary overlap is not identity."""
    field = [f"Player {i}" for i in range(1, 9)]
    texts = {
        "806": _text("National Bank Open", "August 1-13 2026", field),
        "1017": _text("Cincinnati Open", "August 13-23 2026", field),
    }
    monkeypatch.setattr(official, "wta_candidate_ids", lambda *args: [
        {"id": "806"}, {"id": "1017"},
    ])
    monkeypatch.setattr(official, "live_dir", lambda tour: tmp_path)
    monkeypatch.setattr(official, "_download", lambda url, cache: url.encode())
    monkeypatch.setattr(official, "extract_pdf_text",
                        lambda body: texts["806" if b"/806/" in body else "1017"])

    draw, rejected = official.fetch_official_draw(
        "wta", 2026,
        {"name": "Cincinnati Open", "espnId": "718-2026",
         "start": "2026-08-11", "end": "2026-08-24"},
        {"sourceIds": {"wta": "806"}}, field,
    )

    assert draw and draw["sourceId"] == "1017"
    assert any("wta:806 calendar overlap is too small" in reason for reason in rejected)


def test_atp_seasonal_window_wraps_without_widening_the_45_day_cutoff(monkeypatch):
    assert official._seasonal_delta(date(2028, 12, 31), date(2026, 1, 11)) == 11
    assert official._seasonal_delta(date(2027, 2, 28), date(2024, 2, 29)) == 0
    monkeypatch.setattr(official, "_atp_archive_catalog", lambda year: (
        {"id": "1", "date": "2025-11-17"}, {"id": "2", "date": "2025-11-16"}))
    candidates = official.atp_candidate_ids(2027, {"start": "2027-01-01"})
    assert [(c["id"], c["delta"]) for c in candidates] == [("1", 45)]


def test_mifel_reviewed_locator_is_los_cabos_provider_id():
    candidates = official.atp_candidate_ids(
        2026,
        {"name": "Mifel Tennis Open by Telcel Oppo", "espnId": "424-2026",
         "start": "2026-07-25", "end": "2026-08-02"},
        {},
    )
    assert candidates[0]["id"] == "7480"


def test_saved_atp_grand_slam_id_retains_best_of_five_metadata(monkeypatch, tmp_path):
    """An unsettled Slam is fetched again through its persisted provider ID.  That
    preferred candidate must retain the archive's Grand Slam level or the second fetch
    silently rewrites the men's draw from best-of-five to best-of-three."""
    field = [f"Player {i}" for i in range(1, 9)]
    monkeypatch.setattr(official, "_atp_archive_catalog", lambda _year: ({
        "id": "560", "name": "US Open", "date": "2025-08-24",
        "level": "G", "edition": 2025,
    },))
    monkeypatch.setattr(official, "live_dir", lambda _tour: tmp_path)
    monkeypatch.setattr(official, "_download", lambda _url, _cache: b"pdf")
    monkeypatch.setattr(
        official,
        "extract_pdf_text",
        lambda _body: _text("US Open", "August 24-September 13 2026", field),
    )

    draw, rejected = official.fetch_official_draw(
        "atp",
        2026,
        {"name": "US Open", "espnId": "189-2026",
         "start": "2026-08-24", "end": "2026-09-13"},
        {"sourceIds": {"atp": "560"}},
        field,
    )

    assert rejected == []
    assert draw is not None and draw["sourceId"] == "560"
    assert draw["bestOf"] == 5
