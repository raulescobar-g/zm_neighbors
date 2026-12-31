"""Single source of truth for the Wunderfizz display, draw and field guide.

The first seven are registered in the installed ZM Mod Level template.
The other drinks are map-side perks and never occupy engine specialty bits.
"""

from __future__ import annotations

import re

NATIVE = (
    ("specialty_quickrevive", "Quick Revive", "Revive faster or get another solo life."),
    ("specialty_armorvest", "Jugger-Nog", "Survive more hits."),
    ("specialty_fastreload", "Speed Cola", "Reload weapons faster."),
    ("specialty_doubletap2", "Double Tap 2.0", "Increase fire rate and bullet output."),
    ("specialty_staminup", "Stamin-Up", "Run faster and sprint for longer."),
    ("specialty_additionalprimaryweapon", "Mule Kick", "Carry a third primary weapon."),
    ("specialty_deadshot", "Deadshot Daiquiri", "Tighter hip fire and improved aim."),
)

HOUSE = (
    ("tap_one", "Double Tap 1.0", "Every third bullet hit echoes a second shot."),
    ("flopper", "PhD Flopper", "Resist blasts and falls. Heavy landings explode."),
    ("tomb", "Tombstone Soda", "Get your other custom drinks back after bleeding out."),
    ("cherry", "Electric Cherry", "Reload near zombies to shock them."),
    ("widow", "Widow's Wine", "Four web bursts per round slow a crowd when hit."),
    ("bandolier", "Bandolier Bandit", "An extra reserve refills empty weapons each round."),
    ("blaze", "Blaze Phase", "Crouch to charge. Stand to dash and burn a path."),
    ("wolf", "Blood Wolf Bite", "A kill streak calls spectral bites on nearby enemies."),
    ("sight", "Death Perception", "Track the closest enemy through walls by direction."),
    ("wish", "Dying Wish", "A fatal hit starts nine seconds of melee frenzy."),
    ("razor", "Ethereal Razor", "Knives cleave nearby enemies and heal on hit."),
    ("slider", "PhD Slider", "Slide into a blast. Ignore explosive and fall damage."),
    ("stronghold", "Stonecold Stronghold", "Hold still to build armor and extra damage."),
    ("timeslip", "Timeslip", "Box and Pack pickups grant a burst of speed and safety."),
    ("tortoise", "Victorious Tortoise", "Aim for a shield. Breaking it unleashes a blast."),
    ("winter", "Winter's Wail", "Three frost bursts when hit while hurt. Recharges."),
    ("shell", "Zombshell", "Kills can leave a slowing field that exposes targets."),
    ("pop", "Elemental Pop", "Shots can spark, freeze or ignite a group."),
    ("cryo", "Cryo-Slide Soda", "Slides and knife strikes chill nearby zombies."),
    ("snail", "Snail's Pace Slurpee", "Zombies slow in a ring around you."),
    ("wind", "Windrunner Whiskey", "Build up a gust while sprinting to clear a lane."),
    ("brawl", "Brawlstar Punch", "Hold aim and melee to start a ten-second brawl."),
    ("gin", "Glitching Gin", "Aim and throw a lethal to warp to a clear 1A pad."),
    ("cadet", "Space Cadet Cola", "Taking enough damage briefly hides you from zombies."),
    ("slurp", "Slurpentine", "Poison attackers and take less damage while sprinting."),
    ("atomic", "Atomic Liqueur", "Knife strikes ignite a heavy blast around the target."),
    ("salvage", "Salvage Shake", "Stowed weapons slowly rebuild their reserves."),
    ("vigor", "Vigor Rush", "Bullet impacts splash damage onto nearby zombies."),
    ("divine", "Divine Ale", "First gun refills per round and gains powerup bonuses."),
    ("dew", "Double Dew", "Get 50 extra points per kill."),
    ("fighter", "Fighter's Fizz", "A kill in last stand gets you up with your custom drinks."),
    ("icu", "I.C.U.", "Recover health, sprint when hurt and guard revives."),
    ("muscle", "Muscle Milk", "Knife attacks chain shocks to nearby enemies."),
    ("tactical", "Tactiquilla Sangria", "Some shots put a round back in the magazine."),
    ("banana", "Banana Colada", "Sliding leaves a damaging slick behind you."),
    ("bull", "Bull Ice Blast", "Jump twice. Crouch in the air for an icy slam."),
    ("crusader", "Crusader's Ale", "Heavier knife strikes. Earn 130 per melee kill."),
    ("moonshine", "Madgaz Moonshine", "Incendiary bullets and 25 slide blasts per round."),
    ("punch", "Power Aid Punch", "Boost bullets and blasts. Lethals cause secondary blasts."),
    ("americano", "Ammo Americano", "Feed the magazine straight from your reserve."),
    ("astro", "Astro Ale", "Double jump and fall more slowly."),
    ("mary", "Bleeding Bloody Mary", "Deal double damage below half health."),
    ("bramble", "Brimstone Bramble", "Ignore fire damage and scorch close enemies."),
    ("crack", "Crack Shot Cremat", "Headshot kills return ammunition."),
    ("tap_three", "Double Tap 3.0", "Triple weapon damage and add follow-up shots."),
    ("gambler", "Gambler's Gibson", "Mystery Box weapons can come upgraded."),
    ("magnet", "Magnet Mule", "Pull nearby powerups toward you."),
    ("malecon", "Masochist's Malecon", "Getting hit gives you a movement boost."),
    ("medusa", "Medusa's Mauresque", "Your gaze slows and damages visible enemies."),
    ("paloma", "Pickpocket Paloma", "Sprint faster and steal loot from melee attackers."),
    ("prickles", "Prickling Prosecco", "Return melee damage to your attacker."),
    ("reaper", "Reaper's Roulette", "Bullets sometimes kill a zombie outright."),
    ("rebate", "Rebate Rose", "Earn cash back on spending and a small kill bonus."),
    ("samurai", "Samurai's Spirit", "Move faster. Knife kills stack melee damage."),
    ("shandy", "Side-Steppin' Shandy", "Dodge one in four incoming melee attacks."),
    ("slip", "Slip-Away Slushee", "Trade this drink for a safe landing in 1A at zero health."),
    ("spectral", "Spectral Shake", "Lie prone to hide briefly. Move faster when low."),
    ("timeout", "Time Out Tequila", "A successful revive briefly hides you from the horde."),
    ("verruckt", "Verruckt Juggernog", "Recover constantly and take less damage."),
    ("wall", "Wall Power", "New wall guns arrive Pack-a-Punched."),
)

CATALOG = NATIVE + HOUSE


def script():
    keys, titles = set(), set()
    lines = ["function nb_fizz_catalog()", "{", "    level.nb_drinks = [];"]
    for key, title, tip in CATALOG:
        if key in keys or title in titles or not re.fullmatch(r"[a-z_]+[0-9]?", key):
            raise ValueError(f"Duplicate or invalid perk {key}")
        if any(not s.isascii() or not s.isprintable() or '"' in s or '\\' in s for s in (title, tip)):
            raise ValueError(f"Malformed perk {key}")
        keys.add(key)
        titles.add(title)
        native = "true" if key.startswith("specialty_") else "false"
        lines.append(f'    nb_drink( "{key}", "{title}", "{tip}", {native} );')
    return "\n".join([*lines, "}"])
