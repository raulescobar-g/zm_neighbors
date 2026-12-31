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
    pads[3] = ( -156, -288, 0 );
    pads[4] = ( -432, -188, 0 );
    pads[5] = ( -396, -168, 0 );
    pads[6] = ( -324, -156, 0 );
    pads[7] = ( -228, -152, 0 );
    pads[8] = ( -156, -148, 0 );
    pads[9] = ( -224, -16, 0 );
    pads[10] = ( -232, -76, 0 );
    pads[11] = ( -348, -40, 0 );
    level.nb_c_pads = pads;

    // Decorative rugs have no traceable player collision. Each pair is
    // the lower floor corner and the opposite corner at the top of the pile.
    textiles = [];
    textiles[0] = ( -227.22, -175.50, 0 );
    textiles[1] = ( -108.77, 1.48, 0.63 );
    textiles[2] = ( -428.24, 21.66, 0 );
    textiles[3] = ( -327.77, 162.61, 0.84 );
    textiles[4] = ( -243.32, -498.25, 0 );
    textiles[5] = ( -198.44, -338.78, 0.29 );
    textiles[6] = ( 222.79, 114.86, 0 );
    textiles[7] = ( 350.22, 200.15, 0.45 );
    textiles[8] = ( -248.19, -125.70, 192 );
    textiles[9] = ( -164.13, -9.96, 193.67 );
    textiles[10] = ( -435.49, 39.33, 192 );
    textiles[11] = ( -349.08, 160.55, 192.72 );
    textiles[12] = ( -264.12, -300.47, 192 );
    textiles[13] = ( -173.36, -234.56, 193.31 );
    textiles[14] = ( 225.99, 70.36, 192 );
    textiles[15] = ( 321.51, 201.88, 193.90 );
    level.nb_c_textiles = textiles;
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
            level.nb_c_roads = [];
            level thread nb_c_works( ( -168, 52, 0 ) );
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
            level thread nb_c_tint( "nb_lens_eclipse", ( 0.74, 0.15, 0.19 ), 0.29 );
            moon = nb_prop( ( -88, 596, 524 ), "nb_c_moon" );
            moon RotateYaw( 45, 60 );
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
            {
                person nb_speed( "c11", 0.60 );
                person thread nb_c_tracks();
            }
            break;
        case "C12":
            level thread nb_c_rent();
            break;
        case "C13":
            level thread nb_c_tint( "nb_lens_mist", ( 0.90, 0.94, 0.99 ), 0.49 );
            for ( i = 0; i < 3; i++ )
                level thread nb_c_patrol( epoch, true, 5 * i );
            break;
        case "C14":
            level thread nb_c_toll( "C14A", ( -184, -188, 0 ), 1 );
            level thread nb_c_toll( "C14B", ( -152, -188, 0 ), -1 );
            break;
        case "X01":
            level.nb_power_out = true;
            level thread nb_c_tint( "nb_lens_night", ( 0.005, 0.012, 0.026 ), 0.67 );
            IPrintLn( "^1Grid failure  /  Shop power returns next round" );
            break;
        case "X02":
            level thread nb_c_boiler( epoch );
            break;
    }
}

// Keep each filter independent of permanent weather and temporary floods.
function nb_c_tint( shader, color, intensity )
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
    // Larger widths wrap in the client. Keep the same overscan as the
    // stock-size blackout and the other full-screen passes.
    veil SetShader( shader, 1000, 600 );
    veil.color = color;
    veil.alpha = 0;
    veil FadeOverTime( 0.8 );
    veil.alpha = intensity;
    level waittill( "nb_round_over" );
    veil FadeOverTime( 0.35 );
    veil.alpha = 0;
    wait 0.4;
    veil Destroy();
}

// Let the engine interpolate between server samples. The pressure gauge
// has two faces, so either one can follow the actor without a half-turn.
function nb_c_track( position )
{
    if ( DistanceSquared( self.origin, position ) > 0.01 )
        self MoveTo( position, 0.05 );
}

