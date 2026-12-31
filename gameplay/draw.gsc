// Endless apartment game. Stock Zombies owns wave transitions and enemy counts.
function neighbors_draw()
{
    level endon( "end_game" );
    level.nb_deck = nb_catalog();
    level.nb_unlocked = [];
    level.nb_current = [];
    level.nb_previous = [];
    level.nb_epoch = 0;
    level.nb_red_until = 0;
    level.nb_clear_lava = false;
    level.nb_power_out = false;
    level.nb_forecast = -1;
    level.nb_machines = [];
    level.nb_bins = nb_slots();
    level.nb_panels = [];
    level.nb_income_lock = false;
    nb_tracks();
    nb_fizz_setup();
    nb_cabinets();
    level thread nb_jukebox_cleanup();
    nb_mixed_setup();
    nb_hazard_setup();
    zm::register_player_damage_callback( &nb_incoming );
    zm::register_actor_damage_callback( &nb_outgoing );
    level thread nb_people();
    level thread nb_watch_deaths();
    level thread nb_end_round();

    while ( true )
    {
        level waittill( "start_of_round" );
        number = level.round_number;
        level.nb_epoch = number;
        nb_book_malik( number );
        if ( number < 2 )
            continue;

        draws = nb_deal( number, nb_players().size );
        // Commit the complete selection before starting any of the effects.
        foreach ( card in draws )
        {
            level.nb_current[card.key] = true;
            if ( card.once )
                level.nb_unlocked[card.key] = true;
        }
        level thread nb_reveal( draws, number );
    }
}

function nb_end_round()
{
    level endon( "end_game" );
    while ( true )
    {
        level waittill( "end_of_round" );
        level.nb_previous = level.nb_current;
        level.nb_current = [];
        level.nb_epoch = 0;
        level.nb_income_lock = false;
        level.nb_power_out = false;
        level.nb_bomb = undefined;
        level notify( "nb_round_over" );
        foreach ( person in GetPlayers() )
        {
            person.nb_speed_wave = [];
            person nb_adjust_speed();
        }
    }
}

function nb_card( book, key, suit, id, tier, weight, once, group, title, artwork )
{
    card = SpawnStruct();
    card.key = key;
    card.suit = suit;
    card.id = id;
    card.tier = tier;
    card.weight = weight;
    card.once = once;
    card.group = group;
    card.title = title;
    card.artwork = artwork;
    book.cards[book.cards.size] = card;
}

function nb_count( number )
{
    if ( number < 2 )
        return 0;
    if ( number >= 20 && ( number - 20 ) % 3 == 0 )
        return 3;
    if ( number >= 10 && number % 5 == 0 )
        return 2;
    return 1;
}

function nb_active( key )
{
    return IsDefined( level.nb_current[key] );
}

function nb_allowed( card, players, chosen, previous = undefined )
{
    if ( !IsDefined( previous ) )
        previous = level.nb_previous;
    if ( IsDefined( level.nb_unlocked[card.key] ) || IsDefined( previous[card.key] ) )
        return false;
    if ( card.key == "M17" && players < 2 )
        return false;
    if ( card.key == "M05" && IsDefined( level.nb_m_speaker ) )
        return false;
    if ( card.key == "M08" && ( !IsDefined( level.nb_m_rain ) || IsDefined( level.nb_m_flood ) ) )
        return false;
    if ( card.key == "C07" && level.nb_clear_lava )
        return false;
    if ( card.key == "B08" && IsDefined( level.nb_bomb ) )
        return false;
    if ( card.key == "B07" && IsDefined( level.nb_blind_until ) )
        return false;
    if ( card.key == "B15" && ( !level flag::get( "nb_open_garden" ) || IsDefined( level.nb_m_flood ) ) )
        return false;
    if ( card.key == "X02" && ( IsDefined( level.nb_guard ) || level flag::get( "special_round" ) ) )
        return false;
    foreach ( other in chosen )
    {
        if ( card.key == other.key || ( card.group != "" && card.group == other.group ) )
            return false;
        // Both flood events allocate a courtyard-wide water sheet. They are
        // in different groups and neither has spawned while choosing a hand.
        if ( ( card.key == "M08" && other.key == "B15" ) ||
             ( card.key == "B15" && other.key == "M08" ) )
            return false;
        // A jumping restriction must never coincide with mandatory prone fire.
        if ( ( card.group == "evade" && other.group == "legs" ) ||
             ( card.group == "legs" && other.group == "evade" ) )
            return false;
        if ( ( card.group == "sight" && other.group == "weather" ) ||
             ( card.group == "weather" && other.group == "sight" ) )
            return false;
    }
    return true;
}

