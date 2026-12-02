# Tree and bush fee (FEE)
Every tree costs what the game's bulldozer (demolition mode, since game version 1.25.1.0) charges for it. The game has
no fee function for mods, so the mod finds the fee at runtime, with fallbacks. Bushes cost the construction menu's
landscaping rate per m².

## Where the tree fee comes from
- **FEE-001** The source of the tree fee is decided once, with the first own tree of a count, and kept until the next
  map load.
- **FEE-002** First choice, the bulldozer's hover price: the mod hovers the tree with its own, never activated
  demolition brush (`ConstructionBrushDestruct`, or the brush type manager's `destruct` class) on a cursor of its
  own. The first amount the brush passes to `g_i18n:formatMoney` whose absolute value is a valid fee (FEE-007) is
  the price (a negative amount counts as its absolute value), else the first valid amount in a message the brush
  puts on the cursor.
- **FEE-003** After hovering, the mod hovers nothing again (no tree stays highlighted) and puts `g_i18n.formatMoney`
  back as it was.
- **FEE-004** Second choice, a fee function of the game: a function whose name starts with `get`, `calc` or
  `compute` and contains `price`, `cost`, `fee` or `charge`, on the demolition brush (its class chain included),
  `g_treePlantManager` or `g_splitShapeManager`. Those with `tree` in the name come first, in that source order and
  by name within a source; then the others, only from the demolition brush. The first that gives a valid fee for the
  tree is used. It is called with the tree, and the mod's cursor answers every `getHit...` query with the tree
  (except queries about placeables, which get nothing) and its position queries with the tree's position.
- **FEE-005** Third choice, a constant: a positive number whose name contains `tree` and `price`, `cost`, `fee` or
  `charge`, on the demolition brush class or instance, `TreePlantManager`, `g_treePlantManager`, `Landscaping` or
  `EconomyManager`, the first one in that order (by name within each); every tree then costs that much.
- **FEE-006** Last resort: 250 per tree. The log warns that the bulldozer's tree fee was not found and writes the
  `mteInfo` details (CMD-020).
- **FEE-007** A valid fee is a number above 0 and below 10,000,000; NaN, 0, negative amounts and non-numbers are not.
- **FEE-008** With the hover price or a fee function every tree is priced on its own; a tree that gets no valid price
  costs what the first tree cost.
- **FEE-009** The hover price equals what the game's bulldozer charges for the same tree removed by hand. [manual]

## Reading the cursor price
- **FEE-010** The amount in a money text is all the digits of its first number, with the grouping separators
  (comma, dot, space, no-break or narrow no-break space, apostrophe) skipped: `$ 1,818`, `1.818 €` and `1 818 $` are
  1818; a text without a digit has no amount.

## Errors in the game's code
- **FEE-020** An error in the bulldozer's hover price is not hidden (it reaches the log). The next count puts
  `g_i18n.formatMoney` back, warns once and never uses the hover price again; the fee comes from the next source.
- **FEE-021** An error in a fee function is not hidden. The next call warns, marks that function as failed and never
  calls it again; the fee comes from the next source.

## Bushes and the total
- **FEE-030** A m² of bushes costs the construction menu's landscaping rate: `Landscaping.PAINT_BASE_COST_PER_M2`,
  else `Landscaping.FOLIAGE_BASE_COST_PER_M2`, else 0.5.
- **FEE-031** An area costs the sum of its own trees' fees plus its m² of bushes times the bush rate.

## The log
- **FEE-040** The tree fee's source is logged once, when it is decided: the hover price with the first tree's price
  (`tree fee from the game's bulldozer: ...`), a fee function with its name and the first tree's price, a constant
  with its name and value (`tree fee from the game: ...`). The first hover also logs what the brush did
  (`hover price probe: ...`); later hovers log nothing.
