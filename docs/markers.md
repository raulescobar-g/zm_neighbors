# Gameplay markers

[The complete marker file](../data/gameplay.json) is generated from [points.py](../tools/points.py) with the same transforms as the [art map](../map_source/zm/zm_neighbors.map). Edit the generator and run `python tools/build.py`. The current **version 3** contract covers four homes, two floors, seven zones and five devices.

## Space and ownership

World coordinates are Radiant units, +X east, +Y north and +Z up. The apartment plan uses inches with +Y south. Add the east wing offset `(452, −183)` to local plan coordinates for Unit 1B and Unit 2B. Then use `X = 1.5 × (x − 320)` and `Y = 1.5 × (120 − y)`. Floors are at world Z 0 and 192. Heights in [points.py](../tools/points.py) are already in world units. A machine faces its customer and a spawn faces the direction of view. Zero degrees faces east, 90 north, 180 west and 270 south.

A point is `[x,y,z]`. A placement is an object such as `{"origin":[-310,-256,4],"yaw":90}`. An axis-aligned box is `[xmin,ymin,zmin,xmax,ymax,zmax]`, with every minimum strictly below its maximum. Use finite numbers. Marker coordinates are absolute, including heights on the second floor.

The art map provides structural brushes, open doorways, walking surfaces, stairs, railings, furniture, electronics, lights, probes and sky seal. The [stager](../tools/stage.py) adds the player and zombie entities, playable volumes, gates, use triggers, stock machines and wall buys. Leave these spaces clear of both visible meshes and [collision brushes](ART.md).

## JSON fields

| Field | Meaning |
| --- | --- |
| `version` | Integer 3 |
| `starts` | Four placements in `start_zone`, feet 4 units above the floor and centers at least 40 units apart |
| `zones` | One object per zone, with `name`, `bounds` (a list of boxes) and `spawns` (at least two distinct riser placements in the zone) |
| `doors` | One object per connection below, with `from`, `to`, integer `cost`, one solid gate `bounds` and the full interaction area `trigger` |
| `perks` | Object with `quick_revive` in Unit 1A, `juggernog` in the garden, `speed_cola` in Unit 1B and `double_tap` in Unit 2B |
| `power`, `pap`, `box` | Floor placements for the power switch and Pack-a-Punch in the garage and the Mystery Box in the walk-in closet in 2B |
| `wallbuys` | Two placements in order, Sheiva on the passage side of Unit 1A’s lounge wall and Kuda in the courtyard. Mark the wall at 52 units above the floor. The local stock prefab pivot is at floor height. |
| `quest` | Five ordered objects. Each has a unique `label`, an `origin` on the modeled device, and a `trigger` box on reachable floor in front of it. |

Each spawn placement generates a `riser_location` and a `dog_location` targeting the same zone group. The [Malik wave](../gameplay/malik.gsc) uses one `actor_spawner_zm_factory_zombie_dog` with `script_noteworthy` set to `zombie_dog_spawner`. That actor is a factory. Spawn positions come from the active zone’s location structs.

Split concave zones into adjacent boxes. All boxes of a given zone target the same risers. Boxes can share boundaries. Their interiors must stay disjoint, even within a single zone. The stacked home volumes meet at Z 176, between floors. Both landings and the main flight belong to the garden. The zone for 2B follows the entire return flight to the garage shutter. Keep triggers away from other interactions and extend each door trigger into both approach lanes.

| From | To | Points |
| --- | --- | ---: |
| start_zone | zone_kitchen | 750 |
| zone_kitchen | zone_garage | 1000 |
| start_zone | zone_garden | 1000 |
| zone_garden | zone_unit_1b | 750 |
| zone_garden | zone_unit_2a | 1000 |
| zone_garden | zone_unit_2b | 1250 |
| zone_unit_2b | zone_garage | 0, quest only |

Door array order is immaterial. The connection names in [stage_markers.py](../tools/stage_markers.py) generate both the stock `script_flag` and the server-side adjacency declaration. The return shutter has no paid trigger. The [balcony shortcut](../gameplay/circuit.gsc) sets its connection flag only after the final reset.

The stager splits each gate’s interaction area into two separate `trigger_use` brushes. Each stops one unit short of the panel so the use point is visible from that side. Leave at least 17 units on each approach. The current markers provide 34.5. The two purchase triggers share a target, a flag and a price. Buying either side opens the same door. Both return-shutter hints disappear when the balcony shortcut opens.

The kitchen partition spans the full opening from plan X 154 to 269.75 at Y 335–337.5. Its three glazed panels move as one. The four apartment entrances also use glazed panels. Both garage openings have metal shutters. Openings are 120 units tall except the 144-unit entrance from Unit 1A’s lounge to the garden. Paid doors slide below the ground floor or above the upper floor so that an open door never blocks its neighbor.

Device order matters. After garage power, use the **range timer → 1A TV → 1B radio → 2A amplifier → 2B TV**. Labels allow 1–40 ASCII letters, digits, spaces, apostrophes, periods or hyphens. The label travels as `script_string` on the use trigger. It never becomes source code.

## Checking edits

Run `python tools/check_routes.py` and `python -m unittest discover -s tests -v`. The route checker samples a standing hull over the generated solids, including proxy footprints for local prefabs. It compares reachability with the intended zone graph for every gate combination. It also checks a direct crossing at each of 29 doorways so a second entrance cannot hide a blocked doorway. The tests cover device origins, trigger access before the shortcut, furniture clearances at player and zombie starts, reserved machine spaces, stair dimensions and exported brush planes. Native AI navigation, jumps, mantle behavior, lighting and the exact collision of the installed prefabs still require a Windows build.
