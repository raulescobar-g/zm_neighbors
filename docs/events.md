# Apartment hazards and the Boiler Guard

These rules describe [Apartment Roulette](../gameplay/hazard_events.gsc). The [creator’s roll guide](https://steamcommunity.com/workshop/filedetails/discussion/3587150505/838375593880857976/), [item guide](https://steamcommunity.com/workshop/filedetails/discussion/3587150505/603044224651233213/) and [player reports](https://steamcommunity.com/workshop/filedetails/discussion/3587150505/689743495770977554/) informed the effects. The room layouts, prices, damage, pacing and Boiler Guard encounter are specific to this map. The 180-second recharge comes from the item guide.

Unless a row says otherwise, the hazard ends with the wave. Damage below is before protective effects. Hold **Use** while aiming at a payment point, then release before using it again.

| ID | Roll | What to do |
| --- | --- | --- |
| C01 | Visitors | Shoot the zombies under the two green dishes. Each dish fires straight bolts for 32 damage. Sidestep after the shot or take cover. A new host can take its place. |
| C02 | Flashover | A warning gives you five seconds to enter one of four blue rings in 1A or leave the apartment. Each burst deals 55 damage outside shelter. Brimstone Bramble blocks this damage. |
| C03 | Road Work | Crouch or crawl under the three striped rails in 1A. They push back standing players. Zombies pass freely. |
| C04 | Wrong Address | A two-second warning precedes each move into 1A. Occupied landing spots are skipped. Arrival grants 1.25 seconds of protection. Active damage protection prevents the move. |
| C05 | Event Horizon | Fight the pull toward the spinning disk in the lounge. Walls break its pull. Silver armor counters it. |
| C06 | Red Moon | Look over the courtyard from the upper landing. The red tint lasts this wave. Adverse entries in each of the next two rounds carry four times their normal draw weight. |
| C07 | Fault Line | Jump over nine glowing cracks across both floors. Contact costs 26 health every 0.45 seconds. Remodel and Desert Heat prevent future fissures. |
| C08 | Decaf | Juggernog wears off immediately and every five seconds. When you lose it on clear flooring, an empty bottle drops nearby. Wunderfizz skips it until the next wave. |
| C09 | Closing In | A rolling brick wall follows each player. Turn a corner to shake it. Contact knocks you forward and costs 24 health. The wall can reappear. |
| C10 | Night Patrol | Avoid the red beacon in 1A. Capture moves you to a protected holding cell for three seconds, then back toward your previous position with a five-second movement penalty. |
| C11 | Heavy Boots | Movement drops to 60% of normal. Your first steps can leave brief boot prints. Silver armor counters the penalty. |
| C12 | Rent Due | The collector stays in 1A. The first wave is free. Each later wave adds 1,000 to your personal bill, up to 6,000. Pay the full balance before round end. Broke suspends billing for that wave. |
| C13 | Low Clouds | Three pale creatures drift through 1A. Contact causes a recurring 16 damage every two seconds, leaving at least one health before other hits. Silver armor cures the sickness. |
| C14 | Toll Booth | Two one-way gates stay in the hall near the kitchen. Pay 1,000 at the post to raise its arm. Each passage is personal. Follow the arrow, go prone under either arm, or take the free route west of the booths. Watch for the tram if Express is active. |
| X01 | Grid Failure | The building darkens. Electronic roll shops and Wunderfizz stop taking customers. The stock power switch, doors, wall buys, perks, box and Pack-a-Punch keep their usual power rules. |
| X02 | Boiler Room | Shoot the enemy under the pressure gauge. Leave each orange circle before the steam erupts after 1.35 seconds or take 55 damage. Below half health, vents charge every 3.4 seconds instead of 5.8. |

## Unpaid rent

A missed payment carries forward. The collector can seize your points, take a spare primary weapon or inflict a potentially lethal hit. If you have only one primary, a weapon penalty takes your cash instead. Each tenant owes their own bill.

## Boiler Guard reward

The guard uses one existing enemy from the wave. It has five times the host’s normal health plus another multiple per living player, bounded between 1,600 and 1,000,000. The player credited with the kill receives silver and **Steam Purge** in the action slot. Press **Action 1** to clear living enemies across the map. Future spawns continue normally. The 180-second recharge survives a change of equipment. Pressing it with no living targets costs no charge.

## Placement checks

Once Express is built, Night Patrol and Low Clouds take the west aisle around the tram. They turn back before blocked stretches. Wrong Address skips the track and occupied landing spots.

The collector takes a free display slot in 1A. Its use target sits 38 units above that slot. The other payment points use the fixed world coordinates below. Neither booth adds physical collision or changes the navigation mesh.

| Booth | Model origin | Use target | Direction |
| --- | --- | --- | --- |
| C14A | (-184, -188, 0) | (-197, -188, 37) | Increasing Y, away from the kitchen |
| C14B | (-152, -188, 0) | (-139, -188, 37) | Decreasing Y, toward the kitchen |
