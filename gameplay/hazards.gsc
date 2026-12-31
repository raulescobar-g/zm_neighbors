// Adverse rolls. Permanent machines, short forecasts, and one-wave hazards
// have separate lifetimes. All movement is server-authoritative.
function nb_hazard_setup()
{
    nb_city_setup();
    level.nb_b_breach = false;
    level.nb_b_shed = false;
    level.nb_b_grade = 0;
    level.nb_b_reserve = [];
    level.zm_custom_spawn_location_selection = &nb_b_window;
    level thread nb_b_reinforcements();
}

function nb_hazard( key, epoch )
{
    level endon( "end_game" );
    if ( !level.nb_epoch || epoch != level.nb_epoch )
        return;
    switch ( key )
    {
        case "B01":
            level thread nb_b_pogo();
            break;
        case "B02":
            level thread nb_b_pantry();
            break;
        case "B03":
            level thread nb_b_broke();
            break;
        case "B04":
            level.nb_b_breach = true;
            glass = nb_prop( ( -478, -172.5, 79 ), "nb_breach", true );
            glass.angles = ( 0, 90, 0 );
            glass PlaySound( "zmb_break_glass_barrier" );
            level thread nb_b_shards( glass.origin );
            level thread nb_b_call( "glass", 1 );
            break;
        case "B05":
            level thread nb_b_ambush();
            break;
        case "B06":
            level thread nb_b_mines();
            break;
        case "B07":
            level thread nb_b_dark();
            break;
        case "B08":
            level thread nb_b_bomb();
            break;
        case "B09":
            level thread nb_b_twister();
            break;
        case "B10":
            level thread nb_b_snow();
            break;
        case "B11":
            level thread nb_b_climate();
            break;
        case "B12":
            level thread nb_b_express();
            break;
        case "B13":
            level.nb_b_shed = true;
            level thread nb_b_shed();
            level thread nb_b_call( "shed", 1 );
            break;
        case "B14":
            level thread nb_b_strike();
            break;
        case "B15":
            level thread nb_b_surge();
            break;
        default:
            level thread nb_city( key, epoch );
            break;
    }
}

function nb_b_pogo()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    // A revive or a late join must not leave a player out of the rule.
    while ( true )
    {
        foreach ( person in nb_players() )
        {
            if ( !IsDefined( person.nb_speed_wave ) || !IsDefined( person.nb_speed_wave["b1"] ) )
                person thread nb_b_hop();
        }
        wait 0.25;
    }
}

function nb_b_hop()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    self endon( "disconnect" );
    self nb_speed( "b1", 0.01 );
    ground = self IsOnGround();
    next_jump = 0;
    while ( true )
    {
        now = self IsOnGround();
        // Ignore single-frame floor contacts on stair edges during takeoff.
        if ( ground && !now && GetTime() >= next_jump && !self nb_m_armored() && zm_utility::is_player_valid( self ) )
        {
            v = self GetVelocity();
            if ( v[2] > 50 )
            {
                angles = self GetPlayerAngles();
                forward = AnglesToForward( ( 0, angles[1], 0 ) );
                self SetVelocity( forward * 135 + ( 0, 0, v[2] ) );
                next_jump = GetTime() + 200;
            }
        }
        ground = now;
        wait 0.05;
    }
}

function nb_b_shards( pane )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    glass = nb_prop( pane + ( 1, 0, 0 ), "nb_breach_fall" );
    glass.angles = ( 0, 90, 0 );
    // Turn the near edge away from the Swap Meet trader's shoulder.
    glass MoveTo( pane + ( 18, 8, -55 ), 0.55, 0.45, 0 );
    glass RotateYaw( -24, 0.55 );
    // The higher row falls longer, closer to the center of the sill.
    upper = nb_prop( pane + ( 3, 1, 19 ), "nb_breach_fall" );
    upper.angles = ( 0, 270, 0 );
    upper MoveTo( pane + ( 17, 2, -53 ), 0.7, 0.55, 0 );
    upper RotateYaw( -28, 0.7 );
    wait 0.6;
    glass nb_retire();
    wait 0.15;
    upper nb_retire();
}

function nb_b_broke()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    level.nb_income_lock = true;
    while ( true )
    {
        foreach ( person in nb_players() )
        {
            if ( IsDefined( person.score ) && person.score > 0 )
                person zm_score::minus_to_player_score( person.score );
        }
        wait 0.05;
    }
}

function nb_b_reinforcements()
{
    level endon( "end_game" );
    while ( true )
    {
        level waittill( "start_of_round" );
        level.nb_b_reserve = [];
        if ( level.nb_b_breach )
            level thread nb_b_call( "glass", 2 );
        if ( level.nb_b_shed )
            level thread nb_b_call( "shed", Int( Min( 3, 1 + level.nb_b_grade ) ) );
    }
}

