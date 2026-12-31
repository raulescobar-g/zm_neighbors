// Persistent hazards keep one instance per match. New players get their own
// supplies and HUD. A broken circuit never locks anyone out of food or water.
function nb_b_meter( row, title )
{
    // Separate the three readouts from the draw strip and from each other.
    // Sub-unit client font scales produced oversized text on the PC build.
    meter = SpawnStruct();
    y = -155 + row * 21;
    meter.back = self nb_m_panel( -250, y, 1, 3 );
    if ( title == "FOOD" )
        meter.back SetShader( "nb_stat_food", 86, 20 );
    else if ( title == "WATER" )
        meter.back SetShader( "nb_stat_water", 86, 20 );
    else
        meter.back SetShader( "nb_stat_heat", 86, 20 );
    meter.back.alpha = 1;
    meter.number = self nb_m_panel( -213, y, 1.4, 4 );
    meter.number.alignX = "right";
    meter.number.alpha = 1;
    return meter;
}

function nb_b_read( meter, amount, warn )
{
    if ( IsDefined( meter.last ) && meter.last == amount && meter.warning == warn )
        return;
    meter.last = amount;
    meter.warning = warn;
    meter.number SetValue( amount );
    if ( warn )
        meter.number.color = ( 1, 0.39, 0.27 );
    else
        meter.number.color = ( 0.73, 0.96, 1 );
}

function nb_b_pantry()
{
    level endon( "end_game" );
    food = nb_station( "B02F", "Food  /  1000", undefined, "nb_pantry" );
    food.nb_focus = food.origin + AnglesToForward( ( 0, food.angles[1] - 90, 0 ) ) * 5 + ( 0, 0, 24 );
    food thread nb_b_buy( true );
    water = nb_station( "B02W", "Water  /  500", undefined, "nb_cooler" );
    water.nb_focus = water.origin + AnglesToForward( ( 0, water.angles[1] - 90, 0 ) ) * 7 + ( 0, 0, 27 );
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
    self.nb_food_meter = self nb_b_meter( 0, "FOOD" );
    self.nb_water_meter = self nb_b_meter( 1, "WATER" );
    tick = 0;
    while ( true )
    {
        nb_b_read( self.nb_food_meter, self.nb_food, self.nb_food <= 20 );
        nb_b_read( self.nb_water_meter, self.nb_water, self.nb_water <= 20 );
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
        {
            person.nb_food = 100;
            nb_b_read( person.nb_food_meter, 100, false );
        }
        if ( !food && person nb_charge( 500 ) )
        {
            person.nb_water = 100;
            nb_b_read( person.nb_water_meter, 100, false );
        }
    }
}