function nb_c_turn( heading, seconds, two_sided )
{
    turn = heading - self.angles[1];
    while ( turn > 180 )
        turn -= 360;
    while ( turn < -180 )
        turn += 360;
    if ( two_sided && turn > 90 )
        turn -= 180;
    if ( two_sided && turn < -90 )
        turn += 180;
    if ( Abs( turn ) > 0.5 )
        self RotateYaw( turn, seconds );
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
        dish RotateYaw( 1800, 30 );
        next = GetTime() + 1200;
        while ( IsDefined( actor ) && IsAlive( actor ) )
        {
            dish nb_c_track( actor.origin + ( 0, 0, 77 ) );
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
            wait 0.05;
        }
        dish nb_retire();
        wait 2;
    }
}

function nb_c_bolt( start, direction )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    // One straight flight, limited by the first wall. The original bolt
    // traveled 48 steps of 11 units over 2.4s.
    bolt = nb_prop( start, "nb_c_bolt" );
    trace = BulletTrace( start, start + direction * 528, false, bolt );
    finish = trace["position"];
    duration = Distance( start, finish ) / 220.0;
    if ( duration < 0.05 )
    {
        bolt nb_retire();
        return;
    }
    bolt.angles = VectorToAngles( direction );
    bolt MoveTo( finish, duration );
    arrival = GetTime() + Int( 1000 * duration );
    while ( GetTime() < arrival )
    {
        wait 0.05;
        dest = bolt.origin;
        foreach ( person in nb_players() )
        {
            if ( person nb_c_struck( start, dest ) )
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

// Clip the traveled segment to the player's height first, then test the
// nearest point on it. Grazing shots no longer depend on the server tick.
function nb_c_struck( start, dest )
{
    eye = self GetEye();
    delta = dest - start;
    low = self.origin[2] - start[2];
    high = eye[2] + 8 - start[2];
    first = 0.0;
    last = 1.0;
    if ( Abs( delta[2] ) > 0.001 )
    {
        a = low / delta[2];
        b = high / delta[2];
        first = Max( 0.0, Min( a, b ) );
        last = Min( 1.0, Max( a, b ) );
        if ( first > last )
            return false;
    }
    else if ( low > 0 || high < 0 )
        return false;
    flat = ( delta[0], delta[1], 0 );
    length_sq = VectorDot( flat, flat );
    t = first;
    if ( length_sq > 0.001 )
        t = Max( first, Min( last, VectorDot( eye - start, flat ) / length_sq ) );
    hit = start + delta * t;
    return Distance2D( hit, eye ) <= 17 && self nb_c_visible( hit - ( 0, 0, 30 ), 70 );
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
    nb_prop( level.nb_c_pads[0], "nb_c_refuge" );
    nb_prop( level.nb_c_pads[1], "nb_c_refuge_bedroom" );
    nb_prop( level.nb_c_pads[2], "nb_c_refuge_hall" );
    nb_prop( level.nb_c_pads[3], "nb_c_refuge" );
    while ( true )
    {
        IPrintLn( "^3Fire in 1A  /  Reach a blue ring or leave in 5s" );
        wait 5;
        heat = [];
        for ( i = 4; i < level.nb_c_pads.size; i++ )
        {
            spot = level.nb_c_pads[i];
            // Keep the entire flame footprint outside the blue strips.
            if ( i == 9 )
                spot += ( 0, -12, 0 );
            if ( i == 11 )
                spot += ( 12, -16, 0 );
            flame = nb_prop( spot, "nb_c_flame" );
            flame.angles = ( 0, RandomInt( 360 ), 0 );
            flame RotateYaw( 24 - 48 * ( i % 2 ), 0.9, 0.1, 0.2 );
            heat[heat.size] = flame;
        }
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
    level.nb_c_roads[level.nb_c_roads.size] = spot;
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
    if ( side < 0 || ( side == 0 && velocity[1] > 0 ) )
        speed = -175;
    // Do not fight a player already moving away from the obstruction.
    if ( speed * velocity[1] < 175 * 70 )
        self SetVelocity( ( velocity[0], speed, velocity[2] ) );
}

// A relocation may fail harmlessly. Do not force another player, a live
// actor or an active machine to share a landing site.
function nb_c_clear( spot )
{
    foreach ( person in GetPlayers() )
    {
        if ( person != self && IsDefined( person.origin ) && Abs( person.origin[2] - spot[2] ) < 72 &&
             Distance2D( person.origin, spot ) < 52 )
            return false;
    }
    foreach ( actor in GetAITeamArray( level.zombie_team ) )
    {
        if ( IsDefined( actor ) && IsAlive( actor ) && Abs( actor.origin[2] - spot[2] ) < 72 &&
             Distance2D( actor.origin, spot ) < 72 )
            return false;
    }
    foreach ( node in level.nb_machines )
    {
        if ( IsDefined( node ) && Abs( node.origin[2] - spot[2] ) < 72 &&
             Distance2D( node.origin, spot ) < 38 )
            return false;
    }
    return true;
}

// The flat pads are shared with other events. Reserve the running track
// once built and the whole treadmill belt, not just its control panel.
// A holding cell can extend 22 units beyond the center of an arrival.
function nb_c_landing( spot, obstacles )
{
    if ( IsDefined( level.nb_unlocked["B12"] ) && Abs( spot[0] + 224 ) < 42 )
        return false;
    if ( IsDefined( level.nb_machines["M15"] ) )
    {
        delta = spot - level.nb_machines["M15"].origin;
        if ( Abs( delta[0] ) < 41 && Abs( delta[1] ) < 53 )
            return false;
    }
    foreach ( block in obstacles )
    {
        if ( Distance2D( spot, block ) < 49 )
            return false;
    }
    if ( IsDefined( level.nb_c_walkers ) )
    {
        foreach ( walker in level.nb_c_walkers )
        {
            if ( IsDefined( walker ) && Distance2D( spot, walker.origin ) < 38 )
                return false;
        }
    }
    return true;
}

function nb_c_move( near )
{
    pads = level.nb_c_pads;
    obstacles = nb_c_obstacles();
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
        if ( !nb_c_landing( spot, obstacles ) || !self nb_c_clear( spot ) )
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
    self thread nb_c_arrival();
    self SetVelocity( ( 0, 0, 0 ) );
    self SetOrigin( choice + ( 0, 0, 2 ) );
    return true;
}

// Only the player being relocated gets a short blink at the cut.
function nb_c_arrival()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    blink = NewClientHudElem( self );
    blink.horzAlign = "center";
    blink.vertAlign = "middle";
    blink.alignX = "center";
    blink.alignY = "middle";
    blink.sort = -18;
    blink.foreground = false;
    blink.archived = false;
    blink.hideWhenInMenu = true;
    blink SetShader( "white", 1000, 600 );
    blink.color = ( 0.04, 0.06, 0.08 );
    blink.alpha = 0.48;
    blink FadeOverTime( 0.25 );
    blink.alpha = 0;
    wait 0.3;
    blink Destroy();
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
    next_spin = 0;
    while ( true )
    {
        if ( GetTime() >= next_spin )
        {
            well RotateYaw( 4680, 18 );
            next_spin = GetTime() + 18000;
        }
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
    seams = [];
    foreach ( spot in cracks )
    {
        if ( seams.size == 0 )
            seam = nb_prop( spot, "nb_c_fissure_rug" );
        else if ( seams.size == 3 )
            seam = nb_prop( spot, "nb_c_fissure_runner" );
        else
            seam = nb_prop( spot, "nb_c_fissure" );
        if ( seams.size % 2 )
            seam.angles = ( 0, 180, 0 );
        seams[seams.size] = seam;
    }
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
    foreach ( seam in seams )
        seam nb_retire();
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
            person thread nb_c_drop();
            person IPrintLn( "^1Decaf  /  Wait until next round to buy Juggernog" );
        }
        wait 5;
    }
}

// Skip stairs, jumps, curbs and furniture. All four corners must have
// support at the same height as the center of the footprint.
function nb_c_floor( spot, along, across )
{
    above = ( 0, 0, 7 );
    trace = BulletTrace( spot + above, spot - above, false, self );
    floor = trace["position"];
    if ( trace["fraction"] >= 1 || Abs( floor[2] - spot[2] ) > 1.5 )
        return undefined;
    for ( a = -1; a <= 1; a += 2 )
    {
        for ( b = -1; b <= 1; b += 2 )
        {
            corner = floor + along * a + across * b;
            edge = BulletTrace( corner + above, corner - above, false, self );
            if ( edge["fraction"] >= 1 || Distance( edge["position"], corner ) > 0.08 )
                return undefined;
        }
    }
    // Project both local half-axes, allowing a unit for fringes. A print
    // or fallen bottle may rest on a rug but cannot bridge two heights.
    x = Abs( along[0] ) + Abs( across[0] ) + 1;
    y = Abs( along[1] ) + Abs( across[1] ) + 1;
    for ( i = 0; i < level.nb_c_textiles.size; i += 2 )
    {
        lo = level.nb_c_textiles[i];
        hi = level.nb_c_textiles[i + 1];
        if ( Abs( floor[2] - lo[2] ) > 2 || floor[0] + x < lo[0] || floor[0] - x > hi[0] ||
             floor[1] + y < lo[1] || floor[1] - y > hi[1] )
            continue;
        if ( floor[0] - x < lo[0] || floor[0] + x > hi[0] ||
             floor[1] - y < lo[1] || floor[1] + y > hi[1] )
            return undefined;
        return ( floor[0], floor[1], Max( floor[2], hi[2] ) );
    }
    return floor;
}

function nb_c_dry()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    wait 3;
    // nb_retire notifies nb_finished before deleting its model. Only the
    // parallel round cleanup should cancel itself on that notification.
    self nb_retire();
}

