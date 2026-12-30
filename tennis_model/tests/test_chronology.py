"""Known source defects and conservative evidence rules, without source downloads."""

import json
from pathlib import Path

import pandas as pd
import pytest
from tennis_model.data.chronology import (
    annotate_sources,
    carry_timing_evidence,
    require_chronology,
    resolve_dates,
    round_date_inversions,
)
from tennis_model.data.results import chronological, clean
from tennis_model.model.features import run_context

from tennis_model import config
from tennis_model.data import results


def rows():
    return pd.DataFrame({
        'date':pd.to_datetime(['2024-11-03','2024-11-04']),
        'tourney_id':['2024-341']*2, 'tourney_name':['Metz']*2,
        'winner_name':['Benjamin Bonzi','Alex Michelsen'],
        'loser_name':['Alex Michelsen','Yunchaokete Bu'],
        'score':['4-6 6-0 7-5','6-4 6-3'], 'round':['SF','QF'],
        'round_order':[6,5], 'match_num':[1,2], 'source_kind':['historical']*2,
        'espn_id':[None]*2, 'completed':[True]*2, 'w_games':[17,12],
        'l_games':[11,7], 'surface_b':['Hard']*2,
    })


def test_exact_event_start_repair_preserves_raw_values_and_corrects_pre_match_state():
    raw=rows()
    corrected=chronological(resolve_dates(annotate_sources(raw,'atp'),'atp'))
    assert list(corrected['round']) == ['QF','SF']
    assert corrected.recorded_date.iloc[0] == pd.Timestamp('2024-11-04')
    assert set(corrected.date_basis) == {'event_start'}
    assert set(corrected.stats_available_at) == {pd.Timestamp('2024-11-09')}
    assert corrected.played_date.isna().all()
    require_chronology(corrected)
    bad=corrected.copy();bad['date']=bad.recorded_date
    with pytest.raises(ValueError,match='inversions'):
        require_chronology(bad)
    _, signals=run_context(corrected)
    assert signals.w_wr10.iloc[0] == .5  # QF does not ingest the later semifinal loss
    assert signals.l_wr10.iloc[1] == 1.  # semifinal sees the quarterfinal win
    future=pd.concat([raw,raw.iloc[:1].assign(tourney_id='2025-341',date=pd.Timestamp('2025-11-03'))])
    full=chronological(resolve_dates(annotate_sources(future,'atp'),'atp'))
    pd.testing.assert_frame_equal(corrected,full.iloc[:2])


def test_exact_wrong_event_id_requires_pair_date_score():
    frame=rows().iloc[:1].assign(tourney_id='2026-416',date=pd.Timestamp('2026-04-13'),
        winner_name='Ben Shelton',loser_name='Emilio Nava',score='7-6(4) 3-6 6-3')
    fixed=resolve_dates(annotate_sources(frame,'atp'),'atp')
    assert fixed.tourney_id.iloc[0]=='2026-308'
    assert fixed.recorded_event_id.iloc[0]=='2026-416'
    wrong=frame.assign(loser_name='Another Player')
    assert resolve_dates(annotate_sources(wrong,'atp'),'atp').tourney_id.iloc[0]=='2026-416'


