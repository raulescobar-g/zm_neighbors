// Apartment Roulette. The server draws once for the whole lobby.
// The installed Zombies scripts still own every wave, respawn and game over.
function neighbors_roulette()
{
    level endon( "end_game" );
    wheel = nb_wheel();
    board = nb_board();
    level thread nb_remove_board( board );
    previous = [];
    while ( true )
    {
        level waittill( "start_of_round" );
        number = level.round_number;
        nb_book_malik( number );
        spins = nb_spin( wheel, number, nb_players().size, previous );
        level thread nb_roll( board, wheel, spins, number % 6 == 0 );
        previous = spins;
        level waittill( "end_of_round" );
        nb_hide( board );
    }
}

function nb_event( wheel, tier, key, family, mode, title, tip )
{
    entry = SpawnStruct();
    entry.tier = tier;
    entry.key = key;
    entry.family = family;
    entry.mode = mode;
    entry.title = title;
    entry.tip = tip;
    wheel.events[wheel.events.size] = entry;
}

function nb_wheel()
{
    wheel = SpawnStruct();
    wheel.events = [];
    nb_event( wheel, "GOOD", "cash", "wallet", "start", "CASH DROP", "+500 points each" );
    nb_event( wheel, "GOOD", "double_points", "supply", "start", "DOUBLE POINTS", "Double Points drop" );
    nb_event( wheel, "GOOD", "bottomless", "mag", "start", "INFINITE MAG", "No reloads for 20s" );
    nb_event( wheel, "GOOD", "bounty", "kills", "start", "BOUNTY", "+100 per kill for 20s" );
    nb_event( wheel, "GOOD", "full_ammo", "supply", "all", "MAX AMMO", "Max Ammo drop" );
    nb_event( wheel, "GOOD", "reload", "mag", "all", "KILL CLIP", "Kills refill your magazine" );
    nb_event( wheel, "GOOD", "leech", "kills", "all", "VAMPIRE", "Kills heal 35 HP" );
    nb_event( wheel, "GOOD", "crawl", "horde", "zm", "SLOW LANE", "Walkers only" );
    nb_event( wheel, "GOOD", "brittle", "horde", "zm", "PAPER THIN", "Half zombie health" );
    nb_event( wheel, "GOOD", "cones", "horde", "zm", "CONE HEADS", "Headshot kills pay +150" );
    nb_event( wheel, "GOOD", "fetch", "loot", "all", "FETCH", "3 balls worth +300 each" );
    nb_event( wheel, "GOOD", "pool", "kills", "coop", "SPLIT POT", "Every kill pays everyone +50" );

    nb_event( wheel, "MID", "coin", "wallet", "all", "RED OR BLACK", "Everyone gets +500 or -250" );
    nb_event( wheel, "MID", "mag_spin", "mag", "all", "MAG ROULETTE", "Random clip every 6s for 20s" );
    nb_event( wheel, "MID", "glass", "horde", "zm", "GLASS CANNONS", "Sprinters with half health" );
    nb_event( wheel, "MID", "tanks", "horde", "zm", "HEAVYWEIGHTS", "Walkers with double health" );
    nb_event( wheel, "MID", "skulls", "kills", "zm", "HEAD HUNTER", "Headshot +250, other kill -50" );
    nb_event( wheel, "MID", "close", "kills", "all", "POINT BLANK", "Close kill +250, distant -25" );
    nb_event( wheel, "MID", "case", "supply", "all", "BLIND BOX", "Pay up to 300 for a wild drop" );
    nb_event( wheel, "MID", "split", "loot", "all", "PICK A CHIP", "Gold pays, red explodes" );

    nb_event( wheel, "BAD", "sprint", "horde", "zm", "RUSH HOUR", "All zombies sprint" );
    nb_event( wheel, "BAD", "armor", "horde", "zm", "ARMORED", "75% more zombie health" );
    nb_event( wheel, "BAD", "regen", "horde", "zm", "UNDEAD AGAIN", "Zombies heal every 3s" );
    nb_event( wheel, "BAD", "tiny", "mag", "all", "FUN SIZE", "3-round mags for 20s" );
    nb_event( wheel, "BAD", "drought", "mag", "all", "AMMO CUT", "Lose half your reserve ammo" );
    nb_event( wheel, "BAD", "bust", "wallet", "all", "BUST", "Lose 25%, up to 1500 points" );
    nb_event( wheel, "BAD", "marked", "hazard", "all", "CARPET BOMB", "Get outside the red rings" );
    nb_event( wheel, "BAD", "mines", "loot", "all", "LAST LAUGH", "Kills leave 6 red mines" );
    nb_event( wheel, "BAD", "tax", "kills", "all", "KILL TAX", "First 10 kills cost 60 each" );

    nb_event( wheel, "RARE", "minigun", "supply", "all", "DEATH MACHINE", "Death Machine drop" );
    nb_event( wheel, "RARE", "insta_kill", "supply", "all", "INSTA-KILL", "Insta-Kill drop" );
    nb_event( wheel, "RARE", "perk", "perk", "all", "ON THE HOUSE", "Free random perk or +1500" );
    nb_event( wheel, "RARE", "shower", "supply", "all", "LOOT PINATA", "4 kills, 4 power-ups" );
    nb_event( wheel, "RARE", "blitz", "horde", "zm", "TURBO HORDE", "Super sprinters" );
    nb_event( wheel, "RARE", "switch", "horde", "zm", "TRAFFIC LIGHT", "Walk and sprint swap every 5s" );
    nb_event( wheel, "RARE", "rush", "loot", "all", "GOLD RUSH", "6 gold chips worth +500 each" );
    nb_event( wheel, "RARE", "vortex", "hazard", "all", "VORTEX", "Escape the pull of red chips" );

    nb_event( wheel, "LEGENDARY", "jackpot", "wallet", "all", "JACKPOT", "+7777 points each" );
    nb_event( wheel, "LEGENDARY", "king", "horde", "zm", "KINGPIN", "Kill the crowned boss for loot" );
    nb_event( wheel, "LEGENDARY", "chain", "kills", "all", "CHAIN REACTION", "Kills halve nearby enemy HP" );
    nb_event( wheel, "LEGENDARY", "rain", "hazard", "all", "MELTDOWN", "Red chip storms on everyone" );
    nb_event( wheel, "LEGENDARY", "arsenal", "supply", "all", "FULL SEND", "Max Ammo, 2x and Death Machine" );
    return wheel;
}

