# Neighbors

Four apartments. One busted Wi-Fi network. Somebody ordered a fan and got a Death Machine.

**Neighbors** is an endless Black Ops III Zombies challenge for one to four players. You spawn together on Raul’s side of the courtyard. Every round the whole lobby gets a surprise. Every sixth round the black Labs get out.

**`zm_neighbors` is editable Black Ops III Zombies map source.** A Windows solo test reached round 15, including both Malik waves on rounds 6 and 12. It used selected rolls and accelerated wave clears to check the timing. The new apartment art, Lab face, bonus timer, Cone Zone and Fetch still need a Windows build. Normal play uses shuffled rolls. Four-player co-op and survival balance still need playtesting. The repository contains no game binaries or compiled maps.

| Floor | West wing | East wing | Shared route |
| --- | --- | --- | --- |
| Ground | Raul’s apartment, kitchen and garage | Fer’s radio bench and plant room | Courtyard and main stairs |
| Second | Mau’s recording studio | Eddie’s apartment and balcony | Gallery and fire escape |

Raul’s and Eddie’s apartments use the measured Rooms plans and detailed furnishings, down to the lounge chair, blankets, glass coffee table and plants. The new neighbors share the same courtyard, daylight and warm finishes. Fer has a potting bench and a radio room. Mau has a home studio with a keyboard, guitar and amplifier. The four friends lend their names to the rooms and rolls. Player characters come from the local Zombies template.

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

## House Rules

One endless mode, one shared spin at the start of **every** round. No setup or story objectives are required. Round one always hands out something useful. The server draws from two shuffled decks with 24 cards between them. Solo has 22 because the two spacing dares need a teammate.

| Roll | What to do |
| --- | --- |
| Raul’s Couch Change | Pocket 400 points each. |
| Eddie Ordered a Fan | Grab the Death Machine delivery. |
| Cone Zone | Zombies wear traffic cones. A headshot kill earns another 150 points. |
| Malik Says Fetch | The first three kills drop tennis balls. Pick one up within 15 seconds for 300 points per active player. |
| Tactical Teabag | Crouch to refill your magazine for 20 seconds. |
| Fer’s on a Zoom Call | Crouch or go prone when the timer shows 1. |
| Mau’s Bass Test | Hit the deck on 1. |
| Rent’s Due | One kill pays for everyone. The clock waits until somebody has a clear shot. |
| Emotional Support Bro | Get close to a teammate on 1. |

**Dares** give you three six-second countdowns while the round lasts. Each success pays 100 points and tops up your equipped gun. Each miss costs up to 150 points. Downed players are skipped. Every fifth round stacks a treat and a dare. Timed bonuses keep a separate clock so you can track both effects.

**MALIK** takes over rounds 6, 12, 18 and every six rounds after that. A pack of black Labradors in orange collars replaces the zombies for that wave. The first Lab drops a tennis ball, even without the Fetch card. You still spin. That means on round 30 you get the Labs and a double roll together.

This challenge grew out of the per-round surprises in [One Barrier Roulette](https://steamcommunity.com/sharedfiles/filedetails/?id=3352256337) and [V2](https://steamcommunity.com/sharedfiles/filedetails/?id=3587150505). The apartments, cards, scripts and Lab are made for Neighbors.

## Find your way around

From Raul’s lounge, go through the kitchen for power and Pack-a-Punch in the garage. Buy the garden door for courtyard Juggernog and the stairs. Fer has Speed Cola. Eddie has Double Tap in the bedroom and the Mystery Box in his walk-in closet. There are seven zones, six paid doors, two wall buys and 31 shared spawn locations.

<details>
<summary>Optional Wi-Fi shortcut</summary>

Turn on garage power. Reboot the kitchen range timer, Raul’s TV, Fer’s radio, Mau’s amp and Eddie’s TV in order. Any teammate can do the next step. The shutter opens the way back from Eddie’s fire escape into Raul’s garage.

</details>

## Edit the source

- [Apartment geometry](data/apartments.json) contains plan and collision data from Rooms revision `8f626c0`. Building requires no Rooms checkout.
- [Measured shells](tools/level.py), [new homes and circulation](tools/courtyard.py) and [furniture](tools/furnish.py) feed the [Radiant exporter](tools/build.py).
- [Art and credits](docs/ART.md) covers the editable models, finishes, daylight setup, collision and local conversion to BO3 assets.
- [Placements](tools/points.py) follow the [marker contract](docs/markers.md). The stager adds the [rolls](gameplay/roulette.gsc), [Malik rounds](gameplay/malik.gsc) and [optional shortcut](gameplay/circuit.gsc) to the local server script.
- [Offline checks](tests/) cover brush planes, model conversion, furniture clearance, all 128 gate combinations, script integration, dry runs, rollback and restoration using synthetic templates.

Keep the local Mod Tools installation, stock assets, template backups and compiled output outside this source tree.
