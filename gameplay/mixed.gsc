// The mixed deck. Persistent installations are created once by the server.
// Machines share their world model. Bets, decisions and scores are personal.
function nb_mixed_setup()
{
    level.nb_m_night = false;
    level.nb_m_outage = false;
    level.nb_m_gate_pair = 0;
    level.nb_m_found = [];
    level.nb_m_total = 0;
    // The model index is the original card rank. A soft ace still looks
    // like an ace after a hit, and the three court cards stay distinct.
    level.nb_m_ranks = [];
    level.nb_m_ranks[0] = "nb_m_rank_01";
    level.nb_m_ranks[1] = "nb_m_rank_02";
    level.nb_m_ranks[2] = "nb_m_rank_03";
    level.nb_m_ranks[3] = "nb_m_rank_04";
    level.nb_m_ranks[4] = "nb_m_rank_05";
    level.nb_m_ranks[5] = "nb_m_rank_06";
    level.nb_m_ranks[6] = "nb_m_rank_07";
    level.nb_m_ranks[7] = "nb_m_rank_08";
    level.nb_m_ranks[8] = "nb_m_rank_09";
    level.nb_m_ranks[9] = "nb_m_rank_10";
    level.nb_m_ranks[10] = "nb_m_rank_11";
    level.nb_m_ranks[11] = "nb_m_rank_12";
    level.nb_m_ranks[12] = "nb_m_rank_13";
    level thread nb_m_watch_players();
}

function nb_mixed( id, epoch )
{
    switch ( id )
    {
        case 1:
            level.nb_m_night = !level.nb_m_night;
            nb_m_light();
            if ( level.nb_m_night )
                IPrintLn( "^5Night shift" );
            else
                IPrintLn( "^3Day shift" );
            break;
        case 2:
            // This slot deliberately consumes one draw without an effect.
            break;
        case 3:
            nb_m_install( "M03A", "Flush  /  1A", ( -454, -115, 46 ), "nb_m_flush", 0 );
            nb_m_install( "M03B", "Flush  /  1B", ( 604, 201, 45 ), "nb_m_flush", 270 );
            nb_m_install( "M03C", "Flush  /  2A", ( -349, -44, 238 ), "nb_m_flush", 0 );
            nb_m_install( "M03D", "Flush  /  2B", ( 603, 259, 237 ), "nb_m_flush", 270 );
            break;
        case 4:
            cabinet = nb_m_install( "M04", "Spin for 250  /  777 pays 10000", ( -414, -293, 42 ), "nb_m_slot", 90 );
            nb_m_reels( cabinet );
            break;
        case 5:
            level thread nb_m_buzzer();
            break;
        case 6:
            felt = nb_m_install( "M06", "Blackjack 500  /  Hit or crouch to stand", ( -428, 22, 38 ), "nb_m_blackjack", 90 );
            level thread nb_m_shoe( felt );
            break;
        case 7:
            diviner = nb_m_install( "M07", "Predict next roll  /  2500", undefined, "nb_m_crystal" );
            diviner.nb_orb = nb_prop( diviner.origin + ( 0, 0, 42.4 ), "nb_m_orb", true );
            diviner.nb_orb.angles = diviner.angles;
            diviner.nb_orb.nb_sun = true;
            break;
        case 8:
            level thread nb_m_flood();
            break;
        case 9:
            level.nb_m_rain = true;
            level thread nb_m_rainfall( 0 );
            level thread nb_m_rainfall( 0.25 );
            nb_m_light();
            break;
        case 10:
            nb_m_shelves();
            break;
        case 11:
            nb_m_redecorate();
            break;
        case 12:
            trader = nb_m_install( "M12", "Trade held gun  /  Crouch for quote", ( -454, -198, 0 ), "nb_m_worker", 120 );
            trader.nb_focus = trader.origin + ( 0, 0, 43 );
            break;
        case 13:
            level thread nb_m_sway( epoch );
            break;
        case 14:
            level thread nb_m_worker();
            break;
        case 15:
            treadmill = nb_m_install( "M15", "Start treadmill  /  Run to level up", ( -184, -258, 12 ), "nb_m_treadmill", 180 );
            // Aim at the illuminated console from the running end of the belt.
            treadmill.nb_focus = treadmill.origin + ( 0, -17, 33 );
            break;
        case 16:
            nb_m_install( "M16", "Duel for a revolver  /  Miss and go down", undefined, "nb_m_duel" );
            break;
        case 17:
            level.nb_m_friendly = epoch;
            IPrintLn( "^1Friendly fire  /  Watch your aim" );
            break;
        case 18:
            level thread nb_m_coin( epoch );
            break;
        case 19:
            level thread nb_m_skate( epoch );
            break;
        case 20:
            level.nb_m_metal = true;
            press = nb_m_install( "M20", "Forge silver armor  /  4 ingots", ( -31, -384, 70 ), "nb_m_forge", 0 );
            press.nb_ram = nb_prop( press.origin + ( 0, 0.86, 14.42 ), "nb_m_ram", true );
            break;
        case 21:
            level.nb_clear_lava = true;
            level thread nb_m_desert();
            break;
        case 22:
            dice_table = nb_m_install( "M22", "Pass line 750  /  Free automatic rerolls", ( -169, 164, 38 ), "nb_m_craps", 270 );
            nb_m_place_dice( dice_table );
            break;
        case 23:
            nb_m_party();
            break;
        case 24:
            locker = nb_m_install( "M24", "Swap held gun for a random one  /  3500", undefined, "nb_m_case" );
            rear = AnglesToForward( ( 0, locker.angles[1] + 90, 0 ) );
            hinge = locker.origin + rear * 6.57 + ( 0, 0, 38.95 );
            locker.nb_lid = nb_prop( hinge, "nb_m_lid", true );
            locker.nb_lid.angles = locker.angles;
            break;
        case 25:
            level thread nb_m_show( epoch );
            break;
        case 26:
            nb_m_install( "M26", "Brew a turbo shot  /  2000", ( -260, -293, 68 ), "nb_m_booster", 90 );
            break;
        case 27:
            album = nb_m_install( "M27", "Open selected pack  /  Melee to change price", ( -393, -136, 69 ), "nb_m_album", 0 );
            level thread nb_m_choose_pack( album );
            break;
        case 28:
            level thread nb_m_gates();
            break;
    }
}

function nb_mixed_kill( person, headshot )
{
    // Provide a renewable source in long games even if no other shop rolls.
    if ( !headshot || !IsDefined( person ) || !IsDefined( level.nb_m_metal ) )
        return;
    if ( !IsDefined( person.nb_m_heads ) )
        person.nb_m_heads = 0;
    person.nb_m_heads++;
    if ( person.nb_m_heads % 30 == 0 )
        person nb_m_silver();
}

function nb_m_install( key, title, position, model, yaw )
{
    machine = nb_station( key, title, position, model );
    if ( IsDefined( position ) )
        machine.nb_focus = position;
    else
        machine.nb_focus = machine.origin + ( 0, 0, 38 );
    if ( IsDefined( yaw ) )
        machine.angles = ( 0, yaw, 0 );
    machine thread nb_m_listen( key );
    return machine;
}

function nb_m_listen( key )
{
    level endon( "end_game" );
    self endon( "nb_finished" );
    while ( true )
    {
        self waittill( "nb_use", customer );
        if ( !zm_utility::is_player_valid( customer ) || IsDefined( customer.nb_m_busy ) )
            continue;
        if ( ( level.nb_m_outage || ( IsDefined( level.nb_power_out ) && level.nb_power_out ) ) &&
             ( key == "M04" || key == "M07" || key == "M24" || key == "M26" ) )
        {
            customer IPrintLn( "^1No power  /  Wait for the lights" );
            continue;
        }
        customer thread nb_m_use( self, key );
    }
}

function nb_m_use( machine, key )
{
    level endon( "end_game" );
    self endon( "disconnect" );
    self.nb_m_busy = key;
    switch ( key )
    {
        case "M03A":
        case "M03B":
        case "M03C":
        case "M03D":
            self nb_m_flush( machine, key );
            break;
        case "M04":
            self nb_m_slots( machine );
            break;
        case "M06":
            self nb_m_blackjack( machine );
            break;
        case "M07":
            self nb_m_predict( machine );
            break;
        case "M12":
            self nb_m_trade( machine );
            break;
        case "M15":
            self nb_m_start_run( machine );
            break;
        case "M16":
            self nb_m_duel();
            break;
        case "M20":
            self nb_m_forge( machine );
            break;
        case "M22":
            self nb_m_dice( machine );
            break;
        case "M24":
            self nb_m_case( machine );
            break;
        case "M26":
            self nb_m_brew( machine );
            break;
        case "M27":
            self nb_m_pack( machine );
            break;
    }
    self.nb_m_busy = undefined;
}

// Reuse a private score strip with numeric channels. Replacing changing
// totals with SetText would spend a new network string for each combination.
function nb_m_panel( x, y, size, layer )
{
    item = NewClientHudElem( self );
    item.horzAlign = "center";
    item.vertAlign = "middle";
    item.alignX = "center";
    item.alignY = "middle";
    item.x = x;
    item.y = y;
    item.font = "default";
    item.fontScale = size;
    item.sort = layer;
    item.foreground = true;
    item.archived = false;
    item.hideWhenInMenu = true;
    item.alpha = 0;
    return item;
}

function nb_m_read( artwork, a, b, c )
{
    if ( !IsDefined( self.nb_m_strip ) )
    {
        row = [];
        // Leave a clear band for the stock door and wall weapon prompts.
        row[0] = self nb_m_panel( 0, 158, 1, 7 );
        for ( i = 0; i < 3; i++ )
        {
            row[i + 1] = self nb_m_panel( ( i - 1 ) * 76, 170, 1.8, 8 );
            row[i + 1].color = ( 0.98, 0.8, 0.29 );
        }
        self.nb_m_strip = row;
    }
    row = self.nb_m_strip;
    if ( !IsDefined( self.nb_m_caption ) || self.nb_m_caption != artwork )
    {
        self.nb_m_caption = artwork;
        row[0] SetShader( artwork, 228, 57 );
    }
    row[1] SetValue( a );
    row[2] SetValue( b );
    row[3] SetValue( c );
    // A single timer survives all ten updates of a slot-machine spin.
    if ( !IsDefined( self.nb_m_hide_at ) )
    {
        for ( i = 0; i < row.size; i++ )
            row[i].alpha = 1;
        self.nb_m_hide_at = GetTime() + 4000;
        self thread nb_m_hide_panel();
    }
    else
        self.nb_m_hide_at = GetTime() + 4000;
}

