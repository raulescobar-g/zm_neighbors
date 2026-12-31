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
    // Eight event displays can need a free position at once. Keep two spares.
    spots = [];
    spots[0] = ( -148, -32, 0 );
    spots[1] = ( -340, -12, 0 );
    spots[2] = ( -120, -164, 0 );
    spots[3] = ( -332, -88, 0 );
    spots[4] = ( -212, -8, 0 );
    spots[5] = ( -180, -136, 0 );
    spots[6] = ( -388, -64, 0 );
    spots[7] = ( -380, 32, 0 );
    spots[8] = ( -332, 116, 0 );
    spots[9] = ( -316, 36, 0 );
    for ( i = 0; i < spots.size; i++ )
    {
        slot = SpawnStruct();
        slot.position = spots[i];
        slot.busy = false;
        spots[i] = slot;
    }
    return spots;
}

function nb_station( key, title, position )
{
    if ( IsDefined( level.nb_machines[key] ) )
        return level.nb_machines[key];
    if ( !IsDefined( position ) )
    {
        for ( i = 0; i < level.nb_bins.size; i++ )
        {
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
    machine = nb_prop( position, "nb_terminal", true );
    machine.nb_key = key;
    machine.nb_prompt = title;
    machine.nb_focus = position + ( 0, 0, 24 );
    if ( IsDefined( index ) )
        machine.nb_slot = index;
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

function nb_facing()
{
    eye = self GetEye();
    forward = AnglesToForward( self GetPlayerAngles() );
    best = 0.89;
    picked = undefined;
    foreach ( node in level.nb_machines )
    {
        if ( !IsDefined( node ) || !IsDefined( node.nb_focus ) || DistanceSquared( eye, node.nb_focus ) > 8100 )
            continue;
        dot = VectorDot( VectorNormalize( node.nb_focus - eye ), forward );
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
    hint.y = 74;
    hint.fontScale = 1.08;
    hint.hideWhenInMenu = true;
    hint.foreground = true;
    hint.archived = false;
    hint.alpha = 0;
    last = "";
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
            node = self nb_facing();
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
