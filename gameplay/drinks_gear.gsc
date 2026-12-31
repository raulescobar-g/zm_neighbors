// Register event listeners once per player, including late joins. Only
// primary weapons with a conventional magazine participate in ammo perks.
function nb_fizz_gear()
{
    self thread nb_fizz_shots();
    self thread nb_fizz_reload();
    self thread nb_fizz_grenade();
    self thread nb_fizz_box();
    self thread nb_fizz_packed();
    self endon( "disconnect" );
    level endon( "end_game" );
    while ( true )
    {
        wait 1;
        if ( !zm_utility::is_player_valid( self ) || !self.nb_drinks.size )
            continue;
        if ( self nb_has( "magnet" ) )
        {
            foreach ( drop in zm_powerups::get_powerups( self.origin, 195 ) )
            {
                if ( IsDefined( drop ) && Distance( self.origin, drop.origin ) > 28 )
                    drop notify( "move_powerup", self.origin + ( 0, 0, 28 ), 70 );
            }
        }
        if ( !self nb_has( "salvage" ) && !self nb_has( "bandolier" ) && !self nb_has( "americano" ) )
            continue;
        held = self GetCurrentWeapon();
        foreach ( gun in self GetWeaponsListPrimaries() )
        {
            if ( !nb_fizz_magazine( gun ) )
                continue;
            reserve = self GetWeaponAmmoStock( gun );
            if ( self nb_has( "bandolier" ) && reserve <= 0 &&
                IsDefined( self.nb_pockets[gun.rootWeapon.name] ) && self.nb_pockets[gun.rootWeapon.name] > 0 )
            {
                self SetWeaponAmmoStock( gun, self.nb_pockets[gun.rootWeapon.name] );
                self.nb_pockets[gun.rootWeapon.name] = 0;
            }
            if ( gun != held && self nb_has( "salvage" ) )
                self nb_extra_ammo( gun, Max( 1, Int( gun.clipSize / 8 ) ) );
            if ( gun == held && self nb_has( "americano" ) )
                self nb_fill_clip( gun );
        }
    }
}

function nb_fizz_magazine( gun )
{
    return IsDefined( gun ) && IsDefined( gun.name ) && gun.name != "none" &&
           IsDefined( gun.rootWeapon ) && IsDefined( gun.maxAmmo ) && gun.maxAmmo > 0 &&
           IsDefined( gun.clipSize ) && gun.clipSize > 0;
}

function nb_primary( gun )
{
    if ( !nb_fizz_magazine( gun ) )
        return false;
    foreach ( slot in self GetWeaponsListPrimaries() )
    {
        if ( gun == slot )
            return true;
    }
    return false;
}

function nb_extra_ammo( gun, count )
{
    if ( !self nb_primary( gun ) )
        return;
    stock = self GetWeaponAmmoStock( gun );
    if ( stock >= 0 && stock < gun.maxAmmo )
        self SetWeaponAmmoStock( gun, Int( Min( gun.maxAmmo, stock + count ) ) );
}

function nb_fill_clip( gun )
{
    ammo = self GetWeaponAmmoClip( gun );
    reserve = self GetWeaponAmmoStock( gun );
    transfer = Min( reserve, gun.clipSize - ammo );
    if ( ammo >= 0 && transfer > 0 )
    {
        self SetWeaponAmmoStock( gun, Int( reserve - transfer ) );
        self SetWeaponAmmoClip( gun, Int( ammo + transfer ) );
    }
}

function nb_pockets()
{
    self.nb_pockets = [];
    foreach ( gun in self GetWeaponsListPrimaries() )
    {
        if ( nb_fizz_magazine( gun ) )
            self.nb_pockets[gun.rootWeapon.name] = Int( Max( 1, gun.maxAmmo * 0.5 ) );
    }
}

function nb_divine_refill()
{
    primary = self GetWeaponsListPrimaries();
    if ( primary.size && nb_fizz_magazine( primary[0] ) )
        self GiveMaxAmmo( primary[0] );
}

function nb_is_divine( weapon )
{
    if ( !self nb_has( "divine" ) || !nb_fizz_magazine( weapon ) )
        return false;
    guns = self GetWeaponsListPrimaries();
    return guns.size > 0 && guns[0] == weapon;
}

function nb_fizz_shots()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    while ( true )
    {
        self waittill( "weapon_fired", gun );
        if ( !self nb_has( "tactical" ) && !self nb_has( "americano" ) )
            continue;
        if ( !zm_utility::is_player_valid( self ) || !self nb_primary( gun ) )
            continue;
        if ( self nb_has( "tactical" ) && RandomInt( 100 ) < 30 )
        {
            clip = self GetWeaponAmmoClip( gun );
            if ( clip >= 0 && clip < gun.clipSize )
                self SetWeaponAmmoClip( gun, clip + 1 );
        }
        if ( self nb_has( "americano" ) )
            self nb_fill_clip( gun );
    }
}

