// The mixed deck. Persistent installations are created once by the server.
// Machines share their world model. Bets, decisions and scores are personal.
function nb_mixed_setup()
{
    level.nb_m_night = false;
    level.nb_m_outage = false;
    level.nb_m_gate_pair = 0;
    level.nb_m_found = [];
    level.nb_m_total = 0;
    level thread nb_m_watch_players();
}

function nb_mixed( id, epoch )
{
    switch ( id )
    {
        case 1:
            level.nb_m_night = !level.nb_m_night;
            nb_m_light();
            if ( level.nb_m_night )
                IPrintLn( "^5Night shift" );
            else
                IPrintLn( "^3Day shift" );
            break;
        case 2:
            // This slot deliberately consumes one draw without an effect.
            break;
        case 3:
            nb_m_install( "M03A", "Flush  /  1A", ( -454, -130, 46 ), "nb_m_flush", 0 );
            nb_m_install( "M03B", "Flush  /  1B", ( 582, 201, 46 ), "nb_m_flush", 90 );
            nb_m_install( "M03C", "Flush  /  2A", ( -349, -64, 238 ), "nb_m_flush", 0 );
            nb_m_install( "M03D", "Flush  /  2B", ( 581, 259, 238 ), "nb_m_flush", 90 );
            break;
        case 4:
            nb_m_install( "M04", "Spin for 250  /  777 pays 10000", ( -414, -290, 42 ), "nb_m_slot", 180 );
            break;
        case 5:
            level thread nb_m_buzzer();
            break;
        case 6:
            nb_m_install( "M06", "Blackjack 500  /  Hit or crouch to stand", ( -436, 46, 48 ), "nb_m_blackjack", 0 );
            break;
        case 7:
            nb_m_install( "M07", "Predict next roll  /  2500" );
            break;
        case 8:
            level thread nb_m_flood();
            break;
        case 9:
            level.nb_m_rain = true;
            level thread nb_m_rainfall( 0 );
            level thread nb_m_rainfall( 0.25 );
            nb_m_light();
            break;
        case 10:
            nb_m_shelves();
            break;
        case 11:
            nb_m_redecorate();
            break;
        case 12:
            trader = nb_m_install( "M12", "Trade held gun  /  Crouch for quote", ( -454, -198, 0 ), "nb_m_worker", 180 );
            trader.nb_focus = trader.origin + ( 0, 0, 43 );
            break;
        case 13:
            level thread nb_m_sway( epoch );
            break;
        case 14:
            level thread nb_m_worker();
            break;
        case 15:
            nb_m_install( "M15", "Start treadmill  /  Run to level up", ( -212, -191, 12 ), "nb_m_treadmill", 0 );
            break;
        case 16:
            nb_m_install( "M16", "Duel for a revolver  /  Miss and go down" );
            break;
        case 17:
            level.nb_m_friendly = epoch;
            IPrintLn( "^1Friendly fire  /  Watch your aim" );
            break;
        case 18:
            level thread nb_m_coin( epoch );
            break;
        case 19:
            level thread nb_m_skate( epoch );
            break;
        case 20:
            level.nb_m_metal = true;
            nb_m_install( "M20", "Forge silver armor  /  4 ingots", ( -22, -385, 70 ), "nb_m_forge", 0 );
            break;
        case 21:
            level.nb_clear_lava = true;
            level thread nb_m_desert();
            break;
        case 22:
            nb_m_install( "M22", "Pass line 750  /  Free automatic rerolls", ( -144, 150, 48 ), "nb_m_craps", 180 );
            break;
        case 23:
            nb_m_party();
            break;
        case 24:
            nb_m_install( "M24", "Swap held gun for a random one  /  3500" );
            break;
        case 25:
            level thread nb_m_show( epoch );
            break;
        case 26:
            nb_m_install( "M26", "Brew a turbo shot  /  2000", ( -265, -296, 68 ), "nb_m_booster", 90 );
            break;
        case 27:
            album = nb_m_install( "M27", "Open selected pack  /  Melee to change price", ( -393, -133, 62 ), "nb_m_album", 0 );
            level thread nb_m_choose_pack( album );
            break;
        case 28:
            level thread nb_m_gates();
            break;
    }
}

function nb_mixed_kill( person, headshot )
{
    // Provide a renewable source in long games even if no other shop rolls.
    if ( !headshot || !IsDefined( person ) || !IsDefined( level.nb_m_metal ) )
        return;
    if ( !IsDefined( person.nb_m_heads ) )
        person.nb_m_heads = 0;
    person.nb_m_heads++;
    if ( person.nb_m_heads % 30 == 0 )
        person nb_m_silver();
}

function nb_m_install( key, title, position, model, yaw )
{
    machine = nb_station( key, title, position );
    if ( IsDefined( position ) )
        machine.nb_focus = position;
    if ( IsDefined( model ) )
    {
        machine SetModel( model );
        machine NotSolid();
        machine.angles = ( 0, yaw, 0 );
    }
    machine thread nb_m_listen( key );
    return machine;
}

function nb_m_listen( key )
{
    level endon( "end_game" );
    self endon( "nb_finished" );
    while ( true )
    {
        self waittill( "nb_use", customer );
        if ( !zm_utility::is_player_valid( customer ) || IsDefined( customer.nb_m_busy ) )
            continue;
        if ( ( level.nb_m_outage || ( IsDefined( level.nb_power_out ) && level.nb_power_out ) ) &&
             ( key == "M04" || key == "M07" || key == "M24" || key == "M26" ) )
        {
            customer IPrintLn( "^1No power  /  Wait for the lights" );
            continue;
        }
        customer thread nb_m_use( self, key );
    }
}

function nb_m_use( machine, key )
{
    level endon( "end_game" );
    self endon( "disconnect" );
    self.nb_m_busy = true;
    switch ( key )
    {
        case "M03A":
        case "M03B":
        case "M03C":
        case "M03D":
            self nb_m_flush( machine, key );
            break;
        case "M04":
            self nb_m_slots();
            break;
        case "M06":
            self nb_m_blackjack();
            break;
        case "M07":
            self nb_m_predict();
            break;
        case "M12":
            self nb_m_trade();
            break;
        case "M15":
            self nb_m_start_run( machine );
            break;
        case "M16":
            self nb_m_duel();
            break;
        case "M20":
            self nb_m_forge();
            break;
        case "M22":
            self nb_m_dice();
            break;
        case "M24":
            self nb_m_case();
            break;
        case "M26":
            self nb_m_brew();
            break;
        case "M27":
            self nb_m_pack( machine );
            break;
    }
    self.nb_m_busy = undefined;
}

