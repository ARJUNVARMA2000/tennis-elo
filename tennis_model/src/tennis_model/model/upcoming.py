"""Scheduled matchup -> current model prediction: the shared forecasting primitive.

The live feed captures every upcoming / in-progress matchup (``data.live.parse_upcoming``
-> ``upcoming.csv``). Turning one of those rows into a probability takes three steps that
used to live only inside ``eval.track``: resolve the ESPN display names to the model's
canonical spellings, infer the event's surface / best-of, and price it with
``predictor.win_prob``.

Both consumers need exactly that, so it lives here once:
  - the forecast log (``eval.track``) — locked at first sighting, for grading;
  - the web schedule board (``model.export`` -> ``upcoming-index`` + lazy shards).

``enrich_upcoming`` returns neutral rows; each caller decorates them with its own fields.
"""

from __future__ import annotations

import pandas as pd

from ..config import PLAYER_ALIASES, ROUND_ORDER, live_dir
from ..data.bracket_rounds import (
    BracketRoundIndex,
    load_bracket_round_index,
    player_identity_key,
    unique_bracket_round,
)
from ..data.live import UPCOMING_COLS
from ..data.results import _name_key as nkey
from ..data.results import tier_mults
from ..data.surface import resolve_level, resolve_surface
from ..timing import timed
from .predict import can_predict_match, predictor_player_names


def _tier_context(level: str | None, tour: str) -> float:
    """Map the public tier vocabulary back to the combiner's trained tier multiplier."""
    text = str(level or "").lower()
    key = (
        "grand_slam" if "grand slam" in text
        else "tour_finals" if "finals" in text
        else "masters" if "1000" in text or "masters" in text
        else "olympics" if "olympic" in text
        else "davis_cup" if "davis" in text or "bjk" in text
        else "atp500" if "500" in text
        else "challenger" if "125" in text or "challenger" in text
        else "atp250" if "250" in text or "united cup" in text
        else None
    )
    mults, default = tier_mults(tour)
    return float(mults.get(key, default)) if key else float(default)


def _pair_key(a, b) -> frozenset[str]:
    return frozenset((player_identity_key(a), player_identity_key(b)))


def _pending_draw_rows(tour: str, rows: list[dict], failures: list[dict]) -> list[dict]:
    # An opening draw still supplies unpublished fixtures on day one, even after
    # some seats have played. Read the ESPN results before model population filters
    # (which deliberately exclude, among others, WTA 125 matches).
    try:
        results = pd.read_csv(live_dir(tour) / "live.csv", dtype=str)
        results = results.dropna(subset=["espn_id", "round", "winner_name", "loser_name"])
    except FileNotFoundError:
        return rows
    except (OSError, ValueError, KeyError) as exc:
        failures.append({"source": "espn-results", "errorType": type(exc).__name__})
        return rows
    opening_round = {str(row["espn_id"]): row["round"] for row in rows if row.get("espn_id")}
    finished = set()
    for r in results.itertuples(index=False):
        # ESPN numbers rounds from the opening of the draw. An extra TBD fixture
        # can inflate its inferred width (Quito: 17 R1 rows in a 32-slot draw).
        # Older cached results and named rounds still carry the resolved label.
        round_id = getattr(r, "espn_round_id", None)
        if round_id in ("2", "3", "4"):
            continue
        rnd = opening_round.get(r.espn_id) if round_id == "1" else r.round
        finished.add((r.espn_id, rnd, _pair_key(r.winner_name, r.loser_name)))
    return [r for r in rows
            if (str(r.get("espn_id")), r["round"], _pair_key(r["playerA"], r["playerB"]))
            not in finished]


