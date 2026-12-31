# Mixed rolls

Look at a machine and hold **Use**. Release before using it again. The machine and its unlock are shared. Bets, hands, exercise progress and purchases belong to the player using it. Spending uses in-game points. A payout is the total credited after the stake has been deducted.

The table describes the [apartment implementation](../gameplay/mixed.gsc). Prices, odds, weapon substitutions, hazards and timers here apply to this map. The [creator’s guide](https://steamcommunity.com/workshop/filedetails/discussion/3587150505/838375593880857976/) and a [community play report](https://steamcommunity.com/workshop/filedetails/discussion/3587150505/838375444718939367/) informed the design. Gameplay references include [blackjack](https://www.youtube.com/watch?v=0dA8rcBd3-0&t=1750s), [the dice table](https://www.youtube.com/watch?v=X_1XJym91sM&t=710s), [the rising water](https://www.youtube.com/watch?v=Wpv3n5hXvzc&t=950s) and [alternating gates](https://www.youtube.com/watch?v=1lqROkIzvtc&t=675s).

| ID | Roll | Effect and controls |
| --- | --- | --- |
| M01 | Light Switch | Toggles a cool night tint and daylight. The apartment retains its baked lighting. |
| M02 | All Clear | This draw has no effect. Other draws in the same wave still apply. |
| M03 | Plumbing | Flush each apartment’s toilet once to earn one silver ingot. Look for the small blue valve. Each player can complete the set. |
| M04 | Three Reels | Spin for 250 in the 1A laundry. A pair pays 400, a triple pays 1,500 and three sevens pay 10,000. Only the highest matching prize pays. |
| M05 | Feedback | A speaker near the base of the 1A TV console buzzes until someone shoots it. |
| M06 | Twenty One | The 1A bedroom table takes 500 for a hand. Use to hit, crouch and use to stand. The dealer stands on 17. A natural pays 1,250, a regular win pays 1,000 and a push returns 500. |
| M07 | Crystal Ball | Spend 2,500 in 1A to see the next round’s first category. A competing forecast or Red Moon warning costs nothing. The forecast reserves a mixed result or a hazard for the team. |
| M08 | Burst Pipe | Requires rain. Water rises downstairs over 55 seconds and slows players in deep water. Slots, the forecast, weapon cases and the coffee blender go offline. Head upstairs for dry ground. Drainage starts at 165 seconds and ends at 180. Stock doors, power and perks stay usable. |
| M09 | On the Roof | Rain continues in the courtyard and permits a future Burst Pipe roll. |
| M10 | Top Shelf | Extra shelves obscure sight lines above existing furniture in the four homes. Players and zombies can still pass. |
| M11 | Remodel | Patterned rugs appear around the complex and extinguish earthquake lava. |
| M12 | Swap Meet | The stationary robot in the 1A bathroom trades basic guns. Crouch and use for a free quote. Stand and use to trade. A Ray Gun trades for an MR6 and an ingot. |
| M13 | Last Call | Small changes in aim and speed every 1.35 seconds for the wave. |
| M14 | Maintenance | A mobile maintenance robot moves to a new work spot in 1A every minute. It nudges standing players away. Crouch to get past. |
| M15 | Cardio | Start the belt in the 1A lounge, then run on it. Moving on the belt earns five levels of athletics, each adding 5% speed. Step off to pause. |
| M16 | High Noon | Use the 1A challenge station twice to accept a lethal duel. Five seconds later, shoot a red target within three seconds or take lethal damage. It appears along a clear sight line in the room. Winning grants a revolver or 5,000 points if the weapon is unavailable. |
| M17 | Crossfire | Co-op only. A direct hit on a teammate during the wave deals 35 damage, doubled near the head. The check traces the line of aim once per shot. |
| M18 | Coin Toss | The whole team gains or loses 100 every ten seconds during the wave. Nobody goes into debt. |
| M19 | Wet Floors | Water glistens downstairs. Movement on both floors gains speed and carries momentum for the wave. Crouch to brake. |
| M20 | Silversmith | At the garage workbench, use four ingots to make silver armor. It occupies the item slot, cuts incoming damage by 70% and protects against blindness and slowing. After crafting it you can re-equip it here for free. |
| M21 | Desert Heat | Sand covers the floors and cancels earthquake lava. Contact with any of eight cacti costs 55 health, with at least 0.9 seconds between hits. |
| M22 | Two Dice | A 750-point pass-line wager on the patio pays 1,500 on a win. Seven or eleven wins immediately, while two, three or twelve loses. Any other sum becomes the point. Automatic free throws continue until the point wins or seven loses. |
| M23 | House Party | Balloon clusters remain across both floors. Purely decorative. |
| M24 | Lucky Case | Pay 3,500 to replace your held primary in 1A. Each draw has a 70% common, 24% rare and 6% gold chance. A refused swap returns the stake. |
| M25 | Standing Room | A jumping crowd and blue tint obscure vision for this wave. The crowd has no collision and leaves each player’s music selection alone. |
| M26 | Overclock | Spend 2,000 at the 1A coffee bar. After three seconds a drink gives a brief dark tint and 30 seconds of speed. Every fifth drink brings a 30-second color drift and alternating bursts of speed and fatigue in the same room. |
| M27 | Collectors Club | At the 1A bathroom album, melee while aiming at the dispenser to select a 750, 2,000 or 10,000 pack. Use once to see the price, again to buy. Further purchases within 6.5 seconds use the same price. Fill all 15 slots together. Duplicates still pay. |
| M28 | Turnstiles | Each wave a three-second warning precedes a pair of shutters across the lower or upper entrances. They alternate floors, reopen between waves and affect only purchased doors. Crouch to pass. Shots and zombies can pass through. |

### Collectors Club payouts

Draws use 10,000 equally likely tickets per pack. The three series have equal chances. One card fills one team album slot. Its rarity sets the payout.

| Rarity | Points | Starter · 750 | Rare · 2,000 | Collector · 10,000 |
| --- | ---: | ---: | ---: | ---: |
| Common | 300 | 72.49% | 30% | 0% |
| Uncommon | 1,000 | 23% | 48% | 4% |
| Rare | 3,500 | 4.1% | 18% | 57% |
| Epic | 12,000 | 0.4% | 3.9% | 37% |
| Grail | 100,000 | 0.01% | 0.1% | 2% |

### Finding silver

Your first visit to the workbench gives one ingot. After Silversmith appears, every 30 headshots earns another. Plumbing, Swap Meet and defeating the Boiler Guard offer other ways to get silver.

### Checking a build

The [offline checks](../tests/test_mixed.py) cover the slot and card probabilities, wagers, generated [models](../tools/mixed_props.py), interaction sight lines and all 128 combinations of purchase gates with the cactus contact areas excluded. These checks use conservative player hulls. Verify the live controls, armoring, aim traces, animations, sound, readability and simultaneous purchases with a native solo and co-op playtest.