function nb_m_hide_panel()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    while ( GetTime() < self.nb_m_hide_at )
        wait 0.1;
    self.nb_m_hide_at = undefined;
    foreach ( item in self.nb_m_strip )
        item Destroy();
    self.nb_m_strip = undefined;
    self.nb_m_caption = undefined;
}

// A single low-contrast filter combines the weather and hour. A blackout
// temporarily overrides the hour. Restoring it preserves a later day roll.
function nb_m_light()
{
    if ( !IsDefined( level.nb_m_sky ) )
    {
        layer = NewHudElem();
        layer.horzAlign = "center";
        layer.vertAlign = "middle";
        layer.alignX = "center";
        layer.alignY = "middle";
        layer.x = 0;
        layer.y = 0;
        layer.sort = -20;
        layer.foreground = false;
        layer.archived = false;
        layer.hideWhenInMenu = true;
        layer SetShader( "nb_lens_night", 1000, 600 );
        layer.alpha = 0;
        level.nb_m_sky = layer;
    }
    sky = level.nb_m_sky;
    sky FadeOverTime( 1.5 );
    if ( level.nb_m_outage )
    {
        sky.color = ( 0.005, 0.012, 0.03 );
        sky.alpha = 0.74;
    }
    else if ( IsDefined( level.nb_m_dance ) )
    {
        sky.color = ( 0.04, 0.015, 0.31 );
        sky.alpha = 0.48;
    }
    else if ( level.nb_m_night )
    {
        sky.color = ( 0.012, 0.025, 0.09 );
        sky.alpha = 0.55;
    }
    else if ( IsDefined( level.nb_m_rain ) )
    {
        sky.color = ( 0.12, 0.21, 0.33 );
        sky.alpha = 0.17;
    }
    else
        sky.alpha = 0;
}

function nb_m_flush( machine, key )
{
    if ( !IsDefined( self.nb_m_flushes ) )
    {
        self.nb_m_flushes = [];
        self.nb_m_flushed = 0;
    }
    if ( !IsDefined( self.nb_m_flushes[key] ) )
    {
        self.nb_m_flushes[key] = true;
        self.nb_m_flushed++;
        if ( self.nb_m_flushed == 4 )
            self nb_m_silver();
        else
            self IPrintLn( "^5Drains checked  " + self.nb_m_flushed + " / 4" );
    }
    // Credit both players if they arrive together, but only run one flush.
    if ( !IsDefined( machine.nb_pressed ) )
        machine thread nb_m_press();
}

function nb_m_press()
{
    level endon( "end_game" );
    self endon( "nb_finished" );
    self.nb_pressed = true;
    home = self.origin;
    front = AnglesToForward( ( 0, self.angles[1] - 90, 0 ) );
    self MoveTo( home - ( 0, 0, 0.58 ), 0.15, 0.04, 0.06 );
    self waittill( "movedone" );
    self PlaySound( "zmb_perks_power_on" );
    level thread nb_m_spin_drain( home + front * 18, self.angles[1] - 90 );
    wait 0.18;
    self MoveTo( home, 0.24, 0.07, 0.13 );
    wait 0.8;
    self.nb_pressed = undefined;
}

function nb_m_spin_drain( position, facing )
{
    level endon( "end_game" );
    coin = nb_prop( position + ( 0, 0, 5 ), "nb_token_blue", true );
    // Present the enamel to the aisle, then settle flat just above the lid.
    coin.angles = ( 58, facing, 0 );
    coin RotatePitch( 302, 0.69, 0.08, 0.27 );
    drop = 16.76;
    if ( facing == -90 ) // 1A and 2A have deeper tanks.
        drop = 17.95;
    coin MoveTo( position - ( 0, 0, drop ), 0.85, 0.35, 0.06 );
    wait 0.92;
    coin nb_retire();
}

function nb_m_payout( a, b, c )
{
    if ( a == 7 && b == 7 && c == 7 )
        return 10000;
    if ( a == b && b == c )
        return 1500;
    if ( a == b || b == c || c == a )
        return 400;
    return 0;
}

function nb_m_reels( cabinet )
{
    reels = [];
    for ( i = 0; i < 3; i++ )
    {
        reel = nb_prop( cabinet.origin + ( 1.5, 7 * ( i - 1 ), 3.8 ), "nb_m_reel", true );
        reel.nb_digit = 7;
        reels[i] = reel;
    }
    cabinet.nb_reels = reels;
}

function nb_m_turn_reel( digit, seconds )
{
    steps = digit - self.nb_digit;
    while ( steps < 5 )
        steps += 10;
    self.nb_digit = digit;
    self RotatePitch( steps * 36, seconds, 0.12, seconds * 0.53 );
}

function nb_m_slots( machine )
{
    if ( !self nb_charge( 250 ) )
        return;
    // Reserve the shared mechanism for one spin. Simultaneous players still
    // draw independent hands and see their own results on their displays.
    a = RandomInt( 10 );
    b = RandomInt( 10 );
    c = RandomInt( 10 );
    if ( !IsDefined( machine.nb_spin_until ) || GetTime() >= machine.nb_spin_until )
    {
        machine.nb_spin_until = GetTime() + 1350;
        machine.nb_reels[0] nb_m_turn_reel( a, 0.65 );
        machine.nb_reels[1] nb_m_turn_reel( b, 0.95 );
        machine.nb_reels[2] nb_m_turn_reel( c, 1.2 );
    }
    // Ten HUD updates, synchronized to the three staggered drum stops.
    for ( i = 0; i < 10; i++ )
    {
        left = a;
        middle = b;
        right = c;
        if ( i < 6 )
            left = RandomInt( 10 );
        if ( i < 8 )
            middle = RandomInt( 10 );
        if ( i < 9 )
            right = RandomInt( 10 );
        self nb_m_read( "nb_read_slots", left, middle, right );
        if ( i < 5 )
            wait 0.1;
        else if ( i < 8 )
            wait 0.15;
        else if ( i == 8 )
            wait 0.25;
        else
            wait 0.15;
    }
    pay = nb_m_payout( a, b, c );
    if ( pay )
    {
        self nb_award( pay );
        self IPrintLn( "^3Spin paid  +" + pay );
    }
    else
        self IPrintLn( "^1No match" );
}

// Put a real card on the shoe when the table appears. Its back shares the
// rank texture, so the first face can load before anyone buys a hand.
function nb_m_shoe( table )
{
    level endon( "end_game" );
    back = nb_prop( table.origin + ( -7, 0, 2 ), "nb_m_rank_01", true );
    back.angles = ( 0, 90, 180 );
    back endon( "nb_finished" );
    table waittill( "nb_finished" );
    if ( IsDefined( back ) )
        back nb_retire();
}

function nb_m_deal( hand )
{
    rank = RandomInt( 13 ) + 1;
    hand.faces[hand.count] = level.nb_m_ranks[rank - 1];
    if ( rank == 1 )
    {
        hand.soft++;
        hand.total += 11;
    }
    else
        hand.total += Int( Min( rank, 10 ) );
    hand.count++;
    if ( hand.total > 21 && hand.soft > 0 )
    {
        hand.total -= 10;
        hand.soft--;
    }
}

function nb_m_hand()
{
    hand = SpawnStruct();
    hand.faces = [];
    hand.total = 0;
    hand.soft = 0;
    hand.count = 0;
    nb_m_deal( hand );
    return hand;
}

function nb_m_blackjack( machine )
{
    if ( !IsDefined( self.nb_m_cards ) )
    {
        if ( !self nb_charge( 500 ) )
            return;
        self.nb_m_cards = nb_m_hand();
        nb_m_deal( self.nb_m_cards );
        self.nb_m_dealer = nb_m_hand();
        stand = false;
    }
    else
    {
        stand = self GetStance() != "stand";
        if ( !stand )
            nb_m_deal( self.nb_m_cards );
    }
    player_hand = self.nb_m_cards;
    dealer = self.nb_m_dealer;
    if ( !stand && player_hand.total < 21 )
    {
        self nb_m_read( "nb_read_blackjack", player_hand.total, 21, dealer.total );
        self nb_m_display_cards( machine, player_hand, dealer, false );
        return;
    }
    // The house stands on soft seventeen. A two-card 21 outranks a drawn 21.
    if ( player_hand.total <= 21 )
    {
        while ( dealer.total < 17 )
            nb_m_deal( dealer );
    }
    natural = player_hand.total == 21 && player_hand.count == 2;
    house_natural = dealer.total == 21 && dealer.count == 2;
    pay = 0;
    if ( natural && !house_natural )
        pay = 1250;
    else if ( player_hand.total <= 21 && !house_natural && ( dealer.total > 21 || player_hand.total > dealer.total ) )
        pay = 1000;
    else if ( player_hand.total == dealer.total && natural == house_natural )
        pay = 500;
    if ( pay )
        self nb_award( pay );
    self nb_m_read( "nb_read_paid", player_hand.total, pay, dealer.total );
    self nb_m_display_cards( machine, player_hand, dealer, true );
    self.nb_m_cards = undefined;
    self.nb_m_dealer = undefined;
}

