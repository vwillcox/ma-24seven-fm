"""Tests of reading the stations' feeds, which need no server or network."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from twentyfourseven_fm import feed

NOW = datetime(2026, 10, 17, 17, 53, 45, tzinfo=UTC)
# the example at https://24seven.fm/developers.php
EXAMPLE: dict[str, Any] = {
    "schema_version": 1,
    "status": "playing",
    "generated_at": "2026-10-17T17:53:41+00:00",
    "refresh_after_seconds": 10,
    "track": {
        "id": "12255",
        "play_id": "2394629",
        "title": "Doesn't Really Matter",
        "artist": "Platinum Blonde",
        "album": "Standing In The Dark",
        "started_at": "2026-10-17T17:52:16+00:00",
        "duration_seconds": 242.183,
    },
    "artwork_url": "https://1980s.fm/images/cover/500/B00000EGZT.jpg?v=1784914994",
}


def _song() -> feed.Song:
    song = feed.parse_song(EXAMPLE, NOW)
    assert song is not None
    return song


def test_example() -> None:
    """The documented response is read, its cover's query string kept."""
    song = _song()
    assert (song.title, song.artist, song.duration) == (
        "Doesn't Really Matter",
        "Platinum Blonde",
        242,
    )
    assert song.artwork_url == EXAMPLE["artwork_url"]


@pytest.mark.parametrize(
    "change",
    [
        {"status": "unavailable"},
        {"track": None},
        {"schema_version": 2},
        {"generated_at": "soon"},
        {"generated_at": "2026-10-17T17:53:41"},
        {"track": {"title": ""}},
    ],
)
def test_nothing_to_show(change: dict[str, Any]) -> None:
    """A response that names no song, or can't be trusted, gives none."""
    assert feed.parse_song(EXAMPLE | change, NOW) is None


def test_old_or_broken_response() -> None:
    """A response over a minute old, or no JSON object, gives no song."""
    assert feed.parse_song(EXAMPLE, NOW + timedelta(minutes=2)) is None
    assert feed.parse_song("<html>", NOW) is None


def test_cover_must_be_https() -> None:
    """Only a cover on the web is passed on."""
    song = feed.parse_song(EXAMPLE | {"artwork_url": "file:///etc/passwd"}, NOW)
    assert song is not None
    assert song.artwork_url is None


def test_stream_title() -> None:
    """The title inside the stream is matched to the feed's song, whatever its punctuation."""
    song = _song()
    assert song.is_called("Platinum Blonde - Doesn\u2019t Really Matter")
    assert song.is_called("PLATINUM BLONDE - Doesn`t Really Matter ")
    for other in ("", " - ", "Luba - Giving Away A Miracle", "Platinum Blonde"):
        assert not song.is_called(other)


def test_lists() -> None:
    """A queue is read without who asked for each song."""
    one = {
        "Artist": "Fixx, The",
        "Album": "Television&#039;s Greatest Hits 3, 70&#039;s &amp; 80&#039;s",
        "Track": "One Thing",
        "Length": "194303",
        "CoverLink": "https://1980s.fm/images/cover/B1.jpg",
        "RequestedBy": "someone",
        "Message": "hello",
    }
    two = one | {
        "Artist": None,
        "Length": None,
        "CoverLink": "http://x/y.jpg",
        "Track": "Earth, Wind &amp; Fire",
    }
    first, second = feed.parse_list([one, {"Track": ""}, "?", two])
    assert (first.artist, first.album, first.duration) == (
        "The Fixx",
        "Television's Greatest Hits 3, 70's & 80's",
        194,
    )
    assert (second.artist, second.title) == ("", "Earth, Wind & Fire")
    assert (second.duration, second.image_url) == (None, None)
    assert "someone" not in str(first)
    assert feed.parse_list({"error": 1}) == []
