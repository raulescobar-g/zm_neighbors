// The apartment is a shared space. The player looking at a particular
// object owns the prompt and input state, including release between uses.
function nb_players()
{
    alive = [];
    foreach ( person in GetPlayers() )
    {
        if ( zm_utility::is_player_valid( person ) )
            alive[alive.size] = person;
    }
    return alive;
}

function nb_award( amount )
{
    if ( amount > 0 && !level.nb_income_lock )
        self zm_score::add_to_player_score( Int( amount ) );
}

function nb_charge( amount )
{
    amount = Int( amount );
    if ( amount < 0 || !IsDefined( self.score ) || self.score < amount || ( amount && level.nb_income_lock ) )
    {
        self PlaySound( "door_deny" );
        return false;
    }
    if ( amount )
        self zm_score::minus_to_player_score( amount );
    return true;
}

function nb_exchange( weapon_id, replace = false )
{
    weapon = GetWeapon( weapon_id );
    if ( !IsDefined( weapon ) || weapon.name == "none" || self zm_weapons::has_weapon_or_upgrade( weapon ) )
    {
        self IPrintLn( "Weapon already held or unavailable" );
        return false;
    }
    old = self GetCurrentWeapon();
    primary = false;
    foreach ( held in self GetWeaponsListPrimaries() )
    {
        if ( held == old )
            primary = true;
    }
    if ( !primary && replace )
    {
        self IPrintLn( "Hold a primary weapon first" );
        return false;
    }
    // Let the stock limit/attachment handler swap a full inventory itself.
    result = self zm_weapons::weapon_give( weapon );
    if ( !IsDefined( result ) || !self HasWeapon( result ) )
        return false;
    if ( replace && old != result && self HasWeapon( old ) )
        self zm_weapons::weapon_take( old );
    return true;
}

// Silver armor and Steam Purge share a slot. Swapping out the armor
// immediately restores any slows that are still active.
function nb_equip( code )
{
    self.nb_item = code;
    self nb_adjust_speed();
}

function nb_prop( position, model, persistent = false )
{
    prop = Spawn( "script_model", position );
    prop SetModel( model );
    prop NotSolid();
    if ( !persistent )
        prop thread nb_expire();
    return prop;
}

function nb_expire()
{
    self endon( "nb_finished" );
    level waittill( "nb_round_over" );
    self Delete();
}

function nb_retire()
{
    if ( IsDefined( self.nb_key ) )
    {
        level.nb_machines[self.nb_key] = undefined;
        if ( IsDefined( self.nb_slot ) )
            level.nb_bins[self.nb_slot].busy = false;
    }
    self notify( "nb_finished" );
    self Delete();
}

function nb_slots()
{
    // Keep the dog arrival points and the two window landings clear, even
    // with all eight stations in 1A. The two positions beside Quick Revive
    // stay in reserve so its approach remains open.
    spots = [];
    spots[0] = ( -148, -32, 0 );
    spots[1] = ( -380, 32, 0 );
    // Use the laundry alcove. The lounge window needs a clear landing.
    spots[2] = ( -440, -318, 0 );
    spots[3] = ( -94, -309, 0 );
    spots[4] = ( -177, 14, 0 );
    spots[5] = ( -144, -216, 0 );
    spots[6] = ( -363, 156, 0 );
    spots[7] = ( -180, -214, 0 );
    spots[8] = ( -408, -36, 0 );
    spots[9] = ( -388, -64, 0 );
    for ( i = 0; i < spots.size; i++ )
    {
        slot = SpawnStruct();
        slot.position = spots[i];
        slot.busy = false;
        spots[i] = slot;
    }
    return spots;
}

// A cabinet faces local -Y. Turn the controls toward the open approach at
// each pad rather than into the sofa, wall, or a neighboring cabinet.
function nb_station_yaw()
{
    angles = [];
    angles[0] = 270;
    angles[1] = 90;
    angles[2] = 90;
    angles[3] = 270;
    angles[4] = 270;
    angles[5] = 180;
    angles[6] = 60;
    angles[7] = 180;
    angles[8] = 90;
    angles[9] = 135;
    return angles[self.nb_slot];
}

function nb_station( key, title, position, model = "nb_terminal" )
{
    if ( IsDefined( level.nb_machines[key] ) )
        return level.nb_machines[key];
    if ( !IsDefined( position ) )
    {
        for ( i = 0; i < level.nb_bins.size; i++ )
        {
            // Reserve the space behind the treadmill for the small seal.
            // A tall cabinet there would obscure the controls.
            if ( ( i == 7 ) != ( key == "B14" ) )
                continue;
            if ( !level.nb_bins[i].busy )
            {
                level.nb_bins[i].busy = true;
                index = i;
                position = level.nb_bins[i].position;
                break;
            }
        }
    }
    if ( !IsDefined( position ) )
        position = ( -320, 80, 0 );
    // Request the final mesh before publishing the prompt. A busy client
    // can otherwise briefly display a generic terminal while streaming it.
    machine = nb_prop( position, model, true );
    machine.nb_key = key;
    machine.nb_prompt = title;
    machine.nb_focus = position + ( 0, 0, 24 );
    // Allow a snapshot for the world model to reach the client before
    // presenting a floating Use prompt at the previously empty station.
    machine.nb_ready_at = GetTime() + 100;
    if ( IsDefined( index ) )
    {
        machine.nb_slot = index;
        machine.angles = ( 0, machine nb_station_yaw(), 0 );
    }
    level.nb_machines[key] = machine;
    return machine;
}

