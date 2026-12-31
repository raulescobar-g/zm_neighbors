"""Map-only Mystery Box entries. All stats and pairings are authored here.

Model, animation and effect names refer to the owner's common BO3 assets.
Only the original definitions, HUD images and four table rows are generated.
No stock weapon, model, animation, sound or gameplay script is redistributed.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass

if __package__:
    from . import art_assets, weapon_icons
else:
    import art_assets
    import weapon_icons


TABLE = "gamedata/weapons/zm/zm_neighbors_weapons.csv"
CSV = "usermaps/zm_neighbors/" + TABLE
GDT = "source_data/zm_neighbors_weapons.gdt"
DEFAULT_TABLE = "gamedata/weapons/zm/zm_levelcommon_weapons.csv"
COMMON = "zone_source/all/assetlist/core_common.csv"
EXAMPLE = "source_data/smg_standard.gdt"
COLUMNS = (
    "weapon_name", "upgrade_name", "hint", "cost", "weaponVO", "weaponVOresp", "ammo_cost",
    "create_vox", "obsolete_false", "in_box", "upgrade_in_box", "is_limited", "limit",
    "upgrade_limit", "obsolete2_false", "wallbuy_autospawn", "class", "is_aat_exempt",
    "is_wonder_weapon", "force_attachments",
)


@dataclass(frozen=True)
class Variant:
    name: str
    title: str
    upgrade: str
    model: str
    anim: str
    clip: int
    upgraded_clip: int
    magazines: int
    rpm: int
    damage: int
    reach: int
    reload: float
    ads: float
    spread: float
    kick: int

    def key(self, upgraded):
        # The Zombies lookup takes the unsuffixed name. APE and the zone
        # require the actual asset name including its game mode suffix.
        return self.name + ("_upgraded" if upgraded else "")

    @property
    def icon(self):
        return self.name + "_hud"


# Two BO2-era designs and two Modern Warfare-era designs. Fixed builds use
# four separate common view/world rigs. No multiplayer weapon is loaded.
VARIANTS = (
    Variant("nb_msmc", "MSMC Courier", "Special Delivery", "pharaoh", "pharaoh",
            30, 48, 8, 720, 112, 510, 1.95, .21, 2.25, 57),
    Variant("nb_vector", "Vector Switch", "Circuit Breaker", "vmp", "vmp",
            36, 60, 9, 1050, 74, 335, 1.85, .18, 2.55, 42),
    Variant("nb_mp5", "MP5 Relay", "Night Shift", "ap9", "ap9",
            30, 50, 9, 800, 93, 440, 1.70, .16, 1.70, 35),
    Variant("nb_p90", "P90 Turnstile", "Over Capacity", "wvl", "weevil",
            50, 80, 7, 900, 82, 375, 2.45, .24, 2.05, 47),
)
WEAPONS = tuple(v.key(up) + "_zm" for v in VARIANTS for up in (False, True))
ICONS = tuple(v.icon for v in VARIANTS)
TARGETS = {CSV, GDT, *(f"{art_assets.TEXTURES}/{icon}.tif" for icon in ICONS)}

# Only the base sight, normal magazine and standard movement animations are
# needed. Reuse the same family on both sides of the Pack-a-Punch exchange.
ANIMATIONS = {
    "idleAnim": "idle", "walkAnim": "walk_f", "jumpAnim": "jump", "jumpLandAnim": "jump_land",
    "fallAnim": "fall", "fireAnim": "fire", "lastShotAnim": "fire",
    "adsUpAnim": "ads_base_up", "adsDownAnim": "ads_base_down",
    "adsFireAnim": "fire_ads", "adsLastShotAnim": "fire_ads",
    "firstRaiseAnim": "first_raise", "raiseAnim": "pullout", "emptyRaiseAnim": "pullout",
    "dropAnim": "putaway", "emptyDropAnim": "putaway", "quickDropAnim": "putaway_quick",
    "quickRaiseAnim": "pullout_quick", "reloadAnim": "reload", "reloadEmptyAnim": "reload_empty",
    "meleeAnim": "gunbutt_swipe", "meleeMissAnim": "gunbutt_swipe", "meleeChargeAnim": "gunbutt_swipe",
    "sprintInAnim": "sprint_in", "sprintOutAnim": "sprint_out", "sprintLoopAnim": "sprint_loop",
    "slide_in": "slide_in", "slide_in_air": "slide_air_in", "slide_loop": "slide_loop",
    "slide_out": "slide_out", "crawlInAnim": "crawl_in", "crawlOutAnim": "crawl_out",
    "crawlForwardAnim": "crawl_f", "crawlBackAnim": "crawl_b", "crawlLeftAnim": "crawl_l",
    "crawlRightAnim": "crawl_r", "trmInAnim": "mantle_wall_in", "trmInLowAnim": "mantle_wall_in_low",
    "trmOverAnim": "mantle_over", "trmOverLeftAnim": "mantle_over_l", "trmOverRightAnim": "mantle_over_r",
    "wallRunInAnim": "wallrun_in", "wallRunLoopAnim": "wallrun_loop", "wallRunOutAnim": "wallrun_out",
}


def _bindings(v):
    # The base tools list multiplayer camos in core_common but cannot link
    # their DLC dependencies. Let the rig keep its built-in material.
    model = f"wpn_t7_smg_{v.model}"
    fields = dict(
        gunModel=model + "_view", worldModel=model + "_world",
        attachViewModel5=model + "_mag_view", attachWorldModel5=model + "_mag_world",
        worldClipModel=model + "_mag_world",
        fireTypeIcon="hud_mp_firerate_auto",
        reticleSide="reticle_side_small_rotated", trmOutAnim="vm_bare_hands_mantle_wall_out",
        trmOutLowAnim="vm_bare_hands_mantle_wall_out_low",
        viewFlashEffect=r"fx\weapon\fx_muz_sm_pistol_1p.efx",
        worldFlashEffect=r"fx\weapon\fx_muz_sm_pistol_3p.efx",
        viewShellEjectEffect=r"fx\weapon\fx_shellejects_pistol.efx",
        worldShellEjectEffect=r"fx\weapon\fx_shellejects_pistol.efx",
        normalImpactsFxTable="bullet_small_enter", exitImpactsFxTable="bullet_small_exit",
        normalImpactsSoundsTable="bullet_impact", exitImpactsSoundsTable="bullet_exit",
        sharedWeaponSounds="smg", tracerType="smg", enemyTracerType="smg_enemy",
    )
    fields.update({key: f"vm_{v.anim}_{suffix}" for key, suffix in ANIMATIONS.items()})
    return fields


def references():
    """Return the typed common-asset identifiers used by these definitions."""
    kinds = {
        "xanim": (*ANIMATIONS, "trmOutAnim", "trmOutLowAnim"),
        "xmodel": ("gunModel", "worldModel", "attachViewModel5", "attachWorldModel5", "worldClipModel"),
        "image": ("fireTypeIcon", "reticleSide"),
        "tracer": ("tracerType", "enemyTracerType"),
        "sharedweaponsounds": ("sharedWeaponSounds",),
        "impactsfxtable": ("normalImpactsFxTable", "exitImpactsFxTable"),
        "impactsoundstable": ("normalImpactsSoundsTable", "exitImpactsSoundsTable"),
        "fx": ("viewFlashEffect", "worldFlashEffect", "viewShellEjectEffect", "worldShellEjectEffect"),
    }
    required = set()
    for v in VARIANTS:
        bindings = _bindings(v)
        for kind, keys in kinds.items():
            for key in keys:
                name = bindings.pop(key)
                if kind == "fx":
                    name = name.replace("\\", "/").removeprefix("fx/").removesuffix(".efx")
                required.add((kind, name))
        if bindings:
            raise ValueError(f"Unchecked Mystery Box references: {sorted(bindings)}")
    return required


def fields(v, upgraded):
    key = v.key(upgraded)
    clip = v.upgraded_clip if upgraded else v.clip
    reserve = clip * (v.magazines + (2 if upgraded else 0))
    damage = v.damage * (3 if upgraded else 1)
    reach = v.reach + (150 if upgraded else 0)
    reload_time = round(v.reload * (.85 if upgraded else 1), 3)
    kick = round(v.kick * (.8 if upgraded else 1))
    title = v.upgrade if upgraded else v.title
    spec = dict(
        displayName=title, fictionname=title, hudIcon=v.icon, killIcon=v.icon,
        inventoryType="primary", weaponType="bullet", weaponClass="smg", weapon_hold_mode="wield",
        fireType="Full Auto", fireTypeString="WEAPON_FIRERATE_AUTO", ignoreAttachments=1,
        aimDownSight=1, hideTags="tag_sights_off", playerAnimType="handleclip",
        clipType="top" if v.model == "wvl" else "bottom", ammoCounterClip="Magazine",
        ammoName=key, clipName=key, ammoCountClipRelative=0, sharedAmmo=0, unlimitedAmmo=0,
        # APE counts the loaded magazine in startAmmo and excludes it from maxAmmo.
        clipSize=clip, startAmmo=reserve + clip, maxAmmo=reserve, lowAmmoWarningThreshold=.25,
        fireTime=round(60 / v.rpm, 6), fireDelay=0, damageType="normal", damage=damage,
        maxDamageRange=reach, minDamageRange=reach + 800, minDamage=round(damage * .5),
        impactType="bullet_small", penetrateType="medium",
        moveSpeedScale=1, adsMoveSpeedScale=1.5, aimAssistRange=640, aimAssistRangeAds=1200,
        adsSpread=.30 if upgraded else .40, adsTransInTime=v.ads, adsTransOutTime=v.ads,
        adsTransBlendTime=.1, adsReloadTransTime=.15, adsZoom1_focalLength=18, adsZoom1_fStop=24,
        adsZoomInFrac=.8, adsZoomOutFrac=.4, hipSpreadStandMin=v.spread, hipSpreadMax=v.spread + 3,
        hipSpreadDuckedMin=v.spread - .25, hipSpreadDuckedMax=v.spread + 2,
        hipSpreadProneMin=v.spread - .5, hipSpreadProneMax=v.spread + 1.5,
        hipSpreadSlideMin=v.spread + 1, hipSpreadSlideMax=v.spread + 4,
        hipSpreadFireAdd=.25, hipSpreadDecayRate=4, hipSpreadMoveAdd=4,
        hudIconRatio="2:1", killIconRatio="2:1", reticleSideSize=8, reticleCenterSize=8,
        reloadTime=reload_time, reloadEmptyTime=round(reload_time + .5, 3),
        reloadAddTime=round(reload_time * .72, 3), reloadEmptyAddTime=round(reload_time * .93, 3),
        firstRaiseTime=1, raiseTime=.45, emptyRaiseTime=.55, quickRaiseTime=.24, dropTime=.34,
        emptyDropTime=.38, quickDropTime=.24, meleeTime=.8, meleeChargeTime=.8,
        sprintInTime=.28, sprintLoopTime=.58, sprintOutTime=.28,
        slideInTime=.23, slideLoopTime=.53, slideOutTime=.33,
        crawlInTime=.15, crawlOutTime=.1, crawlForwardTime=1.1, crawlBackTime=1,
        crawlLeftTime=1.1, crawlRightTime=1.1, wallRunInTime=.25, wallRunLoopTime=.7, wallRunOutTime=.15,
        loopFireSound="wpn_smg_standard_fire_npc", loopFireSoundPlayer="wpn_smg_standard_fire_plr",
        loopFireEndSound="wpn_smg_npc_decay", loopFireEndSoundPlayer="wpn_smg_plr_decay",
        emptyFireSound="wpn_generic_dryfire_npc", emptyFireSoundPlayer="wpn_generic_dryfire_plr",
        ammoPickupSound="wpn_ammo_pickup", ammoPickupSoundPlayer="wpn_ammo_pickup",
        shellCasing="prj_brass_impact_small", shellCasingPlayer="prj_brass_impact_plr_small",
        **_bindings(v),
    )
    for i, fraction in enumerate((.92, .80, .70, .60), start=2):
        spec[f"damage{i}"] = round(damage * fraction)
        spec[f"damageRange{i}"] = reach + 160 * (i - 1)
    for part in ("None", "TorsoUpper", "TorsoMid", "TorsoLower", "Neck", "Head", "Helmet"):
        spec["loc" + part] = 3 if part in ("Head", "Helmet") else 1
    for side in ("Left", "Right"):
        for limb in ("ArmUpper", "ArmLower", "Hand", "LegUpper", "LegLower", "Foot"):
            spec["loc" + side + limb] = 1
    for stance in ("ads", "hip"):
        spec[stance + "ViewKickCenterSpeed"] = 1350
        spec[stance + "ViewKickPitchMin"] = -(kick // 2)
        spec[stance + "ViewKickPitchMax"] = kick
        spec[stance + "ViewKickYawMin"] = -(kick // 2)
        spec[stance + "ViewKickYawMax"] = kick // 2
    if v.model == "ap9":
        # This common frame uses root-relative transforms in the installed
        # authoring example. Other frames use their moving magazine socket.
        spec.update(attachViewModelOffsetX5=4.952, attachViewModelOffsetZ5=-.476,
                    attachWorldModelOffsetX5=4.303, attachWorldModelOffsetZ5=-.476,
                    attachWorldModelOffsetPitch5=-12.581)
    else:
        spec.update(attachViewModelTag5="tag_clip", attachWorldModelTag5="tag_clip")
    return spec


def check_support(table, common, example):
    """Check names and field support locally. Never merge or rewrite stock data."""
    rows = csv.reader(io.StringIO(table))
    if tuple(next(rows, ())) != COLUMNS:
        raise ValueError(f"Unexpected Zombies table columns in {DEFAULT_TABLE}")
    keys = {v.key(up) for v in VARIANTS for up in (False, True)}
    for row in rows:
        if keys.intersection(value.lower() for value in row[:2]):
            raise ValueError("Neighbors weapon already registered in the stock table")
    available = {tuple(row[:2]) for row in csv.reader(io.StringIO(common)) if len(row) >= 2}
    missing = references() - available
    if missing:
        raise ValueError(f"Missing common weapon reference in {COMMON}: {sorted(missing)[0]}")
    weapon = re.search(r'"smg_standard_mp"\s*\(\s*"bulletweapon\.gdf"\s*\)\s*\{([^{}]*)\}', example)
    known = set(re.findall(r'^\s*"([\w]+)"\s+"', weapon[1], re.MULTILINE)) if weapon else set()
    for v in VARIANTS:
        missing = fields(v, False).keys() - known
        if missing:
            raise ValueError(f"Cannot verify bulletweapon fields in {EXAMPLE}: {sorted(missing)[0]}")


def files():
    """Build a map stringtable, pickup icons and eight standalone weapons."""
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=COLUMNS)
    writer.writeheader()
    definitions, images = [], {}
    names = set()
    for v in VARIANTS:
        icon = art_assets._asset(v.icon)
        path = f"{art_assets.TEXTURES}/{icon}.tif"
        image = weapon_icons.texture(v.name)
        art_assets._check_tiff(icon, image, alpha=True)
        images[path] = image
        definitions.append(art_assets._entry(
            icon, "image", baseImage=path.replace("/", "\\"), imageType="Texture", type="image",
            semantic="2d", coreSemantic="Linear4ch", compressionMethod="compressed",
            clampU=1, clampV=1, streamable=0, mipMode="Average", mipBase="1/1", noPicMip=1,
        ))
        writer.writerow({
            "weapon_name": v.name, "upgrade_name": v.key(True), "class": "smg",
            "cost": 5000, "in_box": "TRUE", "upgrade_in_box": "FALSE", "is_limited": "FALSE",
            "obsolete2_false": "FALSE", "wallbuy_autospawn": "FALSE",
            "is_aat_exempt": "FALSE", "is_wonder_weapon": "FALSE",
        })
        for up in (False, True):
            name = art_assets._asset(v.key(up) + "_zm")
            if name in names:
                raise ValueError(f"Duplicate box weapon name: {name}")
            names.add(name)
            definitions.append(art_assets._entry(name, "bulletweapon", **fields(v, up)))
    if names != set(WEAPONS) or len(names) != 2 * len(VARIANTS):
        raise ValueError("Incomplete Mystery Box pairs")
    gdt = "\n".join(["{", *definitions, "}", ""]).replace("\n", "\r\n")
    return {**images, CSV: buf.getvalue().encode("ascii"), GDT: gdt.encode("ascii")}
