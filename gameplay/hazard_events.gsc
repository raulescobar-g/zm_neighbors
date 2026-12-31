// Apartment hazards use the stock wave clock. All visible barriers are soft
// player obstacles so they cannot strand the last zombie behind a new clip.
function nb_city_setup()
{
    level.nb_guard = undefined;
    // Standing hulls in 1A, reachable with every door shut. The first four
    // also mark the protected corners during a flashover.
    pads = [];
    pads[0] = ( -236, 44, 0 );
    pads[1] = ( -324, 16, 0 );
    pads[2] = ( -324, -256, 0 );
    pads[3] = ( -156, -292, 0 );
    pads[4] = ( -432, -188, 0 );
    pads[5] = ( -396, -168, 0 );
    pads[6] = ( -324, -156, 0 );
    pads[7] = ( -228, -152, 0 );
    pads[8] = ( -156, -148, 0 );
    pads[9] = ( -204, -28, 0 );
    pads[10] = ( -232, -76, 0 );
    pads[11] = ( -348, -40, 0 );
    level.nb_c_pads = pads;
}

function nb_city( key, epoch )
{
    level endon( "end_game" );
    if ( level.nb_epoch != epoch )
        return;
    switch ( key )
    {
        case "C01":
            level thread nb_c_visitors();
            break;
        case "C02":
            level thread nb_c_fire();
            break;
        case "C03":
            level thread nb_c_works( ( -228, -88, 0 ) );
            level thread nb_c_works( ( -332, -88, 0 ) );
            level thread nb_c_works( ( -168, -164, 0 ) );
            break;
        case "C04":
            level thread nb_c_shuffle();
            break;
        case "C05":
            level thread nb_c_pull();
            break;
        case "C06":
            level.nb_red_until = epoch + 2;
            level thread nb_c_tint( ( 0.66, 0.01, 0.035 ), 0.22 );
            nb_prop( ( -228, -151, 103 ), "nb_c_moon" );
            IPrintLn( "^1Red Moon  /  Bad draws weigh four times as much for two rounds" );
            break;
        case "C07":
            if ( !level.nb_clear_lava )
                level thread nb_c_cracks();
            break;
        case "C08":
            level thread nb_c_decaf();
            break;
        case "C09":
            foreach ( person in nb_players() )
                level thread nb_c_wall( person );
            break;
        case "C10":
            level thread nb_c_patrol( epoch, false, 0 );
            break;
        case "C11":
            foreach ( person in nb_players() )
                person nb_speed( "c11", 0.60 );
            break;
        case "C12":
            level thread nb_c_rent();
            break;
        case "C13":
            level thread nb_c_tint( ( 0.83, 0.9, 0.91 ), 0.39 );
            for ( i = 0; i < 3; i++ )
                level thread nb_c_patrol( epoch, true, 5 * i );
            break;
        case "C14":
            level thread nb_c_toll( "C14A", ( -208, -262, 0 ), 1 );
            level thread nb_c_toll( "C14B", ( -176, -262, 0 ), -1 );
            break;
        case "X01":
            level.nb_power_out = true;
            level thread nb_c_tint( ( 0.005, 0.012, 0.026 ), 0.54 );
            IPrintLn( "^1Grid failure  /  Shop power returns next round" );
            break;
        case "X02":
            level thread nb_c_boiler( epoch );
            break;
    }
}

// Keep each filter independent of permanent weather and temporary floods.
function nb_c_tint( color, intensity )
{
    level endon( "end_game" );
    veil = NewHudElem();
    veil.horzAlign = "center";
    veil.vertAlign = "middle";
    veil.alignX = "center";
    veil.alignY = "middle";
    veil.sort = -19;
    veil.foreground = false;
    veil.archived = false;
    veil.hideWhenInMenu = true;
    veil SetShader( "white", 1000, 600 );
    veil.color = color;
    veil.alpha = 0;
    veil FadeOverTime( 0.8 );
    veil.alpha = intensity;
    level waittill( "nb_round_over" );
    veil Destroy();
}

function nb_c_visible( center, radius )
{
    if ( DistanceSquared( self.origin, center ) > radius * radius )
        return false;
    trace = BulletTrace( self GetEye(), center + ( 0, 0, 30 ), false, self );
    return trace["fraction"] == 1;
}

