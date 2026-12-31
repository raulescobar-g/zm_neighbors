"""Check the emitted GDT and map tables without compiling or loading a game."""

import csv
import io
import re
import struct
import unittest
from unittest.mock import patch

from tools import art_assets, stage, weapon_assets as weapons, weapon_icons


def definitions(blob):
    text = blob.decode("ascii").replace("\r\n", "\n")
    records = re.findall(r'^\t"(\w+)" \( "bulletweapon\.gdf" \)\n\t\{\n(.*?)^\t\}', text, re.M | re.S)
    result = {}
    for name, body in records:
        items = re.findall(r'^\t\t"(\w+)" "([^"]*)"$', body, re.M)
        if len(dict(items)) != len(items) or len(items) != len(body.splitlines()) or name in result:
            raise ValueError(f"Duplicate or malformed weapon field in {name}")
        result[name] = dict(items)
    return result


class WeaponAssets(unittest.TestCase):
    def setUp(self):
        self.files = weapons.files()
        self.entries = definitions(self.files[weapons.GDT])
        self.csv = self.files[weapons.CSV].decode("ascii")
        self.rows = list(csv.DictReader(io.StringIO(self.csv)))

    def test_four_distinct_box_only_pairs_are_linked_by_their_native_names(self):
        self.assertEqual(self.files, weapons.files())
        self.assertEqual(set(self.files), weapons.TARGETS)
        self.assertEqual(len(self.entries), 8)
        self.assertEqual(len(self.rows), 4)
        self.assertEqual({r["weapon_name"] for r in self.rows}, {"nb_mp5", "nb_p90", "nb_msmc", "nb_vector"})
        self.assertEqual(tuple(self.rows[0]), weapons.COLUMNS)
        self.assertEqual(list(self.entries), list(weapons.WEAPONS))
        self.assertEqual(len({d["displayName"] for d in self.entries.values()}), 8)
        zone = stage.patch_zone("sound,fixture\n").splitlines()
        linked = [s.removeprefix("weapon,") for s in zone if s.startswith("weapon,")]
        self.assertCountEqual(linked, self.entries.keys())
        self.assertEqual(zone.count("stringtable," + weapons.TABLE), 1)
        self.assertNotIn(weapons.DEFAULT_TABLE, "\n".join(zone))
        self.assertNotRegex(self.files[weapons.GDT].decode(), r'\b\w+_mp"|\[\s*"')
        for row in self.rows:
            self.assertEqual(row["upgrade_name"], row["weapon_name"] + "_upgraded")
            for key in ("weapon_name", "upgrade_name"):
                self.assertIn(row[key] + "_zm", self.entries)
            self.assertEqual(row["in_box"], "TRUE")
            self.assertEqual(row["class"], "smg")
            for key in ("upgrade_in_box", "is_limited", "wallbuy_autospawn", "is_aat_exempt", "is_wonder_weapon"):
                self.assertEqual(row[key], "FALSE")
            self.assertEqual(row["force_attachments"], "")
            self.assertFalse(any(x is None for x in row.values()))

    def test_per_gun_tuning_pap_and_no_shared_ammo_pools(self):
        for field in ("ammoName", "clipName"):
            self.assertEqual(len({d[field] for d in self.entries.values()}), 8)
        for field in ("gunModel", "worldModel", "reloadEmptyAnim", "hudIcon", "fireTime", "damage",
                      "reloadTime", "maxAmmo", "adsTransInTime", "hipSpreadStandMin"):
            self.assertEqual(len({self.entries[row["weapon_name"] + "_zm"][field] for row in self.rows}), 4, field)
        for name, d in self.entries.items():
            self.assertEqual(d["ammoName"] + "_zm", name)
            self.assertEqual(d["clipName"], d["ammoName"])
            self.assertEqual(d["weaponType"], "bullet")
            self.assertEqual(d["weaponClass"], "smg")
            self.assertEqual(d["inventoryType"], "primary")
            self.assertEqual(d["ignoreAttachments"], "1")
            for key in ("sharedAmmo", "unlimitedAmmo", "ammoCountClipRelative"):
                self.assertEqual(d[key], "0")
            self.assertEqual(int(d["startAmmo"]), int(d["maxAmmo"]) + int(d["clipSize"]))
            self.assertEqual(d["clipType"], "top" if name.startswith("nb_p90") else "bottom")
            self.assertEqual(int(d["maxAmmo"]) % int(d["clipSize"]), 0)
            self.assertTrue(0 < float(d["reloadAddTime"]) < float(d["reloadTime"]))
            self.assertTrue(0 < float(d["reloadEmptyAddTime"]) < float(d["reloadEmptyTime"]))
            self.assertEqual(d["worldClipModel"], d["attachWorldModel5"])
            self.assertTrue(d["gunModel"].endswith("_view"))
            self.assertEqual(d["gunModel"].removesuffix("_view"), d["worldModel"].removesuffix("_world"))
            self.assertEqual(d["reloadAnim"] + "_empty", d["reloadEmptyAnim"])
            ranges = [int(d[k]) for k in ("maxDamageRange", "damageRange2", "damageRange3",
                                           "damageRange4", "damageRange5", "minDamageRange")]
            damage = [int(d[k]) for k in ("damage", "damage2", "damage3", "damage4", "damage5", "minDamage")]
            self.assertEqual(sorted(set(ranges)), ranges)
            self.assertEqual(sorted(set(damage), reverse=True), damage)
            self.assertGreater(damage[-1], 0)
        for row in self.rows:
            base, up = (self.entries[row[k] + "_zm"] for k in ("weapon_name", "upgrade_name"))
            for field in ("damage", "minDamage", "maxDamageRange", "clipSize", "maxAmmo"):
                self.assertGreater(int(up[field]), int(base[field]))
            self.assertLess(float(up["reloadTime"]), float(base["reloadTime"]))
            self.assertNotIn("camo", base)
            self.assertNotIn("camo", up)
            for field in ("gunModel", "worldModel", "reloadAnim", "fireAnim"):
                self.assertEqual(base[field], up[field])

    def test_original_pickup_icons_use_masked_two_to_one_images(self):
        gdt = self.files[weapons.GDT].decode("ascii")
        zone = stage.patch_zone("").splitlines()
        self.assertEqual(gdt.count('( "image.gdf" )'), 4)
        self.assertEqual(gdt.count('"semantic" "2d"'), 4)
        self.assertEqual(gdt.count('"compressionMethod" "compressed"'), 4)
        self.assertEqual(set(weapon_icons.SHAPES), {r["weapon_name"] for r in self.rows})
        self.assertEqual(set(weapons.ICONS), {d["hudIcon"] for d in self.entries.values()})
        alpha_maps = set()
        for icon in weapons.ICONS:
            self.assertEqual(zone.count("image," + icon), 1)
            self.assertEqual(gdt.count(f'"{icon}" ( "image.gdf" )'), 1)
            self.assertEqual(gdt.count(f'"hudIcon" "{icon}"'), 2)
            self.assertEqual(gdt.count(f'"killIcon" "{icon}"'), 2)
            path = f"{art_assets.TEXTURES}/{icon}.tif"
            self.assertIn(path.replace("/", "\\\\"), gdt)
            payload = self.files[path]
            art_assets._check_tiff(icon, payload, alpha=True)
            tags = {tag: value for tag, _, _, value in struct.iter_unpack("<HHII", payload[10:10 + 12 * 11])}
            self.assertEqual((tags[256], tags[257]), (256, 128))
            mask = payload[tags[273] + 3::4]
            self.assertGreater(mask.count(255), 5000)
            self.assertGreater(len(set(mask)), 2)
            self.assertFalse(any(mask[:256] + mask[-256:] + mask[::256] + mask[255::256]))
            alpha_maps.add(mask)
        self.assertEqual(len(alpha_maps), 4)

    def test_common_reference_validation_rejects_mp_only_assets_and_incompatible_installations(self):
        table = self.csv.splitlines()[0] + "\n"
        common = "".join(",".join(r) + "\n" for r in sorted(weapons.references()))
        self.assertNotIn("weapon,", common)
        fields = set().union(*(d.keys() for d in self.entries.values()))
        sample = '"smg_standard_mp" ( "bulletweapon.gdf" ) {\n' + "".join(f'"{k}" ""\n' for k in fields) + "}"
        weapons.check_support(table, common, sample)
        for row in ("xmodel,wpn_t7_smg_ap9_view", "xanim,vm_vmp_reload", "xanim,vm_weevil_reload_empty",
                    "image,reticle_side_small_rotated", "fx,weapon/fx_muz_sm_pistol_1p"):
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, "Missing common"):
                weapons.check_support(table, common.replace(row + "\n", "weapon,unrelated_mp\n"), sample)
        with self.assertRaisesRegex(ValueError, "already registered"):
            weapons.check_support(self.csv, common, sample)
        with self.assertRaisesRegex(ValueError, "columns"):
            weapons.check_support(table.replace("in_box", "elsewhere"), common, sample)
        with self.assertRaisesRegex(ValueError, "bulletweapon fields"):
            weapons.check_support(table, common, sample.replace('"clipSize"', '"other"'))

    def test_loader_only_extends_the_active_callback_once_on_both_sides(self):
        stock = f'zm_weapons::load_weapon_spec_from_table("{weapons.DEFAULT_TABLE}", 1);'
        for client, hook, startup in (
            (False, "fixture", "level._zombie_custom_add_weapons =&fixture;"),
            (True, "include_weapons", "include_weapons();"),
        ):
            source = (
                "#using scripts/zm/_zm_weapons;\n"
                f"function main() {{ {startup} }}\n"
                f"function {hook} () {{ /* {stock} */ {stock} finish(); }}\n"
            )
            def extend(text):
                return stage._add_box_table(text, client=client)
            patched = extend(source)
            self.assertEqual(patched.count(weapons.TABLE), 1)
            self.assertLess(patched.rindex(stock), patched.index(weapons.TABLE))
            self.assertLess(patched.index(weapons.TABLE), patched.index("finish();"))
            for bad in (source.replace(stock, ""), source.replace(startup, ""),
                        source.replace(", 1);", ", 0);"), source.replace(stock, "/* " + stock + " */"),
                        source.replace(weapons.DEFAULT_TABLE, "different.csv"), patched,
                        source.replace(stock + " finish();", "") + "function unrelated() {" + stock + "}"):
                with self.subTest(client=client, text=bad), self.assertRaises(ValueError):
                    extend(bad)

    def test_zone_rejects_duplicate_references_and_obeys_comments(self):
        for row in ("weapon," + weapons.WEAPONS[0], "stringtable," + weapons.TABLE.replace("/", "\\")):
            with self.assertRaisesRegex(ValueError, "Existing"):
                stage.patch_zone(row.upper())
            self.assertIn("stringtable," + weapons.TABLE, stage.patch_zone("//" + row))
        with patch.object(weapons, "VARIANTS", (weapons.VARIANTS[0],) * 4), self.assertRaisesRegex(ValueError, "Duplicate"):
            weapons.files()


if __name__ == "__main__":
    unittest.main()