// A single dealer animates the table. New bets resolve immediately for
// each player, even if the dealer is still clearing the previous hand.
function nb_m_display_cards( machine, player_hand, dealer, settled )
{
    if ( !IsDefined( machine ) )
        return;
    first = !IsDefined( machine.nb_tableau );
    if ( first )
    {
        display = SpawnStruct();
        display.owner = self;
        machine.nb_tableau = display;
    }
    else
    {
        display = machine.nb_tableau;
        if ( display.closed || !IsDefined( display.owner ) || display.owner != self )
        {
            // Only the latest pending hand owns the next display. Never
            // append another player's ranks to cards already on the felt.
            display = SpawnStruct();
            display.owner = self;
            machine.nb_pending_hand = display;
            // Allow for eight pickups and the next deal. A later action
            // replaces the readout and restarts its normal four-second timer.
            self.nb_m_hide_at = GetTime() + 7500;
        }
    }
    display.players = player_hand.faces;
    display.house = dealer.faces;
    display.closed = settled;
    display.expiry = GetTime() + 6000;
    if ( first )
        level thread nb_m_tableau( machine );
}

function nb_m_tableau( machine )
{
    level endon( "end_game" );
    while ( IsDefined( machine ) && IsDefined( machine.nb_tableau ) )
    {
        display = machine.nb_tableau;
        if ( IsDefined( display.owner ) )
        {
            display.expiry = GetTime() + 6000;
            nb_m_spread( machine, display );
        }
        if ( !IsDefined( machine ) )
            return;
        machine.nb_tableau = undefined;
        if ( IsDefined( machine.nb_pending_hand ) )
        {
            machine.nb_tableau = machine.nb_pending_hand;
            machine.nb_pending_hand = undefined;
        }
    }
}

function nb_m_spread( machine, display )
{
    cards = [];
    // A late arrival can already have a long hand. Start with its latest
    // four ranks on each side, then animate any new hits as they happen.
    players = Int( Max( 0, display.players.size - 4 ) );
    house = Int( Max( 0, display.house.size - 4 ) );
    shoe = machine.origin + ( -7, 0, 3 );
    while ( IsDefined( machine ) && IsDefined( display.owner ) )
    {
        // Open with one card each. The player's last hit must land before
        // the dealer draws to seventeen, even when both arrive in one update.
        if ( players < display.players.size && ( players == 0 || house > 0 ) )
        {
            side = -1;
            index = players % 4;
            model = display.players[players];
            players++;
        }
        else if ( house < display.house.size )
        {
            side = 1;
            index = house % 4;
            model = display.house[house];
            house++;
        }
        else
        {
            if ( display.closed || IsDefined( machine.nb_pending_hand ) || GetTime() >= display.expiry )
                break;
            wait 0.1;
            continue;
        }
        // Each half has four spaces. For a fifth or later draw, let the
        // previous landing finish, then take back that side's oldest card.
        slot = index * 2;
        if ( side == 1 )
            slot++;
        if ( IsDefined( cards[slot] ) )
        {
            wait 0.18;
            nb_m_return_card( cards[slot], shoe );
        }
        card = nb_prop( shoe, model, true );
        card.angles = ( 0, 90, 0 );
        cards[slot] = card;
        // Clients can round resting coordinates to whole units. Spreading
        // cards across the cloth prevents one from hiding another.
        destination = machine.origin + ( 5 - 6 * Int( index / 2 ), ( 2 + 4 * ( index % 2 ) ) * side, 1 );
        card thread nb_m_deal_to( destination, side * ( 0.65 + 0.2 * index ) );
        wait 0.29;
    }
    // Mark the display closed before yielding. Bets during the sweep then
    // reserve a new hand instead of updating cards about to be collected.
    hold = display.closed;
    display.closed = true;
    wait 0.18;
    if ( hold )
    {
        for ( i = 0; i < 12; i++ )
        {
            if ( !IsDefined( display.owner ) || !IsDefined( machine ) || IsDefined( machine.nb_pending_hand ) )
                break;
            wait 0.1;
        }
    }
    for ( i = 7; i >= 0; i-- )
    {
        if ( IsDefined( cards[i] ) )
            nb_m_return_card( cards[i], shoe );
    }
}

function nb_m_return_card( card, shoe )
{
    card MoveTo( ( card.origin[0], card.origin[1], shoe[2] ), 0.12, 0.04, 0.05 );
    card waittill( "movedone" );
    card MoveTo( shoe, 0.17, 0.04, 0.06 );
    card waittill( "movedone" );
    card nb_retire();
}

function nb_m_deal_to( destination, tilt )
{
    level endon( "end_game" );
    self endon( "nb_finished" );
    self RotateYaw( tilt, 0.22, 0.05, 0.08 );
    self MoveTo( ( destination[0], destination[1], self.origin[2] ), 0.22, 0.05, 0.08 );
    self waittill( "movedone" );
    self MoveTo( destination, 0.17, 0.08, 0.04 );
}

function nb_m_predict( machine )
{
    if ( level.nb_red_until > level.round_number || level.nb_forecast != -1 )
    {
        self IPrintLn( "^3Forecast locked  /  Draw already influenced" );
        return;
    }
    // Use the dealer's eligible pool and ticket weights. During intermission
    // the completed round has already moved from current to previous.
    previous = level.nb_previous;
    if ( level.nb_epoch )
        previous = level.nb_current;
    chosen = [];
    pick = nb_pick( level.round_number + 1, nb_players().size, chosen, -1, previous );
    if ( !IsDefined( pick ) || !self nb_charge( 2500 ) )
        return;
    level.nb_forecast = pick.tier;
    if ( IsDefined( machine ) && IsDefined( machine.nb_orb ) )
    {
        // The previous result stays facing the aisle between forecasts.
        // End on the sun for mixed, the red crescent for a hazard.
        orb = machine.nb_orb;
        turn = 360;
        sun = pick.tier == 1;
        if ( orb.nb_sun != sun )
            turn = 540;
        orb.nb_sun = sun;
        orb RotateYaw( turn, 1.55, 0.27, 0.76 );
    }
    if ( pick.tier == 1 )
        IPrintLn( "^5Forecast  /  Mixed next round" );
    else
        IPrintLn( "^1Forecast  /  Bad next round" );
}

// Use one firing listener per connected player, shared between the noisy
// speaker, shootout and friendly-fire wave. Joining mid-effect works too.
function nb_m_watch_players()
{
    level endon( "end_game" );
    while ( true )
    {
        foreach ( person in GetPlayers() )
        {
            if ( !IsDefined( person.nb_m_listening ) )
            {
                person.nb_m_listening = true;
                person thread nb_m_shots();
                person thread nb_b_grenades();
            }
        }
        wait 0.5;
    }
}

function nb_m_sight( from, direction, target, radius )
{
    delta = target - from;
    along = direction[0] * delta[0] + direction[1] * delta[1] + direction[2] * delta[2];
    if ( along < 0 || Distance( from + direction * along, target ) > radius )
        return false;
    trace = BulletTrace( from, target, false, self );
    return trace["fraction"] == 1;
}

function nb_m_shots()
{
    level endon( "end_game" );
    self endon( "disconnect" );
    while ( true )
    {
        self waittill( "weapon_fired", gun );
        friendly = level.nb_epoch && IsDefined( level.nb_m_friendly ) && level.nb_m_friendly == level.nb_epoch;
        if ( !friendly && !IsDefined( level.nb_bomb ) && !IsDefined( self.nb_m_target ) && !IsDefined( level.nb_m_speaker ) )
            continue;
        if ( !zm_utility::is_player_valid( self ) || !IsDefined( gun ) )
            continue;
        eye = self GetEye();
        direction = AnglesToForward( self GetPlayerAngles() );
        if ( IsDefined( level.nb_bomb ) )
            self nb_b_shot( eye, direction );
        if ( IsDefined( level.nb_m_speaker ) && self nb_m_sight( eye, direction, level.nb_m_speaker.origin, 12 ) )
        {
            speaker = level.nb_m_speaker;
            level.nb_m_speaker = undefined;
            speaker PlaySound( "break_metal_bar" );
            // Reuse the same non-solid prop. No debris, pickup or trigger
            // can interfere with nearby trades, weapon drops or teammates.
            speaker SetModel( "nb_m_blown" );
            speaker NotSolid();
            level.nb_m_silent = speaker;
            speaker thread nb_expire();
            speaker thread nb_m_rock();
            IPrintLn( "^2Silence at last" );
        }
        if ( IsDefined( self.nb_m_target ) && self nb_m_sight( eye, direction, self.nb_m_target.origin, 15 ) )
            self.nb_m_hit = true;
        if ( !friendly )
            continue;
        shot = BulletTrace( eye, eye + direction * 3200, true, self );
        victim = shot["entity"];
        if ( !IsDefined( victim ) || !IsPlayer( victim ) || victim == self || !zm_utility::is_player_valid( victim ) )
            continue;
        damage = 35;
        if ( Distance( shot["position"], victim GetEye() ) <= 14 )
            damage *= 2;
        victim nb_hurt( damage );
    }
}

function nb_m_rock()
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    self endon( "nb_finished" );
    self RotateYaw( 3, 0.12, 0.02, 0.08 );
    wait 0.15;
    self RotateYaw( -3, 0.26, 0.1, 0.12 );
}

function nb_m_buzzer()
{
    level endon( "end_game" );
    if ( IsDefined( level.nb_m_speaker ) )
        return;
    // A shot between waves may have happened after the round-over signal.
    if ( IsDefined( level.nb_m_silent ) )
        level.nb_m_silent nb_retire();
    level.nb_m_silent = undefined;
    speaker = nb_prop( ( -254, -128, 16 ), "nb_m_speaker", true );
    speaker.angles = ( 0, 66, 0 );
    level.nb_m_speaker = speaker;
    IPrintLn( "^3Find and shoot the buzzing speaker in 1A" );
    while ( IsDefined( speaker ) && IsDefined( level.nb_m_speaker ) && speaker == level.nb_m_speaker )
    {
        speaker PlaySound( "door_deny" );
        wait 3.4;
    }
}

// Rain runs outside the apartment windows. The flood raises one translucent
// water surface across the ground floor. Stairs and upper units stay usable.
function nb_m_rainfall( delay )
{
    level endon( "end_game" );
    if ( delay > 0 )
        wait( delay );
    top = ( 0, 170, -3 );
    if ( delay > 0 )
        top = ( 5, 174, -3 );
    sheet = nb_prop( top, "nb_m_rain", true );
    while ( true )
    {
        // Identical streak positions every 128 units. Wrap by exactly one
        // period so no drop in the visible part of the stream changes lane.
        sheet.origin = top;
        sheet MoveTo( top - ( 0, 0, 128 ), 0.55 );
        sheet waittill( "movedone" );
    }
}