def load_upcoming(tour: str, *, status: dict | None = None) -> pd.DataFrame:
    """The tour's scheduled / in-progress matchups: ESPN's day-by-day feed unioned with the
    pending first-round pairs from a released complete draw (including matchups ESPN has
    yet to name). Deduped by event + round +
    canonical unordered player pair (ESPN wins ties, including date and orientation).
    A missing or corrupt source is a no-op, never fatal."""
    frames = []
    failures: list[dict[str, str]] = []
    path = live_dir(tour) / "upcoming.csv"
    if path.exists():
        try:
            frame = pd.read_csv(path, encoding="utf-8")
            missing = sorted(set(UPCOMING_COLS) - set(frame.columns))
            if missing:
                failures.append({"source": "espn-upcoming", "errorType": "SchemaError"})
            else:
                frames.append(frame)
        except Exception as exc:  # noqa: BLE001 — retain other provider input
            failures.append({"source": "espn-upcoming", "errorType": type(exc).__name__})
    try:
        from ..data.draws import tournament_draw_upcoming_rows
        draw_status: dict = {}
        rows = tournament_draw_upcoming_rows(tour, status=draw_status)
        failures.extend(
            item for item in (draw_status.get("failures") or [])
            if isinstance(item, dict)
        )
        if rows:
            frames.append(pd.DataFrame(_pending_draw_rows(tour, rows, failures)))
    except Exception as exc:  # noqa: BLE001 — ESPN rows remain usable
        failures.append({"source": "complete-draw", "errorType": type(exc).__name__})
    if status is not None:
        status["failures"] = failures
    if not frames:
        return pd.DataFrame(columns=UPCOMING_COLS)
    df = pd.concat(frames, ignore_index=True).reindex(columns=UPCOMING_COLS)
    # Draws retain accents/punctuation and may reverse the ESPN player order. Use the
    # same reviewed identity rules as prediction, before two raw rows become one priced
    # match and overwrite each other's lazy evidence. Do not fuzzy-match player names.
    pair = [_pair_key(a, b)
            for a, b in zip(df["playerA"], df["playerB"])]
    # Dedup on the event ID where both rows carry one, else the name. The ESPN feed and the
    # complete-draw overlay can name the same event differently, so a first-round matchup was
    # only ever collapsed when the two happened to agree on the title.
    ev_key = df["espn_id"].astype("object").where(df["espn_id"].notna(),
                                                  df["tourney_name"].astype(str))
    df = df.assign(_ev=ev_key.astype(str), _pair=pair)
    return (df[~df.duplicated(subset=["_ev", "round", "_pair"])]
            .drop(columns=["_ev", "_pair"]).reset_index(drop=True))


def event_attrs(df: pd.DataFrame, event: str) -> tuple:
    """(surface, best_of) for an ESPN event name, taken from its rows in the match frame
    (matched by loose name containment). Returns (None, None) if not found."""
    if "tourney_name" not in df.columns or "surface_b" not in df.columns:
        return None, None
    ek = str(event).lower()
    names = df["tourney_name"].astype(str)
    mask = names.str.lower().apply(lambda t: bool(t) and (t in ek or ek in t))
    sub = df[mask]
    if sub.empty:
        return None, None
    # Month-guessed rows are excluded: handing one back as `archive_surface` would
    # short-circuit the Wikipedia tier with a season guess (see sim.tournaments._known_surface).
    known = sub[sub["surface_src"] != "month"] if "surface_src" in sub.columns else sub
    surf = known["surface_b"].mode()
    bo = pd.to_numeric(sub["best_of"], errors="coerce").max() if "best_of" in sub.columns else None
    return (surf.iloc[0] if not surf.empty else None,
            int(bo) if pd.notna(bo) else None)


def _surface_best_of(df: pd.DataFrame, event: str, date: str, tour: str,
                     event_id: str | None = None) -> tuple:
    """Event surface / best-of. Surface: the archive value for a known event, else the
    Wikipedia main-article surface (data.surface), else a season-by-month fallback. Best-of
    defaults to 3 for a brand-new week's first matches not yet in the frame."""
    surface, bo = event_attrs(df, event)
    surface = resolve_surface(tour, event, date, archive_surface=surface, event_id=event_id)
    return surface, int(bo) if bo else 3