function nb_count( number )
{
    if ( number >= 20 && number % 3 == 0 )
        return 3;
    if ( number >= 10 && number % 5 == 0 )
        return 2;
    return 1;
}

function nb_tier( roll )
{
    if ( roll < 32 )
        return "GOOD";
    if ( roll < 58 )
        return "MID";
    if ( roll < 86 )
        return "BAD";
    if ( roll < 97 )
        return "RARE";
    return "LEGENDARY";
}

function nb_eligible( entry, number, players, previous, spins )
{
    if ( number == 1 && entry.mode != "start" )
        return false;
    if ( entry.mode == "zm" && number % 6 == 0 )
        return false;
    if ( entry.mode == "coop" && players < 2 )
        return false;
    foreach ( last in previous )
    {
        if ( entry.key == last.key )
            return false;
    }
    foreach ( other in spins )
    {
        if ( entry.family == other.family )
            return false;
        // Avoid erasing the enemy modifiers with a guaranteed power-up.
        if ( ( entry.family == "horde" && other.family == "supply" ) ||
             ( entry.family == "supply" && other.family == "horde" ) )
            return false;
        if ( ( entry.key == "king" && other.key == "chain" ) ||
             ( entry.key == "chain" && other.key == "king" ) )
            return false;
        if ( ( entry.family == "loot" && other.family == "hazard" ) ||
             ( entry.family == "hazard" && other.family == "loot" ) )
            return false;
    }
    return true;
}

// Filter before drawing. Even if a particular tier has no legal entries
// left on a triple, the draw finishes in one pass without a reroll loop.
function nb_spin( wheel, number, players, previous )
{
    spins = [];
    count = nb_count( number );
    for ( slot = 0; slot < count; slot++ )
    {
        tier = nb_tier( RandomInt( 100 ) );
        legal = [];
        preferred = [];
        foreach ( entry in wheel.events )
        {
            if ( !nb_eligible( entry, number, players, previous, spins ) )
                continue;
            legal[legal.size] = entry;
            if ( entry.tier == tier )
                preferred[preferred.size] = entry;
        }
        if ( !preferred.size )
            preferred = legal;
        spins[slot] = preferred[RandomInt( preferred.size )];
    }
    return spins;
}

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