function nb_m_flood()
{
    level endon( "end_game" );
    if ( IsDefined( level.nb_m_flood ) || !IsDefined( level.nb_m_rain ) )
        return;
    level.nb_m_flood = true;
    start = GetTime();
    sheet = nb_prop( ( 65, -54, 3.2 ), "nb_m_water", true );
    sheet MoveTo( ( 65, -54, 36 ), 55, 1, 2 );
    while ( GetTime() - start < 180000 )
    {
        elapsed = GetTime() - start;
        if ( elapsed >= 55000 && !level.nb_m_outage )
        {
            level.nb_m_outage = true;
            nb_m_light();
            IPrintLn( "^1Flood outage  /  Electronic games offline" );
            sheet PlaySound( "break_metal_bar" );
        }
        if ( elapsed >= 165000 && !IsDefined( sheet.nb_m_draining ) )
        {
            sheet.nb_m_draining = true;
            sheet MoveTo( ( 65, -54, -2 ), 14, 1, 0.5 );
        }
        foreach ( person in nb_players() )
        {
            speed = 1.0;
            if ( person.origin[2] + 12 < sheet.origin[2] && !person nb_m_armored() )
                speed = 0.76;
            person nb_speed( "m8", speed, true );
        }
        wait 0.5;
    }
    sheet nb_retire();
    foreach ( person in GetPlayers() )
        person nb_speed( "m8", 1.0, true );
    level.nb_m_outage = false;
    level.nb_m_flood = undefined;
    nb_m_light();
    IPrintLn( "^5Ground floor drained" );
}

function nb_m_scenery( position, model, yaw )
{
    prop = nb_prop( position, model, true );
    prop.angles = ( 0, yaw, 0 );
    return prop;
}

function nb_m_shelves()
{
    nb_m_scenery( ( -82, -83, 96 ), "nb_m_shelf", 270 );
    nb_m_scenery( ( -82, -376, 111 ), "nb_m_shelf", 270 );
    nb_m_scenery( ( 604, 287, 60 ), "nb_m_shelf", 270 );
    nb_m_scenery( ( -82, -313, 270 ), "nb_m_shelf", 270 );
    nb_m_scenery( ( 396, 96, 279 ), "nb_m_shelf", 270 );
}

function nb_m_redecorate()
{
    level.nb_clear_lava = true;
    nb_m_scenery( ( -147, -211, 2.5 ), "nb_m_rug", 0 );
    nb_m_scenery( ( -229, -444, 2.5 ), "nb_m_rug", 0 );
    nb_m_scenery( ( -207, -230, 194.5 ), "nb_m_rug", 90 );
    nb_m_scenery( ( 304, 132, 2.5 ), "nb_m_rug", 0 );
    nb_m_scenery( ( 312, 129, 194.5 ), "nb_m_rug", 0 );
    nb_m_scenery( ( 165, -514, 2.5 ), "nb_m_rug", 90 );
}

// Quotes and actual exchanges use the same lookup. Leave upgraded weapons,
// equipment and quest items alone. Handing in a Ray Gun also earns silver.
function nb_m_trade( machine )
{
    gun = self GetCurrentWeapon();
    if ( !IsDefined( gun ) || !IsDefined( gun.name ) )
        return;
    switch ( gun.name )
    {
        case "pistol_standard":
            offer = "shotgun_pump";
            quote = "MR6 for KRM";
            break;
        case "shotgun_pump":
            offer = "smg_versatile";
            quote = "KRM for Kuda";
            break;
        case "smg_versatile":
            offer = "ar_standard";
            quote = "Kuda for KN";
            break;
        case "ar_standard":
            offer = "ray_gun";
            quote = "KN for Ray Gun";
            break;
        case "ray_gun":
            offer = "pistol_standard";
            quote = "Ray Gun for MR6 and silver";
            break;
        case "ar_damage":
            offer = "shotgun_precision";
            quote = "Sheiva for Argus";
            break;
        case "shotgun_precision":
            offer = "pistol_standard";
            quote = "Argus for MR6";
            break;
        case "ar_accurate":
            offer = "lmg_light";
            quote = "ICR for BRM";
            break;
        case "smg_burst":
            offer = "ar_accurate";
            quote = "Pharo for ICR";
            break;
        case "lmg_light":
            offer = "sniper_powerbolt";
            quote = "BRM for Locus";
            break;
        default:
            self IPrintLn( "^3No offer  /  Try a plain MR6, Kuda or KN" );
            return;
    }
    if ( self GetStance() != "stand" )
    {
        self IPrintLn( "^5Offer  /  " + quote );
        return;
    }
    silver = gun.name == "ray_gun";
    if ( self nb_exchange( offer, true ) )
    {
        if ( IsDefined( machine ) && !IsDefined( machine.nb_turning ) )
            machine thread nb_m_acknowledge( self.origin );
        if ( silver )
            self nb_m_silver();
        self IPrintLn( "^2Traded  /  " + quote );
    }
    else
        self IPrintLn( "^3Trade unavailable  /  Check other weapon" );
}

// A turn from 179 to -179 is two degrees, even when the client wraps a
// view angle between samples. Keep the small, signed displacement.
function nb_m_signed_angle( turn )
{
    while ( turn > 180 )
        turn -= 360;
    while ( turn < -180 )
        turn += 360;
    return turn;
}

// Pivot toward the buyer once the exchange goes through. The robot owns
// the return motion, so it finishes even if the buyer disconnects.
function nb_m_acknowledge( buyer )
{
    level endon( "end_game" );
    self endon( "nb_finished" );
    self.nb_turning = true;
    facing = VectorToAngles( buyer - self.origin );
    turn = nb_m_signed_angle( facing[1] + 90 - self.angles[1] );
    turn = Max( -15, Min( 15, turn ) );
    if ( turn < 0 && turn > -8 )
        turn = -8;
    else if ( turn >= 0 && turn < 8 )
        turn = 8;
    self RotateYaw( turn, 0.36, 0.12, 0.18 );
    wait 0.64;
    self RotateYaw( -turn, 0.46, 0.21, 0.16 );
    wait 0.55;
    self.nb_turning = undefined;
}

function nb_m_sway( epoch )
{
    level endon( "nb_round_over" );
    level endon( "end_game" );
    while ( level.nb_epoch == epoch )
    {
        foreach ( person in nb_players() )
            person thread nb_m_drift( epoch, RandomInt( 7 ) - 3, RandomInt( 13 ) - 6, 0.75 + RandomInt( 7 ) * 0.1 );
        wait 1.35;
    }
}

// Apply a fraction of the nudge to the current view, never an old absolute
// aim direction. A quick player turn takes priority for the rest of the drift.
function nb_m_drift( epoch, pitch, yaw, speed )
{
    level endon( "nb_round_over" );
    level endon( "end_game" );
    self endon( "disconnect" );
    previous = self GetPlayerAngles();
    last = 0;
    begin = 1;
    if ( IsDefined( self.nb_speed_wave ) && IsDefined( self.nb_speed_wave["m13"] ) )
        begin = self.nb_speed_wave["m13"];
    steering = false;
    for ( i = 1; i <= 20 && level.nb_epoch == epoch; i++ )
    {
        if ( !zm_utility::is_player_valid( self ) )
            return;
        t = i * 0.05;
        progress = t * t * ( 3 - 2 * t );
        step = progress - last;
        last = progress;
        if ( i % 2 == 0 )
            self nb_speed( "m13", begin + ( speed - begin ) * progress );
        angles = self GetPlayerAngles();
        view_pitch = nb_m_signed_angle( angles[0] );
        if ( Abs( nb_m_signed_angle( angles[0] - previous[0] ) ) > 2 ||
             Abs( nb_m_signed_angle( angles[1] - previous[1] ) ) > 3 )
            steering = true;
        if ( !steering && Abs( view_pitch ) < 77 )
        {
            previous = ( view_pitch + pitch * step, angles[1] + yaw * step, angles[2] );
            self SetPlayerAngles( previous );
        }
        wait 0.05;
    }
}

function nb_m_near( spot, radius )
{
    if ( Abs( self.origin[2] - spot[2] ) > 60 || Distance2D( self.origin, spot ) > radius )
        return false;
    trace = BulletTrace( self GetEye(), spot + ( 0, 0, 30 ), false, self );
    return trace["fraction"] == 1;
}

function nb_m_worker()
{
    level endon( "end_game" );
    // The intermediate bends keep the chassis inside the open 1A aisles.
    // Stops 3, 5 and 7 are corners, not additional one-minute jobs.
    stops = [];
    stops[0] = ( -268, -175, 0 );
    stops[1] = ( -325, -188, 0 );
    stops[2] = ( -325, -216, 0 );
    stops[3] = ( -325, -193, 0 );
    stops[4] = ( -400, -193, 0 );
    stops[5] = ( -324, -193, 0 );
    stops[6] = ( -324, -129, 0 );
    stops[7] = ( -324, -201, 0 );
    stops[8] = ( -268, -201, 0 );
    // A shed may already be sitting in the hallway when this roll appears.
    // Start on the other side so Maintenance is visible immediately.
    first = 0;
    if ( IsDefined( level.nb_b_spawn ) && Distance2D( level.nb_b_spawn, stops[0] ) < 43 )
        first = 1;
    bot = nb_prop( stops[first], "nb_m_worker", true );
    bot.angles = ( 0, 20, 0 );
    level.nb_maintenance_bot = bot;
    bot.nb_destination = stops[first];
    bot thread nb_m_bump();
    next_job = GetTime() + 60000;
    for ( i = first + 1; ; i = ( i + 1 ) % stops.size )
    {
        if ( i != 4 && i != 6 && i != 8 )
        {
            remaining = next_job - GetTime();
            if ( remaining > 0 )
                wait( remaining * 0.001 );
            next_job += 60000;
        }
        if ( !IsDefined( bot ) )
            return;
        // Reserve the full leg before waiting. The next shed site excludes
        // this segment, even if we have not started turning the wheels yet.
        bot.nb_destination = stops[i];
        while ( IsDefined( level.nb_b_spawn ) && bot nb_b_crosses( level.nb_b_spawn ) )
        {
            wait 0.2;
            if ( !IsDefined( bot ) )
                return;
        }
        direction = VectorToAngles( stops[i] - bot.origin );
        turn = nb_m_signed_angle( direction[1] + 90 - bot.angles[1] );
        if ( Abs( turn ) > 1 )
            bot RotateYaw( turn, 0.68, 0.22, 0.22 );
        duration = Max( 0.86, Distance2D( stops[i], bot.origin ) / 49.0 );
        bot MoveTo( stops[i], duration, 0.32, 0.32 );
        bot waittill( "movedone" );
    }
}

