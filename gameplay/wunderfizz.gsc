// One powered cabinet, one price, independent collections per player.
function nb_fizz_setup()
{
    nb_fizz_catalog();
    level thread nb_fizz_spending();
    level thread nb_fizz_wall();
    if ( !IsDefined( level.magicbox_should_upgrade_weapon_override ) )
        level.magicbox_should_upgrade_weapon_override = &nb_fizz_box_upgrade;
    level thread nb_fizz_rounds();
}

function nb_drink( key, label, tip, native )
{
    drink = SpawnStruct();
    drink.key = key;
    drink.label = label;
    drink.tip = tip;
    drink.stock = native;
    level.nb_drinks[level.nb_drinks.size] = drink;
}

function nb_has( key )
{
    return IsDefined( self.nb_drinks ) && IsDefined( self.nb_drinks[key] );
}

function nb_fizz_owned( drink )
{
    if ( drink.stock )
        return self HasPerk( drink.key ) || self zm_perks::has_perk_paused( drink.key );
    return self nb_has( drink.key );
}

function nb_fizz_candidates()
{
    options = [];
    foreach ( drink in level.nb_drinks )
    {
        if ( drink.stock )
        {
            if ( !IsDefined( level._custom_perks[drink.key] ) )
                continue;
            if ( IsDefined( self.perk_purchased ) && self.perk_purchased == drink.key )
                continue;
            if ( drink.key == "specialty_armorvest" && nb_active( "C08" ) )
                continue;
            if ( drink.key == "specialty_quickrevive" && IsDefined( level.solo_lives_given )
                 && level.solo_lives_given >= 3 && level flag::get( "solo_game" ) )
                continue;
        }
        if ( !self nb_fizz_owned( drink ) )
            options[options.size] = drink;
    }
    return options;
}

function nb_fizz_power()
{
    return !level.nb_power_out && !level.nb_m_outage && level flag::get( "power_on" );
}

function nb_fizz_prompt()
{
    if ( self AdsButtonPressed() )
        return "^3WUNDERFIZZ  ^7Hold [{+activate}] to review perks  /  Free";
    if ( !nb_fizz_power() )
        return "^3WUNDERFIZZ  ^7Power required";
    return "^3WUNDERFIZZ  ^7Hold [{+activate}] for a random perk  /  1500\nAim to review perks";
}

function nb_fizz_show( drink )
{
    self IPrintLnBold( "^3" + drink.label );
    self IPrintLn( drink.tip );
}

function nb_fizz_review()
{
    if ( !IsDefined( self.nb_review ) )
        self.nb_review = 0;
    count = level.nb_drinks.size;
    for ( i = 0; i < count; i++ )
    {
        drink = level.nb_drinks[self.nb_review];
        self.nb_review = ( self.nb_review + 1 ) % count;
        if ( self nb_fizz_owned( drink ) )
        {
            self nb_fizz_show( drink );
            return;
        }
    }
    self IPrintLn( "No perks yet" );
}

function nb_fizz_use()
{
    if ( !zm_utility::is_player_valid( self ) || !IsDefined( self.nb_drinks ) )
        return;
    if ( self AdsButtonPressed() )
    {
        self nb_fizz_review();
        return;
    }
    if ( !nb_fizz_power() || IsDefined( self.perk_purchased ) || self zm_utility::in_revive_trigger() )
        return;
    if ( IsDefined( self.nb_fizz_ready ) && self.nb_fizz_ready > GetTime() )
        return;

    // Resolve eligibility before spending. There is no wait between the
    // snapshot, the debit and the grant, even if two clients hold Use.
    options = self nb_fizz_candidates();
    if ( !options.size )
    {
        self IPrintLn( "No more perks available right now" );
        return;
    }
    if ( !self nb_charge( 1500 ) )
        return;
    drink = options[RandomInt( options.size )];
    self.nb_fizz_ready = GetTime() + 1200;
    if ( drink.stock )
        self zm_perks::give_perk( drink.key, false );
    else
    {
        self.nb_drinks[drink.key] = drink;
        self nb_fizz_activate( drink.key );
    }
    self PlayLocalSound( "zmb_perks_packa_ready" );
    self nb_fizz_show( drink );
}