@pytest.mark.parametrize('stamp', ['2025-01-01', '2024-12-31'])
def test_unique_wta_result_evidence_and_partial_edition_fallback(tmp_path,monkeypatch,stamp):
    monkeypatch.setattr(config,'stats_dir',lambda tour:tmp_path)
    cache=tmp_path/'_httpcache/2025';cache.mkdir(parents=True)
    payload={'tournament':{'year':2025,'tournamentGroup':{'id':123},
        'startDate':'2025-01-01','endDate':'2025-01-07'},'matches':[
        {'MatchID':'LS001','MatchState':'F','Winner':'2','DrawMatchType':'S',
         'MatchTimeStamp':'2025-01-03T12:00:00Z',
         'PlayerNameFirstA':'Alex','PlayerNameLastA':'Michelsen',
         'PlayerNameFirstB':'Yunchaokete','PlayerNameLastB':'Bu',
         'ScoreSet1A':'6','ScoreSet1B':'4','ScoreSet2A':'6','ScoreSet2B':'3'}]}
    (cache/'sample.json').write_text(json.dumps(payload))
    frame=rows().assign(tourney_id='2025-W123',date=pd.Timestamp(stamp),
                        source_match_id=['LS002','LS001'],source_kind='stats')
    annotated=annotate_sources(frame,'wta')
    assert annotated.played_date.notna().sum()==1
    resolved=resolve_dates(annotated,'wta')
    assert set(resolved.date_basis)=={'event_start'}
    assert resolved.played_date.notna().sum()==1
    assert set(resolved.date) == {pd.Timestamp(stamp)}
    assert list(resolved.stats_availability_basis)==['event_end','played_date']
    assert resolved.stats_available_at.iloc[0]==pd.Timestamp('2025-01-07')
    require_chronology(chronological(resolved))
    bad=frame.copy();bad.loc[1,'score']='6-1 6-2'
    assert annotate_sources(bad,'wta').played_date.isna().all()


def test_ambiguous_donor_days_are_excluded_and_no_evidence_is_unknown():
    f=annotate_sources(rows(),'atp')
    keys=pd.Series(['same','same'])
    f['played_date']=pd.to_datetime(['2024-11-06','2024-11-07'])
    f['date_evidence']='verified-source'
    carried=carry_timing_evidence(f,keys)
    assert carried.played_date.isna().all()
    unknown=resolve_dates(annotate_sources(rows().assign(tourney_id='2024-unknown'),'atp'),'atp')
    assert set(unknown.stats_availability_basis)=={'unknown'}
    assert unknown.stats_available_at.isna().all()


def test_schema_columns_survive_cleaning():
    f=rows().assign(tourney_date='20241103',surface='Hard',tourney_level='A',indoor='I',
                   w_svpt=60,l_svpt=60,best_of=3)
    f=resolve_dates(annotate_sources(f,'atp'),'atp')
    assert list(clean(f).recorded_date)==list(f.recorded_date)


@pytest.mark.parametrize('full', [True, False])
def test_unresolved_chronology_stops_every_export_before_writes(monkeypatch, full):
    from tennis_model.model import export

    frame = resolve_dates(annotate_sources(rows(),'atp'),'atp')
    frame['date'] = frame.recorded_date
    monkeypatch.setattr(export, '_clear_upcoming_outputs', lambda *a: pytest.fail('write before guard'))
    with pytest.raises(ValueError, match='inversions'):
        export.export_all('atp', frame, None, None, None, None, full=full)


@pytest.fixture
def atp_sources(tmp_path, monkeypatch):
    monkeypatch.setattr(config, 'RAW_DIR', tmp_path / 'raw')
    monkeypatch.setattr(results, 'NORMALIZED_HISTORY_CACHE_DIR', tmp_path / 'history')
    monkeypatch.setattr(results, 'NORMALIZED_MATCH_CACHE_DIR', tmp_path / 'matches')
    for directory in (config.lower_dir, config.stats_dir, config.historical_dir):
        directory('atp').mkdir(parents=True)


@pytest.fixture
def stats_backfill(atp_sources):
    # Two TML copies per result. Only the date and serve totals vary in this fixture.
    fixture = pd.read_csv(Path(__file__).parent / 'fixtures/atp_stats_backfill.csv')
    fields = ['tourney_date', 'w_svpt', 'l_svpt']
    stats = fixture.drop(columns=['archive_' + c for c in fields])
    archive = stats.assign(**{c: fixture['archive_' + c] for c in fields})
    archive.to_csv(config.historical_dir('atp') / 'archive.csv', index=False)
    return stats


