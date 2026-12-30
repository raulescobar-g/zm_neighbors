# Neighbors

Four friends are trapped in their apartment complex after dark. Start together in Raul’s living room. Take the kitchen route to the garage breaker or open the garden and climb to the second-floor landing. Eddie’s balcony has a way back down, if the team can get the shutter working.

**`zm_neighbors` is editable Black Ops III Zombies map source.** The map and installer have offline tests. A native Windows compile and an in-game playtest are still outstanding. There are no compiled game files in this repository.

| Floor | West wing | East wing | Shared route |
| --- | --- | --- | --- |
| Ground | Raul’s apartment, kitchen and garage | Maya’s radio bench and plant room | Courtyard and main stairs |
| Second | Luis’s recording studio | Eddie’s apartment and balcony | Gallery and fire escape |

The two original apartments use the measured Rooms floor plans. Maya’s and Luis’s homes were designed for this level. Apartment numbers, damaged windows, the parked car and the two flights of stairs are editable brushwork. The four friends are the setting for the map. Player models and the round system come from the local Zombies template.

## Build the map

**For the Windows game build, follow [Install and playtest](docs/INSTALL.md).** Start with a fresh local **ZM Mod Level** named `zm_neighbors`. Staging preserves the template’s scripts, stock dependencies and settings, replaces its test room and adds gameplay to the generated geometry.

The [Radiant art map](map_source/zm/zm_neighbors.map) and [gameplay data](data/gameplay.json) are already generated. To regenerate and check the source on any platform, use Python 3.10 or newer with the standard library.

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
- [Placements](tools/points.py) follow the [marker contract](docs/markers.md). The [original quest script](gameplay/circuit.gsc) is added locally to the generated map GSC.
- [Offline checks](tests/) cover geometry, route access, script integration, dry runs, rollback and restoration using synthetic templates.

Keep the local Mod Tools installation, stock assets, template backups and compiled output outside this source tree.