function nb_fizz_activate( key )
{
    switch ( key )
    {
        case "bandolier":
            self nb_pockets();
            break;
        case "divine":
            self nb_divine_refill();
            break;
        case "sight":
            self thread nb_fizz_sight();
            break;
        case "widow":
            self.nb_webs = 4;
            break;
        case "winter":
            self.nb_wails = 3;
            break;
        case "tortoise":
            self.nb_shell = 150;
            break;
        case "moonshine":
            self.nb_moon = 25;
            break;
    }
}

function nb_fizz_rounds()
{
    level endon( "end_game" );
    while ( true )
    {
        level waittill( "start_of_round" );
        // Keep all seven native specialties purchasable. Custom drinks
        // never touch the engine perk count, HUD slots or specialty bits.
        level.perk_purchase_limit = 7;
        foreach ( person in nb_players() )
        {
            if ( !IsDefined( person.nb_drinks ) )
                continue;
            foreach ( key in GetArrayKeys( person.nb_drinks ) )
            {
                if ( key != "sight" && person nb_has( key ) )
                    person nb_fizz_activate( key );
            }
        }
    }
}

function nb_fizz_player()
{
    self.nb_drinks = [];
    self.nb_timers = [];
    self.nb_perk_speed = 1.0;
    self.nb_armor = 0;
    self.nb_blades = 0;
    self.nb_streak = 0;
    self.nb_hits = 0;
    self.nb_charged = 0;
    self thread nb_fizz_down();
    self thread nb_fizz_reviver();
    self thread nb_fizz_gear();
    self thread nb_fizz_motion();
}

function nb_ready( key, delay )
{
    if ( IsDefined( self.nb_timers[key] ) && self.nb_timers[key] > GetTime() )
        return false;
    self.nb_timers[key] = GetTime() + delay;
    return true;
}

function nb_during( key )
{
    return IsDefined( self.nb_timers[key] ) && self.nb_timers[key] > GetTime();
}

function nb_fizz_down()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    while ( true )
    {
        self waittill( "player_downed" );
        // Save just this life. A new down must never re-use an old recovery.
        self.nb_fighter_up = undefined;
        self.nb_lost = self.nb_drinks;
        self.nb_drinks = [];
        self.nb_armor = 0;
        self.nb_blades = 0;
        self.nb_hits = 0;
        self.nb_streak = 0;
        self.nb_charged = 0;
        self.nb_perk_speed = 1.0;
        self.nb_timers = [];
        if ( IsDefined( self.nb_bubbles ) )
            self.nb_bubbles["fizz"] = undefined;
        self nb_unhide();
        self notify( "nb_lost_drinks" );
        self thread nb_fizz_revived();
        self thread nb_fizz_bled();
    }
}

function nb_fizz_recover( used )
{
    if ( !IsDefined( self.nb_lost ) )
        return;
    self.nb_drinks = self.nb_lost;
    self.nb_drinks[used] = undefined;
    if ( self nb_has( "sight" ) )
        self thread nb_fizz_sight();
    self IPrintLn( "^3Recovered your Wunderfizz perks" );
}

function nb_fizz_revived()
{
    self endon( "disconnect" );
    self endon( "bled_out" );
    self endon( "player_downed" );
    level endon( "end_game" );
    self waittill( "player_revived" );
    timeout = IsDefined( self.nb_lost["timeout"] );
    if ( IsDefined( self.nb_fighter_up ) )
        self nb_fizz_recover( "fighter" );
    self.nb_lost = undefined;
    self.nb_fighter_up = undefined;
    if ( timeout )
    {
        wait 0.45;
        if ( zm_utility::is_player_valid( self ) )
            self nb_hide( 4000 );
    }
}

function nb_fizz_bled()
{
    self endon( "disconnect" );
    self endon( "player_revived" );
    self endon( "player_downed" );
    level endon( "end_game" );
    self waittill( "bled_out" );
    self.nb_fighter_up = undefined;
    self waittill( "spawned_player" );
    if ( IsDefined( self.nb_lost["tomb"] ) )
        self nb_fizz_recover( "tomb" );
    self.nb_lost = undefined;
}

function nb_fizz_reviver()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    while ( true )
    {
        self waittill( "revive_done" );
        if ( self nb_has( "timeout" ) )
            self nb_hide( 4000 );
    }
}