// A lost drink leaves an empty bottle. The fall and small rebound are
// visual only. Refuse a toss through a wall or onto a ledge.
function nb_c_drop()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    level endon( "nb_round_over" );
    angles = self GetPlayerAngles();
    flat = ( 0, angles[1], 0 );
    forward = AnglesToForward( flat );
    right = AnglesToRight( flat );
    spot = self.origin + forward * 34 + right * 8;
    floor = self nb_c_floor( spot, forward * 5, right * 6.4 );
    if ( !IsDefined( floor ) )
        return;
    target = floor + ( 0, 0, 2.24 );
    launch = target - forward * 13 + ( 0, 0, 30 );
    path = BulletTrace( self GetEye(), launch, false, self );
    fall = BulletTrace( launch, target, false, self );
    low = BulletTrace( self.origin + ( 0, 0, 6 ), target, false, self );
    if ( path["fraction"] < 1 || fall["fraction"] < 1 || low["fraction"] < 1 )
        return;
    bottle = nb_prop( launch, "nb_c_empty" );
    bottle thread nb_c_dry();
    bottle.angles = ( -64, angles[1] + 90, 0 );
    bottle RotatePitch( 64, 0.3 );
    bottle MoveTo( target - forward * 2, 0.3, 0.25, 0 );
    wait 0.3;
    bottle RotateRoll( 102, 0.35, 0, 0.15 );
    bottle MoveTo( target + ( 0, 0, 1.8 ), 0.1, 0, 0.08 );
    wait 0.1;
    bottle MoveTo( target + forward * 1.4, 0.1, 0.08, 0 );
    wait 0.1;
    bottle MoveTo( target + forward * 2, 0.15, 0, 0.1 );
}

