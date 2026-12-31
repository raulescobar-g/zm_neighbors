// Bounded movement bonuses. Use the same speed combiner as the round cards.
function nb_fizz_motion()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    while ( true )
    {
        wait 0.1;
        if ( !zm_utility::is_player_valid( self ) || !self.nb_drinks.size )
        {
            // Time Out can outlast the rest of a downed player's drinks.
            if ( !zm_utility::is_player_valid( self ) || !self nb_during( "hide" ) )
                self nb_unhide();
            self.nb_kneel = undefined;
            self.nb_feet = undefined;
            self.nb_anchor = undefined;
            self.nb_run = undefined;
            self.nb_sliding = undefined;
            continue;
        }
        now = GetTime();
        stance = self GetStance();
        speed = 1.0;
        if ( self nb_has( "samurai" ) )
            speed *= 1.12;
        if ( self nb_during( "fast" ) )
            speed *= 1.28;
        if ( self nb_has( "icu" ) && self.health < self.maxhealth * 0.45 )
            speed *= 1.22;
        if ( self nb_has( "paloma" ) && self IsSprinting() )
            speed *= 1.14;
        if ( self nb_has( "spectral" ) && stance != "stand" )
            speed *= 1.36;
        self.nb_perk_speed = Min( speed, 1.68 );

        if ( self nb_has( "stronghold" ) )
        {
            if ( !IsDefined( self.nb_anchor ) || DistanceSquared( self.origin, self.nb_anchor ) > 625 )
            {
                self.nb_anchor = self.origin;
                self.nb_armor = 0;
                self.nb_timers["plate"] = now + 1100;
            }
            else if ( self.nb_armor < 5 && self nb_ready( "plate", 1100 ) )
                self.nb_armor++;
        }
        if ( self nb_has( "verruckt" ) || self nb_has( "icu" ) )
        {
            if ( self nb_ready( "regen", 400 ) )
                self nb_heal( 6 );
        }
        if ( self nb_has( "winter" ) && self.nb_wails < 3 && self nb_ready( "wail", 30000 ) )
            self.nb_wails++;
        if ( self nb_has( "tortoise" ) && self.nb_shell <= 0 && !self nb_during( "shell" ) )
            self.nb_shell = 150;
        if ( self nb_has( "brawl" ) && self AdsButtonPressed() && self MeleeButtonPressed() &&
             self nb_ready( "fists", 55000 ) )
        {
            self.nb_timers["brawl"] = now + 10000;
            self IPrintLn( "^3Brawl  /  Melee frenzy" );
        }
        if ( self nb_has( "bramble" ) && self nb_ready( "bramble", 850 ) )
            self thread nb_pulse( self.origin, 77, 0.12, "fire" );
        if ( ( self nb_has( "snail" ) || self nb_has( "medusa" ) ) && self nb_ready( "aura", 500 ) )
            self nb_fizz_gaze();

        self nb_fizz_run( now, stance );
        self nb_fizz_jump( stance );
        if ( IsDefined( self.nb_hiding ) && ( !self nb_during( "hide" ) ||
             ( self.nb_hiding == "prone" && stance == "stand" ) ) )
            self nb_unhide();
    }
}

function nb_fizz_run( now, stance )
{
    slide = self IsSliding();
    if ( slide && !IsDefined( self.nb_sliding ) )
    {
        self.nb_sliding = true;
        if ( self nb_has( "slider" ) && self nb_ready( "slider", 2200 ) )
            self thread nb_pulse( self.origin, 124, 0.87, "blast" );
        if ( self nb_has( "cryo" ) )
            self thread nb_pulse( self.origin, 117, 0.18, "ice" );
        if ( self nb_has( "banana" ) && self nb_ready( "banana", 1600 ) )
            self thread nb_slick();
    }
    if ( !slide && IsDefined( self.nb_sliding ) )
    {
        self.nb_sliding = undefined;
        if ( self nb_has( "moonshine" ) && self.nb_moon > 0 )
        {
            self.nb_moon--;
            self thread nb_pulse( self.origin, 133, 0.85, "fire" );
        }
    }
    if ( self nb_has( "wind" ) && self IsSprinting() )
    {
        if ( !IsDefined( self.nb_run ) )
            self.nb_run = now;
        if ( now - self.nb_run > 1600 )
        {
            self.nb_run = now;
            self thread nb_pulse( self.origin, 124, 0.65, "gust" );
        }
    }
    else
        self.nb_run = undefined;

    if ( !slide && stance != "stand" && self IsOnGround() )
    {
        if ( !IsDefined( self.nb_kneel ) )
            self.nb_kneel = now;
        if ( self nb_has( "spectral" ) && stance == "prone" && now - self.nb_kneel >= 1500 &&
             self nb_ready( "spectral", 18000 ) )
            self nb_hide( 5000, "prone" );
    }
    else if ( IsDefined( self.nb_kneel ) )
    {
        charge = now - self.nb_kneel;
        self.nb_kneel = undefined;
        if ( self nb_has( "blaze" ) && !slide && charge >= 850 && self IsOnGround() &&
             self nb_ready( "blaze", 3200 ) )
        {
            angles = self GetPlayerAngles();
            forward = AnglesToForward( ( 0, angles[1], 0 ) );
            self SetVelocity( forward * Min( 470, 265 + charge * 0.075 ) );
            self thread nb_pulse( self.origin, 95, 0.5, "fire" );
            self thread nb_afterburn();
        }
    }
}

