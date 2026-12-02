# Mod package (PKG)
What the mod ships and declares: modDesc.xml, the construction menu tab and store item, the translations, and the
numbers the description and README state.

## modDesc
- **PKG-001** modDesc.xml has the English title "Mass Tree Exterminator", the icon `icon_massTreeExterminator.dds`,
  supports multiplayer, takes its texts from `translations/translation_*.xml` and loads
  `scripts/events/MassTreeExterminatorRemoveEvent.lua`, `scripts/events/MassTreeExterminatorResultEvent.lua` and
  `scripts/MassTreeExterminator.lua`, in that order.
- **PKG-002** modDesc.xml adds the construction menu tab `massTreeExterminator` under `landscaping`, titled by the text
  `construction_tab_massTreeExterminator`, with `store_massTreeExterminator.dds` as its icon, and the one store item
  `massTreeExterminatorTool.xml`.

## Store item
- **PKG-010** The store item is a `simplePlaceable` named by the text `shopItem_massTreeExterminatorTool`, with the
  image `store_massTreeExterminator.dds`, price 0, daily upkeep 0, not sellable and shown in the store.
- **PKG-011** Its brush is `FS25_MassTreeExterminator.massTreeExterminator` (TOOL-001) in the category `landscaping`,
  tab `massTreeExterminator`.

## Texts and files
- **PKG-020** Every text the scripts and XML files use is in the English and the German translation, and both have
  the same texts.
- **PKG-021** Every file the mod loads ships with it: the three scripts in modDesc, the brush script, the store item,
  the icon, the store image and both translations.

## Numbers in the docs
- **PKG-030** The English and German descriptions state a price of $0 / 0 € and no monthly upkeep, as the store item
  has (PKG-010).
- **PKG-031** The README states the fallback fee of 250 per tree (FEE-006), at most 1000 m per side (AREA-010) and a
  2 m resolution for bushes (BUSH-011), as the script has them.