// Spend at most four temporary prints per player, only while actually
// taking steps during the opening seconds of Heavy Boots.
function nb_c_tracks()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    level endon( "nb_round_over" );
    anchor = self.origin;
    side = 1;
    prints = 0;
    for ( i = 0; i < 80 && prints < 4; i++ )
    {
        wait 0.1;
        if ( !zm_utility::is_player_valid( self ) || self nb_m_armored() )
            return;
        delta = self.origin - anchor;
        step = Distance2D( self.origin, anchor );
        if ( step < 15 )
            continue;
        anchor = self.origin;
        if ( step > 42 || Abs( delta[2] ) > 2 || self GetStance() != "stand" )
            continue;
        heading = VectorToAngles( ( delta[0], delta[1], 0 ) );
        forward = AnglesToForward( heading );
        right = AnglesToRight( heading );
        spot = anchor - forward * 4 + right * ( side * 3 );
        floor = self nb_c_floor( spot, forward * 6, right * 2.67 );
        if ( !IsDefined( floor ) )
            continue;
        imprint = nb_prop( floor, "nb_c_tread" );
        imprint.angles = ( 0, heading[1], 0 );
        imprint thread nb_c_dry();
        side = -side;
        prints++;
    }
}

// The wall is almost 70 units wide. If it would start inside a live
// zombie or clip a doorway, try the two nearby bearings behind the player.
// Never turn a blocked rear approach into a surprise attack from the side.
function nb_c_wall_start( origin, yaw )
{
    choice = undefined;
    best = 1000;
    minimum = 0.32;
    actors = GetAITeamArray( level.zombie_team );
    for ( i = 0; i < 3; i++ )
    {
        turn = yaw;
        if ( i == 1 )
            turn += 23;
        if ( i == 2 )
            turn -= 23;
        dir = AnglesToForward( ( 0, turn, 0 ) );
        right = AnglesToRight( ( 0, turn, 0 ) );
        trace = BulletTrace( origin, origin - dir * 142, false, self );
        if ( i == 0 )
        {
            if ( trace["fraction"] < 0.32 )
                return undefined;
            minimum = Max( 0.32, trace["fraction"] * 0.9 );
        }
        if ( trace["fraction"] < minimum )
            continue;
        spot = trace["position"] + dir * 6;
        support = BulletTrace( spot, spot - ( 0, 0, 38 ), false, self );
        floor = support["position"];
        if ( support["fraction"] >= 1 || Abs( spot[2] - floor[2] - 34 ) > 3 )
            continue;
        cost = 0;
        for ( side = -1; side <= 1; side += 2 )
        {
            edge = BulletTrace( spot, spot + right * ( side * 35 ), false, self );
            if ( edge["fraction"] < 1 )
                cost += 2;
        }
        foreach ( actor in actors )
        {
            if ( !IsDefined( actor ) || !IsAlive( actor ) )
                continue;
            delta = actor.origin - spot;
            if ( Abs( delta[2] ) < 70 && Abs( VectorDot( delta, dir ) ) < 21 &&
                 Abs( VectorDot( delta, right ) ) < 51 )
                cost++;
        }
        if ( cost < best )
        {
            best = cost;
            choice = spot;
        }
        if ( !cost )
            break;
    }
    return choice;
}

