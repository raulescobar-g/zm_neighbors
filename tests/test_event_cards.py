"""Check the actual HUD art, packaging and lifetime without any art-time modules."""

from dataclasses import replace
from pathlib import Path
import re
import struct
import unittest
from unittest.mock import patch
import zlib

from tools import event_cards, rolls, stage

GAME = Path(__file__).resolve().parents[1] / "gameplay"


def rgba(blob):
    """Decode just the straight-alpha, deflated RGB TIFFs the card baker writes."""
    marker, version, directory = struct.unpack_from("<2sHI", blob)
    assert (marker, version) == (b"II", 42)
    count, = struct.unpack_from("<H", blob, directory)
    tags = {}
    for i in range(count):
        start = directory + 2 + i * 12
        tag, kind, n, offset = struct.unpack_from("<HHII", blob, start)
        if tag not in (256, 257, 258, 259, 262, 273, 277, 279, 284, 338):
            continue
        fmt = f"<{n}" + {3: "H", 4: "I"}[kind]
        tags[tag] = struct.unpack_from(fmt, blob, start + 8 if struct.calcsize(fmt) <= 4 else offset)
    assert tags[258] == (8, 8, 8, 8) and tags[259] == (8,) and tags[262] == (2,)
    assert tags[277] == (4,) and tags[284] == (1,) and tags[338] == (2,)
    assert len(tags[273]) == len(tags[279])
    pixels = b"".join(zlib.decompress(blob[p:p+n]) for p, n in zip(tags[273], tags[279]))
    return (tags[256][0], tags[257][0]), pixels


class EventCards(unittest.TestCase):
    def test_all_art_is_unique_and_readable_with_real_alpha(self):
        files = dict(event_cards.textures())
        self.assertEqual(len(files), 59 + 3 + len(event_cards.SPIN) + len(event_cards.SCORES)
                         + len(event_cards.LENSES))
        self.assertEqual(set(files), {path.stem for path in event_cards.ART.glob("*.tif")})
        icons = set()
        for name, blob in files.items():
            with self.subTest(name=name):
                (w, h), data = rgba(blob)
                if name in event_cards.LENSES:
                    self.assertEqual((w, h), (1024, 512) if name == "nb_lens_frost" else (512, 256))
                    self.assertEqual(len(data), w*h*4)
                    continue
                card = name not in event_cards.METERS
                self.assertEqual((w, h), (512, 128) if card else (256, 64))
                self.assertEqual(len(data), w*h*4)
                self.assertEqual(data[3], 0)
                self.assertGreater(min(data[((h//2)*w+6)*4+3:((h//2+1)*w-6)*4:4]), 190)
                picture = b"".join(data[y*w*4:(y*w+h)*4] for y in range(h))
                if name not in event_cards.SCORES:
                    self.assertGreater(max(picture[0::4]), 145)
                if name in event_cards.SCORES:
                    continue
                if card:
                    self.assertNotIn(picture, icons)
                    icons.add(picture)
                    if name in event_cards.SPIN:
                        continue
                    # A visible light instruction underneath the colored name.
                    caption = b"".join(data[(y*w+139)*4:(y*w+496)*4] for y in range(72, 110))
                    self.assertGreater(sum(v > 210 for v in caption[1::4]), 170)
        self.assertEqual(len(icons), 59 + len(event_cards.SPIN))

    def test_full_screen_effects_keep_a_clear_sight_picture(self):
        files = dict(event_cards.textures())
        script = stage.scripts()
        # The PC client displayed a 1280-wide element at just 256 virtual
        # pixels even though the compiler accepted the larger dimensions.
        calls = re.findall(r"SetShader\( [^,\n]+, (\d+), (\d+) \)", script)
        self.assertGreaterEqual(calls.count(("1000", "600")), 4)
        for width, height in calls:
            self.assertLessEqual(max(int(width), int(height)), 1023)
        fingerprints = set()
        for name in event_cards.LENSES:
            with self.subTest(name=name):
                (w, h), pixels = rgba(files[name])
                alpha = pixels[3::4]
                fingerprints.add(alpha)
                sight = alpha[h//2*w + w//2]
                # The art extends beyond the normal 16:9 viewport. Test
                # falloff inside that region, independently on both sides.
                for x in (w//5, 4*w//5):
                    self.assertGreater(alpha[h//2*w + x], sight + 12)
                self.assertLess(sight, 195)
                self.assertIn(f'"{name}"', script)
        self.assertEqual(len(fingerprints), len(event_cards.LENSES))

    def test_running_display_uses_per_player_progress_through_the_final_tick(self):
        script = (GAME / "mixed.gsc").read_text(encoding="ascii")
        belt = script.split("function nb_m_run(", 1)[1].split("\nfunction ", 1)[0]
        self.assertEqual(event_cards.SCORES["nb_read_run"], ("LEVEL", "DONE %", "SPEED +%"))
        self.assertIn("progress = self.nb_m_fitness * 20 + self.nb_m_training;", belt)
        self.assertLess(belt.index("self.nb_m_fitness++;"), belt.index("progress ="))
        self.assertIn('self nb_m_read( "nb_read_run", self.nb_m_fitness, progress, 5 * self.nb_m_fitness );', belt)

    def test_mismatched_gameplay_copy_or_rarity_cannot_silently_ship(self):
        first = rolls.DECK[0]
        for changed in (replace(first, tip="Do something else"), replace(first, key="B14")):
            with self.subTest(key=changed.key), patch.dict(event_cards.CARDS, {first.artwork: changed}):
                with self.assertRaisesRegex(ValueError, first.artwork):
                    next(event_cards.textures())

    def test_catalog_and_meters_link_their_own_art_once(self):
        source = stage.scripts()
        for i, name in enumerate(event_cards.SPIN):
            self.assertEqual(source.count(f'frames[{i}] = "{name}";'), 1)
        self.assertIn("tiles[i] SetShader( frames[tick]", source)
        catalog = re.findall(r'nb_card\( book, "(\w+)", [^\n]*, "(nb_roll_\w+)" \);', source)
        self.assertEqual(catalog, [(r.key, r.artwork) for r in rolls.DECK])
        for name in event_cards.SCORES:
            self.assertIn(f'"{name}"', source)
        meters = re.findall(r'meter\.back SetShader\( "(\w+)"', source)
        self.assertCountEqual(meters, event_cards.METERS)
        zone = stage.patch_zone("").splitlines()
        for name in event_cards.MATERIALS:
            self.assertEqual(zone.count("image," + event_cards.image_name(name)), 1)
            self.assertEqual(zone.count("material," + name), 1)
        with self.assertRaisesRegex(ValueError, "nb_roll_c02"):
            stage.patch_zone("material,nb_roll_c02\n")

    def test_short_lived_elements_are_released(self):
        draw = (GAME / "draw.gsc").read_text(encoding="ascii")
        reveal = draw.split("function nb_reveal(", 1)[1].split("\nfunction ", 1)[0]
        self.assertEqual(reveal.count("nb_panel("), 2)
        self.assertLess(reveal.index("names[i] Destroy()"),
                        reveal.index("tiles[i] SetShader( draws[i].artwork"))
        self.assertIn('level endon( "nb_round_over" )', reveal)
        self.assertIn("nb_hide_panels();", reveal)
        mixed = (GAME / "mixed.gsc").read_text(encoding="ascii")
        expiry = mixed.split("function nb_m_hide_panel()", 1)[1].split("\nfunction ", 1)[0]
        self.assertIn("item Destroy();", expiry)
        self.assertIn("self.nb_m_strip = undefined;", expiry)
        self.assertIn("self.nb_m_caption = undefined;", expiry)
