# Console commands and the log (CMD)
Four console commands: one switch for bushes, two to find out how the game's bulldozer prices trees, one for debug
logging. Loading a map starts the mod fresh.

## Map load and unload
- **CMD-001** Loading a map adds the console commands `mteInfo`, `mteTrace`, `mteBushes` and `mteDebug`; leaving it
  removes them and turns a running trace off.
- **CMD-002** Loading a map starts fresh: no area, the tree fee decided again (FEE-001), the bush layers looked up
  again, no running jobs. The log says `loaded (dedicated server)`, `loaded (server)` or `loaded (client)`.
- **CMD-003** The mod registers its event listener with the game, so it gets `loadMap`, `deleteMap` and `update`.

## Commands
- **CMD-010** `mteBushes` switches bush removal on or off, counts a marked area again and answers
  `[MassTreeExterminator] bushes ON: trees and bushes are removed` or `... bushes OFF: only trees are removed`.
- **CMD-020** `mteInfo` writes to the log the demolition brush's functions and values, the fee function and constant
  candidates (FEE-004, FEE-005), the tree and demolition globals, tree events in `EventIds`, the fee in use, the bush
  rate and whether bushes are on, looks the bush layers up again, and answers
  `[MassTreeExterminator] details written to log.txt`.
- **CMD-030** `mteTrace` logs every call of the demolition brush's functions (except `new`; `update` and `draw`
  silent; a call repeated with the same line once), every `addMoney` and every event sent to the server, with their
  arguments, and answers `trace ON: ...`. Run again, it puts everything back (a connection whose `sendEvent` comes from
  its class gets no field of its own left) and answers `trace OFF`.
- **CMD-040** `mteDebug` switches debug logging on or off (`debug ON`, `debug OFF`); while on, counts and messages are
  logged too.

## Log
- **CMD-050** Every line the mod writes to the log starts with `[MassTreeExterminator] `.
