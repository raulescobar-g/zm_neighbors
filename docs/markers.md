# Gameplay markers

[The complete marker file](../data/gameplay.json) is generated from [points.py](../tools/points.py) with the same transforms as the [art map](../map_source/zm/zm_neighbors.map). Edit the generator and run `python tools/build.py`. The current **version 6** contract covers four homes, two floors, seven zones and seven buyable doors.

## Space and ownership

World coordinates are Radiant units, +X east, +Y north and +Z up. The apartment plan uses inches with +Y south. Add the east wing offset `(452, −183)` to local plan coordinates for Unit 1B and Unit 2B. Then use `X = 1.5 × (x − 320)` and `Y = 1.5 × (120 − y)`. Floors are at world Z 0 and 192. Heights in [points.py](../tools/points.py) are already in world units. A machine faces its customer and a spawn faces the direction of view. Zero degrees faces east, 90 north, 180 west and 270 south.

A point is `[x,y,z]`. A placement is an object such as `{"origin":[-310,-256,4],"yaw":90}`. An axis-aligned box is `[xmin,ymin,zmin,xmax,ymax,zmax]`, with every minimum strictly below its maximum. Use finite numbers. Marker coordinates are absolute, including heights on the second floor.

The art map provides structural brushes, open doorways, walking surfaces, stairs, railings, furniture, electronics, lights, probes and sky seal. The [stager](../tools/stage.py) adds the player and zombie entities, playable volumes, gates, use triggers, stock machines and wall buys. Leave these spaces clear of both visible meshes and [collision brushes](ART.md).

## JSON fields

| Field | Meaning |
| --- | --- |
| `version` | Integer 6 |
| `starts` | Four placements in `start_zone`, feet 4 units above the floor and centers at least 40 units apart |
| `zones` | One object per zone, with `name`, `bounds` (a list of boxes) and `dog_spawns` (at least two distinct dog locations inside the zone) |
| `windows` | Nine exterior window centers, each with a unique `id`, its `zone`, a wall-axis `origin` at floor height, and a cardinal `yaw` facing into the room |
| `doors` | One object per connection below, with `from`, `to`, positive integer `cost`, one solid gate `bounds` and the full interaction area `trigger` |
| `perks` | Object with `quick_revive` in Unit 1A, `juggernog` in the garden, `speed_cola` in Unit 1B and `double_tap` in Unit 2B |
| `wunderfizz`, `jukebox` | One east-facing floor placement each in 2A’s studio and 2B’s kitchen |
| `power`, `pap`, `box` | Floor placements for the power switch and Pack-a-Punch in the garage and the Mystery Box in the walk-in closet in 2B |
| `wallbuys` | Two placements in order, Sheiva on the passage side of Unit 1A’s lounge wall and Kuda in the courtyard. Mark the wall at 52 units above the floor. The local stock prefab pivot is at floor height. |

[Window geometry](../tools/entries.py) and spawn placement share the same reference frame. Each of the nine boarded openings is 64 units wide, with a 35-unit sill and a lintel at 123. The local wood receiver sits eight units inside the wall and rotates 90 degrees from the inward yaw. Two exterior `spawn_location` points share its `nb_w_<id>` identifier. Each pair has its own outside corridor. The player clip keeps the window impassable to survivors. No ground risers are staged.

The stock dog routine reads 31 `dog_location` points and one `zombie_dog_spawner` factory. Every zone must supply dog locations even if players stay inside 1A. The 1B kitchen point sits clear of the breakfast stools. Keep the original dog factory model in the map. The [Malik hook](../gameplay/malik.gsc) applies the Labrador model to each spawned actor and schedules the next pack for rounds 6, 12, 18 and so on.

Split concave zones into adjacent boxes. All boxes of a given zone target the same group of spawn points. Boxes can share boundaries. Their interiors must stay disjoint, even within a single zone. The stacked home volumes meet at Z 176, between floors. Both landings and the main flight belong to the garden. The zone for 2B follows the entire return flight to the garage shutter. Keep triggers away from other interactions and extend each door trigger into both approach lanes.

| From | To | Points | Gate width | Clear lanes tested |
| --- | --- | ---: | ---: | ---: |
| start_zone | zone_kitchen | 750 | 173.625 | 2 |
| zone_kitchen | zone_garage | 1000 | 99 | 2 |
| start_zone | zone_garden | 1000 | 114 | 3 |
| zone_garden | zone_unit_1b | 750 | 114 | 3 |
| zone_garden | zone_unit_2a | 1000 | 114 | 3 |
| zone_garden | zone_unit_2b | 1250 | 84 | 2 |
| zone_unit_2b | zone_garage | 1250 | 90 | 2 |

Door array order is immaterial. The connection names in [stage_markers.py](../tools/stage_markers.py) generate both the stock `script_flag` and the server-side adjacency declaration. Both garage shutters are ordinary doors and can be bought before turning on power.

The stager splits each gate’s interaction area into two separate `trigger_use` brushes. Each stops one unit short of the panel so the use point is visible from that side. Leave at least 17 units on each approach. The current markers provide 34.5. The two purchase triggers share a target, a flag and a price. Buying either side opens the same door.

The kitchen partition spans the full opening from plan X 154 to 269.75 at Y 335–337.5. Its three glazed panels move as one. The four apartment entrances also use glazed panels. Both garage openings have metal shutters. Openings are 120 units tall except the 144-unit entrance from Unit 1A’s lounge to the garden. Paid doors slide below the ground floor or above the upper floor so that an open door never blocks its neighbor.

## Checking edits

The [entrance checks](../tools/check_routes.py) sweep 32 × 32 × 72 standing boxes over continuous floor. The three parallel routes at both ground-floor front doors go 80 units past the gate center on either side. Two more routes lead from the 1A bathroom window landing through the hall to the lounge, for 19 total. [Visible geometry checks](../tests/test_art.py) also test mesh overhangs above the rugs. The lane counts show static clearance. BO3 controls crowd spacing and path selection.

The [native mesh checker](../tools/check_navmesh.py) reports any of those centerlines that fail to cross linked walkable faces on the correct floor. For a strict review, run `python tools/check_navmesh.py --require-lanes <fresh-navmesh.hkt>` after compiling the current map. An older bake cannot validate the wider doorways.

Run `python tools/check_routes.py` and `python -m unittest discover -s tests -v`. The route checker samples a standing hull over the generated solids, including proxy footprints for local prefabs. It compares reachability with the intended zone graph for every gate combination. It also checks direct crossings so a second entrance cannot hide a blocked doorway. The tests cover both approaches to each door, furniture clearances at player and zombie starts, reserved machine spaces, stair dimensions and exported brush planes. Native AI navigation, jumps, mantle behavior, lighting and the exact collision of the installed prefabs still require a Windows build.


## Scripted cabinets

Each marker has an `origin` and a `yaw` of zero. [The cabinet dimensions](../tools/level.py) also determine the collision brush in each room. [The model generator](../tools/cabinet_props.py) uses a floor pivot and faces east. Move both the visual and collision by editing the cabinet’s local plan point and regenerating the map.

| Cabinet | Room | World pivot | Width × depth × height |
| --- | --- | --- | --- |
| Wunderfizz | 2A studio | `[-291, -206.25, 192]` | 40 × 32 × 94 |
| Jukebox | 2B kitchen | `[213, 376.5, 192]` | 39 × 26 × 74 |

The stager emits one persistent model per marker. Both use the same per-player facing trace and release check as the event stations. Neither consumes a random station slot. The route and native mesh checks sample standing space 23 units east of each front face.
