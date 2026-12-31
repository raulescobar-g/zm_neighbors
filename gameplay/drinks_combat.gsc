// Damage callbacks stay synchronous. Follow-up hits run on the next frame
// with a distinct MOD so a perk can never recursively proc itself.
function nb_explosion( mod )
{
    return mod == "MOD_GRENADE" || mod == "MOD_GRENADE_SPLASH" || mod == "MOD_EXPLOSIVE" ||
           mod == "MOD_PROJECTILE" || mod == "MOD_PROJECTILE_SPLASH" || mod == "MOD_EXPLOSIVE_BULLET";
}

function nb_phd()
{
    return self nb_has( "flopper" ) || self nb_has( "slider" );
}

function nb_fizz_defend( attacker, damage, mod )
{
    if ( nb_explosion( mod ) && self nb_phd() )
        return 0;
    if ( mod == "MOD_FALLING" && ( self nb_phd() || self nb_has( "bull" ) ) )
        return 0;
    if ( ( mod == "MOD_BURNED" || mod == "MOD_FIRE" ) && self nb_has( "bramble" ) )
        return 0;
    if ( self nb_has( "icu" ) && self UseButtonPressed() && self zm_utility::in_revive_trigger() )
        return 0;
    if ( self nb_has( "verruckt" ) )
        damage *= 0.72;
    if ( self.nb_armor > 0 )
        damage *= 1.0 - self.nb_armor * 0.08;
    if ( self nb_during( "brawl" ) )
        damage *= 0.48;
    if ( IsDefined( attacker ) && IsAI( attacker ) )
    {
        if ( self nb_has( "shandy" ) && RandomInt( 4 ) == 0 )
            return 0;
        if ( self nb_has( "tortoise" ) && self AdsButtonPressed() && self.nb_shell > 0 )
        {
            self.nb_shell -= damage;
            if ( self.nb_shell <= 0 )
            {
                self.nb_timers["shell"] = GetTime() + 35000;
                self thread nb_pulse( self.origin, 145, 0.94, "blast" );
            }
            return 0;
        }
        if ( IsDefined( attacker.nb_toxic ) && attacker.nb_toxic > GetTime() )
            damage *= 0.65;
        if ( self nb_has( "slurp" ) && self IsSprinting() )
            damage *= 0.65;
        self nb_on_swipe( attacker, damage );
    }
    damage = Int( Max( 1, damage ) );
    if ( damage >= self.health && self.health > 0 )
    {
        if ( self nb_has( "wish" ) && self nb_ready( "wish", 180000 ) )
        {
            self nb_protect( "fizz", 9 );
            self.nb_timers["berserk"] = GetTime() + 9000;
            self IPrintLnBold( "^1Dying Wish  /  Melee frenzy" );
            return 0;
        }
        if ( self nb_has( "slip" ) && self nb_c_move( ( -447, -52.5, 0 ) ) )
        {
            self.nb_drinks["slip"] = undefined;
            self nb_heal( self.maxhealth );
            self IPrintLn( "Slip-Away Slushee saved you" );
            return 0;
        }
    }
    return damage;
}

function nb_on_swipe( attacker, damage )
{
    if ( self nb_has( "malecon" ) || self nb_has( "slurp" ) )
        self.nb_timers["fast"] = GetTime() + 3500;
    if ( self nb_has( "prickles" ) )
        self thread nb_afterhit( attacker, Max( 80, damage * 3 ), 1 );
    if ( self nb_has( "slurp" ) )
    {
        attacker.nb_toxic = GetTime() + 4000;
        self thread nb_afterhit( attacker, 64, 4 );
    }
    if ( self nb_has( "widow" ) && self.nb_webs > 0 && self nb_ready( "web", 2200 ) )
    {
        self.nb_webs--;
        self thread nb_pulse( self.origin, 155, 0.26, "web" );
    }
    if ( self nb_has( "winter" ) && self.health < self.maxhealth && self.nb_wails > 0 &&
         self nb_ready( "winter", 2200 ) )
    {
        if ( self.nb_wails == 3 )
            self.nb_timers["wail"] = GetTime() + 30000;
        self.nb_wails--;
        self thread nb_pulse( self.origin, 174, 0.33, "ice" );
    }
    if ( self nb_has( "cadet" ) )
    {
        self.nb_charged += damage;
        if ( self.nb_charged >= 100 && self nb_ready( "cadet", 45000 ) )
        {
            self.nb_charged = 0;
            self nb_hide( 3500 );
        }
    }
    if ( self nb_has( "paloma" ) && self nb_ready( "loot", 5000 ) )
    {
        if ( RandomInt( 2 ) )
            self nb_award( 80 );
        else
            self nb_extra_ammo( self GetCurrentWeapon(), 8 );
    }
}