// Keep vertical and tangential movement, and leave players moving away alone.
// Shallow overlaps brake the inward component without a full-speed rebound.
function nb_m_deflect( normal, overlap )
{
    velocity = self GetVelocity();
    current = VectorDot( velocity, normal );
    speed = Min( 155, Max( 0, overlap ) * 6 );
    if ( current <= 0 && current < speed )
        self SetVelocity( velocity + normal * ( speed - current ) );
}

function nb_m_bump()
{
    level endon( "end_game" );
    self endon( "nb_finished" );
    while ( true )
    {
        foreach ( person in nb_players() )
        {
            if ( person GetStance() != "stand" || !person nb_m_near( self.origin, 32 ) )
                continue;
            delta = person.origin - self.origin;
            length = Distance2D( person.origin, self.origin );
            if ( length > 0.1 )
                person nb_m_deflect( ( delta[0] / length, delta[1] / length, 0 ), 32 - length );
            if ( !IsDefined( person.nb_m_last_bump ) || GetTime() - person.nb_m_last_bump > 5000 )
            {
                person.nb_m_last_bump = GetTime();
                person IPrintLn( "^3Maintenance  /  Please crouch past the wet paint" );
            }
        }
        wait 0.1;
    }
}

function nb_m_start_run( machine )
{
    if ( !IsDefined( self.nb_m_training ) )
    {
        self.nb_m_training = 0;
        self.nb_m_fitness = 0;
    }
    if ( self.nb_m_fitness >= 5 )
    {
        self IPrintLn( "^2Athletics maxed" );
        return;
    }
    if ( !IsDefined( self.nb_m_running ) )
    {
        self.nb_m_running = true;
        self thread nb_m_run( machine );
    }
}

function nb_m_run( machine )
{
    self endon( "disconnect" );
    level endon( "end_game" );
    self IPrintLn( "^5Run toward the console  /  Step off to pause" );
    epoch = level.nb_epoch;
    grace = GetTime() + 4000;
    next_tick = 0;
    while ( level.nb_epoch == epoch && IsDefined( machine ) &&
            zm_utility::is_player_valid( self ) )
    {
        delta = self.origin - machine.origin;
        // The belt runs south. Only engage when the runner moves along it.
        // Backing up, strafing, jumping or stopping releases the speed cap.
        velocity = self GetVelocity();
        aboard = Abs( delta[0] ) < 20 && delta[1] < 37 && delta[1] > -13 && Abs( delta[2] ) < 25;
        forward = velocity[1] < -0.25 && Abs( velocity[0] ) < -velocity[1] * 0.75;
        if ( !aboard || !forward || Abs( velocity[2] ) > 3 || self GetStance() != "stand" )
        {
            if ( IsDefined( self.nb_m_on_belt ) || GetTime() >= grace )
                break;
        }
        else
        {
            if ( !IsDefined( self.nb_m_on_belt ) )
            {
                self.nb_m_on_belt = true;
                self nb_adjust_speed();
                // Remove entry momentum once, then leave movement to the
                // native controller. All other speed modifiers survive.
                if ( velocity[1] < -4 )
                    self SetVelocity( ( velocity[0] * 0.01, -2, velocity[2] ) );
            }
            if ( delta[1] < -6 )
                self nb_m_deflect( ( 0, 1, 0 ), 0 );
            // A held forward key must not launch the runner through the
            // console when the last upgrade restores their full speed.
            if ( self.nb_m_fitness < 5 && GetTime() >= next_tick )
            {
                next_tick = GetTime() + 100;
                self.nb_m_training++;
                if ( self.nb_m_training == 20 )
                {
                    self.nb_m_training = 0;
                    self.nb_m_fitness++;
                    self nb_speed( "m15", 1.0 + 0.05 * self.nb_m_fitness, true );
                    if ( self.nb_m_fitness == 5 )
                        self IPrintLn( "^2Athletics  5 / 5  ^7/  Step off to finish" );
                    else
                        self IPrintLn( "^2Athletics  " + self.nb_m_fitness + " / 5" );
                }
                // Each runner sees their own progress. Twenty ticks earn a
                // level, so the cumulative tick count is also percent done.
                progress = self.nb_m_fitness * 20 + self.nb_m_training;
                self nb_m_read( "nb_read_run", self.nb_m_fitness, progress, 5 * self.nb_m_fitness );
            }
        }
        wait 0.05;
    }
    if ( IsDefined( self.nb_m_on_belt ) )
    {
        self.nb_m_on_belt = undefined;
        self nb_adjust_speed();
    }
    self.nb_m_running = undefined;
}

// Pick a real sight line from the player's position. Walls, doors and floor
// changes limit candidate distance. No scripted teleports through locked zones.
function nb_m_duel()
{
    if ( !IsDefined( self.nb_m_confirm ) || GetTime() > self.nb_m_confirm )
    {
        self.nb_m_confirm = GetTime() + 6500;
        self IPrintLn( "^1Lethal duel  /  Use again to accept" );
        return;
    }
    self.nb_m_confirm = undefined;
    self IPrintLn( "^3In five seconds find and shoot the red target" );
    wait 5;
    if ( !zm_utility::is_player_valid( self ) )
        return;
    eye = self GetEye();
    angles = self GetPlayerAngles();
    side = 1;
    if ( RandomInt( 2 ) )
        side = -1;
    best = 0;
    for ( i = 0; i < 10; i++ )
    {
        yaw = angles[1] + side * ( 20 + 16 * i );
        side *= -1;
        direction = AnglesToForward( ( 0, yaw, 0 ) );
        trace = BulletTrace( eye, eye + direction * 244, false, self );
        room = trace["fraction"] * 244 - 20;
        // The plate is 30 units across. Verify the four rim points too, so
        // the target cannot be embedded halfway in a doorway or countertop.
        if ( room <= best )
            continue;
        across = ( -direction[1] * 16, direction[0] * 16, 0 );
        center = eye + direction * room;
        if ( !self nb_m_clear_plate( eye, center, across ) )
            continue;
        if ( room > best )
        {
            best = room;
            spot = eye + direction * room;
            facing = yaw - 90;
        }
        if ( best > 122 )
            break;
    }
    if ( best < 50 )
    {
        self IPrintLn( "^3No clear shot  /  Try from open space" );
        return;
    }
    target = nb_m_scenery( spot, "nb_m_target", facing );
    level thread nb_m_target_expire( target );
    self.nb_m_target = target;
    self.nb_m_hit = false;
    self PlayLocalSound( "zmb_perks_packa_ready" );
    self IPrintLnBold( "^3DRAW" );
    until = GetTime() + 3000;
    while ( GetTime() < until && !self.nb_m_hit && zm_utility::is_player_valid( self ) )
        wait 0.05;
    self.nb_m_target = undefined;
    if ( IsDefined( target ) )
        target nb_retire();
    if ( !zm_utility::is_player_valid( self ) )
        return;
    if ( !self.nb_m_hit )
    {
        self nb_hurt( 99999 );
        return;
    }
    if ( self nb_exchange( "pistol_revolver38" ) )
        self IPrintLn( "^3Draw won  /  Revolver" );
    else
    {
        self nb_award( 5000 );
        self IPrintLn( "^3Draw won  /  Weapon unavailable, +5000" );
    }
}

function nb_m_clear_plate( eye, center, across )
{
    offsets = [];
    offsets[0] = across;
    offsets[1] = across * -1;
    offsets[2] = ( 0, 0, 16 );
    offsets[3] = ( 0, 0, -16 );
    foreach ( offset in offsets )
    {
        trace = BulletTrace( eye, center + offset, false, self );
        if ( trace["fraction"] < 1 )
            return false;
    }
    return true;
}

function nb_m_target_expire( target )
{
    // A challenger can disconnect while the target is in flight.
    level endon( "end_game" );
    wait 3.5;
    if ( IsDefined( target ) )
        target nb_retire();
}

function nb_m_coin( epoch )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    while ( level.nb_epoch == epoch )
    {
        win = RandomInt( 2 );
        foreach ( person in nb_players() )
        {
            person thread nb_m_toss( win );
            if ( win )
                person nb_award( 100 );
            else
                person nb_charge( Int( Min( person.score, 100 ) ) );
        }
        if ( win )
            IPrintLn( "^2Heads  +100 each" );
        else
            IPrintLn( "^1Tails  /  Lost up to 100 each" );
        wait 10;
    }
}

// This flourish never affects the score. Keep the coin to one side of the
// crosshair and omit it if both arcs are behind cover or in another player.
function nb_m_toss( win )
{
    eye = self GetEye();
    angles = self GetPlayerAngles();
    forward = AnglesToForward( ( 0, angles[1], 0 ) );
    across = ( forward[1], -forward[0], 0 );
    if ( eye[2] - self.origin[2] < 28 )
        return;
    for ( side = 1; side >= -1; side -= 2 )
    {
        low = eye + forward * 61 + across * ( 24 * side ) - ( 0, 0, 17 );
        high = low + ( 0, 0, 19 );
        clear = true;
        foreach ( node in level.nb_machines )
        {
            if ( IsDefined( node ) && Abs( node.origin[2] - low[2] ) < 79 && Distance2D( node.origin, low ) < 24 )
                clear = false;
        }
        for ( i = -1; i <= 1 && clear; i++ )
        {
            from = eye + across * ( 4 * i );
            trace = BulletTrace( from, low + across * ( 4 * i ) - ( 0, 0, 4 ), true, self );
            if ( trace["fraction"] < 1 )
                clear = false;
            trace = BulletTrace( from, high + across * ( 4 * i ) + ( 0, 0, 4 ), true, self );
            if ( trace["fraction"] < 1 )
                clear = false;
        }
        if ( !clear )
            continue;
        facing = VectorToAngles( low - eye );
        coin = nb_prop( low, "nb_m_coin" );
        coin.angles = ( 0, facing[1] - 90, 0 );
        coin thread nb_m_flip( low, high, win );
        return;
    }
}

