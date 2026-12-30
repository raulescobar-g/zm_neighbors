# Apartment Roulette

One to four players share the same rolls. Every round starts with a spin, including Malik rounds. There is no round limit. A triple gives you three different effects at the same time.

- **Round 1** gives Cash Drop, Double Points, Infinite Mag or Bounty.
- **Double rolls** start on round 10 and repeat on multiples of five.
- **Triple rolls** start on round 21 and repeat on multiples of three. They take priority on rounds 30, 45, 60 and so on.
- **Malik** replaces the zombies with black Labs every sixth round. The first credited kill drops a tennis ball. Any chip drops start on the next kill so a mine cannot hide inside the ball. Round 30 combines Malik with a triple roll.

Each reel first rolls a tier, then picks an eligible event from that tier. The percentages below are the initial weights. If a tier has no eligible events, the reel picks from the remaining legal events. Events from the preceding round sit out. No two reels can change the same system, such as your magazine. Zombie modifiers sit out during Malik waves.

The large windows show the results for four seconds. Timed effects have individual clocks. Effects stop at the end of the round, except for rewards and costs already applied and native pickups, which use the usual Zombies rules. All point losses stop at zero. Rewards for the whole team go to active players.

## Good · 32%

| Roll | Effect |
| --- | --- |
| CASH DROP | Everyone gets 500 points. |
| DOUBLE POINTS | Drops Double Points at one player. |
| INFINITE MAG | Your held primary refills continuously for 20 seconds. |
| BOUNTY | Each kill pays an extra 100 points for 20 seconds. |
| MAX AMMO | Drops Max Ammo at one player. |
| KILL CLIP | Each kill refills your current magazine. |
| VAMPIRE | Each kill heals you for 35 HP, up to your normal maximum. |
| SLOW LANE | All zombies walk. |
| PAPER THIN | Zombies have half their usual health. |
| CONE HEADS | Zombies wear traffic cones. Aim under the cone for 150 extra points per headshot kill. |
| FETCH | The first three kills drop tennis balls. Each pickup gives everyone 300 points. On a Malik wave this includes the usual first ball. |
| SPLIT POT | In co-op, any kill pays everyone another 50 points. |

## Mid · 26%

| Roll | Effect |
| --- | --- |
| RED OR BLACK | One flip for the lobby. Black pays 500 each. Red costs 250 each. |
| MAG ROULETTE | The current magazine rolls between one round and full at 0, 6, 12 and 18 seconds. |
| GLASS CANNONS | Sprinters have half health. |
| HEAVYWEIGHTS | Walkers have double health. |
| HEAD HUNTER | Headshot kills pay 250 extra. Other kills cost 50. |
| POINT BLANK | Kills within 120 units pay 250 extra. Longer shots cost 25. |
| BLIND BOX | Everyone pays up to 300 points for one random power-up in the lobby. |
| PICK A CHIP | The first six kills alternate between gold pickups and red mines, starting with gold. |

## Bad · 28%

| Roll | Effect |
| --- | --- |
| RUSH HOUR | The entire horde sprints. |
| ARMORED | Zombies have 75% more health. |
| UNDEAD AGAIN | Wounded zombies recover 15% of maximum health every three seconds. |
| FUN SIZE | For 20 seconds your held primary holds at most three rounds at once. Excess goes back into reserves if there is room. |
| AMMO CUT | Each primary loses half its reserve rounds, rounded down. |
| BUST | Everyone loses a quarter of their points, up to 1,500 each. |
| CARPET BOMB | Four red chips rise in succession, each at a randomly chosen player’s feet. |
| LAST LAUGH | The first six kills leave red mines. |
| KILL TAX | Your first ten kills each cost 60 points. |

## Rare · 11%

| Roll | Effect |
| --- | --- |
| DEATH MACHINE | Drops a Death Machine at one player. |
| INSTA-KILL | Drops Insta-Kill at one player. |
| ON THE HOUSE | Everyone gets a random missing perk, or 1,500 points if unavailable. |
| LOOT PINATA | The first four kills drop a Death Machine, Insta-Kill, Max Ammo and Double Points in order. |
| TURBO HORDE | Zombies use the fastest supported sprint. |
| TRAFFIC LIGHT | The horde switches between walking and sprinting every five seconds. |
| GOLD RUSH | The first six kills drop gold chips. Each pickup gives everyone 500 points. |
| VORTEX | Four red chips pull nearby players horizontally for four seconds each. Sprint away before they go off. |

## Legendary · 3%

| Roll | Effect |
| --- | --- |
| JACKPOT | Everyone gets 7,777 points. |
| KINGPIN | One crowned sprinter gets eight times its normal health and a boss meter. Kill it for 2,000 points each and a Max Ammo drop. |
| CHAIN REACTION | A kill halves the remaining health of nearby enemies within 180 units and line of sight. It leaves at least 1 HP. |
| MELTDOWN | Four salvos place a red chip at every active player. One salvo can charge each player only once. |
| FULL SEND | Drops Max Ammo, Double Points and a Death Machine in rapid succession. |

## Pickups and hazards

A gold chip has a star. Run over it or a tennis ball within 15 seconds to collect it for the team. Pickups require an unobstructed view within 48 units.

A red chip has an X. It spins faster and rises before going off. The striped ring around it marks the danger zone on flat ground. Move more than 88 units away or get behind solid cover within 2.5 seconds. Vortex gives you four seconds. A hit costs up to 300 points. A second hit within one second costs nothing. These props disappear at the round boundary.

See the [server script](../gameplay/roulette.gsc) for the catalog, stacking rules, timers and scoring. These are the rules in the source. Check them in a local build using the [playtest checklist](INSTALL.md#5-playtest-checklist).