function nb_fizz_attack( actor, damage, mod, weapon )
{
    if ( IsDefined( actor.nb_exposed ) && actor.nb_exposed > GetTime() )
        damage *= 1.4;
    if ( self nb_has( "mary" ) && self.health < self.maxhealth * 0.5 )
        damage *= 2;
    if ( self.nb_armor > 0 )
        damage *= 1.0 + self.nb_armor * 0.10;
    if ( self nb_has( "tap_three" ) )
        damage *= 3;
    if ( self nb_has( "punch" ) && mod != "MOD_MELEE" )
        damage *= 1.35;
    if ( self nb_is_divine( weapon ) && level.zombie_vars[self.team]["zombie_powerup_double_points_on"] )
        damage *= 2;
    if ( mod == "MOD_MELEE" )
        return self nb_melee_damage( actor, damage );
    if ( mod != "MOD_RIFLE_BULLET" && mod != "MOD_PISTOL_BULLET" && mod != "MOD_HEAD_SHOT" )
        return damage;
    if ( self nb_has( "reaper" ) && RandomInt( 100 ) < 5 )
        return Max( damage, actor.health * 2.0 );
    if ( self nb_has( "tap_one" ) || self nb_has( "tap_three" ) )
    {
        self.nb_hits++;
        if ( self.nb_hits % 3 == 0 )
            self thread nb_afterhit( actor, damage, 1 );
    }
    if ( self nb_has( "vigor" ) && self nb_ready( "vigor", 220 ) )
        self thread nb_pulse( actor.origin, 88, 0.14, "blast" );
    if ( self nb_has( "moonshine" ) && self nb_ready( "ignite", 430 ) )
        self thread nb_afterhit( actor, Max( 25, damage * 0.24 ), 3 );
    if ( self nb_has( "pop" ) && RandomInt( 100 ) < 12 && self nb_ready( "pop", 1600 ) )
    {
        types = [];
        types[0] = "shock";
        types[1] = "ice";
        types[2] = "fire";
        self thread nb_pulse( actor.origin, 136, 0.62, types[RandomInt( 3 )] );
    }
    return damage;
}

function nb_melee_damage( actor, damage )
{
    if ( self nb_has( "razor" ) )
    {
        damage *= 1.8;
        self nb_heal( 30 );
        self thread nb_pulse( actor.origin, 72, 0.45, "blade" );
    }
    if ( self nb_has( "crusader" ) )
        damage *= 2;
    if ( self nb_has( "samurai" ) )
        damage *= 1 + self.nb_blades * 0.25;
    if ( self nb_during( "brawl" ) || self nb_during( "berserk" ) )
        damage = Max( damage, actor.health * 2.0 );
    if ( self nb_has( "atomic" ) && self nb_ready( "atomic", 3800 ) )
        self thread nb_pulse( actor.origin, 118, 1.0, "blast" );
    if ( self nb_has( "muscle" ) && self nb_ready( "muscle", 1100 ) )
        self thread nb_pulse( actor.origin, 146, 0.58, "shock" );
    if ( self nb_has( "cryo" ) && self nb_ready( "cryo", 1150 ) )
        self thread nb_pulse( actor.origin, 118, 0.2, "ice" );
    return damage;
}