function nb_c_host()
{
    people = nb_players();
    foreach ( actor in GetAITeamArray( level.zombie_team ) )
    {
        if ( !IsDefined( actor ) || !IsAlive( actor ) || !IsDefined( actor.maxhealth ) ||
             actor.maxhealth <= 0 || actor.origin[2] < -1 || IsDefined( actor.nb_boiler ) ||
             ( IsDefined( actor.nb_c_visitor ) && actor.nb_c_visitor == level.nb_epoch ) )
            continue;
        foreach ( person in people )
        {
            if ( person nb_c_visible( actor.origin, 520 ) )
                return actor;
        }
    }
    return undefined;
}

// A pair of hovering transmitters can arm ordinary enemies. Taking down
// their hosts interrupts the windup. Once fired, a bolt cannot turn.
function nb_c_visitors()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    for ( i = 0; i < 2; i++ )
    {
        level thread nb_c_transmitter();
        wait 1.6;
    }
}

function nb_c_transmitter()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    while ( true )
    {
        actor = nb_c_host();
        if ( !IsDefined( actor ) )
        {
            wait 0.35;
            continue;
        }
        actor.nb_c_visitor = level.nb_epoch;
        dish = nb_prop( actor.origin + ( 0, 0, 77 ), "nb_c_dish" );
        next = GetTime() + 1200;
        while ( IsDefined( actor ) && IsAlive( actor ) )
        {
            dish.origin = actor.origin + ( 0, 0, 77 );
            if ( GetTime() >= next )
            {
                foreach ( person in nb_players() )
                {
                    spot = person GetEye() - ( 0, 0, 10 );
                    if ( Distance( dish.origin, spot ) < 70 || Distance( dish.origin, spot ) > 500 )
                        continue;
                    trace = BulletTrace( dish.origin, spot, false, actor );
                    if ( trace["fraction"] < 1 )
                        continue;
                    level thread nb_c_bolt( dish.origin, VectorNormalize( spot - dish.origin ) );
                    next = GetTime() + 2800;
                    break;
                }
            }
            wait 0.1;
        }
        dish nb_retire();
        wait 2;
    }
}

function nb_c_bolt( start, direction )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    bolt = nb_prop( start, "nb_c_bolt" );
    for ( i = 0; i < 48; i++ )
    {
        dest = start + direction * 11;
        trace = BulletTrace( start, dest, false, bolt );
        if ( trace["fraction"] < 1 )
            break;
        bolt MoveTo( dest, 0.05 );
        wait 0.05;
        foreach ( person in nb_players() )
        {
            eye = person GetEye();
            if ( Distance2D( dest, eye ) <= 17 && dest[2] >= person.origin[2] &&
                 dest[2] <= eye[2] + 8 && person nb_c_visible( dest - ( 0, 0, 30 ), 70 ) )
            {
                person nb_hurt( 32 );
                bolt nb_retire();
                return;
            }
        }
        start = dest;
    }
    bolt nb_retire();
}

function nb_c_sheltered()
{
    p = self.origin;
    if ( p[2] > 135 || p[0] < -480 || p[0] > -74 || p[1] < -394 || p[1] > 180 )
        return true;
    if ( p[0] > -294 && ( p[1] < -325 || p[1] > 97 ) )
        return true;
    for ( i = 0; i < 4; i++ )
    {
        if ( self nb_c_visible( level.nb_c_pads[i], 54 ) )
            return true;
    }
    return false;
}

function nb_c_fire()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    for ( i = 0; i < 4; i++ )
        nb_prop( level.nb_c_pads[i], "nb_c_refuge" );
    while ( true )
    {
        IPrintLn( "^3Fire in 1A  /  Reach a blue ring or leave in 5s" );
        wait 5;
        heat = [];
        for ( i = 4; i < level.nb_c_pads.size; i++ )
            heat[heat.size] = nb_prop( level.nb_c_pads[i], "nb_c_flame" );
        foreach ( person in nb_players() )
        {
            if ( !person nb_c_sheltered() && !person nb_has( "bramble" ) )
                person nb_hurt( 55 );
        }
        wait 0.9;
        foreach ( flame in heat )
            flame nb_retire();
        wait 5;
    }
}

function nb_c_works( spot )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    nb_prop( spot, "nb_c_stripes" );
    wait 1.5;
    while ( true )
    {
        foreach ( person in nb_players() )
        {
            delta = person.origin - spot;
            if ( Abs( delta[2] ) > 76 || Abs( delta[0] ) > 37 || Abs( delta[1] ) > 17 ||
                 person GetStance() != "stand" )
                continue;
            person nb_c_bump( delta[1] );
        }
        wait 0.05;
    }
}