// Give the wave manager extra entries in its own budget. Special rounds
// manage a separate pack and must never acquire a zombie debt.
function nb_b_call( source, count )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    wait 0.55;
    if ( level flag::get( "special_round" ) || !IsDefined( level.zombie_total ) || level.zombie_total <= 0 )
        return;
    level.zombie_total += count;
    level.nb_b_reserve[source] = count;
}

// The stock selector already filtered the list by active zones. A breach
// sends the next reinforcements through the west window. The shed attracts
// traffic to the nearest available window. Never place actors in the room.
function nb_b_window( spots )
{
    if ( IsDefined( level.nb_b_reserve["glass"] ) && level.nb_b_reserve["glass"] > 0 )
    {
        level.nb_b_reserve["glass"]--;
        lanes = [];
        foreach ( spot in spots )
        {
            if ( IsDefined( spot.script_string ) && spot.script_string == "nb_w_bath" )
                lanes[lanes.size] = spot;
        }
        if ( lanes.size )
            return lanes[RandomInt( lanes.size )];
    }
    if ( IsDefined( level.nb_b_reserve["shed"] ) && level.nb_b_reserve["shed"] > 0 &&
         IsDefined( level.nb_b_spawn ) )
    {
        level.nb_b_reserve["shed"]--;
        best = spots[0];
        foreach ( spot in spots )
        {
            if ( DistanceSquared( spot.origin, level.nb_b_spawn ) < DistanceSquared( best.origin, level.nb_b_spawn ) )
                best = spot;
        }
        return best;
    }
    return spots[RandomInt( spots.size )];
}

function nb_b_ambush()
{
    level endon( "nb_round_over" );
    level endon( "end_game" );
    start = ( 119, 262, 0.05 );
    stop = ( -150, 262, 0.05 );
    cab = nb_prop( start, "nb_cab" );
    cab.angles = ( 0, 180, 0 );
    axles = [];
    for ( i = 0; i < 2; i++ )
    {
        offset = ( -39 + i * 78, 0, 10.68 );
        axle = nb_prop( start + offset, "nb_cab_axle" );
        axle.angles = cab.angles;
        axle.nb_offset = offset;
        axles[i] = axle;
    }
    cab nb_b_drive( axles, stop, 1443.124, 3.4, 0.1, 1 );
    IPrintLnBold( "^1Get prone before the car stops!" );
    cab PlaySound( "zmb_perks_power_on" );
    wait 3.5;
    for ( i = 0; i < 12; i++ )
    {
        level thread nb_b_flash( cab.origin, cab.angles );
        cab PlaySound( "break_metal_bar" );
        foreach ( person in nb_players() )
        {
            if ( person GetStance() != "prone" )
                person nb_hurt( 29 );
        }
        wait 0.32;
    }
    // Back out along the same clear lane instead of driving through the
    // vending machine and courtyard wall beyond the stop.
    cab nb_b_drive( axles, start, -1443.124, 1.9, 0.5, 0.25 );
    wait 2;
    foreach ( axle in axles )
        axle nb_retire();
    cab nb_retire();
    IPrintLn( "All clear" );
}

function nb_b_drive( axles, goal, degrees, duration, accel, decel )
{
    // degrees = 269 / 10.68 * 180 / pi. Match both ramps to avoid sliding.
    self MoveTo( goal, duration, accel, decel );
    foreach ( axle in axles )
    {
        axle MoveTo( goal + axle.nb_offset, duration, accel, decel );
        axle RotatePitch( degrees, duration, accel, decel );
    }
}

function nb_b_flash( point, angles )
{
    level endon( "nb_round_over" );
    level endon( "end_game" );
    light = nb_prop( point, "nb_cab_flash" );
    light.angles = angles;
    wait 0.1;
    light nb_retire();
}

function nb_b_ground_pad( index )
{
    // Keep the teleport landings unchanged. The wider shed and casings
    // need room beside the feeder, treadmill, work barrier and spectators.
    point = level.nb_c_pads[index];
    if ( index == 0 )
        point += ( 12, 0, 0 );
    if ( index == 2 )
        point += ( 8, 0, 0 );
    if ( index == 3 )
        point += ( -8, -16, 0 );
    if ( index == 8 )
        point += ( 0, 9, 0 );
    if ( index == 11 )
        point += ( 8, -8, 0 );
    return point;
}

