# Neighbors

It’s broad daylight when the zombies reach the complex. Four friends are stuck inside. Start together in Raul’s living room. Take the kitchen route to the garage breaker or open the garden and climb to the second-floor landing. Eddie’s balcony has a way back down if the team can get the shutter working.

**`zm_neighbors` is editable Black Ops III Zombies map source.** The map and installer have offline tests. A native Windows compile and an in-game playtest are still outstanding. There are no compiled game files in this repository.

| Floor | West wing | East wing | Shared route |
| --- | --- | --- | --- |
| Ground | Raul’s apartment, kitchen and garage | Maya’s radio bench and plant room | Courtyard and main stairs |
| Second | Luis’s recording studio | Eddie’s apartment and balcony | Gallery and fire escape |

Raul’s and Eddie’s apartments use the measured Rooms plans and detailed furnishings, down to the lounge chair, blankets, glass coffee table and plants. The new neighbors share the same courtyard, daylight and warm finishes. Maya has a potting bench and a radio room. Luis has a home studio with a keyboard, guitar and amplifier. The four friends are the premise. Player characters and rounds come from the local Zombies template.

## Build the map

**For the Windows game build, follow [Install and playtest](docs/INSTALL.md).** Start with a fresh local **ZM Mod Level** named `zm_neighbors`. The stager prepares the custom models, material definitions and textures for Mod Tools, replaces the test room and connects the map to stock Zombies gameplay. Run the dry run before applying changes.

The [Radiant art map](map_source/zm/zm_neighbors.map) and [gameplay data](data/gameplay.json) are already generated. Keep the [source art](art/) with them. To regenerate and check everything offline, use Python 3.10 or newer with the standard library.

```sh
python3 tools/build.py
python3 tools/build.py --check
python3 tools/stage.py --check
python3 tools/check_routes.py
python3 -m unittest discover -s tests -v
```

## Play the circuit

The intended setup supports one to four players. There are seven zones, six paid doors, 31 ground risers, two wall buys, four perks, power, a Mystery Box and Pack-a-Punch. The two wings meet at the courtyard. The garage shutter is the only quest lock. Dog rounds are disabled.

<details>
<summary>Service Call quest solution</summary>

Turn on garage power. Any teammate can perform the next reset. Work from the kitchen range timer to Raul’s TV, Maya’s radio, Luis’s amp and Eddie’s TV. The last signal opens the shutter at the bottom of the fire escape, completing the loop through the garage.

</details>

## Edit the source

- [Apartment geometry](data/apartments.json) contains plan and collision data from Rooms revision `8f626c0`. Building requires no Rooms checkout.
- [Measured shells](tools/level.py), [new homes and circulation](tools/courtyard.py) and [furniture](tools/furnish.py) feed the [Radiant exporter](tools/build.py).
- [Art and credits](docs/ART.md) covers the editable models, finishes, daylight setup, collision and local conversion to BO3 assets.
- [Placements](tools/points.py) follow the [marker contract](docs/markers.md). The [original quest script](gameplay/circuit.gsc) is added locally to the generated map GSC.
- [Offline checks](tests/) cover brush planes, model conversion, furniture clearance, all 128 gate combinations, script integration, dry runs, rollback and restoration using synthetic templates.

Keep the local Mod Tools installation, stock assets, template backups and compiled output outside this source tree.