function nb_c_bump( side )
{
    velocity = self GetVelocity();
    speed = 175;
    if ( side < 0 )
        speed = -175;
    self SetVelocity( ( velocity[0], speed, velocity[2] ) );
}

// A relocation may fail harmlessly. Do not force another player, a live
// actor or an active machine to share a landing site.
function nb_c_clear( spot )
{
    foreach ( person in GetPlayers() )
    {
        if ( person != self && IsDefined( person.origin ) && Distance( person.origin, spot ) < 52 )
            return false;
    }
    foreach ( actor in GetAITeamArray( level.zombie_team ) )
    {
        if ( IsDefined( actor ) && IsAlive( actor ) && Distance( actor.origin, spot ) < 72 )
            return false;
    }
    foreach ( node in level.nb_machines )
    {
        if ( IsDefined( node ) && Distance( node.origin, spot ) < 19 )
            return false;
    }
    return true;
}

function nb_c_move( near )
{
    pads = level.nb_c_pads;
    offset = RandomInt( pads.size );
    best = 10000000;
    for ( i = 0; i < pads.size; i++ )
    {
        index = ( offset + i ) % pads.size;
        // B06 deliberately leaves every third pad clear for arrivals.
        if ( nb_active( "B06" ) && index % 3 != 1 )
            continue;
        spot = pads[index];
        if ( !IsDefined( near ) && Distance( self.origin, spot ) < 105 )
            continue;
        if ( !self nb_c_clear( spot ) )
            continue;
        if ( !IsDefined( near ) )
        {
            choice = spot;
            break;
        }
        distance = DistanceSquared( near, spot );
        if ( distance < best )
        {
            best = distance;
            choice = spot;
        }
    }
    if ( !IsDefined( choice ) )
        return false;
    self nb_protect( "c_arrive", 1.25 );
    self SetVelocity( ( 0, 0, 0 ) );
    self SetOrigin( choice + ( 0, 0, 2 ) );
    return true;
}

function nb_c_shuffle()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    while ( true )
    {
        wait 5;
        IPrintLn( "^3Wrong address  /  Moving to 1A in 2s" );
        wait 2;
        foreach ( person in nb_players() )
        {
            if ( !person nb_guarded() )
                person nb_c_move( undefined );
        }
        wait 4;
    }
}

function nb_c_pull()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    center = ( -228, -152, 0 );
    well = nb_prop( center + ( 0, 0, 48 ), "nb_c_well" );
    angle = 0;
    while ( true )
    {
        angle = ( angle + 13 ) % 360;
        well.angles = ( 0, angle, 0 );
        foreach ( person in nb_players() )
        {
            dist = Distance2D( person.origin, center );
            if ( dist < 8 || !person nb_c_visible( center, 320 ) || person nb_m_armored() )
                continue;
            delta = center - person.origin;
            velocity = person GetVelocity();
            pull = 0.18 * Min( 115, 0.8 * dist ) / dist;
            person SetVelocity( ( velocity[0] * 0.82 + delta[0] * pull,
                                  velocity[1] * 0.82 + delta[1] * pull, velocity[2] ) );
        }
        wait 0.05;
    }
}

function nb_c_cracks()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    cracks = [];
    cracks[0] = ( -232, -52, 0 );
    cracks[1] = ( -332, -120, 0 );
    cracks[2] = ( -204, -212, 0 );
    cracks[3] = ( -180, -464, 0 );
    cracks[4] = ( 28, -464, 0 );
    cracks[5] = ( 144, 132, 0 );
    cracks[6] = ( 348, 244, 0 );
    cracks[7] = ( -220, -208, 192 );
    cracks[8] = ( 348, 244, 192 );
    foreach ( spot in cracks )
        nb_prop( spot, "nb_c_fissure" );
    wait 2;
    while ( !level.nb_clear_lava )
    {
        foreach ( person in nb_players() )
        {
            foreach ( spot in cracks )
            {
                d = person.origin - spot;
                if ( Abs( d[2] ) < 10 && Abs( d[0] ) < 26 && Abs( d[1] ) < 10 )
                {
                    person nb_hurt( 26 );
                    break;
                }
            }
        }
        wait 0.45;
    }
}

function nb_c_decaf()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    while ( true )
    {
        foreach ( person in nb_players() )
        {
            if ( !person HasPerk( "specialty_armorvest" ) )
                continue;
            person notify( "specialty_armorvest_stop" );
            person IPrintLn( "^1Decaf  /  Wait until next round to buy Juggernog" );
        }
        wait 5;
    }
}