// The rolling wall retraces the owner's floor. On loss of sight or a floor
// change it disappears and starts a fresh approach from behind.
function nb_c_wall( person )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    while ( IsDefined( person ) && zm_utility::is_player_valid( person ) )
    {
        // Start on the floor even when the target is jumping. Keep the
        // wheel axles there until line of sight or floor level changes.
        ground = BulletTrace( person.origin + ( 0, 0, 4 ), person.origin - ( 0, 0, 52 ), false, person );
        if ( ground["fraction"] >= 1 )
        {
            wait 0.25;
            continue;
        }
        origin = ground["position"] + ( 0, 0, 34 );
        angles = person GetPlayerAngles();
        start = person nb_c_wall_start( origin, angles[1] );
        if ( !IsDefined( start ) )
        {
            wait 0.5;
            continue;
        }
        wall = nb_prop( start, "nb_c_wall" );
        heading = VectorToAngles( origin - start );
        wall.angles = ( 0, heading[1], 0 );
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
            flat = ( delta[0], delta[1], 0 );
            facing = VectorToAngles( flat );
            wall nb_c_turn( facing[1], 0.1, false );
            wall MoveTo( wall.origin + flat * ( 7.0 / dist ), 0.1 );
            wait 0.1;
        }
        wall nb_retire();
        wait 1.8;
    }
}

