// Effects that temporarily change the surroundings.
function nb_b_surge()
{
    level endon( "nb_round_over" );
    level endon( "end_game" );
    if ( IsDefined( level.nb_m_flood ) )
        return;
    // The deal requires the garden door to be open. The outside stairs
    // reach the upper gallery without buying another door.
    IPrintLnBold( "^1Flood warning / Reach the upper gallery in 20 seconds" );
    water = nb_prop( ( 65, -54, 0.8 ), "nb_m_water" );
    water MoveTo( ( 65, -54, 15 ), 15, 0.8, 0 );
    water waittill( "movedone" );
    IPrintLnBold( "^3Five seconds to high ground!" );
    water MoveTo( ( 65, -54, 96 ), 5.0, 1, 0 );
    water waittill( "movedone" );
    water MoveTo( ( 65, -54, 129 ), 3, 0, 1.45 );
    for ( pulse = 0; pulse < 16; pulse++ )
    {
        foreach ( person in nb_players() )
        {
            if ( person.origin[2] < 110 )
                person nb_hurt( 39 );
        }
        wait 0.8;
    }
    water MoveTo( ( 65, -54, -4 ), 4, 0.6, 0.9 );
    water waittill( "movedone" );
    water nb_retire();
}

function nb_b_snow()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    level thread nb_b_haze();
    foreach ( person in nb_players() )
        person thread nb_b_flakes();
}

function nb_b_haze()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    snow = nb_b_veil( ( 0.87, 0.94, 1 ), "nb_lens_frost" );
    level thread nb_b_clear_veil( snow );
    snow FadeOverTime( 4 );
    snow.alpha = 0.76;
    wait 20;
    snow FadeOverTime( 4 );
    snow.alpha = 0;
    wait 4;
    snow Destroy();
}

function nb_b_veil( color, shader = "white" )
{
    layer = NewHudElem();
    layer.horzAlign = "center";
    layer.vertAlign = "middle";
    layer.alignX = "center";
    layer.alignY = "middle";
    layer.foreground = false;
    layer.hideWhenInMenu = true;
    layer.archived = false;
    layer.sort = -16;
    layer SetShader( shader, 1000, 600 );
    layer.color = color;
    layer.alpha = 0;
    return layer;
}

function nb_b_clear_veil( layer )
{
    level waittill( "nb_round_over" );
    if ( IsDefined( layer ) )
    {
        layer FadeOverTime( 0.35 );
        layer.alpha = 0;
        wait 0.4;
        layer Destroy();
    }
}

function nb_b_flakes()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    self endon( "disconnect" );
    // Pre-fill the near field, then introduce fresh snow above the viewer.
    // A layer falls in one uninterrupted trajectory and retires below floor.
    level thread nb_b_drift( self.origin, 14, 2.35 );
    for ( i = 0; i < 17; i++ )
    {
        velocity = self GetVelocity();
        point = self.origin + ( velocity[0], velocity[1], 0 ) * 0.75;
        level thread nb_b_drift( point, 128, 4 );
        wait 1.5;
    }
}

function nb_b_drift( point, height, duration )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    snow = nb_prop( point + ( 0, 0, height ), "nb_flakes" );
    snow.angles = ( 0, RandomInt( 360 ), 0 );
    snow MoveTo( point + ( 36 + RandomInt( 18 ), -12 + RandomInt( 24 ), -150 ), duration );
    snow waittill( "movedone" );
    snow nb_retire();
}

// A non-solid prop must not give players another perch. Check both the
// actual firing line and the explosion position of thrown grenades.
function nb_b_bomb()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    IPrintLnBold( "^1Any hit on the yellow bomb ends the game" );
    bomb = nb_prop( ( -269, 32, 0 ), "nb_bomb" );
    bomb PlaySound( "zmb_perks_power_on" );
    wait 1;
    level.nb_bomb = bomb;
    bomb thread nb_b_impacts();
}

function nb_b_impacts()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    self SetCanDamage( true );
    while ( true )
    {
        self waittill( "damage", amount, who );
        if ( amount > 0 && IsDefined( who ) && IsPlayer( who ) )
        {
            trace = BulletTrace( who GetEye(), self.origin + ( 0, 0, 24 ), false, who );
            if ( trace["fraction"] == 1 )
                level thread nb_b_detonate();
        }
    }
}

