// Neighbors / House Rules. One server owns both shuffled decks. Everyone
// sees the same roll, even if the party splits up across the two floors.
function neighbors_roulette()
{
    level endon( "end_game" );
    treats = nb_treats();
    dares = nb_dares();
    board = nb_board();
    level thread nb_remove_board( board );
    streak = 0;

    while ( true )
    {
        level waittill( "start_of_round" );
        number = level.round_number;
        nb_book_malik( number );

        gift = undefined;
        dare = undefined;
        if ( number % 5 == 0 )
        {
            gift = nb_draw( treats, false );
            dare = nb_draw( dares, false );
        }
        else if ( number == 1 || streak >= 2 || ( streak > -2 && RandomInt( 2 ) == 0 ) )
        {
            gift = nb_draw( treats, number == 1 );
        }
        else
        {
            dare = nb_draw( dares, false );
        }

        if ( IsDefined( gift ) && IsDefined( dare ) )
            streak = 0;
        else if ( IsDefined( dare ) )
            streak = Max( 0, streak ) + 1;
        else
            streak = Min( 0, streak ) - 1;

        level thread nb_roll( board, treats, dares, gift, dare, number % 6 == 0 );
        level waittill( "end_of_round" );
        nb_hide( board );
    }
}

function nb_deck()
{
    deck = SpawnStruct();
    deck.cards = [];
    deck.left = 0;
    deck.previous = "";
    return deck;
}

function nb_card( deck, key, title, tip )
{
    card = SpawnStruct();
    card.key = key;
    card.title = title;
    card.tip = tip;
    deck.cards[deck.cards.size] = card;
}

function nb_treats()
{
    deck = nb_deck();
    // The first four also work with a fresh MR6 and an empty wallet.
    nb_card( deck, "couch", "RAUL'S COUCH CHANGE", "+400 each. Check the cushions." );
    nb_card( deck, "bottomless", "RELOAD BUTTON BROKE", "Bottomless mags for 20 seconds." );
    nb_card( deck, "double_points", "UNPAID INTERNSHIP", "Just kidding. Double Points!" );
    nb_card( deck, "tips", "TIPPING GOT OUT OF HAND", "+100 for every kill for 20 seconds." );
    nb_card( deck, "minigun", "EDDIE ORDERED A FAN", "They delivered a Death Machine." );
    nb_card( deck, "insta_kill", "THEY'RE ONE SHOT BRO", "Actually true this time. Insta-Kill!" );
    nb_card( deck, "full_ammo", "FER HIT RESTOCK", "Max Ammo. Even for the hoarders." );
    nb_card( deck, "squat", "TACTICAL TEABAG", "Crouch to refill your mag for 20s." );
    nb_card( deck, "split", "GROUP PROJECT", "One gets a kill. Everyone gets +50." );
    nb_card( deck, "deposit", "DEPOSIT REFUNDED?!", "+1000 each and a Max Ammo." );
    nb_card( deck, "cones", "CONE ZONE", "Headshots pay an extra 150 points." );
    nb_card( deck, "fetch", "MALIK SAYS FETCH", "Grab the tennis balls. +300 each!" );
    return deck;
}

function nb_dares()
{
    deck = nb_deck();
    nb_card( deck, "lava", "FLOOR IS LAVA", "Jump on 1" );
    nb_card( deck, "quiet", "FER'S ON A ZOOM CALL", "Crouch or go prone on 1" );
    nb_card( deck, "bass", "MAU'S BASS TEST", "Go prone on 1" );
    nb_card( deck, "freeze", "BRO IS BUFFERING", "Stay still for all of 1" );
    nb_card( deck, "ceiling", "WHO TOUCHED THE AC?", "Look at the ceiling on 1" );
    nb_card( deck, "shoes", "WHAT ARE THOSE?!", "Look at your shoes on 1" );
    nb_card( deck, "run", "TOUCH GRASS", "Move a sofa length away by 1" );
    nb_card( deck, "rent", "RENT'S DUE", "One kill pays rent for everybody" );
    nb_card( deck, "stomp", "THE UPSTAIRS NEIGHBOR", "Jump twice before time runs out" );
    nb_card( deck, "shuffle", "GROUP CHAT SAYS", "New dare each countdown" );
    nb_card( deck, "close", "EMOTIONAL SUPPORT BRO", "Get close to a teammate on 1" );
    nb_card( deck, "far", "PERSONAL SPACE PLS", "Spread out from teammates on 1" );
    return deck;
}