function nb_b_climate()
{
    level endon( "end_game" );
    dial = nb_station( "B11", "Heat  /  Crouch to cool  /  250", undefined, "nb_dial" );
    // Use the cabinet's placement yaw, including the diagonal approach pads.
    face = AnglesToForward( ( 0, dial.angles[1] - 90, 0 ) );
    pivot = dial.origin + face * 8.87 + ( 0, 0, 35.5 );
    dial.nb_focus = pivot - ( 0, 0, 4.5 );
    hand = nb_prop( pivot, "nb_heat_hand", true );
    hand.angles = dial.angles;
    shown = 20;
    level.nb_air = 20;
    level.nb_trend = 1;
    if ( RandomInt( 2 ) )
        level.nb_trend = -1;
    dial thread nb_b_adjust();
    tick = 0;
    while ( true )
    {
        // Coalesce co-op adjustments into one finished movement per reading.
        if ( shown != level.nb_air )
        {
            hand RotatePitch( 4 * ( level.nb_air - shown ), 0.45, 0.1, 0.15 );
            shown = level.nb_air;
        }
        extreme = level.nb_air < 8 || level.nb_air > 32;
        foreach ( person in nb_players() )
        {
            if ( !IsDefined( person.nb_therm ) )
                person.nb_therm = person nb_b_meter( 2, "TEMP C" );
            nb_b_read( person.nb_therm, level.nb_air, extreme );
            // Nonlethal. Restore movement on the same tick as a correction.
            if ( extreme )
                person nb_speed( "B11", 0.8, true );
            else
                person nb_speed( "B11", 1, true );
        }
        wait 0.5;
        if ( !level.nb_epoch )
            continue;
        tick++;
        if ( tick % 14 != 0 )
            continue;
        // A paid jump directly to an end stop must not push the needle
        // outside the graduated 0..40 C arc on the next natural tick.
        level.nb_air = Int( Max( 0, Min( 40, level.nb_air + level.nb_trend ) ) );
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
    rail = nb_prop( ( -224, -116, 0 ), "nb_track", true );
    rail.angles = ( 0, 90, 0 );
    depart = nb_prop( rail.origin + ( 0, -156, -72 ), "nb_tram_lift", true );
    arrive = nb_prop( rail.origin + ( 0, 156, 0 ), "nb_tram_lift", true );
    depart.angles = rail.angles;
    arrive.angles = rail.angles;
    direction = 1;
    while ( true )
    {
        while ( !level.nb_epoch )
            wait 0.5;
        epoch = level.nb_epoch;
        // The running face is three units high. Keep the couplers inside the
        // 1A doorways at both limits, even when neither gate has been bought.
        start = rail.origin + ( 0, direction * -156, 3 );
        finish = rail.origin + ( 0, direction * 156, 3 );
        // Fully below the opaque ground floor until the warning sounds.
        car = nb_prop( start - ( 0, 0, 72 ), "nb_streetcar", true );
        car.angles = ( 0, direction * 90, 0 );
        car thread nb_b_rise( depart, start );
        foreach ( person in nb_players() )
            person PlayLocalSound( "zmb_perks_packa_ready" );
        IPrintLn( "^3Train in 3 seconds / Clear the tracks" );
        wait 3;
        if ( epoch != level.nb_epoch )
        {
            // Never launch after a wave change. Reset this same platform
            // before a new warning can take ownership of it.
            car nb_b_lower( depart, start );
            continue;
        }
        car MoveTo( finish, 2, 0.35, 0.35 );
        for ( i = 0; i < 41; i++ )
        {
            if ( epoch != level.nb_epoch )
                break;
            foreach ( person in nb_players() )
            {
                delta = person.origin - car.origin;
                if ( Abs( delta[0] ) < 33 && Abs( delta[1] ) < 63 && Abs( delta[2] ) < 70 &&
                     Abs( person.origin[1] + 116 ) < 214 && person nb_c_visible( car.origin, 118 ) )
                    person nb_hurt( 5000 );
            }
            wait 0.05;
        }
        // The descent takes place inside the original cooldown. Swap ends
        // only after a launch, including a wave ending during the crossing.
        car thread nb_b_lower( arrive, finish );
        swap = depart;
        depart = arrive;
        arrive = swap;
        direction *= -1;
        wait( 29 + RandomInt( 19 ) );
    }
}

function nb_b_rise( platform, stop )
{
    level endon( "end_game" );
    self endon( "nb_finished" );
    platform endon( "nb_finished" );
    // On the first pass the empty deck already starts below the floor.
    // Later passes collect the tram with time to spare inside the warning.
    low = self.origin - ( 0, 0, 3 );
    if ( DistanceSquared( platform.origin, low ) > 0.01 )
    {
        platform MoveTo( low, 0.65, 0.3, 0.15 );
        platform waittill( "movedone" );
    }
    platform MoveTo( stop - ( 0, 0, 3 ), 1.35, 0.32, 0.38 );
    self MoveTo( stop, 1.35, 0.32, 0.38 );
}

function nb_b_lower( platform, stop )
{
    level endon( "end_game" );
    platform endon( "nb_finished" );
    // If the round ended in transit, damage has stopped but the two-second
    // crossing must still finish before we descend into the receiver.
    if ( DistanceSquared( self.origin, stop ) > 0.01 )
        self waittill( "movedone" );
    dock = stop - ( 0, 0, 3 );
    platform MoveTo( dock - ( 0, 0, 72 ), 1.35, 0.38, 0.32 );
    self MoveTo( stop - ( 0, 0, 72 ), 1.35, 0.38, 0.32 );
    self waittill( "movedone" );
    // Restore the empty grate over the recess between crossings.
    platform MoveTo( dock, 0.65, 0.15, 0.3 );
    platform waittill( "movedone" );
    self nb_retire();
}

function nb_b_shed_sites()
{
    // The cabin is wider than a teleport marker. Reserve the entire tram
    // lane even before Express is drawn, and give the corner machines room.
    sites = [];
    for ( i = 0; i < level.nb_c_pads.size; i++ )
        sites[i] = nb_b_ground_pad( i );
    sites[0] = ( -264, 72, 0 );
    sites[1] = ( -324, 12, 0 );
    sites[4] = ( -416, -200, 0 );
    sites[7] = ( -264, -168, 0 );
    sites[9] = ( -188, 77, 0 );
    sites[10] = ( -336, -120, 0 );
    return sites;
}

function nb_b_crosses( point )
{
    // Include the turning chassis (21.27) and the shed roof (20.59),
    // even when their corners face each other partway through a leg.
    clearance = 43;
    if ( Distance2D( self.origin, point ) < clearance )
        return true;
    if ( !IsDefined( self.nb_destination ) )
        return false;
    delta = self.nb_destination - self.origin;
    flat = ( delta[0], delta[1], 0 );
    length_sq = VectorDot( flat, flat );
    if ( length_sq < 1 )
        return false;
    fraction = VectorDot( point - self.origin, flat ) / length_sq;
    near = self.origin + flat * Max( 0, Min( 1, fraction ) );
    return Distance2D( point, near ) < clearance;
}

function nb_b_travel( point )
{
    if ( IsDefined( level.nb_c_walkers ) )
    {
        foreach ( walker in level.nb_c_walkers )
        {
            if ( IsDefined( walker ) && walker nb_b_crosses( point ) )
                return true;
        }
    }
    return false;
}

function nb_b_shed_pad( previous, pads )
{
    // A crowded wave can occupy all pads. Prefer an unobstructed landing,
    // then a visibly distinct site that stays off cabinets, mines and rails.
    first = RandomInt( pads.size );
    best = 100;
    for ( i = 0; i < pads.size; i++ )
    {
        index = ( first + i ) % pads.size;
        if ( index == previous )
            continue;
        point = pads[index];
        // A parked robot cannot step aside. Its current leg crosses at
        // most one of the four reserved landing sites, even at a bend.
        if ( IsDefined( level.nb_maintenance_bot ) && level.nb_maintenance_bot nb_b_crosses( point ) )
            continue;
        cost = 0;
        if ( !level nb_c_clear( point ) )
            cost++;
        if ( nb_b_travel( point ) )
            cost += 2;
        // These three sites share a footprint with standing spectators.
        // Leave the rest available to the shed on a crowded wave.
        if ( nb_active( "M25" ) && ( index == 0 || index == 1 || index == 8 ) )
            cost += 4;
        if ( nb_active( "B06" ) && index % 3 != 1 )
            cost += 8;
        foreach ( machine in level.nb_machines )
        {
            if ( IsDefined( machine ) && Distance( machine.origin, point ) < 38 )
            {
                cost += 16;
                break;
            }
        }
        if ( cost < best )
        {
            best = cost;
            choice = index;
        }
        if ( !cost )
            break;
    }
    return choice;
}

function nb_b_shed_yaw( point )
{
    // The four cardinal orientations all fit the measured pad footprint.
    nearest = 10000000;
    delta = ( 0, -1, 0 );
    foreach ( person in nb_players() )
    {
        d = DistanceSquared( person.origin, point );
        if ( d < nearest )
        {
            nearest = d;
            delta = person.origin - point;
        }
    }
    if ( Abs( delta[0] ) > Abs( delta[1] ) )
    {
        if ( delta[0] > 0 )
            return 90;
        return 270;
    }
    if ( delta[1] > 0 )
        return 180;
    return 0;
}

function nb_b_shed()
{
    level endon( "end_game" );
    pads = nb_b_shed_sites();
    index = -1;
    below = ( 0, 0, 75 );
    shed = nb_prop( pads[0] - below, "nb_outbuilding", true );
    while ( true )
    {
        index = nb_b_shed_pad( index, pads );
        spot = pads[index];
        level.nb_b_spawn = spot + ( 0, 0, 4 );
        shed.origin = spot - below;
        shed.angles = ( 0, nb_b_shed_yaw( spot ), 0 );
        shed MoveTo( spot, 1.1, 0.25, 0.4 );
        shed PlaySound( "break_metal_bar" );
        wait 2;
        for ( i = 0; i < 23; i++ )
        {
            foreach ( person in nb_players() )
            {
                if ( person nb_c_visible( spot, 62 + 6 * level.nb_b_grade ) && !person nb_m_armored() )
                    person nb_hurt( 15 + 3 * level.nb_b_grade );
            }
            if ( i == 22 )
                shed MoveTo( spot - below, 0.85, 0.3, 0.15 );
            wait 1;
        }
        level.nb_b_grade = Int( Min( 3, 1 + level.nb_b_grade ) );
    }
}

// An original surprise for the undocumented adverse legendary slot.
function nb_b_strike()
{
    level endon( "end_game" );
    seal = nb_station( "B14", "Break the red seal", undefined, "nb_token_red" );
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
    while ( true )
    {
        self waittill( "nb_use", person );
        if ( !zm_utility::is_player_valid( person ) )
            continue;
        IPrintLn( "^2Seal broken" );
        self nb_retire();
        return;
    }
}

function nb_b_countdown()
{
    level endon( "end_game" );
    self endon( "nb_finished" );
    // The draw card gives the deadline. A second center caption would
    // linger after a quick use and obscure the newly cleared station.
    self RotateYaw( 1440, 16, 0.35, 0.35 );
    wait 11;
    IPrintLn( "^1Damage starts in five seconds" );
    wait 5;
    while ( true )
    {
        foreach ( person in nb_players() )
            person nb_hurt( 55 );
        wait 0.75;
    }
}