function nb_c_waypoint( index )
{
    step = index % 14;
    if ( step > 7 )
        return 14 - step;
    return step;
}

// The Express car occupies the full width of the east passage. This
// second 580-unit circuit keeps both walking speeds and both loop times.
function nb_c_west_lane()
{
    west = [];
    west[0] = ( -332, 20, 0 );
    west[1] = ( -332, -164, 0 );
    west[2] = ( -412, -164, 0 );
    west[3] = ( -412, -200, 0 );
    west[4] = ( -272, -200, 0 );
    west[5] = ( -272, -160, 0 );
    west[6] = ( -316, -160, 0 );
    west[7] = ( -316, -216, 0 );
    return west;
}

// Check other rolls at junctions, including the next job of a moving
// Maintenance bot. Use the same 39-unit separation when choosing a start.
function nb_c_obstacles()
{
    obstacles = [];
    if ( IsDefined( level.nb_b_spawn ) )
        obstacles[obstacles.size] = level.nb_b_spawn;
    if ( nb_active( "C03" ) && IsDefined( level.nb_c_roads ) )
    {
        foreach ( position in level.nb_c_roads )
            obstacles[obstacles.size] = position;
    }
    if ( IsDefined( level.nb_maintenance_bot ) )
    {
        bot = level.nb_maintenance_bot;
        obstacles[obstacles.size] = bot.origin;
        if ( IsDefined( bot.nb_destination ) && Distance2D( bot.origin, bot.nb_destination ) > 1 )
        {
            delta = bot.nb_destination - bot.origin;
            for ( i = 1; i <= 5; i++ )
                obstacles[obstacles.size] = bot.origin + delta * ( 0.2 * i );
        }
    }
    return obstacles;
}

function nb_c_clear_run( start, finish, obstacles )
{
    length = Distance2D( start, finish );
    if ( length < 1 )
        return start;
    direction = VectorNormalize( finish - start );
    foreach ( block in obstacles )
    {
        ahead = VectorDot( block - start, direction );
        if ( ahead <= 0 )
            continue;
        near = start + direction * Min( length, ahead );
        if ( Distance2D( near, block ) < 39 )
            length = Max( 0, ahead - 39 );
    }
    return start + direction * length;
}

