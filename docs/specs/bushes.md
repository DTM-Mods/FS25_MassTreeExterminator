# Bushes (BUSH)
On the base maps bushes are foliage layers painted with the construction menu's plant brush. The mod counts and
clears them with a density map modifier, only on the farm's own land, and only while bush removal is on.

## Bush layers
- **BUSH-001** The bush layers are the terrain's layers `decoBush`, `decoBushUS`, `decoBushEU` and `decoBushAS`, plus
  every key or value in the mission's foliage system, and in the tables nested in it up to 3 levels down, that starts
  with `deco` and contains `bush` in any case. A layer the terrain doesn't have is skipped; each layer counts once.
- **BUSH-002** A layer's pixel is (terrain size / density map size)² m², with a terrain size of 2048 when the mission
  has none and 0.25 m² when the map size is unknown; its channels come from the engine, 4 when unknown.
- **BUSH-003** The layers are looked up once per map and logged (`bush layers: ...`, or `no bush foliage layers on
  this map`); without a terrain there are none.

## Counting and clearing
- **BUSH-010** A layer's bushes are counted with a density map modifier over all its channels and a filter "value
  greater than 0": m² = pixels times the pixel area.
- **BUSH-011** Only the parts of the area that are the farm's own land count: the area is walked in 2 m cells, each
  cell is own land when its center is, and the own cells next to each other in a row form one strip.
- **BUSH-012** Clearing sets the bush pixels in those strips to 0; bushes on other land or outside the area stay.
- **BUSH-013** Without the engine's density map modifier the log warns once for the layer and its bushes are left
  alone (0 m²).
- **BUSH-014** Bush removal is on when a game starts; while it is off, bushes are not counted, cleared or charged.
- **BUSH-015** Bushes cleared on the server reach every client. [manual]
