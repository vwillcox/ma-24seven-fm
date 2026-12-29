"""Tests of the provider, loaded by a real server. None of them reaches a station."""

from typing import Any
from unittest.mock import AsyncMock, Mock

import pytest
from aiohttp import ClientResponseError
from music_assistant_models.enums import MediaType, ProviderTier
from music_assistant_models.errors import MediaNotFoundError, ProviderUnavailableError
from music_assistant_models.media_items import BrowseFolder, Radio

from music_assistant.mass import MusicAssistant
from music_assistant.models.music_provider import MusicProvider
from tests import DOMAIN
from twentyfourseven_fm.feed import ListedSong


@pytest.fixture
async def provider(mass: MusicAssistant) -> Any:
    """Return the provider, added to a server."""
    step = await mass.config.setup_provider(DOMAIN)
    assert step.result is not None
    added = mass.get_provider(step.result["instance_id"])
    assert isinstance(added, MusicProvider)
    return added


async def test_provider_loads(mass: MusicAssistant) -> None:
    """The server loads the provider from this repository as a community provider."""
    assert mass.get_provider_manifest(DOMAIN).tier == ProviderTier.COMMUNITY


async def test_stations(provider: Any) -> None:
    """All five stations are there, and found by name or genre."""
    stations = [radio async for radio in provider.get_library_radios()]
    assert {radio.item_id for radio in stations} == {"80s", "afm", "dfm", "efm", "sst"}
    for query, found in (("adagio", "afm"), ("metal", "dfm"), ("soundtrack", "sst")):
        result = await provider.search(query, [MediaType.RADIO])
        assert [radio.item_id for radio in result.radio] == [found]
    with pytest.raises(MediaNotFoundError):
        await provider.get_radio("nope")


async def test_stream_plays_without_the_feed(
    provider: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A station can be played when its feed says nothing."""
    monkeypatch.setattr(provider, "_read_feed", AsyncMock(return_value=None))
    details = await provider.get_stream_details("efm", MediaType.RADIO)
    assert details.path == "https://entranced.fm/live"
    assert details.stream_metadata is None


async def test_browse(provider: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """A station's folders list its songs, asking the station once for a short while."""
    song = ListedSong("One Thing", "The Fixx", "Reach The Beach", 194, None)
    read = AsyncMock(return_value=[song])
    monkeypatch.setattr(provider, "_read_list", read)
    root = await provider.browse(f"{provider.instance_id}://")
    assert len([item for item in root if isinstance(item, Radio)]) == 5
    for which in ("next", "played"):
        songs = await provider.browse(f"{provider.instance_id}://80s/{which}")
        assert isinstance(songs[0], BrowseFolder)
        assert songs[0].name == "The Fixx - One Thing"
    # the queue and the history, once each
    assert read.await_count == 2


async def test_left_alone_after_an_error(provider: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """A station whose lists can't be read isn't asked again straight away."""
    error = ClientResponseError(Mock(), (), status=503, headers={"Retry-After": "60"})  # type: ignore[arg-type]
    read = AsyncMock(side_effect=error)
    monkeypatch.setattr(provider, "_read_list", read)
    for _ in range(3):
        with pytest.raises(ProviderUnavailableError):
            await provider.songs("80s")
    assert read.await_count == 2