function nb_m_flip( low, high, win )
{
    level endon( "nb_round_over" );
    level endon( "end_game" );
    turn = 360;
    if ( !win )
        turn = 540;
    self RotateYaw( turn, 0.91, 0.08, 0.21 );
    self MoveTo( high, 0.45, 0.04, 0.37 );
    self waittill( "movedone" );
    self MoveTo( low, 0.46, 0.35, 0.06 );
    self waittill( "movedone" );
    wait 0.36;
    self nb_retire();
}

function nb_m_skate( epoch )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    if ( !IsDefined( level.nb_m_flood ) && !nb_active( "M08" ) && !nb_active( "B15" ) )
        nb_prop( ( 65, -54, 3.2 ), "nb_m_water" );
    while ( level.nb_epoch == epoch )
    {
        foreach ( person in nb_players() )
        {
            person nb_speed( "m19", 1.55 );
            velocity = person GetVelocity();
            planar = ( velocity[0], velocity[1], 0 );
            // Preserve some momentum after releasing forward. Crouch brakes
            // immediately. Never carry velocity between waves or into a jump.
            if ( IsDefined( person.nb_m_on_belt ) || Abs( velocity[2] ) > 2 || person GetStance() != "stand" )
                planar = ( 0, 0, 0 );
            else if ( IsDefined( person.nb_m_skating ) && person.nb_m_skating == epoch )
            {
                carry = person.nb_m_glide * 0.91;
                coast = Distance2D( carry, ( 0, 0, 0 ) );
                // Stop feeding motion into walls, opposing input and tiny
                // residual velocities where prediction jitter is most visible.
                if ( coast > 11 && Distance2D( planar, ( 0, 0, 0 ) ) + 4 < coast && VectorDot( carry, planar ) >= 0 )
                {
                    start = person.origin + ( 0, 0, 27 );
                    trace = BulletTrace( start, start + VectorNormalize( carry ) * 28, false, person );
                    if ( trace["fraction"] == 1 )
                    {
                        planar = carry * 0.91 + planar * 0.09;
                        person SetVelocity( planar + ( 0, 0, velocity[2] ) );
                    }
                }
            }
            person.nb_m_glide = planar;
            person.nb_m_skating = epoch;
        }
        wait 0.05;
    }
}

function nb_m_silver()
{
    if ( !IsDefined( self.nb_m_ingots ) )
        self.nb_m_ingots = 0;
    self.nb_m_ingots++;
    self IPrintLn( "^5Silver  /  " + self.nb_m_ingots + " ingots" );
}

function nb_m_armored()
{
    return IsDefined( self.nb_item ) && self.nb_item == "M20";
}

function nb_m_forge( machine )
{
    if ( !IsDefined( self.nb_m_sample ) )
    {
        self.nb_m_sample = true;
        self nb_m_silver();
    }
    if ( !IsDefined( self.nb_m_made ) )
    {
        if ( self.nb_m_ingots < 4 )
        {
            self IPrintLn( "^3Need four ingots  /  Earn one every 30 headshots" );
            return;
        }
        self.nb_m_ingots -= 4;
        self.nb_m_made = true;
        if ( IsDefined( machine ) && IsDefined( machine.nb_ram ) )
            machine.nb_ram thread nb_m_stamp();
    }
    self nb_equip( "M20" );
    self IPrintLn( "^5Silver armor  /  70 percent resistance" );
}

function nb_m_stamp()
{
    self endon( "nb_finished" );
    level endon( "end_game" );
    // Two simultaneous crafts share one stroke and award armor independently.
    if ( IsDefined( self.nb_stamping ) )
        return;
    self.nb_stamping = true;
    raised = self.origin;
    self MoveTo( raised - ( 0, 0, 2.8 ), 0.38, 0.22, 0.05 );
    self waittill( "movedone" );
    wait 0.18;
    self MoveTo( raised, 0.53, 0.19, 0.24 );
    self waittill( "movedone" );
    self.nb_stamping = undefined;
}

function nb_m_desert()
{
    level endon( "end_game" );
    nb_prop( ( 65, -54, 1.79 ), "nb_m_sand", true );
    spikes = [];
    spikes[0] = ( -8, 236, 193 );
    spikes[1] = ( -180, -18, 1 );
    spikes[2] = ( -236, -468, 1 );
    spikes[3] = ( 380, -372, 1 );
    spikes[4] = ( 140, 99, 1 );
    spikes[5] = ( 310, 199, 1 );
    spikes[6] = ( -280, -212, 193 );
    spikes[7] = ( 296, 120, 193 );
    foreach ( position in spikes )
        nb_m_scenery( position, "nb_m_cactus", RandomInt( 4 ) * 90 );
    while ( true )
    {
        foreach ( person in nb_players() )
        {
            if ( IsDefined( person.nb_m_pricked ) && GetTime() - person.nb_m_pricked < 900 )
                continue;
            foreach ( position in spikes )
            {
                if ( person nb_m_near( position, 25 ) )
                {
                    person.nb_m_pricked = GetTime();
                    person nb_hurt( 55 );
                    break;
                }
            }
        }
        wait 0.15;
    }
}

// Pass-line craps. An unresolved point is personal, and every subsequent
// throw on this wager is free. Only a seven can lose after the come-out.
function nb_m_dice_result( point, total )
{
    if ( point == 0 )
    {
        if ( total == 7 || total == 11 )
            return 1;
        if ( total == 2 || total == 3 || total == 12 )
            return -1;
    }
    else
    {
        if ( total == point )
            return 1;
        if ( total == 7 )
            return -1;
    }
    return 0;
}

function nb_m_place_dice( table )
{
    // The felt is 0.26 above the model pivot. Separate the centres by more
    // than two bounding radii so the tumbling dice cannot pass through one another.
    table.nb_left = nb_prop( table.origin + ( -2.12, 4.48, 2.77 ), "nb_m_die", true );
    table.nb_right = nb_prop( table.origin + ( -2.12, -4.48, 2.77 ), "nb_m_die", true );
    table.nb_left.angles = ( 0, -11, 0 );
    table.nb_right.angles = ( 0, 13, 0 );
    table.nb_left.nb_face = 1;
    table.nb_right.nb_face = 1;
}

function nb_m_turn_die( value, inverse )
{
    // Undo the previous face on ascent, then rotate out of that neutral
    // orientation to the new face while the die is still clear of the felt.
    degrees = 360;
    if ( value == 2 || value == 4 )
        degrees = -270;
    if ( value == 3 || value == 5 )
        degrees = 270;
    if ( value == 6 )
        degrees = 180;
    if ( inverse )
        degrees *= -1;
    if ( value == 3 || value == 4 )
        self RotateRoll( degrees, 0.26, 0.04, 0.08 );
    else
        self RotatePitch( degrees, 0.26, 0.04, 0.08 );
}

function nb_m_tumble( value, rise )
{
    level endon( "end_game" );
    self endon( "nb_finished" );
    home = self.origin;
    self MoveTo( home + ( 1.3, 0, rise ), 0.4, 0, 0.35 );
    wait 0.1;
    self nb_m_turn_die( self.nb_face, true );
    self waittill( "movedone" );
    self MoveTo( home, 0.4, 0.35, 0 );
    self nb_m_turn_die( value, false );
    self.nb_face = value;
    self waittill( "movedone" );
    self MoveTo( home + ( 0, 0, 0.46 ), 0.1, 0, 0.08 );
    self waittill( "movedone" );
    self MoveTo( home, 0.1, 0.08, 0 );
}

function nb_m_dice( machine )
{
    if ( IsDefined( self.nb_m_wager ) || !self nb_charge( 750 ) )
        return;
    self.nb_m_wager = true;
    self thread nb_m_throw( machine );
}

function nb_m_throw( machine )
{
    self endon( "disconnect" );
    level endon( "end_game" );
    point = 0;
    while ( true )
    {
        left = 1 + RandomInt( 6 );
        right = 1 + RandomInt( 6 );
        // A single physical pair serves the table. Never interrupt another
        // player's animation or suppress a personal result during a wager.
        if ( IsDefined( machine ) && ( !IsDefined( machine.nb_roll_until ) || GetTime() >= machine.nb_roll_until ) )
        {
            machine.nb_roll_until = GetTime() + 1150;
            machine.nb_left thread nb_m_tumble( left, 5.2 );
            machine.nb_right thread nb_m_tumble( right, 6.3 );
        }
        total = left + right;
        outcome = nb_m_dice_result( point, total );
        // Show the new pips on the first bounce. Keep the interval between
        // consecutive throws at 1.2 seconds, including the time in flight.
        wait 0.85;
        if ( outcome )
            break;
        if ( !point )
            point = total;
        self nb_m_read( "nb_read_dice", left, point, right );
        wait 0.35;
    }
    if ( outcome == 1 )
    {
        self nb_award( 1500 );
        self nb_m_read( "nb_read_win", left, total, right );
    }
    else
        self nb_m_read( "nb_read_lost", left, total, right );
    wait 0.35;
    self.nb_m_wager = undefined;
}

