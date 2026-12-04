# Construction menu tool (TOOL)
The tool in the construction menu (Shift + P > Landscaping > Mass Tree Exterminator): left click sets the corners and
then bulldozes, right click takes a corner back, Esc clears. The area, the corners and the trees are drawn on the
ground; the cursor shows what the area holds and costs, and the result.

## The tool
- **TOOL-001** The tool is the construction brush type `massTreeExterminator`, class
  `ConstructionBrushMassTreeExterminator` from `scripts/ConstructionBrushMassTreeExterminator.lua`. Without the
  game's brush type manager the log warns that the Shift-P tool is unavailable.
- **TOOL-002** The brush uses the primary and the secondary button and needs the landscaping permission.
- **TOOL-003** Activating it clears the area and sets the cursor: no rotation, a circle of size 1, the "success"
  color, terrain only. Deactivating it clears the area and sets the cursor back to the "select" color and not
  terrain only.
- **TOOL-004** While the area has something to bulldoze the cursor has the "select" color, otherwise "success".

## Buttons
- **TOOL-010** Left click: with something to bulldoze it asks for the confirmation (TOOL-020); otherwise it sets a
  corner at the cursor (AREA-001); without a cursor position it does nothing.
- **TOOL-011** The left click is labeled "Set first corner" with no corner, "Set opposite corner" with one,
  "Bulldoze area (cost)" with something to bulldoze, and "Start a new area" with an area that has nothing.
- **TOOL-012** Right click removes the last corner and is labeled "Remove last corner"; without a corner it has no
  label.
- **TOOL-013** Esc is offered only while a corner is set, and clears the area.
- **TOOL-014** The button labels are refreshed when the number of corners, whether there is something to bulldoze,
  or the counted cost changes.

## Confirmation
- **TOOL-020** Bulldozing asks "Bulldoze n trees and m m² of bushes for cost?" (m² rounded, the trees as in
  TOOL-054) in the game's yes/no dialog (`YesNoDialog.show`, else `g_gui:showYesNoDialog`); yes sends the request
  (SRV-001), no does nothing. Without either dialog the request is sent right away. With nothing to bulldoze nothing
  happens.

## Drawing
- **TOOL-030** Each corner gets a yellow post (1, 0.85, 0) 4 m high.
- **TOOL-031** With one corner a white outline (1, 1, 1) runs from it to the cursor (none without a cursor position);
  with two a yellow one (1, 0.85, 0) around the area. Outlines run 0.3 m above the terrain in pieces of about 3 m, 1 to 64 per side.
- **TOOL-032** Own trees get a red post (1, 0.15, 0.1) 3 m high, trees on other land a gray one (0.6, 0.6, 0.6)
  1.5 m high; at most 3,000 posts are drawn.
- **TOOL-033** The outlines and posts stand on the ground and are visible from the construction camera. [manual]

## Cursor text
- **TOOL-040** Without a corner the cursor says "Click two opposite corners of the area to bulldoze"; with one corner
  "Corner 1 set. Click the opposite corner."; with an area not counted yet "Counting trees..."; a too-large area
  shows "The area is too large (at most 1000 m per side)" as an error.
- **TOOL-041** A counted area shows "Area w x d m: n trees, m m² bushes, cost c" (sizes and m² rounded), then
  " (tree fee estimated, see log.txt)" with the fallback fee (FEE-006) and own trees, " (k trees left standing on
  land that is not yours)" with trees on other land, and " [bushes off]" while bush removal is off. Tree counts as in
  TOOL-054.
- **TOOL-042** An area with nothing to bulldoze shows "No trees or bushes on your land in this area", with the note
  about trees on other land when there are some.
- **TOOL-043** A result is shown at the cursor for 5,000 ms instead of the status (a warning as an error message), and
  only when it came after the tool was activated.

## Messages
- **TOOL-050** The results: done "Bulldozed n trees and m m² of bushes for cost" with the note about trees on other
  land; not enough money "Not enough money: bulldozing this area costs cost"; no permission "You do not have
  permission to do landscaping"; too large the too-large text; nothing "Nothing to bulldoze on your land in this
  area"; invalid "The marked area is not valid. Mark it again." (changed in 1.0.0.6: before, invalid showed the
  "nothing" text). All but "done" are warnings. Tree counts as in TOOL-054.
- **TOOL-051** On a dedicated server, or without a mission, a message goes to the log instead.
- **TOOL-052** Money is shown with the game's `g_i18n:formatMoney` (no decimals, with the currency); without it as a
  rounded whole number.
- **TOOL-053** A translation whose placeholders don't fit the values is shown as it is instead of raising an error.
- **TOOL-054** A number of trees in a text reads "1 tree" for one and "n trees" otherwise ("1 Baum" / "n Bäume" in
  German), never "1 trees" (new in 1.0.0.6).