function nb_b_shot( eye, direction )
{
    base = level.nb_bomb.origin;
    center = base + ( 0, 0, 25.8 );
    depth = VectorDot( center - eye, direction );
    if ( depth < -29 || Distance( eye + direction * depth, center ) > 29 )
        return;

    // Clip the shot at the first wall. Visibility of the center alone
    // would miss a visible light or count a shot through a door jamb.
    trace = BulletTrace( eye, eye + direction * ( depth + 30 ), false, self );
    a = eye - base;
    b = trace["position"] - base;
    if ( a[2] > b[2] )
    {
        swap = a;
        a = b;
        b = swap;
    }
    // Each pair is (height, radius) from the canister, shoulder and lamp.
    if ( nb_b_band( a, b, 0, 9.42, 0.57, 10.91 ) ||
         nb_b_band( a, b, 0.57, 10.91, 1.34, 11.28 ) ||
         nb_b_band( a, b, 1.34, 11.28, 3.8, 11.18 ) ||
         nb_b_band( a, b, 3.8, 11.18, 6.24, 11.49 ) ||
         nb_b_band( a, b, 6.24, 10.94, 34.74, 10.94 ) ||
         nb_b_band( a, b, 34.74, 11.07, 35.29, 11.49 ) ||
         nb_b_band( a, b, 35.29, 11.49, 36.7, 11.49 ) ||
         nb_b_band( a, b, 36.7, 11.49, 37.69, 10.52 ) ||
         nb_b_band( a, b, 37.69, 10.52, 39.82, 10.04 ) ||
         nb_b_band( a, b, 39.82, 10.04, 42.21, 8.91 ) ||
         nb_b_band( a, b, 42.21, 8.91, 43.94, 7.27 ) ||
         nb_b_band( a, b, 43.94, 7.27, 44.84, 5.67 ) ||
         nb_b_band( a, b, 44.84, 5.67, 47.17, 4.95 ) ||
         nb_b_band( a, b, 47.17, 3.82, 49.46, 3.79 ) ||
         nb_b_band( a, b, 49.46, 3.79, 51.17, 2.55 ) ||
         nb_b_band( a, b, 51.17, 2.55, 51.58, 0.34 ) )
        level thread nb_b_detonate();
}

function nb_b_band( a, b, low, r0, high, r1 )
{
    if ( b[2] < low || a[2] > high )
        return false;
    // Clip to this vertical slice, including completely horizontal shots.
    path = b - a;
    if ( path[2] > 0.00001 )
    {
        if ( b[2] > high )
            b = a + path * ( ( high - a[2] ) / path[2] );
        if ( a[2] < low )
            a += path * ( ( low - a[2] ) / path[2] );
    }
    // Divide each end by its local radius. A straight ray through the
    // taper projects to a line segment against the unit circle.
    slope = ( r1 - r0 ) / ( high - low );
    first = r0 + ( a[2] - low ) * slope;
    last = r0 + ( b[2] - low ) * slope;
    p = ( a[0] / first, a[1] / first, 0 );
    q = ( b[0] / last, b[1] / last, 0 );
    delta = q - p;
    length_sq = VectorDot( delta, delta );
    if ( length_sq > 0.000001 )
        p += delta * Max( 0, Min( 1, ( 0 - VectorDot( p, delta ) ) / length_sq ) );
    return VectorDot( p, p ) <= 1;
}

function nb_b_grenades()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    while ( true )
    {
        self waittill( "grenade_fire", grenade );
        if ( IsDefined( grenade ) && IsDefined( level.nb_bomb ) )
            grenade thread nb_b_blast();
    }
}

function nb_b_blast()
{
    level endon( "nb_round_over" );
    level endon( "end_game" );
    self waittill( "explode", position );
    if ( !IsDefined( position ) || !IsDefined( level.nb_bomb ) )
        return;
    target = level.nb_bomb.origin + ( 0, 0, 24 );
    if ( Distance( position, target ) <= 136 )
    {
        trace = BulletTrace( position, target, false, self );
        if ( trace["fraction"] == 1 )
            level thread nb_b_detonate();
    }
}

function nb_b_detonate()
{
    level endon( "end_game" );
    if ( !IsDefined( level.nb_bomb ) )
        return;
    level.nb_bomb = undefined;
    flash = nb_b_veil( ( 1, 1, 1 ) );
    flash.alpha = 1;
    IPrintLnBold( "^1Detonation" );
    wait 0.7;
    flash Destroy();
    level notify( "end_game" );
}

// Face the first warning toward the viewer. Once active, track open ground
// independently of their aim so looking into a corner cannot park the storm.
function nb_b_funnel( moving = false )
{
    base = self.origin;
    floor = BulletTrace( base + ( 0, 0, 8 ), base - ( 0, 0, 108 ), false, self );
    if ( floor["fraction"] < 1 )
        base = floor["position"];
    best = base;
    score = 0;
    rays = 4;
    span = 44;
    if ( moving )
    {
        rays = 8;
        span = 120;
    }
    else
        angles = self GetPlayerAngles();
    chest = base + ( 0, 0, 32 );
    for ( i = 0; i < 8; i++ )
    {
        heading = i * 45;
        if ( !moving )
        {
            offset = 45 * Int( ( i + 1 ) * 0.5 );
            if ( i % 2 == 1 )
                offset = -offset;
            heading = angles[1] + offset;
        }
        dir = AnglesToForward( ( 0, heading, 0 ) );
        path = BulletTrace( chest, chest + dir * 110, false, self );
        travel = Min( 70, path["fraction"] * 110 - 32 );
        if ( travel < 27 )
            continue;
        trial = base + dir * travel;
        floor = BulletTrace( trial + ( 0, 0, 22 ), trial - ( 0, 0, 22 ), false, self );
        trial = floor["position"];
        if ( floor["fraction"] == 1 || Abs( trial[2] - base[2] ) > 12 )
            continue;
        center = trial + ( 0, 0, 32 );
        clearance = 1;
        space = 0;
        for ( j = 0; j < rays; j++ )
        {
            ray = center + AnglesToForward( ( 0, j * 360 / rays, 0 ) ) * span;
            edge = BulletTrace( center, ray, false, self );
            clearance = Min( clearance, edge["fraction"] );
            space += edge["fraction"];
        }
        value = travel + 48 * clearance - 5 * i;
        // Give equal weight to the nearest obstacle and the average
        // distance around the full orbit, including diagonal approaches.
        if ( moving )
        {
            value = rays * clearance + space + 0.01 * travel;
            // Tight spots are last resorts. If no full orbit fits, use
            // the widest gap instead of rewarding a long view down a wall.
            if ( clearance * span < 20 )
                value = clearance;
        }
        if ( value > score )
        {
            best = trial;
            score = value;
            if ( !moving && score >= 113 )
                break;
        }
    }
    return best + ( 0, 0, 1.35 );
}