def test_stats_backfill_preserves_archive_order_and_new_box_scores(stats_backfill):
    previous = results.load_matches('atp')
    stats_backfill.to_csv(config.stats_dir('atp') / 'stats.csv', index=False)
    frame = results.load_matches('atp')
    assert len(frame) == 303
    assert len(round_date_inversions(frame.assign(date=frame.recorded_date))) == 8
    require_chronology(frame)
    cols = ['tourney_id', 'match_num', 'round', 'winner_name', 'loser_name', 'score', 'date']
    pd.testing.assert_frame_equal(frame[cols], previous[cols])
    upgraded = frame[frame.source_kind.eq('stats')]
    assert len(upgraded) == 32 and upgraded.has_stats.all()
    keys = ['tourney_id', 'match_num']
    actual = upgraded.set_index(keys)
    source = stats_backfill.set_index(keys).loc[actual.index]
    assert actual.recorded_date.eq(pd.to_datetime(source.tourney_date, format='%Y%m%d')).all()
    assert actual[['w_svpt', 'l_svpt']].eq(source[['w_svpt', 'l_svpt']]).all().all()
    assert upgraded.played_date.isna().all() and upgraded.stats_available_at.isna().all()
    assert frame.date_correction.eq('archive-round-order').sum() == 29
    pd.testing.assert_frame_equal(results.load_matches('atp'), frame)


def test_stats_backfill_cannot_hide_a_real_inversion_or_mismatched_result(stats_backfill):
    path = config.stats_dir('atp') / 'stats.csv'
    # Kecmanovic beat Humbert in R16, after Humbert's July 23 first round.
    later = stats_backfill.tourney_id.eq('2019-6116') & stats_backfill.match_num.eq(19)
    corrupt = stats_backfill.copy()
    corrupt.loc[later, 'tourney_date'] = 20190722
    corrupt.to_csv(path, index=False)
    with pytest.raises(ValueError, match='Ugo Humbert'):
        require_chronology(results.load_matches('atp'))

    different = stats_backfill.copy()
    different.loc[later, 'loser_id'] = 'other'
    different.to_csv(path, index=False)
    with pytest.raises(ValueError, match='Ugo Humbert'):
        require_chronology(results.load_matches('atp'))


def test_reviewed_challenger_dates_preserve_draw_and_rematches(atp_sources):
    fixture = pd.read_csv(Path(__file__).parent / 'fixtures/atp_challenger_dates.csv')
    fixture.to_csv(config.lower_dir('atp') / 'challenger.csv', index=False)
    fixture[fixture.tourney_date.ge(20260101)].to_csv(
        config.stats_dir('atp') / '2026_challenger.csv', index=False)

    frame = results.load_matches('atp')
    assert len(frame) == len(fixture)
    santiago = frame[frame.event_edition.eq('atp:2009:2009-6068')]
    assert len(santiago) == 31
    with pytest.raises(ValueError, match='Eduardo Schwank'):
        require_chronology(santiago.assign(date=santiago.recorded_date))
    require_chronology(frame)
    final = santiago.iloc[-1]
    assert final['round'] == 'F'
    assert final.recorded_date == pd.Timestamp('2009-10-18')
    changed = frame[frame.date.ne(frame.recorded_date)]
    assert list(zip(changed.tourney_id, changed['round'], changed.date.dt.strftime('%Y-%m-%d'))) == [
        ('2009-6068', 'F', '2009-10-25'), ('2010-5055', 'QF', '2010-04-15'),
        ('2010-692', 'R16', '2010-04-21'), ('2026-9678', 'R32', '2026-02-17'),
        ('2026-3181', 'SF', '2026-12-12')]
    assert changed.date.eq(changed.played_date).all() and changed.date.eq(changed.stats_available_at).all()
    assert changed.date_basis.eq('played_date').all()
    assert changed.date_evidence.str.startswith('reviewed-atp-match:').all()
    tigre = frame[frame.loser_name.eq('Luciano Emanuel Ambrogi')]
    assert list(tigre.score) == ['6-3 4-1 RET', '7-5 6-1']
    assert list(tigre.date.dt.day) == [17, 24]


