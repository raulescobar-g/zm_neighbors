// Neighbors / Service Call
// Appended to the locally generated map GSC. One server thread owns the
// circuit, so two players operating the same device can't skip a step.
function neighbors_circuit()
{
    shutter = GetEnt( "nb_return", "targetname" );
    shutter DisconnectPaths();
    lock = GetEnt( "nb_return_hint", "targetname" );
    devices = [];
    devices[0] = GetEnt( "nb_device_1", "targetname" );
    devices[1] = GetEnt( "nb_device_2", "targetname" );
    devices[2] = GetEnt( "nb_device_3", "targetname" );
    devices[3] = GetEnt( "nb_device_4", "targetname" );
    devices[4] = GetEnt( "nb_device_5", "targetname" );

    lock SetCursorHint( "HINT_NOICON" );
    lock SetHintString( "Balcony offline. Restore garage power." );
    foreach ( device in devices )
    {
        device SetCursorHint( "HINT_NOICON" );
        device SetHintString( "Restore garage power to bring the circuit online." );
    }

    level flag::wait_till( "initial_blackscreen_passed" );
    if ( !level flag::get( "power_on" ) )
    {
        IPrintLnBold( "Maya here. We're locked in! Try the garage breaker." );
    }
    level flag::wait_till( "power_on" );
    IPrintLnBold( "Power restored. Reset " + devices[0].script_string );

    device_count = devices.size;
    for ( step = 0; step < device_count; step++ )
    {
        active = devices[step];
        clue = "Reset " + active.script_string + " next.";
        lock SetHintString( "Balcony locked. " + clue );
        for ( other = step + 1; other < device_count; other++ )
        {
            devices[other] SetHintString( clue );
        }
        active SetHintString( "Hold [{+activate}] to reset " + active.script_string );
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
            IPrintLnBold( "Signal restored. Reset " + devices[step + 1].script_string );
        }
    }

    // The return is deliberately outside the stock paid-door system.
    lock Delete();
    shutter NotSolid();
    shutter ConnectPaths();
    level flag::set( "nb_open_return" );
    IPrintLnBold( "Circuit online. Eddie's balcony now leads to Raul's garage." );
    shutter MoveTo( shutter.origin + shutter.script_vector, 0.8, 0.15, 0.15 );
    shutter waittill( "movedone" );
    shutter Delete();
}