// Reuse a private score strip with numeric channels. Replacing changing
// totals with SetText would spend a new network string for each combination.
function nb_m_panel( x, y, size, layer )
{
    item = NewClientHudElem( self );
    item.horzAlign = "center";
    item.vertAlign = "middle";
    item.alignX = "center";
    item.alignY = "middle";
    item.x = x;
    item.y = y;
    item.font = "default";
    item.fontScale = size;
    item.sort = layer;
    item.foreground = true;
    item.archived = false;
    item.hideWhenInMenu = true;
    item.alpha = 0;
    return item;
}

function nb_m_read( title, a, b, c )
{
    if ( !IsDefined( self.nb_m_strip ) )
    {
        row = [];
        row[0] = self nb_m_panel( 0, 120, 1, 7 );
        row[0] SetShader( "white", 258, 44 );
        row[0].color = ( 0.025, 0.04, 0.07 );
        row[1] = self nb_m_panel( 0, 109, 1.15, 8 );
        for ( i = 0; i < 3; i++ )
        {
            row[i + 2] = self nb_m_panel( ( i - 1 ) * 76, 129, 1.7, 8 );
            row[i + 2].color = ( 0.98, 0.8, 0.29 );
        }
        self.nb_m_strip = row;
    }
    row = self.nb_m_strip;
    row[0].alpha = 0.87;
    row[1] SetText( title );
    row[1].alpha = 1;
    row[2] SetValue( a );
    row[3] SetValue( b );
    row[4] SetValue( c );
    for ( i = 2; i < 5; i++ )
        row[i].alpha = 1;
    self notify( "nb_m_refresh" );
    self thread nb_m_hide_panel();
}

function nb_m_hide_panel()
{
    self endon( "disconnect" );
    self endon( "nb_m_refresh" );
    wait 4;
    foreach ( item in self.nb_m_strip )
        item.alpha = 0;
}

// A single low-contrast filter combines the weather and hour. A blackout
// temporarily overrides the hour. Restoring it preserves a later day roll.
function nb_m_light()
{
    if ( !IsDefined( level.nb_m_sky ) )
    {
        layer = NewHudElem();
        layer.horzAlign = "center";
        layer.vertAlign = "middle";
        layer.alignX = "center";
        layer.alignY = "middle";
        layer.x = 0;
        layer.y = 0;
        layer.sort = -20;
        layer.foreground = false;
        layer.archived = false;
        layer.hideWhenInMenu = true;
        layer SetShader( "white", 1000, 600 );
        layer.alpha = 0;
        level.nb_m_sky = layer;
    }
    sky = level.nb_m_sky;
    sky FadeOverTime( 1.5 );
    if ( level.nb_m_outage )
    {
        sky.color = ( 0.005, 0.012, 0.03 );
        sky.alpha = 0.63;
    }
    else if ( IsDefined( level.nb_m_dance ) )
    {
        sky.color = ( 0.04, 0.015, 0.31 );
        sky.alpha = 0.41;
    }
    else if ( level.nb_m_night )
    {
        sky.color = ( 0.012, 0.025, 0.09 );
        sky.alpha = 0.45;
    }
    else if ( IsDefined( level.nb_m_rain ) )
    {
        sky.color = ( 0.12, 0.21, 0.33 );
        sky.alpha = 0.14;
    }
    else
        sky.alpha = 0;
}

function nb_m_flush( machine, key )
{
    if ( !IsDefined( self.nb_m_flushes ) )
    {
        self.nb_m_flushes = [];
        self.nb_m_flushed = 0;
    }
    if ( !IsDefined( self.nb_m_flushes[key] ) )
    {
        self.nb_m_flushes[key] = true;
        self.nb_m_flushed++;
        if ( self.nb_m_flushed == 4 )
            self nb_m_silver();
        else
            self IPrintLn( "^5Drains checked  " + self.nb_m_flushed + " / 4" );
    }
    machine PlaySound( "zmb_perks_power_on" );
    level thread nb_m_spin_drain( machine.origin );
}

function nb_m_spin_drain( position )
{
    level endon( "end_game" );
    coin = nb_prop( position + ( 0, 0, 5 ), "nb_token_blue", true );
    coin RotateYaw( 540, 0.85 );
    coin MoveTo( position - ( 0, 0, 23 ), 0.85, 0.35, 0 );
    wait 0.92;
    coin nb_retire();
}

function nb_m_payout( a, b, c )
{
    if ( a == 7 && b == 7 && c == 7 )
        return 10000;
    if ( a == b && b == c )
        return 1500;
    if ( a == b || b == c || c == a )
        return 400;
    return 0;
}

function nb_m_slots()
{
    if ( !self nb_charge( 250 ) )
        return;
    // The reels slow and lock from left to right.
    for ( i = 0; i < 10; i++ )
    {
        if ( i < 6 )
            a = RandomInt( 10 );
        if ( i < 8 )
            b = RandomInt( 10 );
        c = RandomInt( 10 );
        self nb_m_read( "LAUNDRY    /    PAIR   400     TRIPLE   1500     777   10000", a, b, c );
        wait( 0.05 + i * 0.011 );
    }
    pay = nb_m_payout( a, b, c );
    if ( pay )
    {
        self nb_award( pay );
        self IPrintLn( "^3Spin paid  +" + pay );
    }
    else
        self IPrintLn( "^1No match" );
}

function nb_m_deal( hand )
{
    rank = RandomInt( 13 ) + 1;
    if ( rank == 1 )
    {
        hand.soft++;
        hand.total += 11;
    }
    else
        hand.total += Int( Min( rank, 10 ) );
    hand.count++;
    if ( hand.total > 21 && hand.soft > 0 )
    {
        hand.total -= 10;
        hand.soft--;
    }
}

function nb_m_hand()
{
    hand = SpawnStruct();
    hand.total = 0;
    hand.soft = 0;
    hand.count = 0;
    nb_m_deal( hand );
    return hand;
}

