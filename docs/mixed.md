# Mixed rolls

Look at a machine and hold **Use**. Release before using it again. The machine and its unlock are shared. Bets, hands, exercise progress and purchases belong to the player using it. Spending uses in-game points. A payout is the total credited after the stake has been deducted.

The table describes the [apartment implementation](../gameplay/mixed.gsc). Prices, odds, weapon substitutions, hazards and timers here apply to this map. The [creator’s guide](https://steamcommunity.com/workshop/filedetails/discussion/3587150505/838375593880857976/) and a [community play report](https://steamcommunity.com/workshop/filedetails/discussion/3587150505/838375444718939367/) informed the design. Gameplay references include [blackjack](https://www.youtube.com/watch?v=0dA8rcBd3-0&t=1750s), [the dice table](https://www.youtube.com/watch?v=X_1XJym91sM&t=710s), [the rising water](https://www.youtube.com/watch?v=Wpv3n5hXvzc&t=950s) and [alternating gates](https://www.youtube.com/watch?v=1lqROkIzvtc&t=675s).

| ID | Roll | Effect and controls |
| --- | --- | --- |
| M01 | Light Switch | Toggles between a cool night tint and daylight over 1.5 seconds. The apartment retains its baked lighting. |
| M02 | All Clear | This draw has no effect. Other draws in the same wave still apply. |
| M03 | Plumbing | Press the blue button on each apartment's toilet tank. The button sinks and a token drops over the bowl. Each player can earn one silver ingot by flushing all four. |
| M04 | Three Reels | Find the brass slot machine facing the 1A laundry aisle. Spin for 250. The drums stop from left to right. A pair pays 400, a triple pays 1,500 and three sevens pay 10,000. Only the highest matching prize pays. |
| M05 | Feedback | Shoot the wood-cased speaker on the floor beside the 1A TV console to silence the buzz for everyone. A torn cone and loose wires mark a successful hit. The broken cabinet clears at the end of the wave. |
| M06 | Twenty One | At the green felt table beside the 1A bed, pay 500 for a hand. Use to hit, crouch and use to stand. The dealer stands on 17. A natural pays 1,250, a regular win pays 1,000 and a push returns 500. The player’s cards land face up on the left and the dealer’s on the right. Each side shows its four most recent cards. Your score includes every card. |
| M07 | Crystal Ball | Spend 2,500 at the blue globe in 1A to reserve the next round's first category for the team. It spins to a gold sun for a mixed result or a red crescent for a hazard. A competing forecast or Red Moon warning costs nothing. |
| M08 | Burst Pipe | Requires rain. Water rises downstairs over 55 seconds and slows players in deep water. Slots, forecasts, weapon cases and the coffee mixer go offline. Head upstairs for dry ground. Drainage starts at 165 seconds and ends at 180. Stock doors, power and perks stay usable. |
| M09 | On the Roof | Rain falls in the open courtyard beyond the covered gallery. It persists and permits a future Burst Pipe roll. |
| M10 | Top Shelf | Bookcases appear above the 1A sofa and kitchen island, on the 1B east wall, beside the 2A guitar and over the 2B TV. They affect sight lines. Players and zombies can still pass. |
| M11 | Remodel | Woven rugs appear on both floors and extinguish earthquake lava. |
| M12 | Swap Meet | The orange robot in the 1A bathroom trades basic guns. Crouch and use for a free quote. Stand and use to trade. The robot turns toward the buyer after a successful trade. A Ray Gun trades for an MR6 and an ingot. |
| M13 | Last Call | Aim and movement speed drift every 1.35 seconds for the wave. A quick turn cancels the current aim nudge. |
| M14 | Maintenance | A second orange robot drives between jobs in the 1A hallway and bathroom once a minute. It waits for a blocking shed to move before continuing. It nudges standing players aside. Crouch to pass. |
| M15 | Cardio | Step onto the treadmill beside the 1A office chair. Look at the console, hold **Use** and run toward the display. Every two seconds earns a level of athletics, up to five levels at 5% speed each. The display shows your progress and speed bonus. You can keep running at level five. Stop, jump, strafe or back up to leave the belt at your earned speed. Use again to resume an unfinished run. |
| M16 | High Noon | Use the 1A bullseye station twice to accept a lethal duel. After five seconds, shoot the red target within three seconds or take lethal damage. If there is no room for a clear shot, try again from open space. Winning grants a revolver or 5,000 points if the weapon is unavailable. |
| M17 | Crossfire | Co-op only. A direct hit on a teammate during the wave deals 35 damage, doubled near the head. The check traces the line of aim once per shot. |
| M18 | Coin Toss | The whole team gains or loses 100 every ten seconds during the wave. Nobody goes into debt. The coin flips beside your crosshair where there is space. The announced result applies even in tight quarters. |
| M19 | Wet Floors | Water glistens downstairs. Movement on both floors gains speed and carries momentum for the wave. Crouch to brake. Walls and opposing movement interrupt the glide. |
| M20 | Silversmith | Use four ingots at the garage workbench to press silver armor. The piston stamps the bars when you craft it. Armor occupies the item slot, cuts incoming damage by 70% and protects against blindness and slowing. You can re-equip it here for free. |
| M21 | Desert Heat | Sand covers the floors and cancels earthquake lava. Contact with any of eight flowering cacti costs 55 health, with at least 0.9 seconds between hits. |
| M22 | Two Dice | At the green felt table beside the patio chairs, a 750-point pass-line wager pays 1,500 on a win. The score appears when the dice land. On the first throw, seven or eleven wins and two, three or twelve loses. Any other sum becomes the point. Automatic free throws continue until the point wins or seven loses. |
| M23 | House Party | Eight clusters of three balloons sway on curled ribbons across both floors. Purely decorative. |
| M24 | Lucky Case | Pay 3,500 at the green armory case in 1A to replace your held primary. A draw has a 70% common, 24% rare and 6% gold chance. The lid opens on a successful swap. A refused swap returns the stake. |
| M25 | Standing Room | Helmeted fans jump at different times, wave and raise light sticks. The crowd and a blue tint obscure vision for this wave. The fans have no collision and leave music settings alone. |
| M26 | Overclock | Spend 2,000 at the red mixer on the 1A coffee bar. The machine pours one shot at a time. After three seconds a drink gives a brief dark tint and 30 seconds of speed. Every fifth drink brings a 30-second color drift and alternating bursts of speed and fatigue. |
| M27 | Collectors Club | Aim at the album above the 1A bathroom sink. Melee to select a 750, 2,000 or 10,000 pack. Use once to see the price, again to buy. Further purchases within 6.5 seconds use the same price. Fill the Courtyard, Skyline and After Dark rows together. The machine dispenses one card at a time. Everyone gets their own payout immediately, including for duplicates. |
| M28 | Turnstiles | After a three-second warning, two shutters descend across the lower or upper entrances. They alternate floors, reopen between waves and affect only purchased doors. Crouch under the striped lower rail. Shots and zombies can pass through. |

The globe, bullseye and armory case use available display locations in 1A. Their positions depend on what has already appeared. The controls face the open walking space.

The physical slot reels and tumbling dice show one player's result at a time. If two people play simultaneously, the first animation finishes uninterrupted. At the blackjack table, the latest waiting hand appears once the dealer clears the felt. Check your personal display for your own scores, dice or reel result. Each player has an independent stake and payout.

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

The [offline checks](../tests/test_mixed.py) cover payouts, wagers, [generated meshes](../tools/mixed_props.py), cabinet approaches, shutter clearance, rain repetition and the maintenance route. The navigation checks use conservative player hulls and cover all 128 door configurations with the cactus contact areas excluded.

For a native test, check both floors during rain and a flood. Confirm water clears completely, crouching works under the shutters and a fully equipped player can step off the treadmill at normal speed. Watch the robot through a full job change and make a quick turn during Last Call. In co-op, verify simultaneous bets, card purchases, friendly fire and a late join during an active effect. Offline geometry checks cannot verify network interpolation, in-game lighting, sound or player controls.
