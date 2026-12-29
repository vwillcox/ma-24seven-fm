# 24seven.FM for Music Assistant

Adds the five [24seven.FM](https://24seven.fm) stations to
[Music Assistant](https://music-assistant.io) as a music source:

- **1980s.FM**: vintage nostalgia and 80s hits
- **Adagio.FM**: classical music
- **Death.FM**: metal
- **Entranced.FM**: ambient, chillout and electronic
- **StreamingSoundtracks.com**: film scores and video game soundtracks

They play at 192 kbps AAC, and show the song, artist, album and cover as they change. There's no
account to set up.

This is an unofficial provider, not made or supported by 24seven.FM. The stations are paid for by
their listeners: if you enjoy them, please support them on [their site](https://24seven.fm).

## Install

It needs Music Assistant 2.11 or later. It isn't in the community catalog yet, so for now it's
installed by hand, with the Docker version of the server.

Copy the folder `twentyfourseven_fm` next to the server's `docker-compose.yaml`, and mount it among
the server's own providers:

```yaml
    volumes:
      - ./twentyfourseven_fm:/app/venv/lib/python3.14/site-packages/music_assistant/providers/twentyfourseven_fm:ro
```

Then run `docker compose up -d`. This restarts Music Assistant, which stops any music.

The path has the server's Python version in it. If 24seven.FM goes missing after an update, find
the new path and correct the line:

```sh
docker exec music-assistant-server python3 -c "import music_assistant.providers as p; print(list(p.__path__)[0])"
```

## Add it

In Music Assistant, as an admin: **Settings**, **Music**, **Add a music source**, then search for
24seven.FM. The stations then appear under Radio.

## What's coming up, and what has played

Under Browse, 24seven.FM has a folder for each station with its next songs and its last ones. They
can't be played from there, as the station decides the order, so opening one looks for it in your
other music sources. The station's history leaves out the artists, so those show the album instead.

Apps can ask the server for the same lists with the command `twentyfourseven_fm/songs`, giving the
`station`: `80s`, `afm`, `dfm`, `efm` or `sst`.

## What it connects to

Only the five stations' own sites, for the streams, the
[public feeds](https://24seven.fm/developers.php) and the pictures. It sends nothing about you. The
feed is read while a station plays, no more than once in ten seconds, and only until the song is
known. The names of members who request songs are in the stations' lists, and are left out.

## Help

Open an [issue](https://github.com/vwillcox/ma-24seven-fm/issues). Please don't ask Music Assistant
or 24seven.FM for help with this provider.

## Development

With [uv](https://docs.astral.sh/uv/) and ffmpeg 8 or newer:

```sh
uv sync
uv run pytest
scripts/run.sh
```

The last starts a server with the provider in it, at <http://localhost:8095>. The repository
started from Music Assistant's
[community provider template](https://github.com/music-assistant/community-provider-template).

## Licence

[Apache-2.0](LICENSE), like Music Assistant.