// Allocate the reels once. Text comes from the fixed catalog. Clocks and
// the boss meter use numeric channels, even in a very long match.
function nb_item( board, y, size, layer )
{
    item = NewHudElem();
    item.horzAlign = "center";
    item.vertAlign = "top";
    item.alignX = "center";
    item.alignY = "middle";
    item.font = "default";
    item.fontScale = size;
    item.x = 0;
    item.y = y;
    item.sort = layer;
    item.foreground = true;
    item.archived = false;
    item.hideWhenInMenu = true;
    item.alpha = 0;
    board.parts[board.parts.size] = item;
    return item;
}

function nb_board()
{
    board = SpawnStruct();
    board.parts = [];
    board.reels = [];
    for ( slot = 0; slot < 3; slot++ )
    {
        reel = SpawnStruct();
        reel.panel = nb_item( board, 47, 1, 1 );
        reel.panel.color = ( 0.012, 0.015, 0.026 );
        reel.line = nb_item( board, 21, 1, 2 );
        reel.line SetShader( "white", 184, 2 );
        reel.tier = nb_item( board, 32, 1, 3 );
        reel.title = nb_item( board, 48, 1.65, 3 );
        reel.tip = nb_item( board, 64, 1.12, 3 );
        reel.seconds = nb_item( board, 26, 1.12, 4 );
        board.reels[slot] = reel;
    }
    board.banner = nb_item( board, 12, 1, 1 );
    board.banner.color = ( 0.012, 0.015, 0.026 );
    board.header = nb_item( board, 12, 1.05, 3 );
    board.header.color = ( 1, 0.91, 0.51 );
    board.rail = nb_item( board, 54, 1, 2 );
    board.rail.color = ( 0.07, 0.04, 0.02 );
    board.rail SetShader( "white", 182, 6 );
    board.life = nb_item( board, 54, 1, 3 );
    board.life.alignX = "left";
    board.life.x = -90;
    board.life.color = ( 1, 0.68, 0.08 );
    return board;
}

function nb_hide( board )
{
    foreach ( item in board.parts )
        item.alpha = 0;
}

function nb_remove_board( board )
{
    level waittill( "end_game" );
    foreach ( item in board.parts )
        item Destroy();
}

function nb_color( tier )
{
    if ( tier == "GOOD" )
        return ( 0.30, 1, 0.54 );
    if ( tier == "BAD" )
        return ( 1, 0.29, 0.25 );
    if ( tier == "RARE" )
        return ( 0.73, 0.5, 1 );
    if ( tier == "LEGENDARY" )
        return ( 1, 0.79, 0.18 );
    return ( 0.53, 0.84, 1 );
}

function nb_header( count, malik )
{
    if ( malik )
    {
        if ( count == 3 )
            return "MALIK     /     TRIPLE ROLL";
        return "MALIK     /     ROULETTE";
    }
    if ( count == 3 )
        return "TRIPLE ROLL";
    if ( count == 2 )
        return "DOUBLE ROLL";
    return "ROULETTE";
}

function nb_face( reel, entry )
{
    tint = nb_color( entry.tier );
    reel.line.color = tint;
    reel.tier.color = tint;
    reel.tier SetText( entry.tier );
    reel.title SetText( entry.title );
}