// Bend the crosswind towards the eye as a wall approaches. With an open
// orbit the full original tangential force and inward pull are retained.
function nb_b_crosswind( delta )
{
    wind = ( delta[0] * 0.84 - delta[1], delta[1] * 0.84 + delta[0], 0 );
    if ( VectorDot( wind, wind ) < 1 )
        return 1;
    chest = self.origin + ( 0, 0, 25 );
    edge = BulletTrace( chest, chest + VectorNormalize( wind ) * 52, false, self );
    return Max( 0, Min( 1, ( edge["fraction"] - 0.32 ) / 0.68 ) );
}

// An inward force alone cannot cancel a fast approach in one physics step.
// Ease only the component heading into a nearby wall over three steps.
// Tangential travel and the vertical launch are independent.
function nb_b_coast( speed, axis )
{
    if ( Abs( speed ) < 0.01 )
        return speed;
    if ( speed < 0 )
        axis *= -1;
    reach = 17 + 0.15 * Abs( speed );
    chest = self.origin + ( 0, 0, 25 );
    edge = BulletTrace( chest, chest + axis * reach, false, self );
    if ( edge["fraction"] == 1 )
        return speed;
    room = Max( 0, reach * edge["fraction"] - 17 );
    if ( speed < 0 )
        return -room / 0.15;
    return room / 0.15;
}

function nb_b_twister()
{
    level endon( "nb_round_over" );
    level endon( "end_game" );
    strength = 1 + RandomInt( 5 );
    IPrintLnBold( "^3EF" + strength + " tornado / Spread out" );
    people = nb_players();
    if ( !people.size )
        return;
    host = people[RandomInt( people.size )];
    target = host nb_b_funnel();
    storm = nb_prop( target, "nb_twister" );
    storm RotateYaw( 360 * ( strength + 4 ), 21, 1.5, 0.4 );
    wait 3;
    for ( tick = 0; tick < 360; tick++ )
    {
        people = nb_players();
        if ( !people.size )
            break;
        if ( tick > 0 && tick % 40 == 0 )
        {
            host = people[RandomInt( people.size )];
            target = host nb_b_funnel( true );
            if ( DistanceSquared( storm.origin, target ) > 0.25 )
                storm MoveTo( target, 1.95, 0.4, 0.4 );
        }
        lifted = [];
        foreach ( person in people )
        {
            point = storm.origin;
            if ( !person nb_c_visible( point, 116 + 38 * strength ) )
                continue;
            delta = point - person.origin;
            vel = person GetVelocity();
            dist = Max( 14, Distance2D( point, person.origin ) );
            // Two half-steps reproduce the original 100 ms damping and
            // impulse. d = sqrt(0.76), each substep receives 1 / (1 + d).
            spin = ( 27 + 9 * strength ) * 0.534251 / dist;
            z = vel[2];
            if ( tick % 16 == 0 && person.origin[2] - point[2] < 30 )
                z = 130 + 39 * strength;
            side = person nb_b_crosswind( delta );
            pull = 1.30 - 0.46 * side;
            x = vel[0] * 0.87178 + ( delta[0] * pull - delta[1] * side ) * spin;
            y = vel[1] * 0.87178 + ( delta[1] * pull + delta[0] * side ) * spin;
            x = person nb_b_coast( x, ( 1, 0, 0 ) );
            y = person nb_b_coast( y, ( 0, 1, 0 ) );
            grounded = person IsOnGround();
            person SetVelocity( ( x, y, z ) );
            // Only airborne impacts count, never a group standing at spawn.
            if ( grounded )
                continue;
            foreach ( other in lifted )
            {
                if ( Distance( person.origin, other.origin ) > 38 || ( Abs( z ) < 90 && Abs( other.nb_wind ) < 90 ) )
                    continue;
                person nb_hurt( 5000 );
                other nb_hurt( 5000 );
            }
            person.nb_wind = z;
            lifted[lifted.size] = person;
        }
        wait 0.05;
    }
    storm nb_retire();
}