function nb_afterburn()
{
    self endon( "disconnect" );
    self endon( "nb_lost_drinks" );
    level endon( "end_game" );
    wait 0.22;
    if ( zm_utility::is_player_valid( self ) )
        self thread nb_pulse( self.origin, 120, 0.72, "fire" );
}

function nb_slick()
{
    self endon( "disconnect" );
    self endon( "nb_lost_drinks" );
    level endon( "end_game" );
    start = self.origin;
    wait 0.22;
    finish = self.origin;
    for ( i = 0; i < 4; i++ )
    {
        self thread nb_pulse( start, 75, 0.16, "slick" );
        wait 0.32;
        self thread nb_pulse( finish, 75, 0.16, "slick" );
        wait 0.32;
    }
}

function nb_fizz_jump( stance )
{
    if ( !self nb_has( "bull" ) && !self nb_has( "astro" ) && !self nb_has( "flopper" ) )
        return;
    pressed = self JumpButtonPressed();
    if ( self IsOnGround() )
    {
        if ( IsDefined( self.nb_slam ) )
            self thread nb_pulse( self.origin, 144, 0.8, "ice" );
        else if ( self nb_has( "flopper" ) && IsDefined( self.nb_peak ) && self.nb_peak - self.origin[2] >= 35 )
            self thread nb_pulse( self.origin, 143, 1.0, "blast" );
        self.nb_slam = undefined;
        self.nb_spent_jump = undefined;
        self.nb_peak = self.origin[2];
        self.nb_feet = self.origin[2];
    }
    else if ( IsDefined( self.nb_feet ) )
    {
        velocity = self GetVelocity();
        self.nb_peak = Max( self.nb_peak, self.origin[2] );
        if ( self nb_has( "bull" ) && stance != "stand" && self.origin[2] > self.nb_feet + 15 )
        {
            self.nb_slam = true;
            self SetVelocity( ( velocity[0], velocity[1], -395 ) );
        }
        else if ( ( self nb_has( "bull" ) || self nb_has( "astro" ) ) && !IsDefined( self.nb_spent_jump ) &&
                  pressed && !self.nb_jump_button && self.origin[2] < self.nb_feet + 48 && !IsDefined( self.nb_slam ) )
        {
            // A single extra impulse, still subject to the normal clip hull.
            self.nb_spent_jump = true;
            self SetVelocity( ( velocity[0], velocity[1], 185 ) );
        }
        else if ( self nb_has( "astro" ) && velocity[2] < -166 && !IsDefined( self.nb_slam ) )
            self SetVelocity( ( velocity[0], velocity[1], -166 ) );
    }
    self.nb_jump_button = pressed;
}

function nb_hide( duration, reason = "save" )
{
    if ( !IsDefined( self.nb_hiding ) )
    {
        if ( IsDefined( self.ignoreme ) && self.ignoreme )
            return;
        self.ignoreme = true;
    }
    self.nb_hiding = reason;
    self.nb_timers["hide"] = GetTime() + duration;
}

function nb_unhide()
{
    if ( IsDefined( self.nb_hiding ) )
    {
        self.ignoreme = false;
        self.nb_hiding = undefined;
    }
}

function nb_heal( amount )
{
    if ( self.health > 0 && self.health < self.maxhealth && zm_utility::is_player_valid( self ) )
        self.health = Int( Min( self.maxhealth, self.health + amount ) );
}