function nb_roll( board, wheel, spins, malik )
{
    level endon( "end_game" );
    level endon( "end_of_round" );
    board.banner SetShader( "white", 188 * spins.size - 4, 16 );
    board.banner.alpha = 0.87;
    board.header SetText( nb_header( spins.size, malik ) );
    board.header.alpha = 1;
    for ( i = 0; i < spins.size; i++ )
    {
        reel = board.reels[i];
        x = ( 2 * i + 1 - spins.size ) * 94;
        reel.done = false;
        reel.panel.x = x;
        reel.panel.y = 47;
        reel.panel SetShader( "white", 184, 52 );
        reel.panel.alpha = 0.89;
        reel.line.x = x;
        reel.line.y = 21;
        reel.line.alpha = 1;
        reel.title.x = x;
        reel.title.y = 48;
        reel.title.fontScale = 1.65;
        reel.title.color = ( 1, 1, 1 );
        reel.title.alpha = 1;
        reel.tier.x = x;
        reel.tier.alpha = 1;
        reel.tip.x = x;
        reel.seconds.x = x + 75;
    }

    // The three windows coast to a stop from left to right. All winning
    // effects start together after the last one lands.
    for ( tick = 0; tick < 6 + spins.size; tick++ )
    {
        for ( i = 0; i < spins.size; i++ )
        {
            reel = board.reels[i];
            if ( tick < 6 + i )
                nb_face( reel, wheel.events[RandomInt( wheel.events.size )] );
            else if ( tick == 6 + i )
            {
                nb_face( reel, spins[i] );
                reel.title.color = reel.line.color;
                reel.tip SetText( spins[i].tip );
                reel.tip.alpha = 1;
            }
        }
        if ( tick < 5 + spins.size )
            wait( 0.065 + tick * 0.031 );
    }

    // One listener per actor handles all kill effects and the free ball.
    level thread nb_wave( board, spins, malik );
    for ( i = 0; i < spins.size; i++ )
        level thread nb_effect( spins[i], board.reels[i] );
    wait 4;
    board.banner.alpha = 0;
    board.header.alpha = 0;
    for ( i = 0; i < spins.size; i++ )
    {
        reel = board.reels[i];
        reel.tip.alpha = 0;
        reel.tier.alpha = 0;
        if ( reel.done || ( !nb_continuous( spins[i] ) && !nb_timed_key( spins[i].key ) ) )
        {
            nb_clear_reel( reel );
            continue;
        }
        if ( nb_timed_key( spins[i].key ) )
            reel.seconds.alpha = 1;
        reel.panel SetShader( "white", 164, 17 );
        reel.panel.y = 26;
        reel.panel.alpha = 0.72;
        reel.title.y = 26;
        reel.title.fontScale = 1.1;
        reel.line.alpha = 0;
    }
}

function nb_clear_reel( reel )
{
    reel.panel.alpha = 0;
    reel.line.alpha = 0;
    reel.title.alpha = 0;
    reel.seconds.alpha = 0;
}

function nb_continuous( entry )
{
    return entry.family == "horde" || entry.family == "kills" || entry.key == "reload";
}

function nb_award( amount )
{
    self zm_score::add_to_player_score( Int( amount ) );
}

function nb_charge( amount )
{
    // Stock score calls expect integers, even when Min returns a float.
    fine = Int( Min( amount, self.score ) );
    if ( fine > 0 )
        self zm_score::minus_to_player_score( fine );
}

function nb_perk()
{
    // The installed perk selector excludes owned and pending purchases.
    received = self zm_perks::give_random_perk();
    if ( IsDefined( received ) )
        return;
    self nb_award( 1500 );
    self IPrintLn( "^3Perk exchange  +1500" );
}

function nb_drop( key )
{
    players = nb_players();
    if ( !players.size )
        return;
    recipient = players[RandomInt( players.size )];
    level thread zm_powerups::specific_powerup_drop( key, recipient.origin );
}

function nb_timed_key( key )
{
    return key == "bottomless" || key == "mag_spin" || key == "tiny" || key == "bounty";
}

function nb_effect( entry, reel )
{
    level endon( "end_game" );
    level endon( "end_of_round" );
    key = entry.key;
    if ( nb_timed_key( key ) )
    {
        nb_timed( key, reel );
        return;
    }
    if ( key == "marked" || key == "rain" || key == "vortex" )
    {
        nb_hazards( key );
        return;
    }
    // Compute the result once. The whole team gets the same side.
    if ( key == "coin" )
    {
        if ( RandomInt( 2 ) == 0 )
        {
            key = "cash";
            IPrintLn( "^2Black  +500" );
        }
        else
            IPrintLn( "^1Red  -250" );
    }
    foreach ( person in nb_players() )
    {
        if ( key == "cash" )
            person nb_award( 500 );
        if ( key == "jackpot" )
            person nb_award( 7777 );
        if ( key == "perk" )
            person thread nb_perk();
        if ( key == "coin" )
            person nb_charge( 250 );
        if ( key == "case" )
            person nb_charge( 300 );
        if ( key == "bust" )
            person nb_charge( Min( 1500, person.score * 0.25 ) );
        if ( key == "drought" )
        {
            foreach ( gun in person GetWeaponsListPrimaries() )
            {
                stock = person GetWeaponAmmoStock( gun );
                if ( stock > 1 )
                    person SetWeaponAmmoStock( gun, stock - Int( stock * 0.5 ) );
            }
        }
    }

    // Leave ownership, duration, pickup FX and expiry to the stock scripts.
    if ( key == "case" )
    {
        options = nb_supplies();
        nb_drop( options[RandomInt( options.size )] );
    }
    if ( key == "arsenal" )
    {
        nb_drop( "full_ammo" );
        wait 0.65;
        nb_drop( "double_points" );
        wait 0.65;
        nb_drop( "minigun" );
    }
    if ( key == "full_ammo" || key == "double_points" || key == "insta_kill" || key == "minigun" )
        nb_drop( key );
}