// The folding wall retraces the owner's floor. On loss of sight or a floor
// change it folds away and starts a fresh approach from behind.
function nb_c_wall( person )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    while ( IsDefined( person ) && zm_utility::is_player_valid( person ) )
    {
        origin = person.origin + ( 0, 0, 34 );
        angles = person GetPlayerAngles();
        dir = AnglesToForward( ( 0, angles[1], 0 ) );
        trace = BulletTrace( origin, origin - dir * 142, false, person );
        if ( trace["fraction"] < 0.32 )
        {
            wait 0.5;
            continue;
        }
        wall = nb_prop( trace["position"] + dir * 6, "nb_c_wall" );
        wall.angles = ( 0, angles[1], 0 );
        wait 1.2;
        while ( IsDefined( person ) && zm_utility::is_player_valid( person ) )
        {
            goal = person.origin + ( 0, 0, 34 );
            delta = goal - wall.origin;
            if ( Abs( delta[2] ) > 40 || Distance( goal, wall.origin ) > 375 )
                break;
            trace = BulletTrace( wall.origin, goal, false, person );
            if ( trace["fraction"] < 1 )
                break;
            dist = Distance2D( goal, wall.origin );
            if ( dist <= 28 )
            {
                if ( dist > 1 )
                {
                    velocity = person GetVelocity();
                    person SetVelocity( ( 220 * delta[0] / dist, 220 * delta[1] / dist, velocity[2] ) );
                }
                person nb_hurt( 24 );
                break;
            }
            facing = VectorToAngles( delta );
            wall.angles = ( 0, facing[1], 0 );
            wall MoveTo( wall.origin + VectorNormalize( delta ) * 7, 0.1 );
            wait 0.1;
        }
        wall nb_retire();
        wait 1.8;
    }
}

// The warden and mist creatures share a clear out-and-back route in 1A.
// They never take ownership of a zombie path node.
function nb_c_patrol( epoch, mist, index )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    lane = [];
    lane[0] = ( -232, 56, 0 );
    lane[1] = ( -232, -48, 0 );
    lane[2] = ( -232, -152, 0 );
    lane[3] = ( -232, -200, 0 );
    lane[4] = ( -332, -200, 0 );
    lane[5] = ( -332, -172, 0 );
    lane[6] = ( -332, -72, 0 );
    lane[7] = ( -332, 24, 0 );
    model = "nb_c_warden";
    steps = 14;
    if ( mist )
    {
        model = "nb_c_mist";
        steps = 22;
    }
    cursor = index % 14;
    if ( cursor > 7 )
        cursor = 14 - cursor;
    walker = nb_prop( lane[cursor], model );
    wait 1.8;
    while ( true )
    {
        index = ( index + 1 ) % 14;
        cursor = index;
        if ( cursor > 7 )
            cursor = 14 - cursor;
        heading = VectorToAngles( lane[cursor] - walker.origin );
        walker.angles = ( 0, heading[1], 0 );
        walker MoveTo( lane[cursor], 0.1 * steps );
        for ( i = 0; i < steps; i++ )
        {
            foreach ( person in nb_players() )
            {
                if ( person nb_guarded() || !person nb_c_visible( walker.origin, 34 ) )
                    continue;
                if ( mist )
                {
                    if ( !person nb_m_armored() && ( !IsDefined( person.nb_c_sick ) || person.nb_c_sick != epoch ) )
                        person thread nb_c_infection( epoch );
                }
                else if ( !IsDefined( person.nb_c_release ) || GetTime() > person.nb_c_release )
                    person thread nb_c_detain( epoch );
            }
            wait 0.1;
        }
    }
}

function nb_c_infection( epoch )
{
    self endon( "disconnect" );
    level endon( "nb_round_over" );
    level endon( "end_game" );
    self.nb_c_sick = epoch;
    self IPrintLn( "^1Mist sickness  /  Silver armor clears it" );
    while ( !self nb_m_armored() && zm_utility::is_player_valid( self ) )
    {
        self nb_hurt( Min( 16, self.health - 1 ) );
        wait 2;
    }
    self.nb_c_sick = undefined;
}