function nb_m_blackjack()
{
    if ( !IsDefined( self.nb_m_cards ) )
    {
        if ( !self nb_charge( 500 ) )
            return;
        self.nb_m_cards = nb_m_hand();
        nb_m_deal( self.nb_m_cards );
        self.nb_m_dealer = nb_m_hand();
        stand = false;
    }
    else
    {
        stand = self GetStance() != "stand";
        if ( !stand )
            nb_m_deal( self.nb_m_cards );
    }
    player_hand = self.nb_m_cards;
    dealer = self.nb_m_dealer;
    if ( !stand && player_hand.total < 21 )
    {
        self nb_m_read( "YOU              HIT   /   CROUCH TO STAND              DEALER", player_hand.total, 21, dealer.total );
        return;
    }
    // The house stands on soft seventeen. A two-card 21 outranks a drawn 21.
    if ( player_hand.total <= 21 )
    {
        while ( dealer.total < 17 )
            nb_m_deal( dealer );
    }
    natural = player_hand.total == 21 && player_hand.count == 2;
    house_natural = dealer.total == 21 && dealer.count == 2;
    pay = 0;
    if ( natural && !house_natural )
        pay = 1250;
    else if ( player_hand.total <= 21 && !house_natural && ( dealer.total > 21 || player_hand.total > dealer.total ) )
        pay = 1000;
    else if ( player_hand.total == dealer.total && natural == house_natural )
        pay = 500;
    if ( pay )
        self nb_award( pay );
    self nb_m_read( "YOU                       PAID                       DEALER", player_hand.total, pay, dealer.total );
    self.nb_m_cards = undefined;
    self.nb_m_dealer = undefined;
}

function nb_m_predict()
{
    if ( level.nb_red_until > level.round_number || level.nb_forecast != -1 )
    {
        self IPrintLn( "^3Forecast locked  /  Draw already influenced" );
        return;
    }
    // Use the dealer's eligible pool and ticket weights. During intermission
    // the completed round has already moved from current to previous.
    previous = level.nb_previous;
    if ( level.nb_epoch )
        previous = level.nb_current;
    chosen = [];
    pick = nb_pick( level.round_number + 1, nb_players().size, chosen, -1, previous );
    if ( !IsDefined( pick ) || !self nb_charge( 2500 ) )
        return;
    level.nb_forecast = pick.tier;
    if ( pick.tier == 1 )
        IPrintLn( "^5Forecast  /  Mixed next round" );
    else
        IPrintLn( "^1Forecast  /  Bad next round" );
}

// Use one firing listener per connected player, shared between the noisy
// speaker, shootout and friendly-fire wave. Joining mid-effect works too.
function nb_m_watch_players()
{
    level endon( "end_game" );
    while ( true )
    {
        foreach ( person in GetPlayers() )
        {
            if ( !IsDefined( person.nb_m_listening ) )
            {
                person.nb_m_listening = true;
                person thread nb_m_shots();
                person thread nb_b_grenades();
            }
        }
        wait 0.5;
    }
}

function nb_m_sight( from, direction, target, radius )
{
    delta = target - from;
    along = direction[0] * delta[0] + direction[1] * delta[1] + direction[2] * delta[2];
    if ( along < 0 || Distance( from + direction * along, target ) > radius )
        return false;
    trace = BulletTrace( from, target, false, self );
    return trace["fraction"] == 1;
}

function nb_m_shots()
{
    level endon( "end_game" );
    self endon( "disconnect" );
    while ( true )
    {
        self waittill( "weapon_fired", gun );
        friendly = level.nb_epoch && IsDefined( level.nb_m_friendly ) && level.nb_m_friendly == level.nb_epoch;
        if ( !friendly && !IsDefined( level.nb_bomb ) && !IsDefined( self.nb_m_target ) && !IsDefined( level.nb_m_speaker ) )
            continue;
        if ( !zm_utility::is_player_valid( self ) || !IsDefined( gun ) )
            continue;
        eye = self GetEye();
        direction = AnglesToForward( self GetPlayerAngles() );
        if ( IsDefined( level.nb_bomb ) )
            self nb_b_shot( eye, direction );
        if ( IsDefined( level.nb_m_speaker ) && self nb_m_sight( eye, direction, level.nb_m_speaker.origin, 12 ) )
        {
            speaker = level.nb_m_speaker;
            level.nb_m_speaker = undefined;
            speaker PlaySound( "break_metal_bar" );
            speaker nb_retire();
            IPrintLn( "^2Silence at last" );
        }
        if ( IsDefined( self.nb_m_target ) && self nb_m_sight( eye, direction, self.nb_m_target.origin, 15 ) )
            self.nb_m_hit = true;
        if ( !friendly )
            continue;
        shot = BulletTrace( eye, eye + direction * 3200, true, self );
        victim = shot["entity"];
        if ( !IsDefined( victim ) || !IsPlayer( victim ) || victim == self || !zm_utility::is_player_valid( victim ) )
            continue;
        damage = 35;
        if ( Distance( shot["position"], victim GetEye() ) <= 14 )
            damage *= 2;
        victim nb_hurt( damage );
    }
}

function nb_m_buzzer()
{
    level endon( "end_game" );
    if ( IsDefined( level.nb_m_speaker ) )
        return;
    speaker = nb_prop( ( -258, -128, 16 ), "nb_m_speaker", true );
    speaker.angles = ( 0, 90, 0 );
    level.nb_m_speaker = speaker;
    IPrintLn( "^3Find and shoot the buzzing speaker in 1A" );
    while ( IsDefined( level.nb_m_speaker ) )
    {
        level.nb_m_speaker PlaySound( "door_deny" );
        wait 3.4;
    }
}

// Rain runs outside the apartment windows. The flood raises one translucent
// water surface across the ground floor. Stairs and upper units stay usable.
function nb_m_rainfall( delay )
{
    level endon( "end_game" );
    if ( delay > 0 )
        wait( delay );
    top = ( -47, 217, -5 );
    sheet = nb_prop( top, "nb_m_rain", true );
    if ( delay > 0 )
        sheet.angles = ( 0, 180, 0 );
    while ( true )
    {
        sheet.origin = top;
        sheet MoveTo( top - ( 0, 0, 107 ), 0.5 );
        sheet waittill( "movedone" );
    }
}

