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
            foreach ( person in nb_players() )
                person thread nb_b_hop();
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

function nb_b_hop()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    self endon( "disconnect" );
    self nb_speed( "b1", 0.01 );
    ground = true;
    while ( true )
    {
        now = self IsOnGround();
        if ( ground && !now && !self nb_m_armored() && zm_utility::is_player_valid( self ) )
        {
            v = self GetVelocity();
            if ( v[2] > 50 )
            {
                angles = self GetPlayerAngles();
                forward = AnglesToForward( ( 0, angles[1], 0 ) );
                self SetVelocity( forward * 135 + ( 0, 0, v[2] ) );
            }
        }
        ground = now;
        wait 0.05;
    }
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
    cab = nb_prop( ( 135, 275, 1 ), "nb_cab" );
    cab.angles = ( 0, 180, 0 );
    cab MoveTo( ( -150, 275, 1 ), 3.4, 0.1, 1 );
    IPrintLnBold( "^1Get prone before the car stops!" );
    cab PlaySound( "zmb_perks_power_on" );
    wait 3.5;
    for ( i = 0; i < 12; i++ )
    {
        cab PlaySound( "break_metal_bar" );
        foreach ( person in nb_players() )
        {
            if ( person GetStance() != "prone" )
                person nb_hurt( 29 );
        }
        wait 0.32;
    }
    cab MoveTo( ( -425, 275, 1 ), 1.9, 0.5, 0 );
    wait 2;
    cab nb_retire();
    IPrintLn( "All clear" );
}

function nb_b_mines()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    spots = [];
    foreach ( point in level.nb_c_pads )
        spots[spots.size] = point;
    if ( level flag::get( "nb_open_garden" ) )
    {
        spots[spots.size] = ( -111, 246, 0 );
        spots[spots.size] = ( 150, -24, 0 );
        spots[spots.size] = ( -256, 258, 192 );
        spots[spots.size] = ( 141, 379, 192 );
    }
    if ( level flag::get( "nb_open_kitchen" ) )
        spots[spots.size] = ( -166, -480, 0 );
    for ( i = 0; i < spots.size; i++ )
    {
        point = spots[i];
        safe = true;
        foreach ( person in nb_players() )
        {
            if ( Distance( person.origin, point ) < 70 )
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
    mine = nb_prop( point, "nb_mine_on" );
    wait 1.75;
    pulse = 0;
    while ( true )
    {
        if ( pulse == 0 )
            mine SetModel( "nb_mine_on" );
        if ( pulse == 4 )
            mine SetModel( "nb_mine_off" );
        pulse = ( pulse + 1 ) % 8;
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
        wait 0.08;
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
        wait 7;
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
