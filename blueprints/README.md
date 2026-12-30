# Blueprints

Train stations for [Project Cybersyn](https://mods.factorio.com/mod/cybersyn), for one
locomotive and two wagons. A [level gauge](../mods/mac-level-gauge/README.md) beside the
combinators shows how full the station is.

![A station for iron ore with a level gauge above its combinators](station.jpg)

To place one, copy the text of a file and use **Import string** in the game. The station
then asks for the item or fluid and the train limit, and works out all amounts from that.

| File | Station |
| --- | --- |
| `cybersyn-stations-book.txt` | All of the ones below in one blueprint book |
| `cybersyn-item-provider.txt`, `cybersyn-item-requester.txt` | Chests on the same side as the train stop |
| `cybersyn-fluid-provider.txt`, `cybersyn-fluid-requester.txt` | The same for fluids, with eight tanks |
| `…-opposite.txt` | The chests or tanks, and the gauge, across the track from the train stop |
