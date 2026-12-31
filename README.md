# Apartment Roulette

**Endless Black Ops III Zombies for one to four players.** Spawn in a furnished apartment and spin for a new event every round. One spin might turn the horde into half-health sprinters. Another might put a crown and a boss bar on a zombie. Survive long enough and up to three events can hit at once.

**Playing with friends?** Open the Workshop link from the host and click **Subscribe**. Once the download finishes, launch BO3 and select **Zombies → Private Game → Change Map → Apartment Roulette**. Everyone in the party needs the same map. See the [player instructions](docs/INSTALL.md#play-a-workshop-copy).

**Build status** — The Windows Mod Tools compiled the map, generated ground navigation, baked the daylight and linked the English build. In a solo match the wheel landed on Double Points and activated the stock 2× bonus. The follow-up build with repaired furniture loaded into the starting apartment. Full survival balance and multiplayer still need playtesting. This repository contains editable source for `zm_neighbors`.

## How it plays

- **42 rolls** across Good, Mid, Bad, Rare and Legendary. All players see the same results. [Read the full list and odds](docs/ROLLS.md).
- **Round one** always gives you something useful. From round 10, every fifth round gets two spins. From round 21, multiples of three get three spins instead.
- **Malik rounds** come every six rounds. Black Labradors in orange collars replace the zombies. Grab the first tennis ball for 300 points each. The wheel keeps spinning, including a triple on round 30.
- **Gold chips** pay everyone. Red chips spin up and explode. Watch for the X and move away.

The escalating rolls take inspiration from [One Barrier Roulette V2](https://steamcommunity.com/sharedfiles/filedetails/?id=3587150505). The apartment complex, event scripts, roulette props and Lab are original work for this map.

## Find your way around

| Floor | West wing | East wing | Shared route |
| --- | --- | --- | --- |
| Ground | 1A · Starting lounge, kitchen and garage | 1B · Radio bench and plant room | Courtyard and main stairs |
| Second | 2A · Recording studio | 2B · Workstation and balcony | Gallery and fire escape |

Go through the kitchen for garage power and Pack-a-Punch. Open the courtyard for Juggernog and the stairs. Quick Revive is in 1A, Speed Cola in 1B and Double Tap in 2B. The Mystery Box sits in the walk-in closet in 2B. Seven zones share 31 enemy spawn locations, six paid doors and two wall buys.

<details>
<summary>Optional balcony shortcut</summary>

Turn on garage power. Connect the range timer, 1A TV, 1B radio, 2A amplifier and 2B TV in order. Any player can connect the next device. The shutter opens the way back from the fire escape into the garage.

</details>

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
- [Placements](tools/points.py) follow the [marker contract](docs/markers.md). The stager adds the [rolls](gameplay/roulette.gsc), [Malik rounds](gameplay/malik.gsc) and [optional shortcut](gameplay/circuit.gsc) to the local server script.
- [Offline checks](tests/) cover brush planes, model conversion, furniture clearance, all 128 gate combinations, script integration, dry runs, rollback and restoration using synthetic templates.

Keep the local Mod Tools installation, stock assets, template backups and compiled output outside this source tree.
