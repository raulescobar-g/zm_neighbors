# Apartment Roulette

One team shares a draw. Stay alive as long as you can. The map has one endless mode and no buyable finale. The [catalog](../tools/rolls.py) has 59 entries in V3, with 28 mixed effects and 31 hazards, and the [dealer](../gameplay/draw.gsc) runs on BO3's round events.

## When to expect a draw

| Round | Results |
| --- | --- |
| 1 | Setup, no draw |
| 2–9 | One each |
| 10 and later, every fifth round | Two unless a triple takes priority |
| 20, 23, 26, 29, 32 and every third round after | Three |
| Other rounds | One |

Round 20 gives three results. Round 25 gives two. Round 35 gives three. The first 30 rounds give 41 results in total. The stock dog wave can also have a draw.

The strip at the top of the screen previews possible names while a small roulette wheel spins. When the wheel stops, read the illustration, name and instruction for each result. Blue signals a mixed result and red a hazard. Purple and gold mark rare and legendary results. The wheel is cosmetic. The server picks the team’s results before the wheel starts.

| Tickets per eligible roll | Ordinary | Rare | Legendary |
| --- | --- | --- | --- |
| Mixed | 16 | 6 | — |
| Hazard | 24 | 9 | 3 |

At equal rarity, a hazard is 50% more likely than a mixed result. With the courtyard locked on round 2, the chance of a hazard is about 60% solo or 59% with teammates. It changes as events unlock and installations leave the pool. Red Moon multiplies hazard tickets by four for the next two rounds. Crystal Ball uses the same odds and reserves the first result’s category only.

You cannot draw the same entry twice at once or on consecutive rounds. Permanent installations leave the pool once drawn. Friendly fire requires a teammate. Burst Pipe requires rain. Surge requires an open route to high ground. The dealer keeps the two floods apart, including during a multi-draw. It also separates conflicting movement, evasion, weather, view, wallet and terrain effects within a draw.

## Controls

Look directly at a display and hold **Use** (default **E**) for a third of a second. Release between actions. Crouch for the secondary action when the prompt offers one. **Action 1** activates an equipped power. Perks, wall weapons, points, the box, power and Pack-a-Punch still use the installed game's normal interfaces.

| Entries | Guide |
| --- | --- |
| M01–M28 | [Mixed effects, side games and trades](mixed.md) |
| B01–B15 | [Adverse rolls](#adverse-rolls) |
| C01–C14, X01–X02 | [Apartment events, outages and the Boiler Guard](events.md) |

## Adverse rolls

| ID | Roll | What to do |
| --- | --- | --- |
| B01 | Pogo | Face the direction you want to go and jump. Ground movement drops to 1% for this round. |
| B02 | Empty Fridge | Refill at the apple crate (1,000 points) and blue water cooler (500) in 1A. Your food drops by two every five seconds of play and water by two every four. An empty meter can down you. |
| B03 | Broke | Your balance stays at zero until the round ends. |
| B04 | Broken Pane | Glass falls just inside the west bathroom window in 1A. Extra zombies favor that window on later normal waves, even after repairs. |
| B05 | Cross Street | Get prone before the yellow taxi stops in the courtyard. Stay down through all 12 shots, wherever you are on the map. |
| B06 | Watch Your Step | Jump over the flashing mines. They arm after 1.75 seconds and stay dangerous between flashes. Shooting them has no effect. PhD Flopper and PhD Slider protect you. |
| B07 | Lights Out | Vision drops out in short bursts for about one minute. Silver armor protects against it. |
| B08 | Hair Trigger | Keep gunfire and grenades away from the yellow warning canister with the red beacon in 1A. Detonation ends the match for everyone. |
| B09 | Twister | You have three seconds to get clear of the forming funnel. The EF1–EF5 storm pulls and throws players for 18 seconds. Airborne collisions can down you both. |
| B10 | Whiteout | Visibility drops for about 28 seconds. Watch the floor through the flurries. |
| B11 | Thermostat | Keep the needle between 8 and 32 °C or everyone slows down. At the blue cabinet in 1A, stand to heat or crouch to cool. Each 250-point adjustment changes the shared temperature by up to ten degrees. |
| B12 | Express | When the bell rings, clear the rails in 1A. The red tram rises on a grated lift and departs three seconds after the bell. The next tram comes from the opposite end. |
| B13 | Bad Plumbing | The green shed rises at a new spot every 25 seconds. You have two seconds to back away before it starts hurting you. Its reach and damage grow, and nearby windows draw extra zombies. |
| B14 | Last Strike | Find the spinning red seal on the kitchen side of the 1A lounge. Hold **Use** within 16 seconds. If you miss it, everyone takes repeated damage until the seal breaks or the wave ends. |
| B15 | Surge | Take the outdoor stairs to the upper gallery within 20 seconds. The second warning gives you five seconds to reach high ground. The sofa and table are too low. |

## Reference and adaptations

The [public creator guide](https://steamcommunity.com/workshop/filedetails/discussion/3587150505/838375593880857976/) and [update history](https://steamcommunity.com/sharedfiles/filedetails/changelog/3587150505) inform the rules. Gameplay examples include the [round 20 draw](https://www.youtube.com/watch?v=X_1XJym91sM&t=800s), [intermittent darkness](https://www.youtube.com/watch?v=vaTGaJoW_ec&t=170s), [bomb warning](https://www.youtube.com/watch?v=aD8WVBgDOmM&t=705s) and [round 29 draw](https://www.youtube.com/watch?v=0dA8rcBd3-0&t=1680s).

The public evidence leaves gaps. The names, odds, timing, apartment-specific interactions, room layout and tuning here are original project choices. Last Strike fills an unidentified legendary slot. Grid Failure and the Boiler Guard are separate apartment events. The [guard's reward](https://steamcommunity.com/workshop/filedetails/discussion/3587150505/603044224651233213/) informed the Steam Purge power. Broken Pane and Bad Plumbing use the regular window entrances to preserve the no-floor-spawn rule. These guides describe the source implementation. Verify interactions in solo and co-op before publishing a build.