// The warden and mist creatures share a clear out-and-back route in 1A.
// They never take ownership of a zombie path node. Move at a steady speed
// on each straight, slowing only at corners and at the ends of the route.
function nb_c_patrol( epoch, mist, index )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    lane = [];
    lane[0] = ( -232, 60, 0 );
    lane[1] = ( -232, -48, 0 );
    lane[2] = ( -232, -152, 0 );
    lane[3] = ( -232, -200, 0 );
    lane[4] = ( -332, -200, 0 );
    lane[5] = ( -332, -172, 0 );
    lane[6] = ( -332, -72, 0 );
    lane[7] = ( -332, 20, 0 );
    detour = IsDefined( level.nb_unlocked["B12"] );
    if ( detour )
        lane = nb_c_west_lane();
    model = "nb_c_warden";
    stride = 2.95;
    if ( mist )
    {
        model = "nb_c_mist";
        stride = 1.88;
    }
    // Several encounters can be dealt together. Keep their starts apart
    // even when a job blocks a normal corner. Thirds of a straight serve
    // as additional launches with the same speed and the same next turn.
    if ( !IsDefined( level.nb_c_walking_epoch ) || level.nb_c_walking_epoch != epoch )
    {
        level.nb_c_walking_epoch = epoch;
        level.nb_c_walkers = [];
    }
    base = index;
    while ( true )
    {
        obstacles = nb_c_obstacles();
        for ( i = 0; i < 42; i++ )
        {
            index = ( base + Int( i / 3 ) ) % 14;
            start = lane[nb_c_waypoint( index )];
            target = lane[nb_c_waypoint( index + 1 )];
            start = start + ( target - start ) * ( ( i % 3 ) / 3.0 );
            run = nb_c_clear_run( start, target, obstacles );
            clear = Distance2D( start, run ) >= 24;
            foreach ( block in obstacles )
            {
                if ( Distance2D( start, block ) < 39 )
                    clear = false;
            }
            foreach ( other in level.nb_c_walkers )
            {
                if ( IsDefined( other ) && Distance2D( start, other.origin ) < 32 )
                    clear = false;
            }
            if ( clear )
                break;
        }
        if ( clear )
            break;
        wait 0.25;
    }
    walker = nb_prop( start, model );
    level.nb_c_walkers[level.nb_c_walkers.size] = walker;
    walker.nb_destination = start;
    heading = VectorToAngles( target - start );
    walker.angles = ( 0, heading[1], 0 );
    wait 1.8;
    ease_in = 0.15;
    while ( true )
    {
        start = ( walker.origin[0], walker.origin[1], 0 );
        index = ( index + 1 ) % 14;
        cursor = nb_c_waypoint( index );
        target = lane[cursor];
        finish = nb_c_clear_run( start, target, nb_c_obstacles() );
        blocked = Distance2D( finish, target ) > 0.5;
        if ( blocked )
            index = ( 14 - index ) % 14;
        // Reverse before a shared obstacle, then rejoin the same path.
        // A very short run could end before a corner turn had finished.
        if ( Distance2D( start, finish ) < 24 )
        {
            wait 0.1;
            continue;
        }
        steps = Int( Distance2D( start, finish ) / stride + 0.5 );
        heading = VectorToAngles( finish - start );
        walker nb_c_turn( heading[1], 0.3, false );
        ease_out = 0;
        if ( detour || blocked || cursor == 0 || cursor == 3 || cursor == 4 || cursor == 7 )
            ease_out = 0.15;
        if ( mist && cursor % 2 == 0 )
            finish = finish + ( 0, 0, 3 );
        walker.nb_destination = finish;
        walker MoveTo( finish, 0.05 * steps, ease_in, ease_out );
        ease_in = ease_out;
        for ( i = 0; i < steps; i++ )
        {
            contact = ( walker.origin[0], walker.origin[1], 0 );
            foreach ( person in nb_players() )
            {
                if ( person nb_guarded() || !person nb_c_visible( contact, 34 ) )
                    continue;
                if ( mist )
                {
                    if ( !person nb_m_armored() && ( !IsDefined( person.nb_c_sick ) || person.nb_c_sick != epoch ) )
                        person thread nb_c_infection( epoch );
                }
                else if ( !IsDefined( person.nb_c_release ) || GetTime() > person.nb_c_release )
                    person thread nb_c_detain( epoch );
            }
            wait 0.05;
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
    // A crowded arrival should not rescan the entire level every tick.
    self.nb_c_release = GetTime() + 500;
    if ( !self nb_c_move( undefined ) )
        return;
    self.nb_c_release = GetTime() + 15500;
    self nb_protect( "c_detain", 3.2 );
    self nb_speed( "c_detain", 0.05 );
    self IPrintLn( "^1Night patrol  /  Detained for 3s" );
    cell = nb_prop( self.origin - ( 0, 0, 2 ), "nb_c_cell" );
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
    desk = nb_station( "C12", "Check bill or pay rent  /  Free this round", undefined, "nb_c_collector" );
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
    desk = nb_station( key, "Cross for 1000  /  Go prone or around for free", spot, "nb_c_turnstile" );
    desk.nb_focus = spot + ( -13 * dir, 0, 37 );
    if ( dir < 0 )
        desk.angles = ( 0, 180, 0 );
    ready = GetTime() + 2000;
    desk thread nb_c_ticket( dir );
    // Give the physical post one server tick to arrive before the arm.
    wait 0.05;
    if ( !IsDefined( desk ) )
        return;
    arm = nb_prop( spot + ( -13 * dir, 5.25 * dir, 26 ), "nb_c_arm", true );
    arm.angles = desk.angles;
    raised = false;
    moving_until = 0;
    hold_until = 0;
    while ( IsDefined( desk ) && IsDefined( arm ) )
    {
        now = GetTime();
        foreach ( person in nb_players() )
        {
            delta = person.origin - spot;
            paid = IsDefined( person.nb_c_ticket ) && person.nb_c_ticket == key;
            if ( paid && Abs( delta[2] ) <= 70 && Distance2D( spot, person.origin ) <= 100 )
                hold_until = now + 400;
            if ( paid && delta[1] * dir > 14 )
            {
                person.nb_c_ticket = undefined;
                continue;
            }
            if ( now < ready || Abs( delta[2] ) > 70 || Abs( delta[0] ) > 16 || Abs( delta[1] ) > 13 ||
                 paid || person GetStance() == "prone" )
                continue;
            person nb_c_bump( delta[1] );
        }
        // One physical arm per lane. Two simultaneous purchases extend
        // the same opening without interrupting a rotation already in flight.
        wanted = now < hold_until;
        if ( now >= moving_until && raised != wanted )
        {
            if ( wanted )
                arm RotatePitch( -78, 0.35, 0.1, 0.1 );
            else
                arm RotatePitch( 78, 0.35, 0.1, 0.1 );
            raised = wanted;
            moving_until = now + 400;
        }
        wait 0.05;
    }
    if ( IsDefined( arm ) )
        arm nb_retire();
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
    gauge.angles = ( 0, actor.angles[1], 0 );
    next_turn = GetTime() + 200;
    IPrintLn( "^1Boiler Guard  /  Clear the orange circle before the steam vents" );
    next = GetTime() + 3000;
    while ( IsDefined( actor ) && IsAlive( actor ) && level.nb_epoch == epoch )
    {
        gauge nb_c_track( actor.origin + ( 0, 0, 82 ) );
        if ( GetTime() >= next_turn )
        {
            gauge nb_c_turn( actor.angles[1], 0.2, true );
            next_turn = GetTime() + 200;
        }
        if ( GetTime() >= next )
        {
            level thread nb_c_burst( actor, actor.origin );
            next = GetTime() + 5800;
            if ( actor.health < actor.maxhealth * 0.5 )
                next = GetTime() + 3400;
        }
        wait 0.05;
    }
    gauge nb_retire();
    level.nb_guard = undefined;
}

function nb_c_burst( actor, spot )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    mark = nb_prop( spot, "nb_c_steam" );
    mark RotateYaw( 15, 1.35, 0.2, 0.1 );
    wait 1.35;
    mark nb_retire();
    if ( IsDefined( actor ) && IsAlive( actor ) )
    {
        foreach ( person in nb_players() )
        {
            if ( person nb_c_visible( spot, 112 ) )
                person nb_hurt( 55 );
        }
        vapor = nb_prop( spot - ( 0, 0, 4 ), "nb_c_vapor" );
        vapor MoveTo( spot + ( 0, 0, 16 ), 0.55, 0, 0.28 );
        vapor RotateYaw( 12, 0.6, 0.12, 0.25 );
        wait 0.65;
        vapor nb_retire();
    }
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