function nb_fizz_kill( actor, headshot )
{
    if ( self nb_has( "dew" ) )
        self nb_award( 50 );
    if ( self nb_has( "rebate" ) )
        self nb_award( 15 );
    if ( self nb_has( "cadet" ) && self nb_during( "cadet" ) )
        self.nb_timers["cadet"] -= 1500;
    if ( headshot && self nb_has( "crack" ) )
        self nb_extra_ammo( self GetCurrentWeapon(), 4 );
    if ( IsDefined( actor.nb_last_hit ) && GetTime() - actor.nb_last_hit < 100 && actor.nb_killer == self )
    {
        if ( actor.nb_melee && self nb_has( "crusader" ) )
            self nb_award( 130 );
        if ( actor.nb_melee && self nb_has( "samurai" ) )
            self.nb_blades = Min( 18, self.nb_blades + 1 );
        if ( actor.nb_divine && self zm_powerups::is_insta_kill_active() )
            self nb_award( 100 );
    }
    if ( self nb_has( "shell" ) && RandomInt( 100 ) < 14 && self nb_ready( "shell_field", 4800 ) )
        self thread nb_shell_field( actor.origin );
    if ( self nb_has( "wolf" ) )
    {
        self.nb_streak++;
        if ( self.nb_streak >= 12 && self nb_ready( "wolf", 50000 ) )
        {
            self.nb_streak = 0;
            self thread nb_bites();
        }
    }
}

function nb_fighter_save()
{
    if ( !IsDefined( self.nb_lost ) || !IsDefined( self.nb_lost["fighter"] ) ||
         IsDefined( self.nb_fighter_up ) || !self laststand::player_is_in_laststand() )
        return;
    self.nb_fighter_up = true;
    self zm_laststand::revive_force_revive( self );
}

function nb_target( actor )
{
    return IsDefined( actor ) && IsAlive( actor ) && IsDefined( actor.health ) &&
           actor.health > 0 && IsDefined( actor.origin );
}

function nb_secondary( actor, amount )
{
    if ( !nb_target( actor ) || !zm_utility::is_player_valid( self ) )
        return;
    value = Int( Min( 1000000000, Max( 1, amount ) ) );
    actor DoDamage( value, actor.origin, self, self, "none", "MOD_TRIGGER_HURT" );
}

function nb_afterhit( actor, damage, count )
{
    level endon( "end_game" );
    self endon( "disconnect" );
    self endon( "nb_lost_drinks" );
    wait 0.05;
    for ( i = 0; i < count && nb_target( actor ); i++ )
    {
        self nb_secondary( actor, damage );
        if ( i + 1 < count )
            wait 0.65;
    }
}

function nb_pulse( spot, radius, fraction, mode )
{
    level endon( "end_game" );
    self endon( "disconnect" );
    self endon( "nb_lost_drinks" );
    wait 0.05;
    if ( !zm_utility::is_player_valid( self ) )
        return;
    hits = 0;
    foreach ( actor in GetAITeamArray( level.zombie_team ) )
    {
        if ( !nb_target( actor ) || DistanceSquared( actor.origin, spot ) > radius * radius )
            continue;
        trace = BulletTrace( spot + ( 0, 0, 26 ), actor.origin + ( 0, 0, 32 ), false, self );
        if ( trace["fraction"] < 0.97 )
            continue;
        if ( mode == "ice" || mode == "web" )
            actor thread nb_chill( 3500 );
        else if ( mode == "shock" || mode == "slick" || mode == "gust" )
            actor thread nb_chill( 1250 );
        else if ( mode == "expose" )
        {
            actor.nb_exposed = GetTime() + 1250;
            actor thread nb_chill( 1200 );
        }
        max_hp = actor.health;
        if ( IsDefined( actor.maxhealth ) )
            max_hp = Max( max_hp, actor.maxhealth );
        if ( mode == "fire" )
            self thread nb_afterhit( actor, 35, 2 );
        self nb_secondary( actor, fraction * max_hp );
        hits++;
        if ( hits >= 10 )
            return;
    }
}

// Only change the gait of a walking human zombie. Keep its route and
// target, leave crawlers and dogs alone, and respect existing overrides.
function nb_chill( duration )
{
    self endon( "death" );
    level endon( "end_game" );
    if ( !IsDefined( self.animname ) || self.animname != "zombie" ||
        ( IsDefined( self.isdog ) && self.isdog ) || ( IsDefined( self.missingLegs ) && self.missingLegs ) )
        return;
    if ( IsDefined( self.nb_chilled ) )
    {
        self.nb_chilled = Max( self.nb_chilled, GetTime() + duration );
        return;
    }
    if ( !IsDefined( self.zombie_move_speed ) || self.zombie_move_speed == "walk" ||
         IsDefined( self.zombie_move_speed_override ) )
        return;
    self.nb_chilled = GetTime() + duration;
    self.zombie_move_speed_restore = self.zombie_move_speed;
    self zombie_utility::set_zombie_run_cycle_override_value( "walk" );
    while ( GetTime() < self.nb_chilled )
        wait 0.25;
    if ( IsDefined( self.zombie_move_speed_override ) && self.zombie_move_speed_override == "walk" )
        self zombie_utility::set_zombie_run_cycle_restore_from_override();
    self.nb_chilled = undefined;
}

