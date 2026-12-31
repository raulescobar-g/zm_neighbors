// A physical selector in 2B. Only the player at the controls hears a track.
function nb_track( credit, alias, duration )
{
    entry = SpawnStruct();
    entry.credit = credit;
    entry.sound = alias;
    entry.length = duration;
    level.nb_tracks[level.nb_tracks.size] = entry;
}

function nb_selection()
{
    if ( !IsDefined( self.nb_selection ) )
        self.nb_selection = 0;
    return level.nb_tracks[self.nb_selection];
}

function nb_jukebox_prompt()
{
    disc = self nb_selection();
    action = "Hold to play";
    if ( disc.sound == "" )
        action = "Audio not installed";
    else if ( IsDefined( self.nb_playing ) && self.nb_playing == disc.sound )
        action = "Hold to stop";
    return "^3JUKEBOX  ^7" + disc.credit + "\nTap [{+activate}] to browse  /  Aim to reverse  /  " + action;
}

function nb_flip()
{
    step = 1;
    if ( self AdsButtonPressed() )
        step = -1;
    total = level.nb_tracks.size;
    self.nb_selection = ( self.nb_selection + total + step ) % total;
}

function nb_jukebox_use()
{
    disc = self nb_selection();
    if ( disc.sound == "" )
    {
        self IPrintLn( "No audio installed for this build" );
        return;
    }
    if ( IsDefined( self.nb_playing ) )
    {
        same = self.nb_playing == disc.sound;
        self notify( "nb_record_off" );
        self StopLocalSound( self.nb_playing );
        self.nb_playing = undefined;
        if ( same )
            return;
    }
    self.nb_playing = disc.sound;
    self PlayLocalSound( disc.sound );
    self thread nb_record_ends( disc.length );
}

function nb_record_ends( seconds )
{
    self endon( "nb_record_off" );
    self endon( "disconnect" );
    level endon( "end_game" );
    wait seconds;
    self.nb_playing = undefined;
}

function nb_jukebox_cleanup()
{
    level waittill( "end_game" );
    foreach ( person in GetPlayers() )
    {
        if ( IsDefined( person.nb_playing ) )
            person StopLocalSound( person.nb_playing );
    }
}