function nb_supplies()
{
    drops = [];
    drops[0] = "double_points";
    drops[1] = "full_ammo";
    drops[2] = "insta_kill";
    drops[3] = "minigun";
    return drops;
}

// Only a held primary with an actual magazine can change. In particular,
// leave equipment, downed weapons and a temporary Death Machine alone.
function nb_mag( key )
{
    held = self GetCurrentWeapon();
    foreach ( gun in self GetWeaponsListPrimaries() )
    {
        if ( gun != held || gun.clipSize <= 0 )
            continue;
        ammo = self GetWeaponAmmoClip( gun );
        if ( key == "tiny" )
        {
            if ( ammo > 3 )
            {
                stock = self GetWeaponAmmoStock( gun );
                if ( stock < gun.maxAmmo )
                    self SetWeaponAmmoStock( gun, Int( Min( gun.maxAmmo, stock + ammo - 3 ) ) );
                self SetWeaponAmmoClip( gun, 3 );
            }
        }
        else if ( key == "mag_spin" )
            self SetWeaponAmmoClip( gun, 1 + RandomInt( gun.clipSize ) );
        else if ( ammo < gun.clipSize )
            self SetWeaponAmmoClip( gun, gun.clipSize );
        return;
    }
}

function nb_timed( key, reel )
{
    reel.seconds.color = ( 1, 1, 1 );
    for ( pulse = 0; pulse < 200; pulse++ )
    {
        if ( pulse % 10 == 0 )
        {
            reel.seconds SetValue( 20 - Int( pulse / 10 ) );
            if ( pulse == 170 )
                reel.seconds.color = ( 1, 0.49, 0.16 );
        }
        if ( key == "bounty" )
        {
            foreach ( person in GetPlayers() )
            {
                if ( pulse && zm_utility::is_player_valid( person ) && IsDefined( person.nb_bounty ) && person.kills > person.nb_bounty )
                    person nb_award( 100 * ( person.kills - person.nb_bounty ) );
                person.nb_bounty = person.kills;
            }
        }
        else if ( key != "mag_spin" || pulse % 60 == 0 )
        {
            foreach ( person in nb_players() )
                person nb_mag( key );
        }
        wait 0.1;
    }
    nb_clear_reel( reel );
}

// Only adjust ordinary zombies once their stock initialization has set up
// the health and locomotion fields. Dogs keep their native stats and AI.
function nb_speed( speed )
{
    if ( IsDefined( self.zombie_move_speed ) && self.zombie_move_speed != speed )
    {
        if ( IsDefined( level.zm_variant_type_max ) && !IsDefined( level.zm_variant_type_max[speed] ) )
            speed = "sprint";
        self zombie_utility::set_zombie_run_cycle( speed );
    }
}

function nb_scale( factor )
{
    // Do not heal existing bullet damage or overflow at extreme rounds.
    if ( factor > 1 && self.maxhealth > 100000000 )
        return;
    self.maxhealth = Int( Max( 1, self.maxhealth * factor ) );
    self.health = Int( Max( 1, self.health * factor ) );
}