function nb_shell_field( spot )
{
    self endon( "disconnect" );
    self endon( "nb_lost_drinks" );
    level endon( "end_game" );
    for ( i = 0; i < 6; i++ )
    {
        self thread nb_pulse( spot, 162, 0.09, "expose" );
        wait 0.68;
    }
}

function nb_bites()
{
    self endon( "disconnect" );
    self endon( "nb_lost_drinks" );
    level endon( "end_game" );
    self IPrintLn( "^3Blood Wolf Bite" );
    for ( i = 0; i < 6; i++ )
    {
        victim = self nb_closest_enemy( 300, true );
        if ( IsDefined( victim ) )
            self nb_secondary( victim, victim.health * 2.0 );
        wait 1.25;
    }
}

function nb_closest_enemy( radius, visible )
{
    found = undefined;
    best = radius * radius;
    foreach ( actor in GetAITeamArray( level.zombie_team ) )
    {
        if ( !nb_target( actor ) )
            continue;
        dist = DistanceSquared( self.origin, actor.origin );
        if ( dist >= best )
            continue;
        if ( visible )
        {
            trace = BulletTrace( self GetEye(), actor.origin + ( 0, 0, 32 ), false, self );
            if ( trace["fraction"] < 0.97 )
                continue;
        }
        best = dist;
        found = actor;
    }
    return found;
}

function nb_fizz_gaze()
{
    eye = self GetEye();
    forward = AnglesToForward( self GetPlayerAngles() );
    foreach ( actor in GetAITeamArray( level.zombie_team ) )
    {
        if ( !nb_target( actor ) )
            continue;
        distance = DistanceSquared( self.origin, actor.origin );
        if ( self nb_has( "snail" ) && distance > 5184 && distance < 40000 )
            actor thread nb_chill( 650 );
        if ( distance > 202500 || !self nb_has( "medusa" ) )
            continue;
        focus = actor.origin + ( 0, 0, 40 );
        if ( VectorDot( forward, VectorNormalize( focus - eye ) ) < 0.94 )
            continue;
        trace = BulletTrace( eye, focus, false, self );
        if ( trace["fraction"] >= 0.97 )
        {
            actor thread nb_chill( 900 );
            self nb_secondary( actor, Max( 24, actor.health * 0.06 ) );
        }
    }
}

function nb_fizz_sight()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    self notify( "nb_restart_sight" );
    self endon( "nb_restart_sight" );
    if ( IsDefined( self.nb_sensor ) )
        self.nb_sensor Destroy();
    sensor = NewClientHudElem( self );
    self.nb_sensor = sensor;
    sensor.horzAlign = "center";
    sensor.vertAlign = "top";
    sensor.alignX = "center";
    sensor.alignY = "top";
    sensor.y = 88;
    sensor.fontScale = 0.94;
    sensor.archived = false;
    sensor.hideWhenInMenu = true;
    sensor.foreground = true;
    sensor.alpha = 0;
    last = "";
    while ( self nb_has( "sight" ) )
    {
        actor = self nb_closest_enemy( 880, false );
        if ( !IsDefined( actor ) || !zm_utility::is_player_valid( self ) )
            sensor.alpha = 0;
        else
        {
            delta = actor.origin - self.origin;
            view = self GetPlayerAngles();
            flat = ( 0, view[1], 0 );
            dot = VectorDot( VectorNormalize( delta ), AnglesToForward( flat ) );
            heading = "Left";
            if ( dot > 0.71 )
                heading = "Ahead";
            else if ( dot < -0.71 )
                heading = "Behind";
            else if ( VectorDot( delta, AnglesToRight( flat ) ) > 0 )
                heading = "Right";
            if ( delta[2] > 85 )
                heading += "  /  Above";
            else if ( delta[2] < -85 )
                heading += "  /  Below";
            if ( last != heading )
            {
                sensor SetText( "^3Nearest  ^7" + heading );
                last = heading;
            }
            sensor.alpha = 0.86;
        }
        wait 0.25;
    }
    sensor Destroy();
    self.nb_sensor = undefined;
}