function nb_fizz_reload()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    while ( true )
    {
        self waittill( "reload_start" );
        if ( !self nb_has( "cherry" ) || !zm_utility::is_player_valid( self ) )
            continue;
        gun = self GetCurrentWeapon();
        if ( !self nb_primary( gun ) || !self nb_ready( "cherry", 1000 ) )
            continue;
        spent = 1.0 - ( self GetWeaponAmmoClip( gun ) / ( 1.0 * gun.clipSize ) );
        if ( spent > 0 )
            self thread nb_pulse( self.origin, 80 + spent * 65, 0.3 + spent * 0.7, "shock" );
    }
}

function nb_fizz_grenade()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    while ( true )
    {
        self waittill( "grenade_fire", grenade, weapon );
        if ( !IsDefined( grenade ) || !IsDefined( weapon ) || !zm_utility::is_lethal_grenade( weapon ) )
            continue;
        if ( self nb_has( "gin" ) && self AdsButtonPressed() )
            self thread nb_fizz_warp( grenade );
        else if ( self nb_has( "punch" ) )
            self thread nb_fizz_frag( grenade );
    }
}

function nb_fizz_warp( grenade )
{
    self endon( "disconnect" );
    self endon( "nb_lost_drinks" );
    level endon( "end_game" );
    wait 0.35;
    if ( !IsDefined( grenade ) || !zm_utility::is_player_valid( self ) )
        return;
    // Restrict relocations to collision-tested start pads. A tossed grenade
    // can land outside a window, behind a paid door or on inaccessible props.
    if ( !self nb_c_move( grenade.origin ) )
        self IPrintLn( "No safe landing" );
}

function nb_fizz_frag( grenade )
{
    self endon( "disconnect" );
    self endon( "nb_lost_drinks" );
    level endon( "end_game" );
    for ( tick = 0; tick < 120 && IsDefined( grenade ); tick++ )
    {
        spot = grenade.origin;
        wait 0.05;
    }
    if ( !IsDefined( spot ) || IsDefined( grenade ) || !zm_utility::is_player_valid( self ) )
        return;
    self thread nb_pulse( spot + ( 24, 0, 0 ), 128, 0.48, "fire" );
    wait 0.22;
    self thread nb_pulse( spot - ( 24, 0, 0 ), 128, 0.48, "fire" );
}

function nb_fizz_spending()
{
    level endon( "end_game" );
    while ( true )
    {
        level waittill( "spent_points", person, amount );
        if ( IsDefined( person ) && amount > 0 && person nb_has( "rebate" ) )
            person nb_award( Int( amount * 0.1 ) );
    }
}

function nb_fizz_wall()
{
    level endon( "end_game" );
    while ( true )
    {
        level waittill( "weapon_bought", person, weapon );
        if ( IsDefined( person ) && person nb_has( "wall" ) && IsDefined( weapon ) )
            person thread nb_fizz_wall_upgrade( weapon );
    }
}

function nb_fizz_box()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    while ( true )
    {
        self waittill( "user_grabbed_weapon" );
        self nb_timeslip();
    }
}

function nb_fizz_packed()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    while ( true )
    {
        self waittill( "pap_taken" );
        self nb_timeslip();
    }
}

function nb_timeslip()
{
    if ( self nb_has( "timeslip" ) )
    {
        self.nb_timers["fast"] = GetTime() + 7000;
        self nb_protect( "fizz", 2.5 );
    }
}

// The chest asks this before giving a weapon. Keep the template's Crate
// Power behavior and let its own eligibility check validate the upgrade.
function nb_fizz_box_upgrade( person, weapon )
{
    if ( person bgb::is_enabled( "zm_bgb_crate_power" ) )
        return true;
    return person nb_has( "gambler" ) && RandomInt( 100 ) < 35;
}

// The stock wall sends weapon_bought on a new purchase, never an ammo
// refill. Wait for that exact primary to arrive before changing the slot.
function nb_fizz_wall_upgrade( wall_weapon )
{
    self endon( "disconnect" );
    self endon( "nb_lost_drinks" );
    level endon( "end_game" );
    for ( attempt = 0; attempt < 12; attempt++ )
    {
        wait 0.05;
        if ( !zm_utility::is_player_valid( self ) )
            return;
        foreach ( gun in self GetWeaponsListPrimaries() )
        {
            if ( gun.rootWeapon != wall_weapon.rootWeapon )
                continue;
            if ( zm_weapons::is_weapon_upgraded( gun ) || !self zm_weapons::can_upgrade_weapon( gun ) )
                return;
            upgraded = zm_weapons::get_upgrade_weapon( gun );
            if ( !IsDefined( upgraded ) || upgraded.name == "none" )
                return;
            self zm_weapons::weapon_take( gun );
            result = self zm_weapons::weapon_give( upgraded );
            if ( !IsDefined( result ) || !self HasWeapon( result ) )
                self zm_weapons::weapon_give( gun );
            else
                self IPrintLn( "^3Pack-a-Punched" );
            return;
        }
    }
}