function nb_m_flood()
{
    level endon( "end_game" );
    if ( IsDefined( level.nb_m_flood ) || !IsDefined( level.nb_m_rain ) )
        return;
    level.nb_m_flood = true;
    start = GetTime();
    sheet = nb_prop( ( 65, -54, 1.3 ), "nb_m_water", true );
    sheet MoveTo( ( 65, -54, 36 ), 55 );
    while ( GetTime() - start < 180000 )
    {
        elapsed = GetTime() - start;
        if ( elapsed >= 55000 && !level.nb_m_outage )
        {
            level.nb_m_outage = true;
            nb_m_light();
            IPrintLn( "^1Flood outage  /  Electronic games offline" );
            sheet PlaySound( "break_metal_bar" );
        }
        if ( elapsed >= 165000 && !IsDefined( sheet.nb_m_draining ) )
        {
            sheet.nb_m_draining = true;
            sheet MoveTo( ( 65, -54, 1.3 ), 14 );
        }
        foreach ( person in nb_players() )
        {
            speed = 1.0;
            if ( person.origin[2] + 12 < sheet.origin[2] && !person nb_m_armored() )
                speed = 0.76;
            person nb_speed( "m8", speed, true );
        }
        wait 0.5;
    }
    sheet nb_retire();
    foreach ( person in GetPlayers() )
        person nb_speed( "m8", 1.0, true );
    level.nb_m_outage = false;
    level.nb_m_flood = undefined;
    nb_m_light();
    IPrintLn( "^5Ground floor drained" );
}

function nb_m_scenery( position, model, yaw )
{
    prop = nb_prop( position, model, true );
    prop.angles = ( 0, yaw, 0 );
    return prop;
}

function nb_m_shelves()
{
    nb_m_scenery( ( -106, -83, 46 ), "nb_m_shelf", 270 );
    nb_m_scenery( ( -167, -383, 54 ), "nb_m_shelf", 90 );
    nb_m_scenery( ( 256, 438, 54 ), "nb_m_shelf", 0 );
    nb_m_scenery( ( -98, -266, 243 ), "nb_m_shelf", 270 );
    nb_m_scenery( ( 391, 96, 231 ), "nb_m_shelf", 270 );
}

function nb_m_redecorate()
{
    level.nb_clear_lava = true;
    nb_m_scenery( ( -196, -211, 2.5 ), "nb_m_rug", 90 );
    nb_m_scenery( ( -229, -444, 2.5 ), "nb_m_rug", 0 );
    nb_m_scenery( ( -207, -230, 194.5 ), "nb_m_rug", 90 );
    nb_m_scenery( ( 304, 132, 2.5 ), "nb_m_rug", 0 );
    nb_m_scenery( ( 312, 129, 194.5 ), "nb_m_rug", 0 );
    nb_m_scenery( ( 165, -514, 2.5 ), "nb_m_rug", 90 );
}

// Quotes and actual exchanges use the same lookup. Leave upgraded weapons,
// equipment and quest items alone. Handing in a Ray Gun also earns silver.
function nb_m_trade()
{
    gun = self GetCurrentWeapon();
    if ( !IsDefined( gun ) || !IsDefined( gun.name ) )
        return;
    switch ( gun.name )
    {
        case "pistol_standard":
            offer = "shotgun_pump";
            quote = "MR6 for KRM";
            break;
        case "shotgun_pump":
            offer = "smg_versatile";
            quote = "KRM for Kuda";
            break;
        case "smg_versatile":
            offer = "ar_standard";
            quote = "Kuda for KN";
            break;
        case "ar_standard":
            offer = "ray_gun";
            quote = "KN for Ray Gun";
            break;
        case "ray_gun":
            offer = "pistol_standard";
            quote = "Ray Gun for MR6 and silver";
            break;
        case "ar_damage":
            offer = "shotgun_precision";
            quote = "Sheiva for Argus";
            break;
        case "shotgun_precision":
            offer = "pistol_standard";
            quote = "Argus for MR6";
            break;
        case "ar_accurate":
            offer = "lmg_light";
            quote = "ICR for BRM";
            break;
        case "smg_burst":
            offer = "ar_accurate";
            quote = "Pharo for ICR";
            break;
        case "lmg_light":
            offer = "sniper_powerbolt";
            quote = "BRM for Locus";
            break;
        default:
            self IPrintLn( "^3No offer  /  Try a plain MR6, Kuda or KN" );
            return;
    }
    if ( self GetStance() != "stand" )
    {
        self IPrintLn( "^5Offer  /  " + quote );
        return;
    }
    silver = gun.name == "ray_gun";
    if ( self nb_exchange( offer, true ) )
    {
        if ( silver )
            self nb_m_silver();
        self IPrintLn( "^2Traded  /  " + quote );
    }
    else
        self IPrintLn( "^3Trade unavailable  /  Check other weapon" );
}

function nb_m_sway( epoch )
{
    level endon( "nb_round_over" );
    level endon( "end_game" );
    while ( level.nb_epoch == epoch )
    {
        foreach ( person in nb_players() )
        {
            angles = person GetPlayerAngles();
            pitch = Max( -77, Min( 77, angles[0] + RandomInt( 7 ) - 3 ) );
            person SetPlayerAngles( ( pitch, angles[1] + RandomInt( 13 ) - 6, 0 ) );
            person nb_speed( "m13", 0.75 + RandomInt( 7 ) * 0.1 );
        }
        wait 1.35;
    }
}

function nb_m_near( spot, radius )
{
    if ( Abs( self.origin[2] - spot[2] ) > 60 || Distance2D( self.origin, spot ) > radius )
        return false;
    trace = BulletTrace( self GetEye(), spot + ( 0, 0, 30 ), false, self );
    return trace["fraction"] == 1;
}