def test_champaign_preserves_first_round_and_restores_later_days(atp_sources):
    # Both TML feeds moved 11 later matches to opening day, including matches
    # where neither player had a later R32 date to trip the chronology guard.
    fixture = pd.read_csv(Path(__file__).parent / 'fixtures/champaign_2025.csv')
    expected = pd.to_datetime(fixture.pop('expected_date'))
    for directory in (config.stats_dir, config.lower_dir):
        fixture.to_csv(directory('atp') / '2025_challenger.csv', index=False)

    frame = results.load_matches('atp')
    require_chronology(frame)
    ordered = frame.sort_values('match_num').reset_index(drop=True)
    assert len(ordered) == 31
    for col in ('winner_name', 'loser_name', 'round', 'score'):
        assert ordered[col].tolist() == fixture[col].tolist()
    assert ordered.recorded_date.eq(pd.to_datetime(fixture.tourney_date, format='%Y%m%d')).all()
    assert ordered.date.eq(expected).all()
    repaired = ordered[ordered.date_correction.notna()]
    assert repaired['round'].value_counts().to_dict() == {'R16': 7, 'QF': 3, 'SF': 1}
    assert repaired.stats_available_at.eq(repaired.date).all()
    with pytest.raises(ValueError, match='Aidan McHugh'):
        require_chronology(frame.assign(date=frame.recorded_date))
    pd.testing.assert_frame_equal(results.load_matches('atp'), frame)


def test_backfilled_challengers_keep_each_result_and_correct_san_marino_only(atp_sources):
    fixture = pd.read_csv(Path(__file__).parent / 'fixtures/challenger_backfill_dates.csv')
    keys = ['tourney_id', 'match_num']
    expected = pd.to_datetime(fixture.set_index(keys).expected_date).sort_index()
    raw = fixture.drop(columns='expected_date')
    raw.loc[raw.winner_id.eq('J557'), ['winner_hand', 'winner_rank']] = ['L', 1600]
    raw.loc[raw.loser_id.eq('J557'), ['loser_ht', 'loser_age']] = [178, 30.738]
    raw.to_csv(config.lower_dir('atp') / 'challenger.csv', index=False)
    raw[raw.tourney_date.ge(20230101)].to_csv(config.stats_dir('atp') / '2023_challenger.csv', index=False)

    frame = results.load_matches('atp')
    require_chronology(frame)
    assert frame.set_index(keys).date.sort_index().eq(expected).all()
    assert len(frame) == len(raw)
    assert frame.date.eq(frame.played_date).all() and frame.date.eq(frame.stats_available_at).all()
    first, second = frame[frame.tourney_id.eq('2023-9540')].itertuples()
    assert first.winner_name == second.loser_name == 'Kyrian Jacquet'
    assert first.winner_id == second.loser_id == 'J0AZ'
    assert pd.isna(first.winner_hand) and pd.isna(first.winner_rank)
    assert pd.isna(second.loser_ht) and pd.isna(second.loser_age)

    # Jacq is a distinct player. Neither a similar result nor another event is evidence.
    sample = raw[raw.winner_id.eq('J557')]
    others = pd.concat([sample.assign(tourney_id='2023-other', tourney_date=20230901),
                        sample.assign(score='6-3 4-6 6-2')])
    others.to_csv(config.lower_dir('atp') / 'challenger.csv', index=False)
    uncorrected = results.load_matches('atp')
    jacq = uncorrected[uncorrected.winner_id.eq('J557')]
    assert len(jacq) == 2 and jacq.winner_name.eq('Gregoire Jacq').all()