function nb_modify( key, state, board )
{
    if ( key == "sprint" || key == "glass" )
        self nb_speed( "sprint" );
    if ( key == "blitz" )
        self nb_speed( "super_sprint" );
    if ( key == "tanks" || key == "crawl" )
        self nb_speed( "walk" );
    if ( key == "glass" || key == "brittle" )
        self nb_scale( 0.5 );
    if ( key == "armor" )
        self nb_scale( 1.75 );
    if ( key == "tanks" )
        self nb_scale( 2 );
    if ( key == "cones" )
        self Attach( "nb_traffic_cone", "j_head", true );
    if ( key == "king" && !state.crowned )
    {
        state.crowned = true;
        self.nb_king = true;
        self nb_scale( 8 );
        self nb_speed( "sprint" );
        self Attach( "nb_crown", "j_head", true );
        level thread nb_life( board, self );
    }
}

function nb_life( board, boss )
{
    level endon( "end_game" );
    level endon( "end_of_round" );
    last_width = 0;
    while ( IsDefined( boss ) && IsAlive( boss ) )
    {
        width = Int( Max( 1, Min( 180, 180.0 * boss.health / boss.maxhealth ) ) );
        if ( width != last_width )
        {
            board.life SetShader( "white", width, 4 );
            last_width = width;
        }
        if ( board.header.alpha == 0 )
        {
            board.rail.alpha = 0.9;
            board.life.alpha = 1;
        }
        wait 0.1;
    }
    board.rail.alpha = 0;
    board.life.alpha = 0;
}

function nb_wave( board, spins, malik )
{
    level endon( "end_game" );
    level endon( "end_of_round" );
    state = SpawnStruct();
    state.horde = "";
    state.kills = "";
    state.loot = "";
    state.balls = 0;
    state.chips = 0;
    state.prizes = 0;
    state.reload = false;
    state.crowned = false;
    state.board = board;
    if ( malik )
        state.balls = 1;
    for ( i = 0; i < spins.size; i++ )
    {
        entry = spins[i];
        if ( entry.key == "king" )
            state.crown_reel = board.reels[i];
        if ( entry.family == "horde" )
            state.horde = entry.key;
        if ( entry.family == "kills" && entry.key != "bounty" )
            state.kills = entry.key;
        if ( entry.key == "reload" )
            state.reload = true;
        if ( entry.key == "shower" )
            state.prizes = 4;
        if ( entry.key == "fetch" )
            state.balls = 3;
        else if ( entry.key == "rush" || entry.key == "split" || entry.key == "mines" )
        {
            state.loot = entry.key;
            state.chips = 6;
        }
    }

    if ( state.horde == "cones" || state.kills == "skulls" )
        level thread nb_headshots( state );
    watch_kills = state.balls || state.chips || state.prizes || state.reload ||
                  state.horde == "king" || ( state.kills != "" && state.kills != "skulls" );
    if ( !watch_kills && state.horde == "" )
        return;

    pulse = 0;
    while ( true )
    {
        foreach ( actor in GetAITeamArray( level.zombie_team ) )
        {
            if ( !IsDefined( actor ) || !IsAlive( actor ) || !IsDefined( actor.maxhealth ) || actor.maxhealth <= 0 )
                continue;
            if ( watch_kills && ( !IsDefined( actor.nb_wave_number ) || actor.nb_wave_number != level.round_number ) )
            {
                actor.nb_wave_number = level.round_number;
                actor thread nb_on_kill( state );
            }
            if ( malik || state.horde == "" || !IsDefined( actor.zombie_move_speed ) )
                continue;
            fresh = !IsDefined( actor.nb_modified ) || actor.nb_modified != level.round_number;
            if ( fresh )
            {
                actor.nb_modified = level.round_number;
                actor nb_modify( state.horde, state, board );
            }
            if ( state.horde == "regen" && pulse && pulse % 30 == 0 && actor.health < actor.maxhealth )
                actor.health = Int( Min( actor.maxhealth, actor.health + actor.maxhealth * 0.15 ) );
            if ( state.horde == "switch" && ( fresh || pulse % 50 == 0 ) )
            {
                if ( pulse % 100 < 50 )
                    actor nb_speed( "walk" );
                else
                    actor nb_speed( "sprint" );
            }
        }
        pulse++;
        wait 0.1;
    }
}