function nb_m_worker()
{
    level endon( "end_game" );
    stops = [];
    stops[0] = ( -229, -153, 0 );
    stops[1] = ( -327, -277, 0 );
    stops[2] = ( -209, -244, 0 );
    stops[3] = ( -397, -167, 0 );
    stops[4] = ( -236, 44, 0 );
    stops[5] = ( -312, 22, 0 );
    bot = nb_prop( stops[0], "nb_m_worker", true );
    for ( i = 0; ; i = ( i + 1 ) % stops.size )
    {
        bot.origin = stops[i];
        bot.angles = ( 0, 90 * ( i % 4 ), 0 );
        until = GetTime() + 60000;
        while ( GetTime() < until )
        {
            foreach ( person in nb_players() )
            {
                if ( !person nb_m_near( bot.origin, 32 ) || person GetStance() != "stand" )
                    continue;
                // A soft player-only obstruction avoids trapping the AI.
                delta = person.origin - bot.origin;
                length = Max( 1, Distance2D( person.origin, bot.origin ) );
                velocity = person GetVelocity();
                person SetVelocity( ( delta[0] * 163 / length, delta[1] * 163 / length, velocity[2] ) );
                if ( !IsDefined( person.nb_m_last_bump ) || GetTime() - person.nb_m_last_bump > 5000 )
                {
                    person.nb_m_last_bump = GetTime();
                    person IPrintLn( "^3Maintenance  /  Please crouch past the wet paint" );
                }
            }
            wait 0.1;
        }
    }
}

function nb_m_start_run( machine )
{
    if ( !IsDefined( self.nb_m_training ) )
    {
        self.nb_m_training = 0;
        self.nb_m_fitness = 0;
    }
    if ( self.nb_m_fitness >= 5 )
    {
        self IPrintLn( "^2Athletics maxed" );
        return;
    }
    if ( !IsDefined( self.nb_m_running ) )
    {
        self.nb_m_running = true;
        self thread nb_m_run( machine );
    }
}

function nb_m_run( machine )
{
    self endon( "disconnect" );
    level endon( "end_game" );
    self IPrintLn( "^5Run on the belt  /  Step off to pause" );
    grace = GetTime() + 4000;
    while ( zm_utility::is_player_valid( self ) && self.nb_m_fitness < 5 )
    {
        delta = self.origin - machine.origin;
        if ( Abs( delta[0] ) > 23 || Abs( delta[1] ) > 38 || Abs( delta[2] ) > 30 )
        {
            if ( GetTime() >= grace )
                break;
        }
        else
        {
            grace = GetTime() + 400;
            velocity = self GetVelocity();
            if ( Distance2D( velocity, ( 0, 0, 0 ) ) > 43 && self GetStance() == "stand" )
            {
                self.nb_m_training++;
                self SetVelocity( ( velocity[0] * 0.15, velocity[1] * 0.15, velocity[2] ) );
                if ( self.nb_m_training == 20 )
                {
                    self.nb_m_training = 0;
                    self.nb_m_fitness++;
                    self nb_speed( "m15", 1.0 + 0.05 * self.nb_m_fitness, true );
                    self IPrintLn( "^2Athletics  " + self.nb_m_fitness + " / 5" );
                }
            }
        }
        wait 0.1;
    }
    self.nb_m_running = undefined;
}

// Pick a real sight line from the player's position. Walls, doors and floor
// changes limit candidate distance. No scripted teleports through locked zones.
function nb_m_duel()
{
    if ( !IsDefined( self.nb_m_confirm ) || GetTime() > self.nb_m_confirm )
    {
        self.nb_m_confirm = GetTime() + 6500;
        self IPrintLn( "^1Lethal duel  /  Use again to accept" );
        return;
    }
    self.nb_m_confirm = undefined;
    self IPrintLn( "^3In five seconds find and shoot the red target" );
    wait 5;
    if ( !zm_utility::is_player_valid( self ) )
        return;
    eye = self GetEye();
    angles = self GetPlayerAngles();
    side = 1;
    if ( RandomInt( 2 ) )
        side = -1;
    best = 0;
    for ( i = 0; i < 10; i++ )
    {
        yaw = angles[1] + side * ( 20 + 16 * i );
        direction = AnglesToForward( ( 0, yaw, 0 ) );
        trace = BulletTrace( eye, eye + direction * 244, false, self );
        room = trace["fraction"] * 244 - 20;
        if ( room > best )
        {
            best = room;
            spot = eye + direction * room;
            facing = yaw - 90;
        }
        if ( best > 122 )
            break;
        side *= -1;
    }
    if ( best < 50 )
    {
        self IPrintLn( "^3No clear shot  /  Try from open space" );
        return;
    }
    target = nb_m_scenery( spot, "nb_m_target", facing );
    level thread nb_m_target_expire( target );
    self.nb_m_target = target;
    self.nb_m_hit = false;
    self PlayLocalSound( "zmb_perks_packa_ready" );
    self IPrintLnBold( "^3DRAW" );
    until = GetTime() + 3000;
    while ( GetTime() < until && !self.nb_m_hit && zm_utility::is_player_valid( self ) )
        wait 0.05;
    self.nb_m_target = undefined;
    if ( IsDefined( target ) )
        target nb_retire();
    if ( !zm_utility::is_player_valid( self ) )
        return;
    if ( !self.nb_m_hit )
    {
        self nb_hurt( 99999 );
        return;
    }
    if ( self nb_exchange( "pistol_revolver38" ) )
        self IPrintLn( "^3Draw won  /  Revolver" );
    else
    {
        self nb_award( 5000 );
        self IPrintLn( "^3Draw won  /  Weapon unavailable, +5000" );
    }
}

function nb_m_target_expire( target )
{
    // A challenger can disconnect while the target is in flight.
    level endon( "end_game" );
    wait 3.5;
    if ( IsDefined( target ) )
        target nb_retire();
}

function nb_m_coin( epoch )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    while ( level.nb_epoch == epoch )
    {
        win = RandomInt( 2 );
        foreach ( person in nb_players() )
        {
            if ( win )
                person nb_award( 100 );
            else
                person nb_charge( Int( Min( person.score, 100 ) ) );
        }
        if ( win )
            IPrintLn( "^2Heads  +100 each" );
        else
            IPrintLn( "^1Tails  /  Lost up to 100 each" );
        wait 10;
    }
}

