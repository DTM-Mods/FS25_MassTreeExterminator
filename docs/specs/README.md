# Specs

What Mass Tree Exterminator must do, as numbered requirements. The offline tests in `tests/` name the IDs they
check (`python tests/run_all.py`); `spec_coverage.py` lists the requirements no test covers (DTM-Mods/.github,
`ci/README.md`, section "Specs"), and the CI build runs it with `spec-check: strict`.

New work starts here: change the spec first, then the code and the tests. A requirement that is dropped is
struck through and stays (`~~**AREA-012**~~ Retired in 1.1.0.0, replaced by AREA-031.`); its number is never used again.

| File | Area | IDs |
|------|------|-----|
| [area.md](area.md) | Marking an area: corners, the size limit, counting what is in it | `AREA-` |
| [trees.md](trees.md) | Which trees count, how the server removes them, the stumps they leave | `TREE-` |
| [fee.md](fee.md) | What a tree and a m² of bushes cost: the bulldozer's fee found at runtime, fallbacks | `FEE-` |
| [bushes.md](bushes.md) | The bush foliage layers: finding, counting and clearing them on the farm's own land | `BUSH-` |
| [server.md](server.md) | The server's side of a removal: farm, permission, checks, charging, the answer | `SRV-` |
| [multiplayer.md](multiplayer.md) | The two network events and what they carry | `MP-` |
| [tool.md](tool.md) | The construction menu tool: buttons, cursor texts, drawing, the confirmation, messages | `TOOL-` |
| [console.md](console.md) | Console commands, map load and unload, the log | `CMD-` |
| [package.md](package.md) | modDesc.xml, the store item, the translations, the numbers in the docs | `PKG-` |

Tags at the end of a requirement: `[manual]` only checkable in the game (no test needed), `[todo]` planned, not built.

Written in American English, like everything the player reads (color, center, meter; cover crop, not `catch crop`):
the spec check reports British spellings and terms.