// Custom cabinets have dedicated collision in the map and use no event slots.
function nb_cabinet( key, model, position )
{
    node = nb_prop( position, model, true );
    node.nb_key = key;
    node.nb_focus = position + ( 13, 0, 46 );
    node.nb_prompt = "";
    level.nb_machines[key] = node;
}

function nb_people()
{
    level endon( "end_game" );
    level waittill( "start_of_round" );
    while ( true )
    {
        foreach ( person in nb_players() )
        {
            if ( !IsDefined( person.nb_inputs ) )
            {
                person.nb_inputs = true;
                person nb_fizz_player();
                person thread nb_inputs();
            }
        }
        wait 0.35;
    }
}

function nb_facing( previous )
{
    eye = self GetEye();
    forward = AnglesToForward( self GetPlayerAngles() );
    now = GetTime();
    best = 0.89;
    picked = undefined;
    foreach ( node in level.nb_machines )
    {
        if ( !IsDefined( node ) || !IsDefined( node.nb_focus ) || DistanceSquared( eye, node.nb_focus ) > 8100 )
            continue;
        if ( IsDefined( node.nb_ready_at ) && now < node.nb_ready_at )
            continue;
        // The other players may still need the belt after this runner
        // has finished. Retire only their own start prompt.
        if ( node.nb_key == "M15" && IsDefined( self.nb_m_fitness ) && self.nb_m_fitness >= 5 )
            continue;
        dot = VectorDot( VectorNormalize( node.nb_focus - eye ), forward );
        // Retain the current prompt through small changes in aim. Distance
        // and line of sight still have to pass on every frame of a hold.
        if ( IsDefined( previous ) && previous == node )
            dot += 0.025;
        if ( dot <= best )
            continue;
        trace = BulletTrace( eye, node.nb_focus, false, self );
        if ( trace["fraction"] < 0.9 && Distance( trace["position"], node.nb_focus ) > 9 )
            continue;
        best = dot;
        picked = node;
    }
    return picked;
}

function nb_inputs()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    hint = NewClientHudElem( self );
    hint.horzAlign = "center";
    hint.vertAlign = "middle";
    hint.alignX = "center";
    hint.alignY = "middle";
    hint.x = 0;
    hint.y = 53;
    hint.font = "default";
    hint.fontScale = 1.2;
    hint.sort = 6;
    hint.hideWhenInMenu = true;
    hint.foreground = true;
    hint.archived = false;
    hint.alpha = 0;
    last = "";
    previous = undefined;
    target = undefined;
    since = 0;
    held = false;
    action = false;
    while ( true )
    {
        valid = zm_utility::is_player_valid( self );
        if ( valid )
            self nb_adjust_speed();
        pressed = self ActionSlotOneButtonPressed();
        if ( valid && !action && pressed && IsDefined( self.nb_item ) && self.nb_item == "X02" )
            self thread nb_sweep();
        action = pressed;
        node = undefined;
        if ( valid )
            node = self nb_facing( previous );
        // Show the mechanism while the machine is taking this player's
        // order. Offering the same action again obscures the brew or spin.
        if ( IsDefined( node ) && ( ( IsDefined( self.nb_m_busy ) && self.nb_m_busy == node.nb_key ) ||
             ( node.nb_key == "M15" && IsDefined( self.nb_m_running ) ) ) )
            node = undefined;
        previous = node;
        use = self UseButtonPressed();
        if ( !use )
        {
            if ( !held && IsDefined( target ) && IsDefined( node ) && node == target && node.nb_key == "jukebox" )
                self nb_flip();
            held = false;
            target = undefined;
        }
        if ( !IsDefined( node ) )
        {
            hint.alpha = 0;
            target = undefined;
        }
        else
        {
            if ( node.nb_key == "jukebox" )
                prompt = self nb_jukebox_prompt();
            else if ( node.nb_key == "wunderfizz" )
                prompt = self nb_fizz_prompt();
            else
                prompt = "Hold [{+activate}]  " + node.nb_prompt;
            if ( last != prompt )
            {
                last = prompt;
                hint SetText( prompt );
            }
            hint.alpha = 1;
            if ( use && !held )
            {
                if ( !IsDefined( target ) || target != node )
                {
                    target = node;
                    since = GetTime();
                }
                else if ( GetTime() - since >= 310 )
                {
                    held = true;
                    if ( node.nb_key == "jukebox" )
                        self nb_jukebox_use();
                    else if ( node.nb_key == "wunderfizz" )
                        self nb_fizz_use();
                    else
                        node notify( "nb_use", self );
                }
            }
        }
        wait 0.05;
    }
}