function nb_c_detain( epoch )
{
    self endon( "disconnect" );
    level endon( "end_game" );
    here = self.origin;
    if ( !self nb_c_move( undefined ) )
        return;
    self.nb_c_release = GetTime() + 15500;
    self nb_protect( "c_detain", 3.2 );
    self nb_speed( "c_detain", 0.05 );
    self IPrintLn( "^1Night patrol  /  Detained for 3s" );
    cell = nb_prop( self.origin, "nb_c_cell" );
    wait 3;
    if ( level.nb_epoch != epoch )
        return;
    cell nb_retire();
    self nb_speed( "c_detain", 0.65 );
    if ( zm_utility::is_player_valid( self ) )
        self nb_c_move( here );
    wait 5;
    if ( level.nb_epoch == epoch )
        self nb_speed( "c_detain", 1 );
}

// Bills are personal, and the first wave is always free. Missing a payment
// cannot cost a housemate's points or remove a player's only primary weapon.
function nb_c_rent()
{
    level endon( "end_game" );
    desk = nb_station( "C12", "Check bill or pay rent  /  Free this round", undefined );
    desk SetModel( "nb_c_collector" );
    desk.nb_focus = desk.origin + ( 0, 0, 38 );
    desk thread nb_c_cashier();
    IPrintLn( "^3Rent due  /  First bill next round" );
    while ( true )
    {
        level waittill( "start_of_round" );
        wait 0.15;
        if ( !level.nb_epoch || nb_active( "B03" ) )
            continue;
        billed = level.nb_epoch;
        desk.nb_prompt = "Pay rent  /  Full balance";
        foreach ( person in nb_players() )
        {
            if ( !IsDefined( person.nb_c_debt ) )
                person.nb_c_debt = 0;
            person.nb_c_debt = Min( 6000, person.nb_c_debt + 1000 );
            person.nb_c_due = billed;
            person IPrintLn( "^3Rent  /  Pay " + person.nb_c_debt + " in 1A before round end" );
        }
        level waittill( "nb_round_over" );
        desk.nb_prompt = "Rent office  /  Closed";
        foreach ( person in nb_players() )
        {
            if ( IsDefined( person.nb_c_due ) && person.nb_c_due == billed && person.nb_c_debt > 0 )
                person nb_c_missed();
            person.nb_c_due = undefined;
        }
    }
}

function nb_c_cashier()
{
    level endon( "end_game" );
    while ( true )
    {
        self waittill( "nb_use", person );
        if ( !zm_utility::is_player_valid( person ) )
            continue;
        if ( !IsDefined( person.nb_c_due ) || person.nb_c_due != level.nb_epoch || person.nb_c_debt <= 0 )
        {
            person IPrintLn( "^2No rent due" );
            continue;
        }
        if ( !person nb_charge( person.nb_c_debt ) )
        {
            person IPrintLn( "^3Full payment required  /  " + person.nb_c_debt );
            continue;
        }
        person.nb_c_debt = 0;
        person IPrintLn( "^2Rent paid" );
    }
}

function nb_c_missed()
{
    penalty = RandomInt( 3 );
    guns = self GetWeaponsListPrimaries();
    if ( penalty == 2 )
    {
        self IPrintLn( "^1Unpaid rent  /  Eviction" );
        self nb_hurt( self.health * 20 );
    }
    else if ( penalty == 1 && guns.size > 1 )
    {
        self IPrintLn( "^1Unpaid rent  /  Spare weapon seized" );
        take = guns[0];
        if ( self GetCurrentWeapon() == take )
            take = guns[1];
        self zm_weapons::weapon_take( take );
    }
    else
    {
        self IPrintLn( "^1Unpaid rent  /  Cash seized" );
        if ( IsDefined( self.score ) && self.score > 0 )
            self nb_charge( self.score );
    }
}

// The booths only own the two signed lanes. Walking around the west end is
// always free, even with zero points or a stock door still closed.
function nb_c_toll( key, spot, dir )
{
    level endon( "end_game" );
    desk = nb_station( key, "Cross for 1000  /  Go prone or around for free", spot );
    desk SetModel( "nb_c_turnstile" );
    desk.nb_focus = spot + ( -13 * dir, 0, 37 );
    if ( dir < 0 )
        desk.angles = ( 0, 180, 0 );
    desk thread nb_c_ticket( dir );
    wait 2;
    while ( true )
    {
        foreach ( person in nb_players() )
        {
            delta = person.origin - spot;
            paid = IsDefined( person.nb_c_ticket ) && person.nb_c_ticket == key;
            if ( paid && delta[1] * dir > 14 )
            {
                person.nb_c_ticket = undefined;
                continue;
            }
            if ( Abs( delta[2] ) > 70 || Abs( delta[0] ) > 16 || Abs( delta[1] ) > 13 ||
                 paid || person GetStance() == "prone" )
                continue;
            person nb_c_bump( delta[1] );
        }
        wait 0.05;
    }
}