function nb_headshots( state )
{
    level endon( "end_game" );
    level endon( "end_of_round" );
    while ( true )
    {
        foreach ( person in GetPlayers() )
        {
            heads = 0;
            if ( IsDefined( person.headshots ) )
                heads = person.headshots;
            if ( zm_utility::is_player_valid( person ) && IsDefined( person.nb_stats_round ) && person.nb_stats_round == level.round_number )
            {
                bonus = Int( Max( 0, heads - person.nb_heads ) );
                if ( state.horde == "cones" && bonus )
                    person nb_award( 150 * bonus );
                if ( state.kills == "skulls" )
                {
                    if ( bonus )
                        person nb_award( 250 * bonus );
                    misses = person.kills - person.nb_total - bonus;
                    if ( misses > 0 )
                        person nb_charge( 50 * misses );
                }
            }
            person.nb_stats_round = level.round_number;
            person.nb_heads = heads;
            person.nb_total = person.kills;
        }
        wait 0.15;
    }
}

function nb_on_kill( state )
{
    level endon( "end_game" );
    level endon( "end_of_round" );
    self waittill( "death", attacker );
    if ( !IsDefined( self ) )
        return;
    credited = IsDefined( attacker ) && IsPlayer( attacker ) && zm_utility::is_player_valid( attacker );

    // A pathing cleanup must not cash out a bounty.
    if ( IsDefined( self.nb_king ) )
    {
        if ( !credited )
            state.crowned = false;
        else
        {
            foreach ( player in nb_players() )
                player nb_award( 2000 );
            level thread zm_powerups::specific_powerup_drop( "full_ammo", self.origin );
            state.crown_reel.done = true;
            if ( state.board.header.alpha == 0 )
                nb_clear_reel( state.crown_reel );
            IPrintLn( "^3Kingpin down  +2000 each" );
        }
    }
    if ( !credited )
        return;

    // Claim each limited drop before yielding, including multi-kills.
    spot = self.origin;
    if ( state.balls > 0 )
    {
        state.balls--;
        level thread nb_pickup( spot, true );
    }
    // Never put a mine inside the free ball on a Malik wave.
    else if ( state.chips > 0 )
    {
        state.chips--;
        if ( state.loot == "rush" || ( state.loot == "split" && state.chips % 2 == 1 ) )
            level thread nb_pickup( spot, false );
        else
            level thread nb_mine( spot, false );
    }
    if ( state.prizes > 0 )
    {
        options = nb_supplies();
        state.prizes--;
        level thread zm_powerups::specific_powerup_drop( options[state.prizes], spot );
    }
    if ( state.reload )
        attacker nb_mag( "reload" );
    if ( state.kills == "leech" && attacker.health > 0 && attacker.health < attacker.maxhealth )
        attacker.health = Int( Min( attacker.health + 35, attacker.maxhealth ) );
    if ( state.kills == "pool" )
    {
        foreach ( buddy in nb_players() )
            buddy nb_award( 50 );
    }
    if ( state.kills == "close" )
    {
        if ( Distance( spot, attacker.origin ) <= 120 )
            attacker nb_award( 250 );
        else
            attacker nb_charge( 25 );
    }
    if ( state.kills == "tax" )
    {
        if ( !IsDefined( attacker.nb_tax_round ) || attacker.nb_tax_round != level.round_number )
        {
            attacker.nb_tax_round = level.round_number;
            attacker.nb_paid = 0;
        }
        if ( attacker.nb_paid < 10 )
        {
            attacker.nb_paid++;
            attacker nb_charge( 60 );
        }
    }
    if ( state.kills == "chain" )
    {
        foreach ( enemy in GetAITeamArray( level.zombie_team ) )
        {
            if ( !IsDefined( enemy ) || !IsAlive( enemy ) || enemy == self || Distance( spot, enemy.origin ) > 180 )
                continue;
            trace = BulletTrace( spot + ( 0, 0, 24 ), enemy.origin + ( 0, 0, 24 ), false, self );
            if ( trace["fraction"] == 1 && enemy.health > 1 )
                enemy.health = Int( Max( 1, enemy.health * 0.5 ) );
        }
    }
}

// Each dynamic prop has a round-end owner as well as its local lifetime.
// The model never collides with an actor or obstructs a door.
function nb_prop( position, model )
{
    prop = Spawn( "script_model", position );
    prop SetModel( model );
    prop NotSolid();
    prop thread nb_expire();
    return prop;
}

function nb_expire()
{
    self endon( "nb_finished" );
    level waittill( "end_of_round" );
    self Delete();
}