def test_santiago_repair_leaves_other_results_and_known_dates_alone():
    raw = rows().iloc[:1].assign(tourney_id='2009-6068', source_kind='lower',
        date=pd.Timestamp('2009-10-18'), round='F', winner_name='Eduardo Schwank',
        loser_name='Nicolas Massu', score='6-2 6-2')
    for change in (dict(tourney_id='2009-3406'), dict(round='SF'), dict(score='6-2 6-2 RET'),
                   dict(winner_name='Other'), dict(loser_name='Other'), dict(source_kind='live'),
                   dict(date=pd.Timestamp('2009-10-25'))):
        other = annotate_sources(raw.assign(**change), 'atp')
        assert resolve_dates(other, 'atp').date_correction.isna().all()
    known = raw.assign(played_date=pd.Timestamp('2009-10-24'), date_evidence='independent')
    fixed = resolve_dates(annotate_sources(known, 'atp'), 'atp')
    assert fixed.date.iloc[0] == pd.Timestamp('2009-10-24')
    assert fixed.date_evidence.iloc[0] == 'independent'


def test_brisbane_new_year_copies_do_not_repeat_rounds(atp_sources):
    stats = pd.DataFrame([
        (3, 'R32', 'P09Z', 'Alexei Popyrin', '6-2 6-2', 20190101),
        (14, 'R16', 'TC61', 'Jordan Thompson', '6-4 6-2', 20190102),
    ], columns=['match_num', 'round', 'loser_id', 'loser_name', 'score', 'tourney_date']).assign(
        tourney_id='2019-339', tourney_name='Brisbane', surface='Hard', winner_name='Alex de Minaur', winner_id='DH58')
    stats.assign(tourney_date=20181231).to_csv(config.historical_dir('atp') / '2019.csv', index=False)
    stats.to_csv(config.stats_dir('atp') / '2019.csv', index=False)
    matches = results.load_matches('atp')
    require_chronology(matches)
    assert list(matches['round']) == ['R32', 'R16']
    assert matches.source_kind.eq('historical').all()

    first = matches.iloc[:1]
    overlay = first.assign(source_kind='stats', date=pd.Timestamp('2019-01-01'))
    for change in (dict(tourney_id='2019-451'), dict(winner_id=None), dict(match_num=4),
                   dict(score='6-2 6-1'), dict(date=pd.Timestamp('2019-02-01'))):
        distinct = pd.concat([first, overlay.assign(**change)], ignore_index=True)
        assert len(results._dedup_atp_year_boundary(distinct)) == 2


def test_captured_san_diego_editions_preserve_rows_and_reject_internal_inversions(monkeypatch):
    from tennis_model.data.chronology import round_date_inversions
    frame = pd.read_csv(Path(__file__).parent / 'fixtures/september29_san_diego.csv')
    frame['date'] = pd.to_datetime(frame.tourney_date.astype(str), format='%Y%m%d')
    frame['round_order'] = frame['round'].map(config.ROUND_ORDER)
    frame['source_kind'] = 'stats'
    frame['espn_id'] = None
    annotated = annotate_sources(frame, 'atp')
    fixed = resolve_dates(annotated, 'atp')
    assert len(fixed) == 62
    assert fixed.groupby('event_edition').size().tolist() == [31, 31]
    pd.testing.assert_series_equal(fixed.date, frame.date)
    pd.testing.assert_series_equal(fixed.tourney_id, frame.tourney_id)
    assert fixed.played_date.isna().all()  # edition evidence never invents a played date
    require_chronology(fixed)
    monkeypatch.setattr(config, 'ATP_EVENT_EDITION_WINDOWS', {})
    assert round_date_inversions(resolve_dates(annotated, 'atp'))
    for edition in fixed.event_edition.unique():
        bad = fixed.copy()
        # A first-round result after the final is still a real inversion in either edition.
        mask = bad.event_edition.eq(edition) & bad['round'].eq('R32')
        bad.loc[mask, 'date'] += pd.Timedelta(days=1)
        with pytest.raises(ValueError, match='inversions'):
            require_chronology(bad)
