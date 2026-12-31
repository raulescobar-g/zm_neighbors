// Persistent hazards keep one instance per match. New players get their own
// supplies and HUD. A broken circuit never locks anyone out of food or water.
function nb_b_meter( x, title )
{
    label = self nb_m_panel( x, -133, 0.94, 3 );
    label SetText( title );
    label.alpha = 1;
    meter = self nb_m_panel( x, -121, 1.16, 3 );
    meter.alpha = 1;
    return meter;
}

function nb_b_read( meter, amount, warn )
{
    meter SetValue( amount );
    if ( warn )
        meter.color = ( 1, 0.31, 0.19 );
    else
        meter.color = ( 0.73, 0.96, 1 );
}

function nb_b_pantry()
{
    level endon( "end_game" );
    food = nb_station( "B02F", "Food  /  1000" );
    food SetModel( "nb_pantry" );
    food thread nb_b_buy( true );
    water = nb_station( "B02W", "Water  /  500" );
    water SetModel( "nb_cooler" );
    water thread nb_b_buy( false );
    while ( true )
    {
        foreach ( person in nb_players() )
        {
            if ( !IsDefined( person.nb_food ) )
                person thread nb_b_rations();
        }
        wait 1;
    }
}

function nb_b_rations()
{
    level endon( "end_game" );
    self endon( "disconnect" );
    self.nb_food = 100;
    self.nb_water = 100;
    food = self nb_b_meter( -226, "FOOD" );
    water = self nb_b_meter( -186, "WATER" );
    tick = 0;
    while ( true )
    {
        nb_b_read( food, self.nb_food, self.nb_food <= 20 );
        nb_b_read( water, self.nb_water, self.nb_water <= 20 );
        wait 1;
        if ( !zm_utility::is_player_valid( self ) || !level.nb_epoch )
            continue;
        tick++;
        if ( tick % 5 == 0 )
            self.nb_food -= 2;
        if ( tick % 4 == 0 )
            self.nb_water -= 2;
        if ( self.nb_food <= 0 || self.nb_water <= 0 )
        {
            self IPrintLnBold( "^1Out of supplies" );
            self nb_hurt( 5000 );
            // Allow time to recover after revive.
            self.nb_food = 80;
            self.nb_water = 80;
        }
        else if ( ( tick % 5 == 0 && self.nb_food == 20 ) || ( tick % 4 == 0 && self.nb_water == 20 ) )
            self IPrintLnBold( "^3Refill food and water in 1A" );
    }
}

function nb_b_buy( food )
{
    level endon( "end_game" );
    self endon( "nb_finished" );
    while ( true )
    {
        self waittill( "nb_use", person );
        if ( !zm_utility::is_player_valid( person ) || !IsDefined( person.nb_food ) )
            continue;
        if ( ( food && person.nb_food == 100 ) || ( !food && person.nb_water == 100 ) )
        {
            person IPrintLn( "Already full" );
            continue;
        }
        if ( food && person nb_charge( 1000 ) )
            person.nb_food = 100;
        if ( !food && person nb_charge( 500 ) )
            person.nb_water = 100;
    }
}

function nb_b_climate()
{
    level endon( "end_game" );
    dial = nb_station( "B11", "Heat  /  Crouch to cool  /  250" );
    dial SetModel( "nb_dial" );
    level.nb_air = 20;
    level.nb_trend = 1;
    if ( RandomInt( 2 ) )
        level.nb_trend = -1;
    dial thread nb_b_adjust();
    tick = 0;
    while ( true )
    {
        extreme = level.nb_air < 8 || level.nb_air > 32;
        foreach ( person in nb_players() )
        {
            if ( !IsDefined( person.nb_therm ) )
                person.nb_therm = person nb_b_meter( -143, "TEMP C" );
            nb_b_read( person.nb_therm, level.nb_air, extreme );
            // Nonlethal. Restore movement on the same tick as a correction.
            if ( extreme )
                person nb_speed( "B11", 0.8, true );
            else
                person nb_speed( "B11", 1, true );
        }
        wait 1;
        if ( !level.nb_epoch )
            continue;
        tick++;
        if ( tick % 7 != 0 )
            continue;
        level.nb_air += level.nb_trend;
        if ( level.nb_air >= 40 )
            level.nb_trend = -1;
        if ( level.nb_air <= 0 )
            level.nb_trend = 1;
        if ( level.nb_air == 7 || level.nb_air == 33 )
            IPrintLn( "^3Temperature slowing movement / Check the thermostat" );
    }
}