function nb_retire()
{
    self notify( "nb_finished" );
    self Delete();
}

function nb_bounce()
{
    level endon( "end_game" );
    level endon( "end_of_round" );
    self endon( "nb_finished" );
    low = self.origin;
    while ( true )
    {
        self RotateYaw( 360, 1.2 );
        self MoveTo( low + ( 0, 0, 23 ), 0.6, 0, 0.55 );
        self waittill( "movedone" );
        self MoveTo( low, 0.6, 0.55, 0 );
        self waittill( "movedone" );
    }
}

function nb_visible( player, prop )
{
    trace = BulletTrace( player GetEye(), prop.origin, false, player );
    return trace["fraction"] == 1;
}

function nb_pickup( feet, ball )
{
    level endon( "end_game" );
    level endon( "end_of_round" );
    model = "nb_gold_chip";
    amount = 500;
    if ( ball )
    {
        model = "nb_tennis_ball";
        amount = 300;
        IPrintLn( "^3Fetch  /  Collect the ball for +300 each" );
    }
    prop = nb_prop( feet + ( 0, 0, 16 ), model );
    if ( !ball )
        prop.angles = ( 65, 0, 0 );
    prop thread nb_bounce();
    for ( tick = 0; tick < 150; tick++ )
    {
        players = nb_players();
        foreach ( person in players )
        {
            if ( Distance( person.origin, feet ) > 48 || !nb_visible( person, prop ) )
                continue;
            prop nb_retire();
            foreach ( buddy in players )
                buddy nb_award( amount );
            return;
        }
        wait 0.1;
    }
    prop nb_retire();
}

function nb_hazards( key )
{
    // Don't stack multiple pulls. A storm can mark the entire lobby, but
    // each player is charged at most once per salvo.
    for ( salvo = 0; salvo < 4; salvo++ )
    {
        wait 1;
        players = nb_players();
        if ( !players.size )
            continue;
        if ( key == "rain" )
        {
            foreach ( person in players )
                level thread nb_mine( person.origin, false );
        }
        else
        {
            target = players[RandomInt( players.size )];
            level thread nb_mine( target.origin, key == "vortex" );
        }
        wait 4.5;
    }
}

// Pull only in the ground plane. Neither the vertical velocity nor the
// player's view changes. Solid walls and the second floor block the pull.
function nb_pull( feet, prop )
{
    foreach ( person in nb_players() )
    {
        delta = feet - person.origin;
        range = Distance2D( feet, person.origin );
        if ( range < 12 || range > 200 || Abs( delta[2] ) > 60 || !nb_visible( person, prop ) )
            continue;
        speed = person GetVelocity();
        if ( speed[0] * speed[0] + speed[1] * speed[1] > 22500 )
            continue;
        direction = ( delta[0], delta[1], 0 ) * ( 1.0 / range );
        person SetVelocity( speed + direction * 24 );
    }
}

function nb_mine( feet, vortex )
{
    level endon( "end_game" );
    level endon( "end_of_round" );
    prop = nb_prop( feet + ( 0, 0, 17 ), "nb_red_chip" );
    prop.angles = ( 55, 0, 0 );
    ring = nb_prop( feet + ( 0, 0, 2 ), "nb_chip_ring" );
    // The token rises and accelerates as the fuse runs out.
    fuse = 25;
    if ( vortex )
        fuse = 40;
    prop MoveTo( feet + ( 0, 0, 40 ), fuse * 0.1 );
    ring RotateYaw( 180, fuse * 0.1 );
    for ( tick = 0; tick < fuse; tick++ )
    {
        if ( tick % 5 == 0 )
            prop RotateYaw( 90 + tick * 9, 0.5 );
        if ( vortex )
            nb_pull( feet, prop );
        wait 0.1;
    }
    foreach ( person in nb_players() )
    {
        if ( Distance( person.origin, feet ) > 88 || !nb_visible( person, prop ) )
            continue;
        if ( IsDefined( person.nb_blast ) && GetTime() - person.nb_blast < 1000 )
            continue;
        person.nb_blast = GetTime();
        person nb_charge( 300 );
        person IPrintLn( "^1Red chip  /  Lost up to 300 points" );
    }
    ring nb_retire();
    prop nb_retire();
}
