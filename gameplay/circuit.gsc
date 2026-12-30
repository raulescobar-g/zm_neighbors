// Optional power circuit for the balcony shortcut
// Appended to the locally generated map GSC. One server thread owns the
// circuit, so two players operating the same device can't skip a step.
function neighbors_circuit()
{
    level thread nb_door_labels();
    shutter = GetEnt( "nb_return", "targetname" );
    shutter DisconnectPaths();
    locks = GetEntArray( "nb_return_hint", "targetname" );
    devices = [];
    devices[0] = GetEnt( "nb_device_1", "targetname" );
    devices[1] = GetEnt( "nb_device_2", "targetname" );
    devices[2] = GetEnt( "nb_device_3", "targetname" );
    devices[3] = GetEnt( "nb_device_4", "targetname" );
    devices[4] = GetEnt( "nb_device_5", "targetname" );

    foreach ( lock in locks )
    {
        lock SetCursorHint( "HINT_NOICON" );
        lock SetHintString( "Shortcut locked  /  Turn on garage power" );
    }
    foreach ( device in devices )
    {
        device SetCursorHint( "HINT_NOICON" );
        device SetHintString( "Requires garage power" );
    }

    level flag::wait_till( "power_on" );

    device_count = devices.size;
    for ( step = 0; step < device_count; step++ )
    {
        active = devices[step];
        clue = "Next circuit node  /  " + active.script_string;
        foreach ( lock in locks )
            lock SetHintString( "Shortcut locked  /  " + clue );
        for ( other = step + 1; other < device_count; other++ )
        {
            devices[other] SetHintString( clue );
        }
        active SetHintString( "Hold [{+activate}] to connect " + active.script_string );
        while ( true )
        {
            active waittill( "trigger", operator_player );
            if ( zm_utility::is_player_valid( operator_player ) )
            {
                break;
            }
        }

        active Delete();
        if ( step + 1 < device_count )
        {
            IPrintLn( "Next circuit node  /  " + devices[step + 1].script_string );
        }
    }

    // The return is deliberately outside the stock paid-door system.
    foreach ( lock in locks )
        lock Delete();
    shutter NotSolid();
    shutter ConnectPaths();
    level flag::set( "nb_open_return" );
    IPrintLn( "Balcony shortcut open" );
    shutter MoveTo( shutter.origin + shutter.script_vector, 0.8, 0.15, 0.15 );
    shutter waittill( "movedone" );
    shutter Delete();
}

// Wait for the stock door setup to finish. Both sides keep the original
// trigger, price, purchase checks and door movement.
function nb_door_labels()
{
    level waittill( "start_of_round" );
    names = [];
    names["nb_open_kitchen"] = "Kitchen";
    names["nb_open_garage"] = "Garage";
    names["nb_open_garden"] = "Courtyard";
    names["nb_open_unit_1b"] = "Unit 1B";
    names["nb_open_unit_2a"] = "Unit 2A";
    names["nb_open_unit_2b"] = "Unit 2B";
    foreach ( door in GetEntArray( "zombie_door", "targetname" ) )
    {
        if ( IsDefined( door.script_flag ) && IsDefined( names[door.script_flag] ) )
        {
            door SetCursorHint( "HINT_NOICON" );
            door SetHintString( "Hold [{+activate}] to open " + names[door.script_flag] + " [" + door.zombie_cost + "]" );
        }
    }
}