function nb_m_skate( epoch )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    if ( !IsDefined( level.nb_m_flood ) )
        nb_prop( ( 65, -54, 2 ), "nb_m_water" );
    while ( level.nb_epoch == epoch )
    {
        foreach ( person in nb_players() )
        {
            person nb_speed( "m19", 1.55 );
            velocity = person GetVelocity();
            planar = ( velocity[0], velocity[1], 0 );
            // Preserve some momentum after releasing forward. Crouch brakes
            // immediately. Never carry velocity between waves or into a jump.
            if ( Abs( velocity[2] ) > 2 || person GetStance() != "stand" )
                planar = ( 0, 0, 0 );
            else if ( IsDefined( person.nb_m_skating ) && person.nb_m_skating == epoch )
            {
                carry = person.nb_m_glide * 0.87;
                if ( Distance2D( planar, ( 0, 0, 0 ) ) < Distance2D( carry, ( 0, 0, 0 ) ) )
                {
                    planar = carry * 0.86 + planar * 0.14;
                    person SetVelocity( planar + ( 0, 0, velocity[2] ) );
                }
            }
            person.nb_m_glide = planar;
            person.nb_m_skating = epoch;
        }
        wait 0.08;
    }
}

function nb_m_silver()
{
    if ( !IsDefined( self.nb_m_ingots ) )
        self.nb_m_ingots = 0;
    self.nb_m_ingots++;
    self IPrintLn( "^5Silver  /  " + self.nb_m_ingots + " ingots" );
}

function nb_m_armored()
{
    return IsDefined( self.nb_item ) && self.nb_item == "M20";
}

function nb_m_forge()
{
    if ( !IsDefined( self.nb_m_sample ) )
    {
        self.nb_m_sample = true;
        self nb_m_silver();
    }
    if ( !IsDefined( self.nb_m_made ) )
    {
        if ( self.nb_m_ingots < 4 )
        {
            self IPrintLn( "^3Need four ingots  /  Earn one every 30 headshots" );
            return;
        }
        self.nb_m_ingots -= 4;
        self.nb_m_made = true;
    }
    self nb_equip( "M20" );
    self IPrintLn( "^5Silver armor  /  70 percent resistance" );
}

function nb_m_desert()
{
    level endon( "end_game" );
    nb_prop( ( 65, -54, 1.15 ), "nb_m_sand", true );
    spikes = [];
    spikes[0] = ( -8, 236, 193 );
    spikes[1] = ( -176, -180, 1 );
    spikes[2] = ( -236, -468, 1 );
    spikes[3] = ( 380, -372, 1 );
    spikes[4] = ( 140, 99, 1 );
    spikes[5] = ( 310, 199, 1 );
    spikes[6] = ( -280, -212, 193 );
    spikes[7] = ( 296, 120, 193 );
    foreach ( position in spikes )
        nb_m_scenery( position, "nb_m_cactus", RandomInt( 4 ) * 90 );
    while ( true )
    {
        foreach ( person in nb_players() )
        {
            if ( IsDefined( person.nb_m_pricked ) && GetTime() - person.nb_m_pricked < 900 )
                continue;
            foreach ( position in spikes )
            {
                if ( person nb_m_near( position, 25 ) )
                {
                    person.nb_m_pricked = GetTime();
                    person nb_hurt( 55 );
                    break;
                }
            }
        }
        wait 0.15;
    }
}

// Pass-line craps. An unresolved point is personal, and every subsequent
// throw on this wager is free. Only a seven can lose after the come-out.
function nb_m_dice_result( point, total )
{
    if ( point == 0 )
    {
        if ( total == 7 || total == 11 )
            return 1;
        if ( total == 2 || total == 3 || total == 12 )
            return -1;
    }
    else
    {
        if ( total == point )
            return 1;
        if ( total == 7 )
            return -1;
    }
    return 0;
}

function nb_m_dice()
{
    if ( IsDefined( self.nb_m_wager ) || !self nb_charge( 750 ) )
        return;
    self.nb_m_wager = true;
    self thread nb_m_throw();
}

function nb_m_throw()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    point = 0;
    while ( true )
    {
        left = 1 + RandomInt( 6 );
        right = 1 + RandomInt( 6 );
        total = left + right;
        outcome = nb_m_dice_result( point, total );
        if ( outcome )
            break;
        if ( !point )
            point = total;
        self nb_m_read( "DIE                       POINT                       DIE", left, point, right );
        wait 1.2;
    }
    self.nb_m_wager = undefined;
    if ( outcome == 1 )
    {
        self nb_award( 1500 );
        self nb_m_read( "WIN                       +1500                       WIN", left, total, right );
    }
    else
        self nb_m_read( "DIE                       LOST                       DIE", left, total, right );
}

function nb_m_party()
{
    nb_m_scenery( ( -164, -112, 100 ), "nb_m_balloons", 0 );
    nb_m_scenery( ( -392, 44, 93 ), "nb_m_balloons", 170 );
    nb_m_scenery( ( -195, -391, 105 ), "nb_m_balloons", 80 );
    nb_m_scenery( ( 38, -497, 102 ), "nb_m_balloons", 230 );
    nb_m_scenery( ( -206, 258, 115 ), "nb_m_balloons", 0 );
    nb_m_scenery( ( 254, 154, 96 ), "nb_m_balloons", 180 );
    nb_m_scenery( ( -136, -86, 289 ), "nb_m_balloons", 265 );
    nb_m_scenery( ( 347, 180, 289 ), "nb_m_balloons", 300 );
}

function nb_m_case()
{
    if ( !self nb_charge( 3500 ) )
        return;
    draw = RandomInt( 100 );
    if ( draw < 6 )
    {
        tier = "^3Gold";
        gun = "ray_gun";
        if ( RandomInt( 2 ) )
            gun = "tesla_gun";
    }
    else if ( draw < 30 )
    {
        tier = "^5Rare";
        gun = "lmg_heavy";
        if ( RandomInt( 2 ) )
            gun = "shotgun_fullauto";
    }
    else
    {
        tier = "Common";
        options = [];
        options[0] = "smg_versatile";
        options[1] = "ar_accurate";
        options[2] = "shotgun_pump";
        options[3] = "ar_standard";
        gun = options[RandomInt( options.size )];
    }
    if ( self nb_exchange( gun, true ) )
        self IPrintLn( tier + " exchange" );
    else
    {
        self nb_award( 3500 );
        self IPrintLn( "^3Cannot swap this weapon  /  Refunded" );
    }
}

