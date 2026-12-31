# Wunderfizz

Go upstairs to **2A** and step into the recording studio. Look for the question mark over the carousel of bottles, just inside on your right as you enter from the lounge. There is one new perk machine in the complex. The four fixed machines are still available.

| Control | Result |
| --- | --- |
| Hold **Use** | Spend 1,500 points on one random perk after turning on the garage power. |
| Release and hold again | Buy another after a short cooldown. |
| Aim and hold **Use** | Review one of your perks for free. Repeat to cycle through your collection. |

Everyone draws from their own remaining pool. Each available drink has the same chance. The machine skips owned perks, including purchases from fixed machines and temporarily disabled native perks. The solo Quick Revive limit still applies. With no eligible drink left, it keeps your points. The cabinet stops selling during a power outage.

The map runs standard BO3 perk handling for seven native specialties. The other 60 use a separate per-player inventory. Going down clears the custom inventory, with recovery options from Fighter’s Fizz and Tombstone. A drink purchase is independent of the shared round roll.

## Reference and adaptations

[Big Bang Tower](https://steamcommunity.com/sharedfiles/filedetails/?id=3832432801) advertises over 60 perks and credits Westchief596. Its published description does not identify the exact selection. This build uses all 60 entries in the [Community Perk Pack list](https://www.devraw.net/approved-assets/westchief596/community-perk-pack) plus the template’s seven standard perks. The [author’s descriptions](https://steamcommunity.com/workshop/filedetails/discussion/3604641272/804593328318406979/) informed the new effects.

The cabinet, materials and gameplay code were made for this map. The descriptions below cover this implementation. For example, Death Perception gives directions through walls, the wolf strikes nearby enemies without spawning a second dog AI, and Timeslip gives protection and speed after a pickup. Frost slows the zombies’ gait so they can keep following their paths. Teleports use tested arrival points in the start apartment. The extra Double Tap variants use follow-up hits and damage bonuses.

## Standard perks

| Drink | Effect |
| --- | --- |
| Deadshot Daiquiri | Tighter hip fire and improved aim. |
| Double Tap 2.0 | Increase fire rate and bullet output. |
| Jugger-Nog | Survive more hits. |
| Mule Kick | Carry a third primary weapon. |
| Quick Revive | Revive faster or get another solo life. |
| Speed Cola | Reload weapons faster. |
| Stamin-Up | Run faster and sprint for longer. |

## Custom perks

| Drink | Effect |
| --- | --- |
| Ammo Americano | Feed the magazine straight from your reserve. |
| Astro Ale | Double jump and fall more slowly. |
| Atomic Liqueur | Knife strikes ignite a heavy blast around the target. |
| Banana Colada | Sliding leaves a damaging slick behind you. |
| Bandolier Bandit | An extra reserve refills empty weapons each round. |
| Blaze Phase | Crouch to charge. Stand to dash and burn a path. |
| Bleeding Bloody Mary | Deal double damage below half health. |
| Blood Wolf Bite | A kill streak calls spectral bites on nearby enemies. |
| Brawlstar Punch | Hold aim and melee to start a ten-second brawl. |
| Brimstone Bramble | Ignore fire damage and scorch close enemies. |
| Bull Ice Blast | Jump twice. Crouch in the air for an icy slam. |
| Crack Shot Cremat | Headshot kills return ammunition. |
| Crusader's Ale | Heavier knife strikes. Earn 130 per melee kill. |
| Cryo-Slide Soda | Slides and knife strikes chill nearby zombies. |
| Death Perception | Track the closest enemy through walls by direction. |
| Divine Ale | First gun refills per round and gains powerup bonuses. |
| Double Dew | Get 50 extra points per kill. |
| Double Tap 1.0 | Every third bullet hit echoes a second shot. |
| Double Tap 3.0 | Triple weapon damage and add follow-up shots. |
| Dying Wish | A fatal hit starts nine seconds of melee frenzy. |
| Electric Cherry | Reload near zombies to shock them. |
| Elemental Pop | Shots can spark, freeze or ignite a group. |
| Ethereal Razor | Knives cleave nearby enemies and heal on hit. |
| Fighter's Fizz | A kill in last stand gets you up with your custom drinks. |
| Gambler's Gibson | Mystery Box weapons can come upgraded. |
| Glitching Gin | Aim and throw a lethal to warp to a clear 1A pad. |
| I.C.U. | Recover health, sprint when hurt and guard revives. |
| Madgaz Moonshine | Incendiary bullets and 25 slide blasts per round. |
| Magnet Mule | Pull nearby powerups toward you. |
| Masochist's Malecon | Getting hit gives you a movement boost. |
| Medusa's Mauresque | Your gaze slows and damages visible enemies. |
| Muscle Milk | Knife attacks chain shocks to nearby enemies. |
| PhD Flopper | Resist blasts and falls. Heavy landings explode. |
| PhD Slider | Slide into a blast. Ignore explosive and fall damage. |
| Pickpocket Paloma | Sprint faster and steal loot from melee attackers. |
| Power Aid Punch | Boost bullets and blasts. Lethals cause secondary blasts. |
| Prickling Prosecco | Return melee damage to your attacker. |
| Reaper's Roulette | Bullets sometimes kill a zombie outright. |
| Rebate Rose | Earn cash back on spending and a small kill bonus. |
| Salvage Shake | Stowed weapons slowly rebuild their reserves. |
| Samurai's Spirit | Move faster. Knife kills stack melee damage. |
| Side-Steppin' Shandy | Dodge one in four incoming melee attacks. |
| Slip-Away Slushee | Trade this drink for a safe landing in 1A at zero health. |
| Slurpentine | Poison attackers and take less damage while sprinting. |
| Snail's Pace Slurpee | Zombies slow in a ring around you. |
| Space Cadet Cola | Taking enough damage briefly hides you from zombies. |
| Spectral Shake | Lie prone to hide briefly. Move faster when low. |
| Stonecold Stronghold | Hold still to build armor and extra damage. |
| Tactiquilla Sangria | Some shots put a round back in the magazine. |
| Time Out Tequila | A successful revive briefly hides you from the horde. |
| Timeslip | Box and Pack pickups grant a burst of speed and safety. |
| Tombstone Soda | Get your other custom drinks back after bleeding out. |
| Verruckt Juggernog | Recover constantly and take less damage. |
| Victorious Tortoise | Aim for a shield. Breaking it unleashes a blast. |
| Vigor Rush | Bullet impacts splash damage onto nearby zombies. |
| Wall Power | New wall guns arrive Pack-a-Punched. |
| Widow's Wine | Four web bursts per round slow a crowd when hit. |
| Windrunner Whiskey | Build up a gust while sprinting to clear a lane. |
| Winter's Wail | Three frost bursts when hit while hurt. Recharges. |
| Zombshell | Kills can leave a slowing field that exposes targets. |

## Playtest notes

- Test with power off, less than 1,500 points, a full inventory, an active outage and a disabled perk. Confirm a single purchase per button hold and a separate result for each buyer.
- Check a down with Fighter’s Fizz, a down without it, a bleedout with Tombstone, and revives from both sides. In solo, spending the last Quick Revive should take it out of the machine.
- Try a floor change with Death Perception. Test frost against the windows and both stairs, then check that the affected zombies recover their gait. The movement and shield effects need a co-op check around doors.
- Try Pack-a-Punch and wall purchases with the new [box weapons](WEAPONS.md). Monitor stock, magazine and stowed ammunition while swapping weapons.

The [catalog](../tools/perks.py), [cabinet](../gameplay/wunderfizz.gsc), [weapon effects](../gameplay/drinks_gear.gsc), [movement](../gameplay/drinks_motion.gsc) and [combat rules](../gameplay/drinks_combat.gsc) are editable sources. Native compilation and linking passed in an isolated test build. The individual effects still need in-game validation.