function nb_m_party()
{
    nb_m_bouquet( ( -164, -112, 100 ), 122 );
    nb_m_bouquet( ( -392, 44, 101 ), 170 );
    nb_m_bouquet( ( -195, -391, 105 ), 80 );
    nb_m_bouquet( ( 38, -497, 102 ), 230 );
    nb_m_bouquet( ( -206, 258, 115 ), 0 );
    nb_m_bouquet( ( 248, 154, 96 ), 180 );
    nb_m_bouquet( ( -136, -86, 289 ), 265 );
    nb_m_bouquet( ( 347, 180, 289 ), 300 );
}

function nb_m_bouquet( anchor, yaw )
{
    group = nb_m_scenery( anchor, "nb_m_balloons", yaw );
    group thread nb_m_float( anchor, 3.2 + ( yaw % 7 ) * 0.15 );
}

function nb_m_float( anchor, duration )
{
    level endon( "end_game" );
    self endon( "nb_finished" );
    while ( true )
    {
        self MoveTo( anchor + ( 1.8, 0.8, 2.8 ), duration, 1.45, 1.45 );
        self RotateYaw( 7, duration, 1.42, 1.42 );
        self waittill( "movedone" );
        self MoveTo( anchor, duration, 1.45, 1.45 );
        self RotateYaw( -7, duration, 1.42, 1.42 );
        self waittill( "movedone" );
    }
}

function nb_m_case( machine )
{
    if ( !self nb_charge( 3500 ) )
        return;
    draw = RandomInt( 100 );
    if ( draw < 6 )
    {
        tier = "^3Gold";
        gun = "ray_gun";
        if ( RandomInt( 2 ) )
            gun = "tesla_gun";
    }
    else if ( draw < 30 )
    {
        tier = "^5Rare";
        gun = "lmg_heavy";
        if ( RandomInt( 2 ) )
            gun = "shotgun_fullauto";
    }
    else
    {
        tier = "Common";
        options = [];
        options[0] = "smg_versatile";
        options[1] = "ar_accurate";
        options[2] = "shotgun_pump";
        options[3] = "ar_standard";
        gun = options[RandomInt( options.size )];
    }
    if ( self nb_exchange( gun, true ) )
    {
        if ( IsDefined( machine ) && IsDefined( machine.nb_lid ) )
            machine.nb_lid thread nb_m_open_case();
        self IPrintLn( tier + " exchange" );
    }
    else
    {
        self nb_award( 3500 );
        self IPrintLn( "^3Cannot swap this weapon  /  Refunded" );
    }
}

function nb_m_open_case()
{
    self endon( "nb_finished" );
    level endon( "end_game" );
    // One mechanical cycle for concurrent purchases. The lid inherits the
    // pedestal heading, so roll always swings about the local hinge axle.
    if ( IsDefined( self.nb_opening ) )
        return;
    self.nb_opening = true;
    self RotateRoll( -72, 0.45, 0.14, 0.21 );
    wait 1.16;
    self RotateRoll( 72, 0.54, 0.23, 0.15 );
    wait 0.6;
    self.nb_opening = undefined;
}

function nb_m_show( epoch )
{
    level endon( "end_game" );
    level.nb_m_dance = epoch;
    nb_m_light();
    // Fixed headings keep the groups out of cabinets and the tram lane.
    // Keep the lethal bomb visible and leave the cab's whole lane clear.
    // The other cards in this draw may still be installing their props.
    if ( nb_active( "B08" ) || IsDefined( level.nb_bomb ) )
        nb_m_group( ( -230, 142, 0 ), 0 );
    else
        nb_m_group( ( -259, 51, 0 ), 90 );
    nb_m_group( ( -169, -145, 0 ), 0 );
    nb_m_group( ( -204, -476, 0 ), 270 );
    nb_m_group( ( 128, -520, 0 ), 180 );
    nb_m_group( ( -336, 0, 0 ), 270 );
    nb_m_group( ( -232, -400, 0 ), 90 );
    nb_m_group( ( 16, -460, 0 ), 0 );
    if ( nb_active( "B05" ) )
        nb_m_group( ( -160, 206, 0 ), 0 );
    else
        nb_m_group( ( -148, 260, 0 ), 0 );
    nb_m_group( ( 156, 152, 0 ), 90 );
    nb_m_group( ( 300, 232, 0 ), 0 );
    nb_m_group( ( 356, 244, 0 ), 90 );
    nb_m_group( ( -296, 68, 192 ), 90 );
    nb_m_group( ( -196, -248, 193.3 ), 0 );
    nb_m_group( ( 336, 124, 192 ), 270 );
    nb_m_group( ( 340, 244, 192 ), 0 );
    level waittill( "nb_round_over" );
    level.nb_m_dance = undefined;
    nb_m_light();
}

function nb_m_group( spot, yaw )
{
    if ( IsDefined( level.nb_b_spawn ) && Distance( spot, level.nb_b_spawn ) < 47 )
        return;
    // All three meshes share a local origin. Keep their individual jumps
    // inside the original footprint and stagger the first take-off.
    phase = 0.13 + RandomInt( 7 ) * 0.08;
    nb_m_spectator( spot, yaw, "nb_m_waver", phase );
    nb_m_spectator( spot, yaw, "nb_m_crowd", phase + 0.23 );
    nb_m_spectator( spot, yaw, "nb_m_fan", phase + 0.48 );
}

function nb_m_spectator( spot, yaw, model, phase )
{
    fan = nb_prop( spot, model );
    fan.angles = ( 0, yaw, 0 );
    fan thread nb_m_dance( spot, phase );
}

function nb_m_dance( low, phase )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    self endon( "nb_finished" );
    wait( phase );
    while ( true )
    {
        // Different jump heights and phases break up synchronized rows.
        // Ease out near the apex, then soften the landing.
        lift = 4.6 + RandomInt( 6 ) * 0.74;
        duration = 0.25 + lift * 0.014;
        turn = RandomInt( 7 ) - 3;
        if ( turn )
            self RotateYaw( turn, duration, 0.13, 0.14 );
        self MoveTo( low + ( 0, 0, lift ), duration, 0.06, duration - 0.09 );
        self waittill( "movedone" );
        if ( turn )
            self RotateYaw( -turn, duration, 0.13, 0.14 );
        self MoveTo( low, duration, duration - 0.13, 0.1 );
        self waittill( "movedone" );
        wait( 0.18 + RandomInt( 5 ) * 0.16 );
    }
}

// The coffee bar has one blender. Reserve it before waiting, and release
// by timestamp, so a disconnect during the brew cannot lock out the team.
function nb_m_brew( machine )
{
    if ( IsDefined( level.nb_m_blender ) && GetTime() < level.nb_m_blender )
    {
        self IPrintLn( "^3Still blending" );
        return;
    }
    if ( !self nb_charge( 2000 ) )
        return;
    level.nb_m_blender = GetTime() + 3000;
    if ( IsDefined( machine ) )
        machine thread nb_m_extract();
    self IPrintLn( "^3Brewing  /  Ready in three seconds" );
    wait 3;
    if ( !zm_utility::is_player_valid( self ) )
    {
        self nb_award( 2000 );
        return;
    }
    if ( !IsDefined( self.nb_m_meter ) )
        self.nb_m_meter = 0;
    self.nb_m_meter += 20;
    self IPrintLn( "^3Caffeine  " + self.nb_m_meter + " / 100" );
    self.nb_m_last_cup = GetTime();
    if ( self.nb_m_meter == 100 )
    {
        self.nb_m_meter = 0;
        self.nb_m_dream = GetTime() + 30000;
    }
    if ( !IsDefined( self.nb_m_filter ) )
        self thread nb_m_rush();
}

function nb_m_extract()
{
    level endon( "end_game" );
    // The stream belongs to the machine, so a departing buyer leaves
    // neither a stuck pour nor an extra serving. Finish before the next use.
    spout = self.origin + ( 2.69, 0, -4.4 );
    wait 0.25;
    flow = nb_prop( spout + ( 0, 0, 2.79 ), "nb_m_pour", true );
    flow MoveTo( spout, 0.2, 0.16, 0 );
    flow RotateYaw( 480, 2.35, 0.24, 0.31 );
    flow waittill( "movedone" );
    wait 2.05;
    flow MoveTo( spout - ( 0, 0, 2.81 ), 0.18, 0.14, 0 );
    flow waittill( "movedone" );
    flow nb_retire();
}

function nb_m_rush()
{
    self endon( "disconnect" );
    level endon( "end_game" );
    tint = self nb_m_panel( 0, 0, 1, -10 );
    tint.foreground = false;
    tint SetShader( "nb_lens_rush", 1000, 600 );
    self.nb_m_filter = tint;
    colors = [];
    colors[0] = ( 0.13, 0.02, 0.33 );
    colors[1] = ( 0.04, 0.15, 0.33 );
    colors[2] = ( 0.03, 0.29, 0.27 );
    colors[3] = ( 0.29, 0.075, 0.18 );
    last = -1;
    step = 0;
    faded = true;
    while ( GetTime() - self.nb_m_last_cup < 30000 && zm_utility::is_player_valid( self ) )
    {
        if ( last != self.nb_m_last_cup )
        {
            last = self.nb_m_last_cup;
            step = 0;
            self nb_speed( "m26", 1.8, true );
            if ( !self nb_m_armored() )
            {
                tint FadeOverTime( 0.35 );
                tint.color = ( 0.055, 0.03, 0.10 );
                tint.alpha = 0.49;
                faded = false;
            }
        }
        // On a fifth serving colors drift slowly and movement reverses
        // between a rush and a slump. Never flash white or disable input.
        if ( IsDefined( self.nb_m_dream ) && GetTime() < self.nb_m_dream )
        {
            if ( GetTime() - last >= 900 && step % 8 == 0 )
            {
                tint FadeOverTime( 1.8 );
                tint.color = colors[Int( step / 8 ) % 4];
                tint.alpha = 0.32;
                faded = false;
                if ( step % 16 )
                    self nb_speed( "m26", 0.7, true );
                else
                    self nb_speed( "m26", 1.6, true );
            }
        }
        else if ( GetTime() - last >= 900 && !faded )
        {
            tint FadeOverTime( 1.1 );
            tint.alpha = 0;
            faded = true;
        }
        step++;
        wait 0.25;
    }
    self nb_speed( "m26", 1.0, true );
    self.nb_m_filter = undefined;
    tint FadeOverTime( 0.55 );
    tint.alpha = 0;
    wait 0.6;
    tint Destroy();
}

