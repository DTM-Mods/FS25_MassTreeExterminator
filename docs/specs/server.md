# Bulldozing on the server (SRV)
The player's game sends the marked area; the server checks it, counts it again itself, removes what may be removed,
charges the farm once and answers the player who asked. In single player the game is the server.

## The request
- **SRV-001** Bulldozing sends the marked area as a request: the local farm, the area's four coordinates and whether
  bush removal is on. On the server (single player) the request is handled right away; on a client it goes to the
  server as an event (MP-001); without a marked area nothing is sent.
- **SRV-002** The server takes the farm from the requesting player's connection (that player's farm), not from the
  request; a request without a connection (the server's own player), or from a connection whose player is unknown or
  has no farm, uses the request's farm.
- **SRV-003** A request from a player whose landscaping permission is denied is refused as "no permission" before
  anything else is checked. Only a "yes" from the game allows: a "no" and no answer at all both refuse, as the game's
  own permission checks do (changed in 1.0.0.5; before, no answer counted as allowed). A request without a
  connection (the server's own player) is not asked.

## Checks
- **SRV-010** After the permission, an area that is not valid (AREA-006) is refused as "invalid", then one over 1,000 m
  per side as "too large".
- **SRV-011** The server counts the area itself (AREA-021). With no own tree and under 0.5 m² of bushes it answers
  "nothing", with the number of trees on other land.
- **SRV-012** When the farm's balance (`getBalance` when it returns a number, else the farm's `money`) is below the
  total cost the server answers "not enough money" with that cost, and removes and charges nothing; exactly the cost
  is enough. (Changed in 1.0.0.6: before, a farm the farm manager doesn't know was not checked for money and still
  charged; now SRV-013 refuses it.)
- **SRV-013** A request for a farm the farm manager doesn't know, or for the spectator farm (farm id 0 or below, which
  owns no land: the game's "no owner" is 0 too), is refused as "no permission" right after the permission check,
  before the area is checked: nothing is removed or charged (new in 1.0.0.6). Without a farm manager only the farm
  id is checked.

## Removing and charging
- **SRV-020** The bushes are cleared right away, the trees over the next frames (TREE-012).
- **SRV-021** The farm is charged once, when the job is done: the fees of the trees actually removed plus the cleared
  m² of bushes times the bush rate, as one `addMoney` of minus that cost for that farm, with the money type
  `CONSTRUCTION` (else `LANDSCAPING`, `SHOP_PROPERTY_BUY`, `OTHER`). A cost of 0 is not charged.
- **SRV-022** A job that removed no tree and under 0.5 m² of bushes answers "nothing".
- **SRV-023** The server logs each finished job: trees, stumps, m² of bushes, farm, cost and trees left on other land.
- **SRV-024** The answer (reason, trees removed, trees on other land, m² of bushes, cost) goes to the requesting
  connection as a result event (MP-010), or straight to the local player when there is no connection.
