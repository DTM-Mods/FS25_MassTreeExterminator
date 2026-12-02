# Marking an area (AREA)
The player marks a rectangle on the ground with two opposite corners. The mod counts what is in it on the player's
own machine (trees, bushes, cost) and keeps the counts fresh while the area stays marked.

## Corners
- **AREA-001** Setting a corner with fewer than two corners set adds it at the given position; one corner alone makes
  no area yet.
- **AREA-002** The second corner makes the area: the rectangle between the two corners' x and z, with the smaller
  values first whichever corner came first, and counts it right away.
- **AREA-003** Setting a corner when two are set clears the old area and starts a new one with this corner as its
  first.
- **AREA-004** Removing the last corner drops that corner, the area and its counts; with no corner set it changes
  nothing.
- **AREA-005** Clearing the selection drops every corner, the area and its counts.
- **AREA-006** Corners whose x or z is NaN, infinite or not a number (a string) make no area.

## Size limit
- **AREA-010** An area longer than 1,000 m on either side is too large; exactly 1,000 m is allowed.
- **AREA-011** A too-large area is not counted: it is marked too large, with no trees, 0 m² of bushes and a cost of 0,
  and it has nothing to bulldoze.

## Counting
- **AREA-020** An area is counted for the local player's farm (the local player's farm, else the mission's farm,
  else farm 1), with bushes only while bush removal is on.
- **AREA-021** The counts are the own trees, the trees on other land, the tree cost, the m² of bushes, the bush cost
  and the total cost (tree cost plus bush cost).
- **AREA-022** A marked, counted area is counted again every 5,000 ms of update time.
- **AREA-023** 1,500 ms after a result arrives from the server the marked area is counted again, so the counts show
  what is left.
- **AREA-024** An area has something to bulldoze when it is counted, not too large, and holds at least one own tree or
  at least 0.5 m² of bushes.
