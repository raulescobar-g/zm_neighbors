// Effects that temporarily change the surroundings.
function nb_b_surge()
{
    level endon( "nb_round_over" );
    level endon( "end_game" );
    // The deal requires the garden door to be open. The outside stairs
    // reach the upper gallery without buying another door.
    IPrintLnBold( "^1Flood warning / Reach the upper gallery in 20 seconds" );
    water = nb_prop( ( 65, -54, 0.8 ), "nb_m_water" );
    water MoveTo( ( 65, -54, 15 ), 15 );
    wait 15;
    IPrintLnBold( "^3Five seconds to high ground!" );
    water MoveTo( ( 65, -54, 96 ), 5.0, 1, 0.2 );
    wait 5;
    water MoveTo( ( 65, -54, 129 ), 3 );
    for ( pulse = 0; pulse < 16; pulse++ )
    {
        foreach ( person in nb_players() )
        {
            if ( person.origin[2] < 110 )
                person nb_hurt( 39 );
        }
        wait 0.8;
    }
    water MoveTo( ( 65, -54, -2 ), 4 );
    wait 4.2;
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
    snow = nb_b_veil( ( 0.78, 0.89, 1 ) );
    level thread nb_b_clear_veil( snow );
    snow FadeOverTime( 4 );
    snow.alpha = 0.62;
    wait 20;
    snow FadeOverTime( 4 );
    snow.alpha = 0;
    wait 4;
    snow Destroy();
}

function nb_b_veil( color )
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
    layer SetShader( "white", 1000, 600 );
    layer.color = color;
    layer.alpha = 0;
    return layer;
}

function nb_b_clear_veil( layer )
{
    level waittill( "nb_round_over" );
    if ( IsDefined( layer ) )
        layer Destroy();
}

function nb_b_flakes()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    a = nb_prop( self.origin, "nb_flakes" );
    b = nb_prop( self.origin, "nb_flakes" );
    b.angles = ( 0, 124, 0 );
    for ( i = 0; i < 120; i++ )
    {
        if ( !IsDefined( self ) )
            break;
        x = self.origin;
        a MoveTo( x + ( i % 6 * 4, 0, -15 * ( i % 6 ) ), 0.18 );
        b MoveTo( x + ( 0, i % 7 * 4, 55 - 15 * ( i % 7 ) ), 0.18 );
        wait 0.2;
    }
    a nb_retire();
    b nb_retire();
}

// A non-solid prop must not give players another perch. Test the player's
// firing ray against three overlapping sections and the actual explosion
// position of thrown grenades. Walls block both paths to the prop.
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
            level thread nb_b_detonate();
    }
}

function nb_b_shot( eye, direction )
{
    for ( i = 0; i < 3; i++ )
    {
        center = level.nb_bomb.origin + ( 0, 0, 9 + 15 * i );
        if ( self nb_m_sight( eye, direction, center, 11.5 ) )
        {
            level thread nb_b_detonate();
            return;
        }
    }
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

function nb_b_twister()
{
    level endon( "nb_round_over" );
    level endon( "end_game" );
    strength = 1 + RandomInt( 5 );
    IPrintLnBold( "^3EF" + strength + " tornado / Spread out" );
    wait 3;
    people = nb_players();
    if ( !people.size )
        return;
    host = people[RandomInt( people.size )];
    storm = nb_prop( host.origin + ( 0, 0, 6 ), "nb_twister" );
    for ( tick = 0; tick < 180; tick++ )
    {
        people = nb_players();
        if ( !people.size )
            break;
        if ( tick % 20 == 0 )
        {
            storm RotateYaw( 360 * strength, 1.95 );
            host = people[RandomInt( people.size )];
            storm MoveTo( host.origin, 1.9, 0.35, 0.35 );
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
            spin = ( 27 + 9 * strength ) / dist;
            z = vel[2];
            if ( tick % 8 == 0 && person.origin[2] - point[2] < 30 )
                z = 130 + 39 * strength;
            x = vel[0] * 0.76 + ( delta[0] * 0.84 - delta[1] ) * spin;
            y = vel[1] * 0.76 + ( delta[1] * 0.84 + delta[0] ) * spin;
            person SetVelocity( ( x, y, z ) );
            // Only airborne impacts count, never a group standing at spawn.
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
        wait 0.1;
    }
    storm nb_retire();
}
