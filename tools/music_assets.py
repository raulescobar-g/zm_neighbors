"""A local, optional PCM library for the upstairs jukebox. No network or autoplay."""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
import hashlib
import io
import json
from pathlib import Path
import re
import unicodedata
import wave

SLOTS = 47
SONGS = {i: f"nb_jukebox_{i:02}" for i in range(1, SLOTS + 1)}
LIBRARY = ".local/jukebox"
FOLDER = "sound_assets/zm_neighbors"
ALIAS_DIR = "share/raw/sound/aliases"
TABLE = "nb_neighbors_jukebox"
CSV = f"{ALIAS_DIR}/{TABLE}.csv"
# The old names are restore-only. A verified V2 manifest can still be
# uninstalled without leaving its generated assets in the tools directory.
LEGACY = {
    f"{ALIAS_DIR}/nb_neighbors_radio.csv",
    *(f"{FOLDER}/nb_{name}.wav" for name in ("going_down", "patio_payout", "four_on_the_floor")),
}
TARGETS = LEGACY | {CSV, *(f"{FOLDER}/{song}.wav" for song in SONGS.values())}
# Inherit the stock 2D template but route to the player's music slider. The
# mod supplies the recordings in its streamed bank, never a shared UI bank.
MIX = {
    "Template": "UIN_MOD",
    "Storage": "streamed",
    "Bus": "bus_music",
    "VolumeGroup": "grp_music",
    "DuckGroup": "snp_music",
    "PanType": "2d",
    "Pan": "front",
    "VolMin": "98",
    "VolMax": "98",
    "Looping": "nonlooping",
    "Pauseable": "yes",
    "IsMusic": "no",
    "StopOnEntDeath": "no",
    "FadeIn": "80",
    "FadeOut": "140",
    "LimitCount": "1",
    "LimitType": "oldest",
}


def _display(value):
    """Keep metadata out of the script syntax and controller prompt markup."""
    if not isinstance(value, str) or not value.strip() or len(value) > 160:
        raise ValueError("Expected a short nonempty jukebox credit")
    value = unicodedata.normalize("NFKD", value.replace("¥", "Y")).encode("ascii", "ignore").decode()
    label = " ".join(re.sub(r"[^A-Za-z0-9,.!?'&$()/ +_-]", "", value).split())
    if not label:
        raise ValueError("Missing jukebox label after transliteration")
    return label


def credits(project):
    rows = json.loads((project / "data/jukebox.json").read_text(encoding="utf-8"))
    if not isinstance(rows, list) or len(rows) != SLOTS:
        raise ValueError(f"Expected {SLOTS} jukebox titles")
    labels = {}
    for i, row in enumerate(rows, 1):
        if (not isinstance(row, dict) or set(row) != {"slot", "title", "artist"}
                or type(row["slot"]) is not int or row["slot"] != i):
            raise ValueError(f"Expected jukebox credit {i:02}")
        title = _display(row["title"]).split(" (Parody")[0]
        artist = _display(row["artist"]).split(",")[0]
        labels[i] = f"{i:02}  {title}  /  {artist}"[:74]
    return labels


def _frames(audio, name):
    count = audio.getnframes()
    if (audio.getframerate(), audio.getsampwidth(), audio.getnchannels(), audio.getcomptype()) != (
        48000, 2, 2, "NONE"
    ):
        raise ValueError(f"{name} needs 48 kHz, 16-bit stereo PCM")
    if not count or count > 48000 * 60 * 30:
        raise ValueError(f"Invalid track length in {name}")
    audio.setpos(count - 1)
    if len(audio.readframes(1)) != 4:
        raise ValueError(f"Missing or truncated audio in {name}")
    return count


def library(project):
    """Scan only numbered local files. An empty library is a valid clean build."""
    base = project / LIBRARY
    files = {}
    if not base.exists():
        return files
    allowed = {f"{i:02}.wav": i for i in SONGS}
    for path in sorted(base.iterdir()):
        if path.suffix.lower() != ".wav":
            continue
        if path.name not in allowed or not path.is_file() or path.is_symlink():
            raise ValueError(f"Invalid jukebox file {path.name}. Use 01.wav through {SLOTS}.wav.")
        try:
            with wave.open(str(path)) as audio:
                files[allowed[path.name]] = (path, _frames(audio, path.name))
        except (wave.Error, EOFError) as exc:
            raise ValueError(f"Invalid wave file {path.name}") from exc
    return files


def script(project):
    labels = credits(project)
    local = library(project)
    lines = ["function nb_tracks()", "{", "    level.nb_tracks = [];"]
    # With a partial library the selector only stops at playable entries.
    # In an empty build the player can still inspect every title.
    for i in local or labels:
        name = SONGS[i] if local else ""
        frames = local[i][1] if local else 0
        lines.append(f'    nb_track( "{labels[i]}", "{name}", {frames / 48000:.4f} );')
    return "\n".join([*lines, "}"])


def _stream(path, output=None):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
            if output is not None:
                output.write(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class Recording:
    """Compare a library track and its staged copy by content, independent of path."""

    path: Path = field(compare=False)
    digest: str

    @classmethod
    def inspect(cls, path):
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Invalid jukebox file {path.name}")
        return cls(path, _stream(path))

    def copy_to(self, output):
        if _stream(self.path, output) != self.digest:
            raise ValueError(f"Recording changed while staging: {self.path.name}")


def recordings(slots):
    # A complete PCM playlist can occupy several GiB. Retain only fingerprints.
    return {f"{FOLDER}/{SONGS[i]}.wav": Recording.inspect(path) for i, (path, _) in slots.items()}


def aliases(header, slots):
    """Use the installed tools' column order without modifying their example CSV."""
    fields = next(csv.reader(io.StringIO(header)), [])
    if len(fields) != len(set(fields)) or not {"Name", "FileSpec", *MIX}.issubset(fields):
        raise ValueError("Missing or duplicate fields in the local user_aliases.csv header")
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for slot in slots:
        song = SONGS[slot]
        writer.writerow({"Name": song, "FileSpec": f"zm_neighbors\\{song}.wav", **MIX})
    return output.getvalue().encode("ascii")


def patch_config(source):
    """Add one local sound source. Keep unrelated entries and trailing commas."""
    sources = list(re.finditer(r'"Sources"\s*:\s*\[', source, re.IGNORECASE))
    if len(sources) != 1 or TABLE in source.lower() or not re.search(
        r'"Name"\s*:\s*"zm_neighbors"', source, re.IGNORECASE
    ):
        raise ValueError("Expected a fresh zm_neighbors.szc with a Sources array")
    pos = sources[0].end()
    entry = {"Type": "ALIAS", "Name": TABLE, "Filename": TABLE + ".csv", "Specs": []}
    comma = "" if source[pos:].lstrip().startswith("]") else ","
    return source[:pos] + "\n " + json.dumps(entry) + comma + source[pos:]
