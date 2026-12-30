// Neighbors / Optional Wi-Fi shortcut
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
        lock SetHintString( "Wi-Fi's out. Flip the breaker in the garage." );
    }
    foreach ( device in devices )
    {
        device SetCursorHint( "HINT_NOICON" );
        device SetHintString( "No bars. Garage breaker first." );
    }

    level flag::wait_till( "power_on" );
    IPrintLn( "Wi-Fi side quest unlocked. Unplug the kitchen timer." );

    device_count = devices.size;
    for ( step = 0; step < device_count; step++ )
    {
        active = devices[step];
        clue = "Reboot " + active.script_string + " next.";
        foreach ( lock in locks )
            lock SetHintString( "Balcony locked. " + clue );
        for ( other = step + 1; other < device_count; other++ )
        {
            devices[other] SetHintString( clue );
        }
        active SetHintString( "Hold [{+activate}] to reboot " + active.script_string );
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
            IPrintLn( "Still buffering. Next up: " + devices[step + 1].script_string );
        }
    }

    // The return is deliberately outside the stock paid-door system.
    foreach ( lock in locks )
        lock Delete();
    shutter NotSolid();
    shutter ConnectPaths();
    level flag::set( "nb_open_return" );
    IPrintLnBold( "Full bars! Eddie's balcony shortcut is open." );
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
    names["nb_open_fer"] = "Fer's place";
    names["nb_open_mau"] = "Mau's place";
    names["nb_open_eddie"] = "Eddie's place";
    foreach ( door in GetEntArray( "zombie_door", "targetname" ) )
    {
        if ( IsDefined( door.script_flag ) && IsDefined( names[door.script_flag] ) )
        {
            door SetCursorHint( "HINT_NOICON" );
            door SetHintString( "Hold [{+activate}] to open " + names[door.script_flag] + " [" + door.zombie_cost + "]" );
        }
    }
}