// The tier belongs to the buyer. A shared display fills as the team finds
// each of fifteen cards, so two simultaneous draws never double a slot.
function nb_m_choose_pack( album )
{
    level endon( "end_game" );
    while ( IsDefined( album ) )
    {
        foreach ( person in nb_players() )
        {
            held = person MeleeButtonPressed();
            if ( held && !IsDefined( person.nb_m_swipe ) &&
                 Distance( person.origin, album.origin ) < 96 &&
                 person nb_m_sight( person GetEye(), AnglesToForward( person GetPlayerAngles() ), album.origin, 22 ) )
            {
                if ( !IsDefined( person.nb_m_pack_tier ) )
                    person.nb_m_pack_tier = 0;
                person.nb_m_pack_tier = ( person.nb_m_pack_tier + 1 ) % 3;
                person.nb_m_confirm_pack = undefined;
                if ( person.nb_m_pack_tier == 0 )
                    person IPrintLn( "^5Selected  /  Starter pack   750" );
                if ( person.nb_m_pack_tier == 1 )
                    person IPrintLn( "^5Selected  /  Rare pack   2000" );
                if ( person.nb_m_pack_tier == 2 )
                    person IPrintLn( "^3Selected  /  Collector pack   10000" );
                person.nb_m_swipe = true;
            }
            else if ( !held )
                person.nb_m_swipe = undefined;
        }
        wait 0.08;
    }
}

function nb_m_rarity( tier, draw )
{
    if ( tier == 2 )
    {
        if ( draw < 200 )
            return 4;
        if ( draw < 3900 )
            return 3;
        if ( draw < 9600 )
            return 2;
        return 1;
    }
    if ( tier == 1 )
    {
        if ( draw < 10 )
            return 4;
        if ( draw < 400 )
            return 3;
        if ( draw < 2200 )
            return 2;
        if ( draw < 7000 )
            return 1;
        return 0;
    }
    if ( draw < 1 )
        return 4;
    if ( draw < 41 )
        return 3;
    if ( draw < 451 )
        return 2;
    if ( draw < 2751 )
        return 1;
    return 0;
}

function nb_m_pack( album )
{
    if ( !IsDefined( self.nb_m_pack_tier ) )
        self.nb_m_pack_tier = 0;
    tier = self.nb_m_pack_tier;
    costs = [];
    costs[0] = 750;
    costs[1] = 2000;
    costs[2] = 10000;
    // Never debit a high-tier pack on a stale selection. A short window
    // lets the same player buy a run of packs after seeing the exact price.
    if ( !IsDefined( self.nb_m_confirm_pack ) || GetTime() >= self.nb_m_confirm_pack )
    {
        self.nb_m_confirm_pack = GetTime() + 6500;
        self IPrintLn( "^3Use again to buy for " + costs[tier] + "  /  Melee to switch" );
        return;
    }
    if ( !self nb_charge( costs[tier] ) )
        return;
    self.nb_m_confirm_pack = GetTime() + 6500;

    prizes = [];
    prizes[0] = 300;
    prizes[1] = 1000;
    prizes[2] = 3500;
    prizes[3] = 12000;
    prizes[4] = 100000;
    titles = [];
    titles[0] = "nb_read_common";
    titles[1] = "nb_read_uncommon";
    titles[2] = "nb_read_rare";
    titles[3] = "nb_read_epic";
    titles[4] = "nb_read_grail";
    series = [];
    series[0] = "Courtyard";
    series[1] = "Skyline";
    series[2] = "After dark";
    rarity = nb_m_rarity( tier, RandomInt( 10000 ) );
    set_id = RandomInt( 3 );
    index = set_id * 5 + rarity;
    fresh = !IsDefined( level.nb_m_found[index] );
    if ( fresh )
    {
        level.nb_m_found[index] = true;
        level.nb_m_total++;
        self IPrintLn( "^3New  /  " + series[set_id] + "  " + ( rarity + 1 ) + " of 5" );
    }
    else
        self IPrintLn( "^5Duplicate  /  " + series[set_id] + "  " + ( rarity + 1 ) + " of 5" );
    self nb_award( prizes[rarity] );
    self nb_m_read( titles[rarity], costs[tier], prizes[rarity], level.nb_m_total );
    album thread nb_m_album_queue( fresh, rarity, set_id );
    wait 0.8;
}

// The album has one opening. A second player still gets their own award
// immediately, but two cards must never travel through the same slot at once.
function nb_m_album_queue( fresh, rarity, set_id )
{
    level endon( "end_game" );
    self endon( "nb_finished" );
    first = !IsDefined( self.nb_pending_cards );
    if ( first )
        self.nb_pending_cards = [];
    else if ( !fresh )
        return;
    // Only new pockets can queue, at most fifteen in the whole match.
    entry = SpawnStruct();
    entry.fresh = fresh;
    entry.rarity = rarity;
    entry.set_id = set_id;
    self.nb_pending_cards[self.nb_pending_cards.size] = entry;
    if ( !first )
        return;
    for ( i = 0; i < self.nb_pending_cards.size; i++ )
    {
        draw = self.nb_pending_cards[i];
        nb_m_reveal( self.origin, draw.fresh, draw.rarity, draw.set_id );
    }
    self.nb_pending_cards = undefined;
}

function nb_m_reveal( point, fresh, rarity, set_id )
{
    level endon( "end_game" );
    model = "nb_m_card";
    if ( set_id == 1 )
        model = "nb_m_skyline";
    else if ( set_id == 2 )
        model = "nb_m_nocturne";
    // Feed the long edge all the way past the rollers before turning up
    // the illustration. Returning duplicates reverse through the same path.
    opening = point + ( 0, -4.47, -16.98 );
    clear = point + ( 0, -13.83, -16.98 );
    card = nb_prop( opening, model, true );
    card.angles = ( 0, 0, -90 );
    card MoveTo( clear, 0.26, 0.1, 0.08 );
    card waittill( "movedone" );
    card MoveTo( point + ( 0, -15, 8 ), 0.42, 0.08, 0.22 );
    card RotateRoll( 90, 0.37, 0.13, 0.14 );
    card waittill( "movedone" );
    wait 0.34;
    if ( fresh )
    {
        card MoveTo( point + ( -16 + 8 * rarity, -3.35, -10 + 10 * set_id ), 0.42, 0.13, 0.21 );
        card waittill( "movedone" );
    }
    else
    {
        card MoveTo( clear, 0.4, 0.19, 0.07 );
        card RotateRoll( -90, 0.37, 0.08, 0.14 );
        card waittill( "movedone" );
        card MoveTo( opening, 0.23, 0.08, 0.08 );
        card waittill( "movedone" );
        card nb_retire();
    }
}

// Two downstairs and two upstairs entrances alternate. Players can crawl
// underneath a closed gate. Bullets, AI and bought doors stay independent.
function nb_m_gates()
{
    level endon( "end_game" );
    while ( true )
    {
        if ( level.nb_epoch )
        {
            foreach ( person in nb_players() )
                person PlayLocalSound( "door_deny" );
            level.nb_m_gate_pair = 1 - level.nb_m_gate_pair;
            if ( level.nb_m_gate_pair )
            {
                IPrintLn( "^3Ground gates closing  /  Crouch to pass" );
                level thread nb_m_gate( level.nb_epoch, ( -220.5, 97.5, 0 ), 0, "nb_open_garden" );
                level thread nb_m_gate( level.nb_epoch, ( 193.5, 265.5, 0 ), 90, "nb_open_unit_1b" );
            }
            else
            {
                IPrintLn( "^3Upper gates closing  /  Crouch to pass" );
                level thread nb_m_gate( level.nb_epoch, ( -189, 184.5, 192 ), 0, "nb_open_unit_2a" );
                level thread nb_m_gate( level.nb_epoch, ( 193.5, 250.5, 192 ), 90, "nb_open_unit_2b" );
            }
            level waittill( "nb_round_over" );
            wait 0.1;
        }
        while ( !level.nb_epoch )
            wait 0.2;
    }
}

function nb_m_gate( epoch, point, yaw, purchase )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    wait 3;
    // The original door owns its use region until someone pays for it.
    while ( !level flag::get( purchase ) )
        wait 0.25;
    if ( level.nb_epoch != epoch )
        return;
    model = "nb_m_gate";
    reach = 57;
    if ( purchase == "nb_open_unit_2b" )
    {
        model = "nb_m_gate_short";
        reach = 42;
    }
    raised = point + ( 0, 0, 63 );
    grate = nb_prop( raised, model, true );
    grate.angles = ( 0, yaw, 0 );
    grate thread nb_m_raise( raised );
    grate MoveTo( point, 0.72, 0.2, 0.24 );
    grate waittill( "movedone" );
    grate PlaySound( "break_metal_bar" );
    while ( level.nb_epoch == epoch )
    {
        foreach ( person in nb_players() )
        {
            if ( person GetStance() != "stand" )
                continue;
            delta = person.origin - point;
            if ( Abs( delta[2] ) > 89 )
                continue;
            if ( yaw == 0 && Abs( delta[0] ) < reach && Abs( delta[1] ) < 24 )
            {
                side = 1;
                if ( delta[1] < 0 )
                    side = -1;
                person nb_m_deflect( ( 0, side, 0 ), 24 - Abs( delta[1] ) );
            }
            if ( yaw == 90 && Abs( delta[1] ) < reach && Abs( delta[0] ) < 24 )
            {
                side = 1;
                if ( delta[0] < 0 )
                    side = -1;
                person nb_m_deflect( ( side, 0, 0 ), 24 - Abs( delta[0] ) );
            }
        }
        wait 0.05;
    }
}

function nb_m_raise( raised )
{
    level endon( "end_game" );
    self endon( "nb_finished" );
    level waittill( "nb_round_over" );
    self MoveTo( raised, 0.72, 0.21, 0.23 );
    self waittill( "movedone" );
    self Delete();
}
