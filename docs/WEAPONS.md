# V3 Mystery Box

V3 adds four original SMGs to the closet box in 2B. The first two draw on the Black Ops II era and the other two on Modern Warfare. Each has its own firing cadence, range, recoil, handling, magazine, reserve and Pack-a-Punch upgrade. Each has an [original pickup silhouette](../tools/weapon_icons.py). The weapons use four different model and animation sets already available to BO3 Zombies. Their silhouettes, sounds and stats differ from the earlier games. All four are included in the V3 Workshop build.

| Weapon | BO3 visual family | Rounds/min | Magazine + reserve | Damage, near to far | Pack-a-Punch | Upgraded ammo |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| MSMC Courier | Pharo | 720 | 30 + 240 | 112–56 | Special Delivery | 48 + 480 |
| Vector Switch | VMP | 1,050 | 36 + 324 | 74–37 | Circuit Breaker | 60 + 660 |
| MP5 Relay | Kuda | 800 | 30 + 270 | 93–46 | Night Shift | 50 + 550 |
| P90 Turnstile | Weevil | 900 | 50 + 350 | 82–41 | Over Capacity | 80 + 720 |

These are authored values before round modifiers, hit locations or perks. The Courier favors damage at range. The Switch drains a magazine fastest. The Relay aims and reloads fastest. The Turnstile trades a long reload for sustained fire. All fire automatically. Upgrades increase damage, reach and capacity and reduce recoil and reload time.

## Local integration

[The generator](../tools/weapon_assets.py) emits eight new `bulletweapon.gdf` entries, four masked 256 × 128 HUD images and four map-specific table rows. Each name starts with `nb_`. The table uses unsuffixed identifiers, while the weapon assets in the GDT and zone end in `_zm`. Each definition has a unique clip and ammo name. Weapon Kits, random attachments and stock wall buys stay separate. No multiplayer fastfile or external weapon pack is required.

[Staging](../tools/stage.py) extends the existing server and client callbacks with one additional table load after the default registration. The [server loader](https://bo3explorer.zeroy.com/__zm__weapons_8gsc_source.html) and [client loader](https://bo3explorer.zeroy.com/__zm__weapons_8csc_source.html) read the box flags and register the upgrade pairing. Only the four base guns are eligible for the box. The stock chest handles the offer, purchase and pickup. The normal Zombies systems handle Pack-a-Punch, ammo and drops. The stager appends the table and eight weapon references to this map’s zone and leaves the common table alone.

The installed Zombies lists already include FAMAS and Peacekeeper. Several classic names, including MSMC and AK-74u, appear in the multiplayer list without corresponding usable Zombies definitions in the checked common lists. Loading those multiplayer weapon names in a Zombies zone would leave unresolved dependencies. The V3 variants instead reference common BO3 models, magazines, reticles, animations, effects and tracers by name. The guns keep the rig materials. The base tools could not link several multiplayer camouflage assets even when the names appeared in the common list. The installed example GDT is used only to check field names. No stock definitions, game scripts, sounds or models are copied into the project.

## Validation status

- `python tools/stage.py --check` generates the assets in memory. [Offline tests](../tests/test_weapons.py) read back each record, compare the linked weapon set and check the table flags, damage ranges, ammo pools and independent upgrade paths.
- A local `--bo3` dry run also checks the installed table header, common asset list, supported fields, callback order and conflicting registrations. The [APE reference](https://wiki.gscode.net/docs/launcher/ape) explains global asset naming. Keep the two project GDTs separate from the installed examples.
- The V3 Windows release converted the four HUD images and linked all eight weapon entries. In-game behavior still needs verification. Inspect each weapon and upgrade in APE and check both clients at the box. Verify HUD labels, audio, iron sights, muzzle effects, magazine attachment and reload timing in first and third person. In particular the three non-Kuda frames use the `tag_clip` socket, which needs visual alignment checks in game.
- Carry two new guns together, then carry a new gun and its stock visual counterpart. Fire and reload one, confirm the other keeps its ammo, then test Max Ammo, Pack-a-Punch, alternate ammo types and pickup after a teammate declines a box offer. Confirm the existing wall buys still work. A successful metadata check does not establish any of these runtime results.