function nb_c_ticket( dir )
{
    level endon( "end_game" );
    while ( true )
    {
        self waittill( "nb_use", person );
        if ( !zm_utility::is_player_valid( person ) )
            continue;
        if ( ( person.origin[1] - self.origin[1] ) * dir >= 0 )
        {
            person IPrintLn( "^3Wrong way  /  Use the other booth" );
            continue;
        }
        if ( IsDefined( person.nb_c_ticket ) )
        {
            person IPrintLn( "^2Already paid  /  Follow the arrow" );
            continue;
        }
        if ( person nb_charge( 1000 ) )
        {
            person.nb_c_ticket = self.nb_key;
            person IPrintLn( "^2Pass issued  /  Follow the arrow" );
        }
    }
}

// Keep the original spawn budget and pathing. The gauge rides above the
// host, leaving the head and body visible. A pulse targets the old position
// so a moving player can beat the warning even at close range.
function nb_c_boiler( epoch )
{
    level endon( "end_game" );
    while ( level.nb_epoch == epoch && !IsDefined( level.nb_guard ) )
    {
        actor = nb_c_host();
        if ( IsDefined( actor ) )
            break;
        wait 0.2;
    }
    if ( !IsDefined( actor ) || !IsAlive( actor ) || level.nb_epoch != epoch || IsDefined( level.nb_guard ) )
        return;
    level.nb_guard = actor;
    actor.nb_boiler = true;
    if ( !IsDefined( actor.nb_watched ) )
    {
        actor.nb_watched = true;
        actor thread nb_died();
    }
    actor.maxhealth = Int( Min( 1000000, Max( 1600, actor.maxhealth * ( 5.0 + nb_players().size ) ) ) );
    actor.health = actor.maxhealth;
    gauge = nb_prop( actor.origin + ( 0, 0, 82 ), "nb_c_boiler", true );
    IPrintLn( "^1Boiler Guard  /  Clear the orange circle before the steam vents" );
    next = GetTime() + 3000;
    while ( IsDefined( actor ) && IsAlive( actor ) && level.nb_epoch == epoch )
    {
        gauge.origin = actor.origin + ( 0, 0, 82 );
        gauge.angles = ( 0, actor.angles[1], 0 );
        if ( GetTime() >= next )
        {
            level thread nb_c_burst( actor, actor.origin );
            next = GetTime() + 5800;
            if ( actor.health < actor.maxhealth * 0.5 )
                next = GetTime() + 3400;
        }
        wait 0.1;
    }
    gauge nb_retire();
    level.nb_guard = undefined;
}

function nb_c_burst( actor, spot )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    mark = nb_prop( spot, "nb_c_steam" );
    wait 1.35;
    if ( IsDefined( actor ) && IsAlive( actor ) )
    {
        foreach ( person in nb_players() )
        {
            if ( person nb_c_visible( spot, 112 ) )
                person nb_hurt( 55 );
        }
        mark MoveTo( spot + ( 0, 0, 52 ), 0.24 );
        wait 0.25;
    }
    mark nb_retire();
}

function nb_sweep()
{
    if ( !IsDefined( self.nb_item ) || self.nb_item != "X02" )
        return;
    now = GetTime();
    if ( IsDefined( self.nb_sweep_ready ) && now < self.nb_sweep_ready )
    {
        self IPrintLn( "^3Steam purge  /  " + Int( ( self.nb_sweep_ready - now + 999 ) / 1000 ) + "s" );
        return;
    }
    targets = GetAITeamArray( level.zombie_team );
    cleared = 0;
    foreach ( actor in targets )
    {
        if ( !IsDefined( actor ) || !IsAlive( actor ) || !IsDefined( actor.health ) || actor.health < 1 )
            continue;
        if ( !cleared )
            self.nb_sweep_ready = now + 180000;
        actor DoDamage( Int( Min( 1000000000.0, actor.health * 100.0 ) ), actor.origin,
                        self, self, "none", "MOD_TRIGGER_HURT" );
        cleared++;
    }
    if ( cleared )
        IPrintLn( "^3Steam purge  /  Vented the horde" );
    else
        self IPrintLn( "^3No live targets" );
}
