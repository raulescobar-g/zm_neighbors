// Round modifiers expire independently of persistent movement effects.
function nb_speed( key, scale, permanent = false )
{
    if ( !IsDefined( self.nb_speed_wave ) )
        self.nb_speed_wave = [];
    if ( !IsDefined( self.nb_speed_base ) )
        self.nb_speed_base = [];
    if ( permanent )
        self.nb_speed_base[key] = scale;
    else
        self.nb_speed_wave[key] = scale;
    self nb_adjust_speed();
}

function nb_speed_factor( values, ignore_slow )
{
    scale = 1.0;
    if ( IsDefined( values ) )
    {
        foreach ( value in values )
        {
            if ( !ignore_slow || value >= 1 )
                scale *= value;
        }
    }
    return scale;
}

function nb_adjust_speed()
{
    immune = self nb_m_armored();
    scale = nb_speed_factor( self.nb_speed_wave, immune ) * nb_speed_factor( self.nb_speed_base, immune );
    if ( IsDefined( self.nb_perk_speed ) )
        scale *= self.nb_perk_speed;
    scale = Min( 2.3, Max( 0.01, scale ) );
    // Running against the moving belt is a temporary physical constraint.
    // Keep the player's earned speed intact for the first step off it.
    if ( IsDefined( self.nb_m_on_belt ) )
        scale = 0.01;
    if ( !IsDefined( self.nb_speed_set ) || scale != self.nb_speed_set )
    {
        self SetMoveSpeedScale( scale );
        self.nb_speed_set = scale;
    }
}

function nb_protect( key, seconds )
{
    if ( !IsDefined( self.nb_bubbles ) )
        self.nb_bubbles = [];
    expiry = GetTime() + Int( 1000 * seconds );
    if ( !IsDefined( self.nb_bubbles[key] ) || self.nb_bubbles[key] < expiry )
        self.nb_bubbles[key] = expiry;
}

function nb_guarded()
{
    if ( IsDefined( self.nb_bubbles ) )
    {
        foreach ( expiry in self.nb_bubbles )
        {
            if ( expiry > GetTime() )
                return true;
        }
    }
    return false;
}

function nb_hurt( amount )
{
    if ( amount > 0 && zm_utility::is_player_valid( self ) && !self nb_guarded() )
        self DoDamage( Int( amount ), self.origin, undefined, undefined );
}

function nb_incoming( inflictor, attacker, damage, flags, mod, weapon, point, dir, hitloc, offset )
{
    if ( damage < 1 )
        return -1;
    if ( self nb_guarded() )
        return 0;
    original = damage;
    if ( self nb_m_armored() )
        damage = Int( Max( 1, damage * 0.30 ) );
    if ( IsDefined( self.nb_drinks ) && self.nb_drinks.size && zm_utility::is_player_valid( self ) )
        damage = self nb_fizz_defend( attacker, damage, mod );
    if ( original == damage )
        return -1;
    return damage;
}

// M20 and the drink collection share kill attribution.
function nb_outgoing( inflictor, attacker, damage, flags, mod, weapon, point, dir, hitloc, offset, bone, surface )
{
    if ( !IsDefined( attacker ) || !IsPlayer( attacker ) || damage < 1 )
        return -1;
    if ( mod == "MOD_TRIGGER_HURT" )
    {
        self.nb_last_hit = undefined;
        return -1;
    }
    drinks = IsDefined( attacker.nb_drinks ) && attacker.nb_drinks.size;
    if ( drinks || IsDefined( level.nb_m_metal ) )
    {
        self.nb_head = hitloc == "head" || hitloc == "helmet" || mod == "MOD_HEAD_SHOT";
        self.nb_last_hit = GetTime();
        self.nb_melee = mod == "MOD_MELEE";
        self.nb_divine = attacker nb_is_divine( weapon );
        self.nb_killer = attacker;
    }
    if ( drinks )
    {
        result = attacker nb_fizz_attack( self, damage, mod, weapon );
        if ( result != damage )
            return Int( Min( 1000000000, Max( 1, result ) ) );
    }
    return -1;
}

function nb_watch_deaths()
{
    level endon( "end_game" );
    level waittill( "start_of_round" );
    while ( true )
    {
        foreach ( actor in GetAITeamArray( level.zombie_team ) )
        {
            if ( !IsDefined( actor ) || !IsAlive( actor ) || IsDefined( actor.nb_watched ) )
                continue;
            actor.nb_watched = true;
            actor thread nb_died();
        }
        wait 0.1;
    }
}

function nb_died()
{
    level endon( "end_game" );
    self waittill( "death", person );
    if ( !IsDefined( self ) )
        return;
    if ( IsDefined( person ) && IsPlayer( person ) && !zm_utility::is_player_valid( person ) )
        person nb_fighter_save();
    if ( !IsDefined( person ) || !IsPlayer( person ) || !zm_utility::is_player_valid( person ) )
        person = undefined;
    headshot = IsDefined( self.nb_last_hit ) && GetTime() - self.nb_last_hit < 100 && self.nb_head;
    if ( IsDefined( person ) && IsDefined( person.nb_drinks ) && person.nb_drinks.size )
        person nb_fizz_kill( self, headshot );
    nb_mixed_kill( person, headshot );
    if ( IsDefined( self.nb_boiler ) && IsDefined( person ) )
    {
        person nb_m_silver();
        person nb_equip( "X02" );
        person IPrintLn( "^3Steam purge  /  Action 1 to clear all zombies" );
    }
}
