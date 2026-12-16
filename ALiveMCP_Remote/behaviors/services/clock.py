"""
Clock: tempo, time signature, transport and song position, read from the song.

The wall clock is injected so tests can fix time. Positions are quarter-note
beats, as Live's current_song_time reports them; bars are aligned to beat 0.
Read-only and main thread only.
"""

import math
import time

DEFAULT_TEMPO = 120.0
DEFAULT_SIGNATURE = (4, 4)
_ON_BOUNDARY_BEATS = 1e-6


def _number(song, attr, default):
    value = getattr(song, attr, None) if song is not None else None
    try:
        value = float(value)
    except (TypeError, ValueError):
        return default
    return value if value > 0 else default


class Clock:
    """Musical time for the current song plus the injected wall clock."""

    def __init__(self, song, wall=time.time):
        self.song = song
        self._wall = wall

    def wall_now(self):
        return self._wall()

    @property
    def tempo(self):
        return _number(self.song, "tempo", DEFAULT_TEMPO)

    @property
    def time_signature(self):
        numerator = _number(self.song, "signature_numerator", DEFAULT_SIGNATURE[0])
        denominator = _number(self.song, "signature_denominator", DEFAULT_SIGNATURE[1])
        return (int(numerator), int(denominator))

    @property
    def transport_is_playing(self):
        return self.song is not None and bool(getattr(self.song, "is_playing", False))

    @property
    def song_position_beats(self):
        if self.song is None:
            return 0.0
        try:
            return float(getattr(self.song, "current_song_time", 0.0))
        except (TypeError, ValueError):
            return 0.0

    @property
    def beats_per_bar(self):
        numerator, denominator = self.time_signature
        return numerator * 4.0 / denominator

    @property
    def beat_length_seconds(self):
        return 60.0 / self.tempo

    @property
    def bar_length_seconds(self):
        return self.beats_per_bar * self.beat_length_seconds

    def grid_boundary(self, grid_beats):
        """(boundary_beats, wall_time) of the next grid line, or None if stopped or no grid.

        A song position within 1e-6 beats of a grid line counts as on it (starts now).
        """
        if not self.transport_is_playing or not grid_beats or grid_beats <= 0:
            return None
        position = self.song_position_beats
        boundary = math.ceil((position - _ON_BOUNDARY_BEATS) / grid_beats) * grid_beats
        boundary = max(boundary, 0.0)
        wait = boundary - position
        wait = 0.0 if wait <= _ON_BOUNDARY_BEATS else wait * self.beat_length_seconds
        return (boundary, self.wall_now() + wait)