function nb_b_adjust()
{
    level endon( "end_game" );
    self endon( "nb_finished" );
    while ( true )
    {
        self waittill( "nb_use", person );
        if ( !zm_utility::is_player_valid( person ) )
            continue;
        if ( level.nb_power_out || level.nb_m_outage )
        {
            person IPrintLn( "Thermostat offline" );
            continue;
        }
        step = 10;
        if ( person GetStance() != "stand" )
            step = -10;
        target = Int( Max( 0, Min( 40, level.nb_air + step ) ) );
        if ( target != level.nb_air && person nb_charge( 250 ) )
            level.nb_air = target;
    }
}

// The rail car is cosmetic geometry. Check its swept box at 20 Hz instead
// of adding a moving AI blocker to the only route through the living room.
function nb_b_express()
{
    level endon( "end_game" );
    rail = nb_prop( ( -229, -116, 0 ), "nb_track", true );
    rail.angles = ( 0, 90, 0 );
    direction = 1;
    while ( true )
    {
        while ( !level.nb_epoch )
            wait 0.5;
        foreach ( person in nb_players() )
            person PlayLocalSound( "zmb_perks_packa_ready" );
        IPrintLn( "^3Train in 3 seconds / Clear the tracks" );
        wait 3;
        start = rail.origin - ( 0, direction * 246, 0 );
        finish = rail.origin + ( 0, direction * 246, 0 );
        car = nb_prop( start, "nb_streetcar", true );
        car.angles = ( 0, direction * 90, 0 );
        car MoveTo( finish, 2 );
        for ( i = 0; i < 41; i++ )
        {
            foreach ( person in nb_players() )
            {
                delta = person.origin - car.origin;
                if ( Abs( delta[0] ) < 33 && Abs( delta[1] ) < 63 && Abs( delta[2] ) < 70 &&
                     Abs( person.origin[1] + 116 ) < 214 && person nb_c_visible( car.origin, 118 ) )
                    person nb_hurt( 5000 );
            }
            wait 0.05;
        }
        car nb_retire();
        direction *= -1;
        wait( 29 + RandomInt( 19 ) );
    }
}

function nb_b_shed()
{
    level endon( "end_game" );
    pads = level.nb_c_pads;
    index = RandomInt( pads.size );
    shed = nb_prop( pads[index], "nb_outbuilding", true );
    while ( true )
    {
        // Leave a clear step of warning before each relocation becomes toxic.
        level.nb_b_spawn = pads[index] + ( 0, 0, 4 );
        shed.origin = pads[index];
        shed PlaySound( "break_metal_bar" );
        wait 2;
        for ( i = 0; i < 23; i++ )
        {
            foreach ( person in nb_players() )
            {
                if ( person nb_c_visible( shed.origin, 62 + 6 * level.nb_b_grade ) && !person nb_m_armored() )
                    person nb_hurt( 15 + 3 * level.nb_b_grade );
            }
            wait 1;
        }
        level.nb_b_grade = Int( Min( 3, 1 + level.nb_b_grade ) );
        index = ( index + 1 + RandomInt( pads.size - 1 ) ) % pads.size;
    }
}

// An original surprise for the undocumented adverse legendary slot.
function nb_b_strike()
{
    level endon( "end_game" );
    seal = nb_station( "B14", "Break the red seal" );
    seal SetModel( "nb_token_red" );
    seal.origin += ( 0, 0, 24 );
    seal thread nb_b_break();
    seal thread nb_b_countdown();
    level waittill( "nb_round_over" );
    if ( IsDefined( seal ) )
        seal nb_retire();
}

function nb_b_break()
{
    level endon( "end_game" );
    self waittill( "nb_use", person );
    if ( zm_utility::is_player_valid( person ) )
    {
        IPrintLn( "^2Seal broken" );
        self nb_retire();
    }
}

function nb_b_countdown()
{
    level endon( "end_game" );
    self endon( "nb_finished" );
    IPrintLnBold( "^1Break the red seal in 1A / 16 seconds" );
    self RotateYaw( 1440, 16 );
    wait 11;
    IPrintLn( "^1Seal breaks in five seconds" );
    wait 5;
    while ( true )
    {
        foreach ( person in nb_players() )
            person nb_hurt( 55 );
        wait 0.75;
    }
}
