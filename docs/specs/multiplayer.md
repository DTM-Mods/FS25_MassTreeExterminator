# Multiplayer events (MP)
Two events: the client asks the server to bulldoze an area, the server answers that client with the result. Split
shape removal and density map writes only replicate from the server, so the server does all the work.

## Remove request (client to server)
- **MP-001** `MassTreeExterminatorRemoveEvent` is written as: the farm id (`FarmManager.FARM_ID_SEND_NUM_BITS` bits, 4
  when the game has none), bush removal on (bool), then the area's minX, minZ, maxX and maxZ (float32 each).
- **MP-002** The remove event acts only on the server: it hands the request and the sender's connection to the
  server's removal (SRV-002); on a client it does nothing.

## Result (server to the requesting client)
- **MP-010** `MassTreeExterminatorResultEvent` is written as: the reason (3 bits), the trees removed (20 bits), the
  trees on other land (20 bits), the m² of bushes (float32) and the cost (float32). The counts are held to 0 to
  1,048,575 and the reason to 0 to 7.
- **MP-011** The reasons are 0 done, 1 nothing, 2 not enough money, 3 no permission, 4 too large, 5 invalid.
- **MP-012** A received result is shown to the player (TOOL-050).