function nb_m_show( epoch )
{
    level endon( "end_game" );
    level.nb_m_dance = epoch;
    nb_m_light();
    rows = [];
    rows[0] = ( -220, -93, 0 );
    rows[1] = ( -187, -155, 0 );
    rows[2] = ( -217, -241, 0 );
    rows[3] = ( -329, -197, 0 );
    rows[4] = ( -368, 18, 0 );
    rows[5] = ( -227, -401, 0 );
    rows[6] = ( 21, -460, 0 );
    rows[7] = ( -148, 259, 0 );
    rows[8] = ( 141, 112, 0 );
    rows[9] = ( 300, 220, 0 );
    rows[10] = ( 354, 242, 0 );
    rows[11] = ( -297, 68, 192 );
    rows[12] = ( -197, -247, 192 );
    rows[13] = ( 319, 141, 192 );
    rows[14] = ( 339, 242, 192 );
    foreach ( spot in rows )
    {
        group = nb_prop( spot, "nb_m_crowd" );
        group.angles = ( 0, RandomInt( 8 ) * 45, 0 );
        group thread nb_m_dance( spot );
    }
    level waittill( "nb_round_over" );
    level.nb_m_dance = undefined;
    nb_m_light();
}

function nb_m_dance( low )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    self endon( "nb_finished" );
    wait( 0.15 + RandomInt( 8 ) * 0.1 );
    while ( true )
    {
        self MoveTo( low + ( 0, 0, 11 ), 0.24, 0, 0.18 );
        self waittill( "movedone" );
        self MoveTo( low, 0.24, 0.18, 0 );
        self waittill( "movedone" );
        wait( 0.12 + RandomInt( 3 ) * 0.3 );
    }
}

// The coffee bar has one blender. Reserve it before waiting, and release
// by timestamp, so a disconnect during the brew cannot lock out the team.
function nb_m_brew()
{
    if ( IsDefined( level.nb_m_blender ) && GetTime() < level.nb_m_blender )
    {
        self IPrintLn( "^3Still blending" );
        return;
    }
    if ( !self nb_charge( 2000 ) )
        return;
    level.nb_m_blender = GetTime() + 3000;
    self IPrintLn( "^3Brewing  /  Ready in three seconds" );
    wait 3;
    if ( !zm_utility::is_player_valid( self ) )
    {
        self nb_award( 2000 );
        return;
    }
    if ( !IsDefined( self.nb_m_meter ) )
        self.nb_m_meter = 0;
    self.nb_m_meter += 20;
    self IPrintLn( "^3Caffeine  " + self.nb_m_meter + " / 100" );
    self.nb_m_last_cup = GetTime();
    if ( self.nb_m_meter == 100 )
    {
        self.nb_m_meter = 0;
        self.nb_m_dream = GetTime() + 30000;
    }
    if ( !IsDefined( self.nb_m_filter ) )
        self thread nb_m_rush();
}

function nb_m_rush()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    tint = self nb_m_panel( 0, 0, 1, -10 );
    tint.foreground = false;
    tint SetShader( "white", 1000, 600 );
    self.nb_m_filter = tint;
    colors = [];
    colors[0] = ( 0.13, 0.02, 0.33 );
    colors[1] = ( 0.04, 0.15, 0.33 );
    colors[2] = ( 0.03, 0.29, 0.27 );
    colors[3] = ( 0.29, 0.075, 0.18 );
    last = -1;
    step = 0;
    while ( GetTime() - self.nb_m_last_cup < 30000 && zm_utility::is_player_valid( self ) )
    {
        if ( last != self.nb_m_last_cup )
        {
            last = self.nb_m_last_cup;
            self nb_speed( "m26", 1.8, true );
            if ( !self nb_m_armored() )
            {
                tint.color = ( 0.055, 0.03, 0.10 );
                tint.alpha = 0.65;
            }
        }
        // On a fifth serving colors drift slowly and movement reverses
        // between a rush and a slump. Never flash white or disable input.
        if ( IsDefined( self.nb_m_dream ) && GetTime() < self.nb_m_dream )
        {
            if ( GetTime() - last >= 900 && step % 8 == 0 )
            {
                tint FadeOverTime( 1.8 );
                tint.color = colors[Int( step / 8 ) % 4];
                tint.alpha = 0.4;
                if ( step % 16 )
                    self nb_speed( "m26", 0.7, true );
                else
                    self nb_speed( "m26", 1.6, true );
            }
        }
        else if ( GetTime() - last >= 900 && tint.alpha > 0 )
        {
            tint FadeOverTime( 1.1 );
            tint.alpha = 0;
        }
        step++;
        wait 0.25;
    }
    self nb_speed( "m26", 1.0, true );
    tint Destroy();
    self.nb_m_filter = undefined;
}

// The tier belongs to the buyer. A shared display fills as the team finds
// each of fifteen cards, so two simultaneous draws never double a slot.
function nb_m_choose_pack( album )
{
    level endon( "end_game" );
    while ( IsDefined( album ) )
    {
        foreach ( person in nb_players() )
        {
            held = person MeleeButtonPressed();
            if ( held && !IsDefined( person.nb_m_swipe ) &&
                 Distance( person.origin, album.origin ) < 96 &&
                 person nb_m_sight( person GetEye(), AnglesToForward( person GetPlayerAngles() ), album.origin, 22 ) )
            {
                if ( !IsDefined( person.nb_m_pack_tier ) )
                    person.nb_m_pack_tier = 0;
                person.nb_m_pack_tier = ( person.nb_m_pack_tier + 1 ) % 3;
                person.nb_m_confirm_pack = undefined;
                if ( person.nb_m_pack_tier == 0 )
                    person IPrintLn( "^5Selected  /  Starter pack   750" );
                if ( person.nb_m_pack_tier == 1 )
                    person IPrintLn( "^5Selected  /  Rare pack   2000" );
                if ( person.nb_m_pack_tier == 2 )
                    person IPrintLn( "^3Selected  /  Collector pack   10000" );
                person.nb_m_swipe = true;
            }
            else if ( !held )
                person.nb_m_swipe = undefined;
        }
        wait 0.08;
    }
}

