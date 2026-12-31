# Apartment Roulette

**Black Ops III Zombies for one to four players.** A team-wide draw changes each round of stock Zombies survival. Start in the furnished lounge of 1A and buy your way through four apartments, the courtyard and the garage.

**Playing with friends?** Open the Workshop link from the host and click **Subscribe**. Once the download finishes, launch BO3 and select **Zombies → Private Game → Change Map → Apartment Roulette**. Everyone in the party needs the same map. See the [player instructions](docs/INSTALL.md#play-a-workshop-copy).

**V3 is on the unlisted Workshop item.** Existing subscribers keep the same link. The Windows release passed compilation, high-quality lighting export, navigation checks and linking. All 11 files downloaded by Steam matched the upload.

**This source is ahead of the Workshop release.** All 59 results now have illustrated cards. The update also revises the event models, motion and interaction prompts. A private Windows build showed all 59 results in scripted solo scenes. Two [30-round tests](docs/INSTALL.md#5-playtest-checklist) covered 82 random results and ten Malik rounds. Unassisted survival and co-op testing, including friendly fire, are still pending.

## Find your way around

| Floor | West wing | East wing | Shared route |
| --- | --- | --- | --- |
| Ground | 1A · Starting lounge, kitchen and garage | 1B · Workroom and plant room | Courtyard and main stairs |
| Second | 2A · Studio and Wunderfizz | 2B · Kitchen jukebox and balcony | Gallery and fire escape |

Go through the kitchen for garage power and Pack-a-Punch. Open the courtyard for Juggernog and the stairs. Quick Revive is in 1A, Speed Cola in 1B and Double Tap in 2B. The Mystery Box sits in the walk-in closet in 2B. There are seven buyable doors and two wall buys.

The fire escape connects the 2B balcony to the garage. Open its shutter from either side for 1,250 points. You can buy it before switching on power.

## Play a round

- **Watch the windows.** Zombies come through nine boarded openings. Two face into 1A. Hold Use at a damaged window to repair the boards. The desk chairs, lounge chair and glass coffee table have player clips to keep survivors off inaccessible furniture.
- **Watch the draw.** The opening round gives you time to get set. From round 2, each round rolls a shared effect. Double draws start on round 10 and triple draws start on round 20. See the [roll guide](docs/ROLLS.md) for the schedule, controls and all 59 entries. There is no ending to buy.
- **Buy a mystery perk.** Turn on the garage power and find the question mark in 2A’s studio. Hold **Use** for a random unowned perk at 1,500 points. Aim and hold **Use** to review your perks for free. [All 67 effects](docs/PERKS.md) share a single Wunderfizz cabinet.
- **Pick a track.** In the 2B kitchen, tap **Use** to browse the jukebox. Aim while tapping to go back. Hold **Use** to play or stop your selection. A fresh build has [47 titles](data/jukebox.json) and no recordings. [Local audio](docs/INSTALL.md#jukebox) is optional. Nothing starts automatically.
- **Try the box in 2B.** V3 adds [four original SMG variants](docs/WEAPONS.md) inspired by Black Ops II and Modern Warfare. Each uses a different BO3 model family and has a separate Pack-a-Punch upgrade.
- **Watch for Malik.** The black Labrador returns on rounds 6, 12, 18 and every sixth round after that. Dogs spawn inside active zones. The last dog drops Max Ammo.

## Build the map

**For the Windows game build, follow [Install and playtest](docs/INSTALL.md).** Start with a fresh local **ZM Mod Level** named `zm_neighbors`. The stager prepares the custom models, material definitions and textures for Mod Tools, replaces the test room and connects the map to stock Zombies gameplay. Run the dry run before applying changes.

Steam can put Mod Tools in a separate folder ending in `455130`. The [Windows build helper](docs/INSTALL.md#build-from-powershell) can compile in that folder and install the finished map beside the game, keeping the previous local copy. Then [start a match](docs/INSTALL.md#start-a-match) with Steam open. No Workshop upload is needed.

The [Radiant art map](map_source/zm/zm_neighbors.map) and [gameplay data](data/gameplay.json) are already generated. Keep the [source art](art/) with them. To regenerate and check everything offline, use Python 3.10 or newer with the standard library.

```sh
python3 tools/build.py
python3 tools/build.py --check
python3 tools/stage.py --check
python3 tools/check_routes.py
python3 -m unittest discover -s tests -v
```

## Edit the source

- [Apartment geometry](data/apartments.json) contains plan and collision data from Rooms revision `8f626c0`. Building requires no Rooms checkout.
- [Measured shells](tools/level.py), [new homes and circulation](tools/courtyard.py) and [furniture](tools/furnish.py) feed the [Radiant exporter](tools/build.py).
- [Art and credits](docs/ART.md) covers the editable models, finishes, daylight setup, collision and local conversion to BO3 assets.
- [Placements](tools/points.py) follow the [marker contract](docs/markers.md). The [stager](tools/stage.py) connects each door to the stock zone manager. The local template handles rounds, points, power-ups and weapon behavior.
- [Offline checks](tests/) cover brush planes, model conversion, furniture clearance, all 128 gate combinations, script integration, dry runs, rollback and restoration using synthetic templates.

Keep the local Mod Tools installation, stock assets, template backups and compiled output outside this source tree.