def enrich_upcoming(predictor, df: pd.DataFrame, up_df: pd.DataFrame | None, tour: str, *,
                    bracket_index: BracketRoundIndex | None = None) -> list:
    """Resolve, attribute, and price each scheduled matchup.

    Returns one dict per predictable matchup::

        {event, date, round, surface, best_of, playerA, playerB, pA, level}

    where ``pA`` = P(playerA beats playerB) under the *current* model. Rows with an unknown
    player (not in the rating pool -> ``win_prob`` would be a meaningless ~0.5) or a
    self-pair are dropped. Orientation (A/B) is whatever the feed gave — the match has no
    result yet.
    """
    with timed(tour, "upcoming_enrichment"):
        if up_df is None or up_df.empty:
            return []
        if bracket_index is None:
            # ``export_all`` has just generated this artifact before the shared enrichment
            # seam runs. Loading it here also gives forecast tracking and the schedule board
            # exactly the same round evidence without threading a second tournament graph.
            bracket_index = load_bracket_round_index(tour)
        # The adopted WTA cold-start state contains legitimate lower-only players. Resolve
        # against the union of prediction-time bundles, and apply the same explicit alias
        # table as live/result ingestion before deciding that a scheduled entrant is unknown.
        key2name = {nkey(n): n for n in predictor_player_names(predictor)}

        def resolve_player(value):
            key = nkey(value)
            aliased = PLAYER_ALIASES.get(key, value)
            return key2name.get(nkey(aliased))

        from ..eval.track import match_identity
        out = []
        seen = set()
        for r in up_df.itertuples(index=False):
            a, b = resolve_player(r.playerA), resolve_player(r.playerB)
            if (not a or not b or nkey(a) == nkey(b)
                    or not can_predict_match(predictor, a, b)):
                continue
            event_id = getattr(r, "espn_id", None)
            surface, bo = _surface_best_of(df, r.tourney_name, r.tourney_date, tour, event_id)
            level = resolve_level(tour, str(r.tourney_name), event_id=event_id)
            tier_k = _tier_context(level, tour)
            bracket_round = unique_bracket_round(bracket_index, event_id, a, b)
            round_name = bracket_round if bracket_round is not None else r.round
            # Model name resolution and bracket-round reconciliation can collapse rows
            # that were distinct at the source merge. Price each final identity once,
            # preserving source precedence and all genuine other-event/round rematches.
            identity = match_identity({"event": str(r.tourney_name), "espnId": event_id,
                                       "date": str(r.tourney_date), "round": round_name,
                                       "playerA": a, "playerB": b})
            if identity in seen:
                continue
            seen.add(identity)
            if bracket_round is not None and str(r.round) != bracket_round:
                print(f"  round-reconcile/{tour}: upcoming {event_id} {a!r} vs {b!r} "
                      f"{r.round}->{bracket_round}")
            round_order = int(ROUND_ORDER.get(str(round_name), 3))
            if hasattr(predictor, "prediction_components"):
                components = predictor.prediction_components(
                    a, b, surface=surface, best_of=bo, event=str(r.tourney_name),
                    as_of=r.tourney_date, tier_k=tier_k, round_order=round_order)
                p = float(components["combiner"])
                component_payload = {k: round(float(v), 4) for k, v in components.items()}
            else:  # lightweight test doubles and legacy foreign predictors
                p = float(predictor.win_prob(
                    a, b, surface=surface, best_of=bo, event=str(r.tourney_name)))
                component_payload = None
            evidence_payload = None
            if hasattr(predictor, "prediction_evidence"):
                evidence_payload = predictor.prediction_evidence(
                    a, b, surface=surface, best_of=bo, event=str(r.tourney_name),
                    as_of=r.tourney_date, tier_k=tier_k, round_order=round_order)
            out.append({
                "event": str(r.tourney_name), "date": str(r.tourney_date), "round": round_name,
                "surface": surface, "best_of": bo, "playerA": a, "playerB": b, "pA": p,
                "level": level,
                "espnId": event_id,
                "components": component_payload,
                "evidence": evidence_payload,
            })
        return out
