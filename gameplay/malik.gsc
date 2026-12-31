// The stock round tracker picks a random next wave each time. As soon as
// the current round starts, book the next multiple of six instead. Keep the
// installed spawn logic, dog count, health, AI, last drop and round cleanup.
function nb_book_malik( number )
{
    level.next_dog_round = number + 6 - ( number % 6 );
    if ( number % 6 == 0 && level flag::get( "special_round" ) )
        IPrintLn( "^3Malik  /  Dog round" );
}

// Called on the live actor after teleport, before its "visible" event.
function neighbors_malik()
{
    self SetModel( "nb_malik" );
    self thread nb_lose_the_flames();
}

function nb_lose_the_flames()
{
    self endon( "death" );
    self waittill( "visible" );
    // Allow the stock client field to finish setting up, then stop the
    // flame trail and looping fire. Keep spawn lightning and attack sounds.
    wait 0.05;
    self clientfield::set( "dog_fx", 0 );
    self StopLoopSound();
}