function nb_m_rarity( tier, draw )
{
    if ( tier == 2 )
    {
        if ( draw < 200 )
            return 4;
        if ( draw < 3900 )
            return 3;
        if ( draw < 9600 )
            return 2;
        return 1;
    }
    if ( tier == 1 )
    {
        if ( draw < 10 )
            return 4;
        if ( draw < 400 )
            return 3;
        if ( draw < 2200 )
            return 2;
        if ( draw < 7000 )
            return 1;
        return 0;
    }
    if ( draw < 1 )
        return 4;
    if ( draw < 41 )
        return 3;
    if ( draw < 451 )
        return 2;
    if ( draw < 2751 )
        return 1;
    return 0;
}

function nb_m_pack( album )
{
    if ( !IsDefined( self.nb_m_pack_tier ) )
        self.nb_m_pack_tier = 0;
    tier = self.nb_m_pack_tier;
    costs = [];
    costs[0] = 750;
    costs[1] = 2000;
    costs[2] = 10000;
    // Never debit a high-tier pack on a stale selection. A short window
    // lets the same player buy a run of packs after seeing the exact price.
    if ( !IsDefined( self.nb_m_confirm_pack ) || GetTime() >= self.nb_m_confirm_pack )
    {
        self.nb_m_confirm_pack = GetTime() + 6500;
        self IPrintLn( "^3Use again to buy for " + costs[tier] + "  /  Melee to switch" );
        return;
    }
    if ( !self nb_charge( costs[tier] ) )
        return;
    self.nb_m_confirm_pack = GetTime() + 6500;

    prizes = [];
    prizes[0] = 300;
    prizes[1] = 1000;
    prizes[2] = 3500;
    prizes[3] = 12000;
    prizes[4] = 100000;
    titles = [];
    titles[0] = "COMMON     /     PACK       PAID       ALBUM";
    titles[1] = "UNCOMMON     /     PACK       PAID       ALBUM";
    titles[2] = "RARE     /     PACK       PAID       ALBUM";
    titles[3] = "EPIC     /     PACK       PAID       ALBUM";
    titles[4] = "GRAIL     /     PACK       PAID       ALBUM";
    series = [];
    series[0] = "Courtyard";
    series[1] = "Skyline";
    series[2] = "After dark";
    rarity = nb_m_rarity( tier, RandomInt( 10000 ) );
    set_id = RandomInt( 3 );
    index = set_id * 5 + rarity;
    fresh = !IsDefined( level.nb_m_found[index] );
    if ( fresh )
    {
        level.nb_m_found[index] = true;
        level.nb_m_total++;
        self IPrintLn( "^3New  /  " + series[set_id] + "  " + ( rarity + 1 ) + " of 5" );
    }
    else
        self IPrintLn( "^5Duplicate  /  " + series[set_id] + "  " + ( rarity + 1 ) + " of 5" );
    self nb_award( prizes[rarity] );
    self nb_m_read( titles[rarity], costs[tier], prizes[rarity], level.nb_m_total );
    level thread nb_m_reveal( album.origin, fresh, rarity, set_id );
    wait 0.8;
}

function nb_m_reveal( point, fresh, rarity, set_id )
{
    level endon( "end_game" );
    card = nb_prop( point + ( 0, -9, -17 ), "nb_m_card", true );
    card MoveTo( point + ( 0, -15, 11 ), 0.4, 0, 0.32 );
    card RotateYaw( 360, 0.45 );
    wait 0.75;
    if ( fresh )
        card MoveTo( point + ( -16 + 8 * rarity, -3.25, -10 + 10 * set_id ), 0.35 );
    else
        card nb_retire();
}

// Two downstairs and two upstairs entrances alternate. Players can crawl
// underneath a closed gate. Bullets, AI and bought doors stay independent.
function nb_m_gates()
{
    level endon( "end_game" );
    while ( true )
    {
        if ( level.nb_epoch )
        {
            foreach ( person in nb_players() )
                person PlayLocalSound( "door_deny" );
            level.nb_m_gate_pair = 1 - level.nb_m_gate_pair;
            if ( level.nb_m_gate_pair )
            {
                IPrintLn( "^3Ground gates closing  /  Crouch to pass" );
                level thread nb_m_gate( level.nb_epoch, ( -220.5, 97.5, 0 ), 0, "nb_open_garden" );
                level thread nb_m_gate( level.nb_epoch, ( 193.5, 265.5, 0 ), 90, "nb_open_unit_1b" );
            }
            else
            {
                IPrintLn( "^3Upper gates closing  /  Crouch to pass" );
                level thread nb_m_gate( level.nb_epoch, ( -189, 184.5, 192 ), 0, "nb_open_unit_2a" );
                level thread nb_m_gate( level.nb_epoch, ( 193.5, 250.5, 192 ), 90, "nb_open_unit_2b" );
            }
            level waittill( "nb_round_over" );
            wait 0.1;
        }
        while ( !level.nb_epoch )
            wait 0.2;
    }
}

function nb_m_gate( epoch, point, yaw, purchase )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    wait 3;
    // The original door owns its use region until someone pays for it.
    while ( !level flag::get( purchase ) )
        wait 0.25;
    if ( level.nb_epoch != epoch )
        return;
    model = "nb_m_gate";
    reach = 57;
    if ( purchase == "nb_open_unit_2b" )
    {
        model = "nb_m_gate_short";
        reach = 42;
    }
    grate = nb_prop( point + ( 0, 0, 55 ), model );
    grate.angles = ( 0, yaw, 0 );
    grate MoveTo( point, 0.42 );
    grate PlaySound( "break_metal_bar" );
    while ( level.nb_epoch == epoch )
    {
        foreach ( person in nb_players() )
        {
            if ( person GetStance() != "stand" )
                continue;
            delta = person.origin - point;
            if ( Abs( delta[2] ) > 89 )
                continue;
            velocity = person GetVelocity();
            if ( yaw == 0 && Abs( delta[0] ) < reach && Abs( delta[1] ) < 20 )
            {
                push = 182;
                if ( delta[1] < 0 )
                    push = -182;
                person SetVelocity( ( velocity[0], push, velocity[2] ) );
            }
            if ( yaw == 90 && Abs( delta[1] ) < reach && Abs( delta[0] ) < 20 )
            {
                push = 182;
                if ( delta[0] < 0 )
                    push = -182;
                person SetVelocity( ( push, velocity[1], velocity[2] ) );
            }
        }
        wait 0.05;
    }
}