function nb_odds( card, number )
{
    // Preserve the rarity shown on the card. At equal rarity a hazard
    // gets three tickets for every two tickets a mixed effect gets.
    if ( card.tier == 1 )
        return card.weight * 2;
    weight = card.weight * 3;
    if ( number <= level.nb_red_until )
        weight *= 4;
    return weight;
}

// Crystal Ball samples a category with this same dealer. Only nb_deal
// consumes the forecast, and only the round controller commits results.
function nb_pick( number, players, chosen, requested, previous = undefined )
{
    pool = [];
    total = 0;
    foreach ( card in level.nb_deck )
    {
        if ( requested != -1 && card.tier != requested )
            continue;
        if ( !nb_allowed( card, players, chosen, previous ) )
            continue;
        pool[pool.size] = card;
        total += nb_odds( card, number );
    }
    if ( !total )
        return undefined;
    ticket = RandomInt( total );
    foreach ( card in pool )
    {
        ticket -= nb_odds( card, number );
        if ( ticket < 0 )
            return card;
    }
    return undefined;
}

function nb_deal( number, players )
{
    result = [];
    for ( slot = 0; slot < nb_count( number ); slot++ )
    {
        requested = level.nb_forecast;
        level.nb_forecast = -1;
        card = nb_pick( number, players, result, requested );
        // Eligibility can change after a forecast, e.g. a player leaves.
        if ( !IsDefined( card ) && requested != -1 )
            card = nb_pick( number, players, result, -1 );
        if ( !IsDefined( card ) )
            break;
        result[result.size] = card;
    }
    return result;
}

function nb_panel( x, y, size, layer )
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
    item.alpha = 1;
    level.nb_panels[level.nb_panels.size] = item;
    return item;
}

function nb_reveal( draws, number )
{
    level endon( "end_game" );
    level endon( "nb_round_over" );
    if ( !draws.size )
        return;
    level thread nb_clear_panels();
    frames = nb_spin_frames();
    names = [];
    tiles = [];
    offsets = [];
    for ( i = 0; i < draws.size; i++ )
    {
        x = ( i - ( draws.size - 1 ) * 0.5 ) * 195;
        offsets[i] = RandomInt( level.nb_deck.size );
        tiles[i] = nb_panel( x, 38, 1, 1 );
        tiles[i] SetShader( frames[0], 188, 47 );
        tiles[i].alpha = 0;
        tiles[i] FadeOverTime( 0.12 );
        tiles[i].alpha = 1;
        names[i] = nb_panel( x - 41, 42, 1.6, 3 );
        names[i].alignX = "left";
        names[i].color = ( 0.88, 0.9, 0.94 );
    }
    // The ball coasts to a stop. Keep labels anchored to a fixed left edge
    // and slow the shuffle separately, without flashing the entire card.
    step = 0;
    next = 0;
    for ( tick = 0; tick < frames.size; tick++ )
    {
        for ( i = 0; i < draws.size; i++ )
        {
            if ( tick )
                tiles[i] SetShader( frames[tick], 188, 47 );
            if ( tick == next )
            {
                peek = level.nb_deck[( offsets[i] + step * 7 ) % level.nb_deck.size];
                names[i] SetText( peek.title );
            }
        }
        if ( tick == next )
        {
            next += 2 + Int( step / 3 );
            step++;
        }
        wait 0.05;
    }
    for ( i = 0; i < draws.size; i++ )
    {
        // Reuse the backing element. A final card needs just one slot
        // including its heading, instructions, picture and rarity color.
        names[i] Destroy();
        tiles[i].color = ( 1, 1, 1 );
        tiles[i] SetShader( draws[i].artwork, 188, 47 );
        tiles[i].alpha = 1;
        wait 0.14;
    }
    foreach ( card in draws )
    {
        if ( card.suit == "M" )
            level thread nb_mixed( card.id, number );
        else
            level thread nb_hazard( card.key, number );
    }
    wait 5.2;
    foreach ( panel in tiles )
    {
        panel FadeOverTime( 0.3 );
        panel.alpha = 0;
    }
    wait 0.3;
    nb_hide_panels();
}

function nb_clear_panels()
{
    level endon( "end_game" );
    level waittill( "nb_round_over" );
    nb_hide_panels();
}

function nb_hide_panels()
{
    foreach ( panel in level.nb_panels )
    {
        if ( IsDefined( panel ) )
            panel Destroy();
    }
    level.nb_panels = [];
}
