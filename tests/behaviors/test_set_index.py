"""Tests for the shared SetIndex service (pure Python fakes, no Live needed)."""

import re

from ALiveMCP_Remote.behaviors.services.set_index import SetIndex

GLIDE = re.compile(r"^\s*glide\b", re.I)


class Param:
    def __init__(self, name):
        self.name = name


class Chain:
    def __init__(self, devices):
        self.devices = devices


class Rack:
    can_have_chains = True

    def __init__(self, names, name="Rack", chains=(), return_chains=()):
        self.name = name
        self.parameters = [Param("Device On")] + [Param(n) for n in names]
        self.chains = list(chains)
        self.return_chains = list(return_chains)


class Plain:
    can_have_chains = False
    name = "EQ Eight"
    parameters = [Param("Glide"), Param("Gain")]


class Track:
    def __init__(self, devices, name="T"):
        self.name, self.devices = name, devices


class Song:
    def __init__(self, tracks=(), returns=(), master=None):
        self.tracks, self.return_tracks, self.master_track = list(tracks), list(returns), master


def _index(song):
    index = SetIndex(song)
    index.register("glide", GLIDE)
    return index


def test_match_record_shape():
    rack = Rack(["Glide 2/1", "Freq"], name="FX")
    index = _index(Song([Track([rack], name="Drums")]))
    [match] = index.rescan()["glide"]
    assert match["track"] == {"kind": "track", "index": 0, "name": "Drums"}
    assert match["device"] == {"name": "FX", "path": "0"}
    assert match["rack"] is rack
    assert match["trigger"].name == "Glide 2/1"
    assert match["target"].name == "Freq"
    assert match["macro_index"] == 1
    assert index.matches("glide") == [match]


def test_nested_and_return_chains_get_paths():
    inner = Rack(["Glide", "Cutoff"], name="Inner")
    ret = Rack(["Glide", "Send"], name="Ret")
    outer = Rack(["Macro 1"], chains=[Chain([Plain(), inner])], return_chains=[Chain([ret])])
    paths = [m["device"]["path"] for m in _index(Song([Track([outer])])).rescan()["glide"]]
    assert paths == ["0.c0.1", "0.r0.0"]


def test_return_and_master_tracks():
    song = Song(
        returns=[Track([Rack(["Glide", "A"])], name="Rev")],
        master=Track([Rack(["Glide", "B"])], name="Main"),
    )
    kinds = [(m["track"]["kind"], m["track"]["index"]) for m in _index(song).rescan()["glide"]]
    assert kinds == [("return", 0), ("master", 0)]


def test_skips_last_macro_chain_selector_and_non_racks():
    rack = Rack(["Glide", "Chain Selector", "Other", "Glide 4"])
    song = Song([Track([Plain(), rack])])
    assert _index(song).rescan() == {"glide": []}


def test_multiple_patterns_one_walk():
    index = _index(Song([Track([Rack(["Glide", "X", "Wobble", "Y"])])]))
    index.register("wobble", re.compile(r"^wobble\b", re.I))
    result = index.rescan()
    assert [m["target"].name for m in result["glide"]] == ["X"]
    assert [m["target"].name for m in result["wobble"]] == ["Y"]


def test_rescan_replaces_previous_matches():
    rack = Rack(["Glide", "X"])
    song = Song([Track([rack])])
    index = _index(song)
    assert index.generation == 0
    assert len(index.rescan()["glide"]) == 1
    song.tracks = []
    assert index.rescan()["glide"] == []
    assert index.matches("glide") == []
    assert index.generation == 2


def test_no_song_or_no_patterns_is_empty():
    assert _index(None).rescan() == {"glide": []}
    assert SetIndex(Song([Track([Rack(["Glide", "X"])])])).rescan() == {}
    assert SetIndex(None).matches("glide") == []