function nb_draw( deck, opening )
{
    // Draw without replacement. The selected card goes behind the divider.
    // Discard co-op cards when alone, including after a disconnect.
    while ( true )
    {
        if ( deck.left == 0 )
            deck.left = deck.cards.size;
        pick = RandomInt( deck.left );
        if ( opening )
            pick = RandomInt( 4 );
        card = deck.cards[pick];
        deck.left--;
        deck.cards[pick] = deck.cards[deck.left];
        deck.cards[deck.left] = card;
        if ( card.key == deck.previous )
            continue;
        if ( card.key == "cones" && level.round_number % 6 == 0 )
            continue;
        if ( ( card.key == "close" || card.key == "far" ) && nb_players().size < 2 )
            continue;
        deck.previous = card.key;
        return card;
    }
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

// A fixed pool of server HUD elements, even on long runs. Only predefined
// strings go through SetText. The countdown uses the numeric HUD channel.
function nb_item( x, y, size, layer )
{
    item = NewHudElem();
    item.horzAlign = "center";
    item.vertAlign = "top";
    item.alignX = "center";
    item.alignY = "middle";
    item.font = "default";
    item.fontScale = size;
    item.x = x;
    item.y = y;
    item.sort = layer;
    item.foreground = true;
    item.archived = false;
    item.hideWhenInMenu = true;
    item.alpha = 0;
    return item;
}

function nb_board()
{
    board = SpawnStruct();
    board.panel = nb_item( 0, 43, 1, 1 );
    board.panel SetShader( "white", 266, 56 );
    board.panel.color = ( 0.015, 0.02, 0.04 );
    board.line = nb_item( 0, 15, 1, 2 );
    board.line SetShader( "white", 266, 2 );
    board.kicker = nb_item( 0, 25, 1, 3 );
    board.title = nb_item( 0, 42, 1.55, 3 );
    board.tip = nb_item( 0, 60, 1.08, 3 );
    board.clock = nb_item( 116, 41, 1.7, 4 );
    board.strip = nb_item( 0, 24, 1, 1 );
    board.strip SetShader( "white", 192, 17 );
    board.strip.color = board.panel.color;
    board.perk_name = nb_item( -8, 24, 1, 3 );
    board.seconds = nb_item( 116, 41, 1.25, 4 );
    return board;
}

function nb_hide_card( board )
{
    board.panel.alpha = 0;
    board.line.alpha = 0;
    board.kicker.alpha = 0;
    board.title.alpha = 0;
    board.tip.alpha = 0;
    board.clock.alpha = 0;
}

function nb_hide_timer( board )
{
    board.strip.alpha = 0;
    board.perk_name.alpha = 0;
    board.seconds.alpha = 0;
}

function nb_hide( board )
{
    nb_hide_card( board );
    nb_hide_timer( board );
}

function nb_remove_board( board )
{
    level waittill( "end_game" );
    board.panel Destroy();
    board.line Destroy();
    board.kicker Destroy();
    board.title Destroy();
    board.tip Destroy();
    board.clock Destroy();
    board.strip Destroy();
    board.perk_name Destroy();
    board.seconds Destroy();
}

function nb_roll( board, treats, dares, gift, dare, malik )
{
    level endon( "end_game" );
    level endon( "end_of_round" );
    // One fetch on a Lab wave. The card upgrades that to three and can
    // also put the balls in play on a regular zombie wave.
    if ( IsDefined( gift ) && gift.key == "fetch" )
        level thread nb_fetch( 3 );
    else if ( malik )
        level thread nb_fetch( 1 );
    green = ( 0.34, 1, 0.72 );
    orange = ( 1, 0.58, 0.21 );
    gold = ( 1, 0.83, 0.26 );
    board.panel.alpha = 0.83;
    board.line.alpha = 1;
    board.line.color = gold;
    board.kicker.color = gold;
    board.kicker.alpha = 1;
    board.title.alpha = 1;
    board.tip.alpha = 1;
    board.tip SetText( "Everybody gets the same roll" );
    if ( malik && IsDefined( gift ) && IsDefined( dare ) )
        board.kicker SetText( "MALIK ROUND    /    DOUBLE TROUBLE" );
    else if ( malik )
        board.kicker SetText( "MALIK ROUND    /    WHO LET HIM OUT?" );
    else if ( IsDefined( dare ) && IsDefined( gift ) )
        board.kicker SetText( "HOUSE RULES    /    DOUBLE TROUBLE" );
    else
        board.kicker SetText( "HOUSE RULES    /    ROLLING..." );

    for ( tick = 0; tick < 7; tick++ )
    {
        if ( tick % 2 == 0 )
        {
            board.title.color = green;
            board.title SetText( treats.cards[RandomInt( treats.cards.size )].title );
        }
        else
        {
            board.title.color = orange;
            board.title SetText( dares.cards[RandomInt( dares.cards.size )].title );
        }
        wait( 0.06 + tick * 0.04 );
    }

    if ( IsDefined( gift ) )
    {
        board.line.color = green;
        board.title.color = green;
        board.title SetText( gift.title );
        board.tip SetText( gift.tip );
        if ( !malik )
            board.kicker SetText( "HOUSE RULES    /    FREE STUFF" );
        level thread nb_gift( gift, board, IsDefined( dare ) );
        if ( IsDefined( dare ) )
            wait 2.5;
        else
        {
            wait 5;
            nb_hide_card( board );
            return;
        }
    }

    if ( malik )
        board.kicker SetText( "MALIK ROUND    /    +100 OR -150" );
    else if ( IsDefined( gift ) )
        board.kicker SetText( "DOUBLE TROUBLE    /    +100 OR -150" );
    else
        board.kicker SetText( "HOUSE RULES    /    +100 OR -150" );
    board.line.color = orange;
    board.title.color = orange;
    board.title SetText( dare.title );
    board.clock.alpha = 1;

    for ( turn = 0; turn < 3; turn++ )
    {
        task = dare;
        if ( dare.key == "shuffle" )
        {
            // Pick a solo-compatible rule. The deck has already been shuffled.
            do
            {
                task = dares.cards[RandomInt( dares.cards.size )];
            }
            while ( task.key == "shuffle" || task.key == "close" || task.key == "far" );
        }
        nb_countdown( board, task );
    }
    nb_hide( board );
}

function nb_refill()
{
    held = self GetCurrentWeapon();
    foreach ( gun in self GetWeaponsListPrimaries() )
    {
        if ( gun == held && gun.clipSize > 0 && self GetWeaponAmmoClip( gun ) < gun.clipSize )
        {
            self SetWeaponAmmoClip( gun, gun.clipSize );
            return;
        }
    }
}

function nb_award( amount )
{
    self zm_score::add_to_player_score( Int( amount ) );
}

// The timer starts on the big card. When a dare takes its place, move
// the bonus below it so both clocks can run independently.
function nb_bonus_time( board, title, stacked, pulse )
{
    if ( pulse == 0 )
    {
        board.perk_name SetText( title );
        board.seconds.x = 116;
        board.seconds.y = 41;
        board.seconds.color = ( 0.34, 1, 0.72 );
        board.seconds.alpha = 1;
    }
    if ( ( stacked && pulse == 25 ) || ( !stacked && pulse == 50 ) )
    {
        row = 24;
        if ( stacked )
            row = 83;
        board.strip.y = row;
        board.perk_name.y = row;
        board.seconds.x = 82;
        board.seconds.y = row;
        board.strip.alpha = 0.83;
        board.perk_name.alpha = 1;
    }
    if ( pulse % 10 == 0 )
        board.seconds SetValue( 20 - Int( pulse / 10 ) );
    if ( pulse == 170 )
        board.seconds.color = ( 1, 0.58, 0.21 );
}

function nb_gift( gift, board, stacked )
{
    level endon( "end_game" );
    level endon( "end_of_round" );
    key = gift.key;
    alive = nb_players();
    if ( !alive.size )
        return;
    if ( key == "fetch" )
        return;
    if ( key == "cones" )
    {
        nb_cones();
        return;
    }
    if ( key == "couch" || key == "deposit" )
    {
        amount = 400;
        if ( key == "deposit" )
            amount = 1000;
        foreach ( person in alive )
            person nb_award( amount );
        if ( key == "couch" )
            return;
        key = "full_ammo";
    }
    if ( key == "bottomless" || key == "squat" || key == "tips" || key == "split" )
    {
        foreach ( person in GetPlayers() )
            person.nb_kills = person.kills;
        for ( pulse = 0; pulse < 200; pulse++ )
        {
            nb_bonus_time( board, gift.title, stacked, pulse );
            alive = nb_players();
            foreach ( person in alive )
            {
                if ( key == "bottomless" || ( key == "squat" && person GetStance() != "stand" ) )
                    person nb_refill();
                if ( IsDefined( person.nb_kills ) && person.kills > person.nb_kills )
                {
                    hits = person.kills - person.nb_kills;
                    if ( key == "tips" )
                        person nb_award( 100 * hits );
                    if ( key == "split" )
                    {
                        foreach ( buddy in alive )
                            buddy nb_award( 50 * hits );
                    }
                }
                person.nb_kills = person.kills;
            }
            wait 0.1;
        }
        nb_hide_timer( board );
        return;
    }
    // Leave power-up ownership, duration, pickup FX and expiry to Zombies.
    recipient = alive[RandomInt( alive.size )];
    level thread zm_powerups::specific_powerup_drop( key, recipient.origin );
}

// A cosmetic attachment only. Aim at the zombie, not the cone.
function nb_cones()
{
    foreach ( person in GetPlayers() )
    {
        person.nb_heads = 0;
        if ( IsDefined( person.headshots ) )
            person.nb_heads = person.headshots;
    }
    while ( true )
    {
        foreach ( actor in GetAITeamArray( level.zombie_team ) )
        {
            if ( !IsDefined( actor ) || !IsAlive( actor ) || IsDefined( actor.nb_cone ) )
                continue;
            actor.nb_cone = true;
            actor Attach( "nb_traffic_cone", "j_head", true );
        }
        foreach ( person in nb_players() )
        {
            if ( !IsDefined( person.headshots ) )
                continue;
            if ( IsDefined( person.nb_heads ) && person.headshots > person.nb_heads )
                person nb_award( 150 * ( person.headshots - person.nb_heads ) );
            person.nb_heads = person.headshots;
        }
        wait 0.15;
    }
}

function nb_fetch( count )
{
    level endon( "end_game" );
    level endon( "end_of_round" );
    basket = SpawnStruct();
    basket.left = count;
    while ( basket.left > 0 )
    {
        foreach ( actor in GetAITeamArray( level.zombie_team ) )
        {
            if ( !IsDefined( actor ) || !IsAlive( actor ) || IsDefined( actor.nb_fetch ) )
                continue;
            actor.nb_fetch = true;
            actor thread nb_on_drop( basket );
        }
        wait 0.15;
    }
}

function nb_on_drop( basket )
{
    level endon( "end_game" );
    level endon( "end_of_round" );
    self waittill( "death" );
    if ( basket.left <= 0 || !IsDefined( self ) )
        return;
    // Claim before yielding, even if a grenade got all three at once.
    basket.left--;
    level thread nb_ball( self.origin );
}

function nb_bounce()
{
    level endon( "end_game" );
    level endon( "end_of_round" );
    self endon( "nb_collected" );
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

function nb_end_ball()
{
    self endon( "nb_collected" );
    level waittill( "end_of_round" );
    self Delete();
}

function nb_ball( feet )
{
    level endon( "end_game" );
    level endon( "end_of_round" );
    ball = Spawn( "script_model", feet + ( 0, 0, 14 ) );
    ball SetModel( "nb_tennis_ball" );
    ball NotSolid();
    ball thread nb_end_ball();
    ball thread nb_bounce();
    IPrintLn( "^3FETCH! Run over the tennis ball for +300 each." );
    for ( tick = 0; tick < 150; tick++ )
    {
        players = nb_players();
        foreach ( person in players )
        {
            if ( Distance( person.origin, feet ) > 48 )
                continue;
            trace = BulletTrace( person GetEye(), ball.origin, false, person );
            if ( trace["fraction"] < 1 )
                continue;
            ball notify( "nb_collected" );
            ball Delete();
            foreach ( buddy in players )
                buddy nb_award( 300 );
            IPrintLn( "^2Good human. +300 each!" );
            return;
        }
        wait 0.1;
    }
    ball notify( "nb_collected" );
    ball Delete();
}

// A dog can spend the whole six seconds spawning or coming down the stairs.
// Start the team clock only when someone has a clear shot. The enclosing
// roll ends this wait if the wave finishes between spawns.
function nb_rent_ready()
{
    dogs = level flag::get( "dog_round" );
    targets = GetAITeamArray( level.zombie_team );
    foreach ( person in nb_players() )
    {
        eye = person GetEye();
        foreach ( actor in targets )
        {
            if ( !IsDefined( actor ) || !IsAlive( actor ) || Distance( person.origin, actor.origin ) > 576 )
                continue;
            // The engine can hit a dog before its teleport effect finishes.
            if ( dogs && !IsDefined( actor.nb_malik_visible ) )
                continue;
            trace = BulletTrace( eye, actor.origin + ( 0, 0, 28 ), true, person );
            if ( IsDefined( trace["entity"] ) && trace["entity"] == actor )
                return true;
        }
    }
    return false;
}

function nb_countdown( board, task )
{
    rent_paid = false;
    if ( task.key == "rent" )
    {
        board.clock.alpha = 0;
        board.tip SetText( "Waiting for a target..." );
        while ( !nb_rent_ready() )
            wait 0.2;
        board.clock.alpha = 1;
    }
    board.tip SetText( task.tip );
    participants = nb_players();
    foreach ( person in participants )
    {
        person.nb_pass = task.key == "freeze";
        person.nb_start = person.origin;
        person.nb_ground = person IsOnGround();
        person.nb_jumps = 0;
        person.nb_initial_kills = person.kills;
    }
    for ( left = 6; left > 0; left-- )
    {
        board.clock SetValue( left );
        board.clock.color = ( 1, 1, 1 );
        if ( left == 1 )
            board.clock.color = ( 0.34, 1, 0.72 );
        for ( sample = 0; sample < 10; sample++ )
        {
            foreach ( person in participants )
            {
                if ( !zm_utility::is_player_valid( person ) )
                    continue;
                person nb_check( task.key, left, sample );
                if ( task.key == "rent" && person.nb_pass )
                    rent_paid = true;
            }
            wait 0.1;
        }
    }
    foreach ( person in participants )
    {
        if ( !zm_utility::is_player_valid( person ) )
            continue;
        if ( person.nb_pass || rent_paid )
        {
            person nb_award( 100 );
            person nb_refill();
            person IPrintLn( "^2Understood the assignment. +100 and a reload!" );
        }
        else
        {
            // Min returns a float. The stock score and stat calls need ints.
            fine = Int( Min( 150, person.score ) );
            if ( fine > 0 )
                person zm_score::minus_to_player_score( fine );
            person IPrintLn( "^1Skill issue. The landlord took his cut." );
        }
    }
}

function nb_check( key, left, sample )
{
    if ( key == "stomp" )
    {
        grounded = self IsOnGround();
        if ( self.nb_ground && !grounded )
            self.nb_jumps++;
        self.nb_ground = grounded;
        self.nb_pass = self.nb_jumps >= 2;
    }
    if ( key == "run" && Distance2D( self.origin, self.nb_start ) >= 140 )
        self.nb_pass = true;
    if ( key == "rent" && self.kills > self.nb_initial_kills )
        self.nb_pass = true;
    if ( left != 1 )
        return;

    // A full second of tolerance for jumps, poses, aiming and team spacing.
    if ( key == "lava" && !self IsOnGround() )
        self.nb_pass = true;
    if ( key == "quiet" && self GetStance() != "stand" )
        self.nb_pass = true;
    if ( key == "bass" && self GetStance() == "prone" )
        self.nb_pass = true;
    if ( key == "freeze" )
    {
        if ( sample == 0 )
            self.nb_start = self.origin;
        if ( Distance2D( self.origin, self.nb_start ) > 12 )
            self.nb_pass = false;
    }
    if ( key == "ceiling" || key == "shoes" )
    {
        look = AnglesToForward( self GetPlayerAngles() );
        if ( ( key == "ceiling" && look[2] > 0.68 ) || ( key == "shoes" && look[2] < -0.68 ) )
            self.nb_pass = true;
    }
    if ( key == "close" || key == "far" )
    {
        players = nb_players();
        nearby = false;
        foreach ( buddy in players )
        {
            if ( buddy != self && Distance( buddy.origin, self.origin ) < 150 )
                nearby = true;
        }
        if ( players.size < 2 || nearby == ( key == "close" ) )
            self.nb_pass = true;
    }
}