function nb_b_mines()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    spots = [];
    for ( i = 0; i < level.nb_c_pads.size; i++ )
        spots[spots.size] = nb_b_ground_pad( i );
    // A robot can park over a casing for a full minute. Reserve its
    // workstations even when both cards appear in this same draw.
    if ( IsDefined( level.nb_maintenance_bot ) || nb_active( "M14" ) )
    {
        spots[2] = ( -262, -235, 0 );
        spots[5] = ( -396, -160, 0 );
        spots[6] = ( -358, -160, 0 );
    }
    // A permanent rug covers half this casing. The standing crowd can
    // hide it entirely. Use the other end of the room in either case.
    if ( IsDefined( level.nb_unlocked["M11"] ) || nb_active( "M25" ) )
        spots[8] = ( -188, 76, 0 );
    if ( level flag::get( "nb_open_garden" ) )
    {
        spots[spots.size] = ( -111, 216, 0 );
        spots[spots.size] = ( 150, -24, 0 );
        spots[spots.size] = ( -256, 258, 192 );
        spots[spots.size] = ( 141, 379, 192 );
    }
    if ( level flag::get( "nb_open_kitchen" ) )
        spots[spots.size] = ( -166, -480, 0 );
    for ( i = 0; i < spots.size; i++ )
    {
        point = spots[i];
        // Keep the two northern mines off Express's moving platform. The
        // first fits between the canister, media plant and west rail.
        if ( IsDefined( level.nb_unlocked["B12"] ) || nb_active( "B12" ) )
        {
            if ( i == 0 )
                point = ( -258, 3, 0 );
            if ( i == 9 )
                point = ( -224, -36, 0 );
        }
        safe = true;
        foreach ( person in nb_players() )
        {
            if ( Distance( person.origin, point ) < 70 )
                safe = false;
        }
        if ( IsDefined( level.nb_b_spawn ) && Distance( level.nb_b_spawn, point ) < 36 )
            safe = false;
        foreach ( machine in level.nb_machines )
        {
            if ( IsDefined( machine ) && Distance( machine.origin, point ) < 30 )
                safe = false;
        }
        if ( safe && i % 3 != 1 )
            level thread nb_b_mine( point );
    }
}

function nb_b_mine( point )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    // When Express has installed its track, rest the casing on the sleeper.
    // Keep the contact test at floor level for the same jump clearance.
    base = point;
    if ( ( IsDefined( level.nb_unlocked["B12"] ) || nb_active( "B12" ) ) && point[0] == -224 && point[2] == 0 )
        base += ( 0, 0, 1.31 );
    mine = nb_prop( base, "nb_mine_on" );
    start = GetTime();
    lit = true;
    while ( true )
    {
        // Flash during the arming period too. Change only when a phase
        // boundary is crossed, independent of server tick rounding.
        elapsed = GetTime() - start;
        bright = ( elapsed % 640 ) < 320;
        if ( lit != bright )
        {
            if ( bright )
                mine SetModel( "nb_mine_on" );
            else
                mine SetModel( "nb_mine_off" );
            mine NotSolid();
            lit = bright;
        }
        if ( elapsed < 1750 )
        {
            wait 0.05;
            continue;
        }
        foreach ( person in nb_players() )
        {
            if ( Distance2D( person.origin, point ) > 17 || Abs( person.origin[2] - point[2] ) > 11 )
                continue;
            mine PlaySound( "zmb_break_rock_barrier" );
            mine nb_retire();
            foreach ( victim in nb_players() )
            {
                if ( victim nb_c_visible( point, 43 ) && !victim nb_phd() && !victim HasPerk( "specialty_flakjacket" ) )
                    victim nb_hurt( 135 );
            }
            return;
        }
        wait 0.05;
    }
}

function nb_b_dark()
{
    level endon( "end_game" );
    level.nb_blind_until = GetTime() + 60000;
    while ( GetTime() < level.nb_blind_until )
    {
        foreach ( person in nb_players() )
        {
            if ( !person nb_m_armored() )
                person thread nb_b_shade();
        }
        // The final partial interval ends at the actual one-minute limit.
        wait( Max( 0.05, Min( 7, ( level.nb_blind_until - GetTime() ) * 0.001 ) ) );
    }
    level.nb_blind_until = undefined;
}

function nb_b_shade()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    shade = NewClientHudElem( self );
    shade.horzAlign = "center";
    shade.vertAlign = "middle";
    shade.alignX = "center";
    shade.alignY = "middle";
    shade.sort = -15;
    shade.foreground = false;
    shade.archived = false;
    shade.hideWhenInMenu = true;
    shade SetShader( "white", 1000, 600 );
    shade.color = ( 0, 0, 0 );
    shade.alpha = 0;
    shade FadeOverTime( 0.3 );
    shade.alpha = 1;
    for ( i = 0; i < 21 && !self nb_m_armored(); i++ )
        wait 0.1;
    shade FadeOverTime( 0.35 );
    shade.alpha = 0;
    wait 0.4;
    shade Destroy();
}
