"""Tests for the shared Clock service (pure Python fakes, no Live needed)."""

from ALiveMCP_Remote.behaviors.services.clock import Clock


class Song:
    def __init__(self, tempo=120.0, num=4, den=4, playing=True, pos=0.0):
        self.tempo, self.signature_numerator, self.signature_denominator = tempo, num, den
        self.is_playing, self.current_song_time = playing, pos


def _clock(song, now=100.0):
    return Clock(song, wall=lambda: now)


def test_reads_song_and_wall():
    clock = _clock(Song(tempo=90.0, num=3, den=4, pos=5.5), now=42.0)
    assert clock.wall_now() == 42.0
    assert clock.tempo == 90.0
    assert clock.time_signature == (3, 4)
    assert clock.transport_is_playing is True
    assert clock.song_position_beats == 5.5


def test_fallbacks_for_missing_or_zero_values():
    clock = _clock(Song(tempo=0.0, num=0, den=None))
    assert clock.tempo == 120.0
    assert clock.time_signature == (4, 4)
    empty = _clock(None)
    assert empty.tempo == 120.0
    assert empty.transport_is_playing is False
    assert empty.song_position_beats == 0.0
    assert empty.grid_boundary(4.0) is None


def test_bar_and_beat_lengths():
    four_four = _clock(Song(tempo=120.0))
    assert four_four.beats_per_bar == 4.0
    assert four_four.beat_length_seconds == 0.5
    assert four_four.bar_length_seconds == 2.0
    six_eight = _clock(Song(tempo=120.0, num=6, den=8))
    assert six_eight.beats_per_bar == 3.0
    assert six_eight.bar_length_seconds == 1.5


def test_bar_boundary_early_late_and_on():
    early = _clock(Song(pos=4.25), now=10.0)  # just after bar 2 starts
    assert early.grid_boundary(4.0) == (8.0, 10.0 + 3.75 * 0.5)
    late = _clock(Song(pos=7.9), now=10.0)  # just before bar 3
    boundary, at = late.grid_boundary(4.0)
    assert boundary == 8.0 and abs(at - 10.05) < 1e-9
    on = _clock(Song(pos=8.0 - 1e-7), now=10.0)
    assert on.grid_boundary(4.0) == (8.0, 10.0)
    assert _clock(Song(pos=8.0), now=10.0).grid_boundary(4.0) == (8.0, 10.0)
    assert _clock(Song(pos=0.0), now=10.0).grid_boundary(4.0) == (0.0, 10.0)


def test_beat_boundary_and_six_eight_bar():
    boundary, at = _clock(Song(pos=2.4), now=0.0).grid_boundary(1.0)
    assert boundary == 3.0 and abs(at - 0.3) < 1e-9
    six_eight = _clock(Song(num=6, den=8, pos=4.0), now=0.0)
    assert six_eight.grid_boundary(six_eight.beats_per_bar) == (6.0, 1.0)


def test_stopped_transport_or_bad_grid_has_no_boundary():
    assert _clock(Song(playing=False, pos=1.0)).grid_boundary(4.0) is None
    playing = _clock(Song(pos=1.0))
    assert playing.grid_boundary(0) is None
    assert playing.grid_boundary(-1.0) is None
    assert playing.grid_boundary(None) is None
