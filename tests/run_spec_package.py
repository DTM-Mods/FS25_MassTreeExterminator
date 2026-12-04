"""Spec tests: what the mod ships and declares (docs/specs/package.md, PKG): modDesc.xml, the store item, the
translations and the numbers the description and README state. Parses the shipped XML with ElementTree.

Usage: python tests/run_spec_package.py
"""
import importlib.util
import re
import sys
import xml.etree.ElementTree as ET

from spec_harness import MOD_DIR, check, load, run_tests, test

MODDESC = ET.parse(MOD_DIR / "modDesc.xml").getroot()
STORE = ET.parse(MOD_DIR / "massTreeExterminatorTool.xml").getroot()


@test
def moddesc_basics():
    check(MODDESC.findtext("title/en") == "Mass Tree Exterminator", "PKG-001 English title")
    check(MODDESC.findtext("iconFilename") == "icon_massTreeExterminator.dds", "PKG-001 icon")
    check(MODDESC.find("multiplayer").get("supported") == "true", "PKG-001 multiplayer supported")
    check(MODDESC.find("l10n").get("filenamePrefix") == "translations/translation", "PKG-001 texts from translations/translation_*.xml")
    scripts = [e.get("filename") for e in MODDESC.findall("extraSourceFiles/sourceFile")]
    check(scripts == ["scripts/events/MassTreeExterminatorRemoveEvent.lua", "scripts/events/MassTreeExterminatorResultEvent.lua",
                      "scripts/MassTreeExterminator.lua"], f"PKG-001 the three scripts in order: {scripts}")


@test
def construction_tab_and_store_item():
    tabs = MODDESC.findall("constructionCategories/tab")
    check(len(tabs) == 1, "PKG-002 one construction tab")
    tab = tabs[0]
    check(tab.get("categoryName") == "landscaping" and tab.get("name") == "massTreeExterminator"
          and tab.get("title") == "$l10n_construction_tab_massTreeExterminator" and tab.get("iconFilename") == "store_massTreeExterminator.dds",
          f"PKG-002 tab under landscaping, its title and icon: {tab.attrib}")
    items = [e.get("xmlFilename") for e in MODDESC.findall("storeItems/storeItem")]
    check(items == ["massTreeExterminatorTool.xml"], f"PKG-002 one store item: {items}")


@test
def store_item_data():
    sd = STORE.find("storeData")
    check(STORE.get("type") == "simplePlaceable", "PKG-010 a simplePlaceable")
    check(sd.findtext("name") == "$l10n_shopItem_massTreeExterminatorTool" and sd.findtext("image") == "store_massTreeExterminator.dds",
          "PKG-010 name and image")
    check(sd.findtext("price") == "0" and sd.findtext("dailyUpkeep") == "0", "PKG-010 price 0, daily upkeep 0")
    check(sd.findtext("canBeSold") == "false" and sd.findtext("showInStore") == "true", "PKG-010 not sellable, shown in the store")
    brush = sd.find("brush")
    check(brush.findtext("type") == "FS25_MassTreeExterminator.massTreeExterminator" and brush.findtext("category") == "landscaping"
          and brush.findtext("tab") == "massTreeExterminator", "PKG-011 the brush, its category and tab")
    lua = load()
    g = lua.globals()
    mod_name = lua.eval("g_currentModName")
    check(brush.findtext("type") == f"{mod_name}.{next(iter(g.BRUSH_TYPES))}", "PKG-011 the brush type is the one the script registers")


def load_check_l10n():
    spec = importlib.util.spec_from_file_location("check_l10n", MOD_DIR / "tools" / "check_l10n.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@test
def translations_complete():
    module = load_check_l10n()
    en = module.keys(MOD_DIR / "translations" / "translation_en.xml")
    de = module.keys(MOD_DIR / "translations" / "translation_de.xml")
    lua = "".join(p.read_text(encoding="utf-8") for p in (MOD_DIR / "scripts").rglob("*.lua"))
    xml = (MOD_DIR / "modDesc.xml").read_text(encoding="utf-8") + (MOD_DIR / "massTreeExterminatorTool.xml").read_text(encoding="utf-8")
    used = set(re.findall(r'"(mte_\w+)"', lua)) | set(re.findall(r"\$l10n_(\w+)", xml))
    check(len(used) >= 20, f"found the texts the mod uses: {len(used)}")
    check(not (used - en), f"PKG-020 every used text in English: missing {sorted(used - en)}")
    check(not (used - de), f"PKG-020 every used text in German: missing {sorted(used - de)}")
    check(en == de, f"PKG-020 English and German have the same texts: {sorted(en ^ de)}")
    check(module.main() == 0, "PKG-020 tools/check_l10n.py passes")


@test
def loaded_files_ship():
    files = [e.get("filename") for e in MODDESC.findall("extraSourceFiles/sourceFile")]
    files += ["scripts/ConstructionBrushMassTreeExterminator.lua", "massTreeExterminatorTool.xml", MODDESC.findtext("iconFilename"),
              STORE.findtext("storeData/image"), "translations/translation_en.xml", "translations/translation_de.xml"]
    lua = load()
    registered = lua.globals().BRUSH_TYPES.massTreeExterminator.filename.replace("MODDIR/", "")
    files.append(registered)
    missing = [f for f in files if not (MOD_DIR / f).is_file()]
    check(not missing, f"PKG-021 every loaded file is there: missing {missing}")


@test
def numbers_in_the_descriptions():
    en, de = MODDESC.findtext("description/en"), MODDESC.findtext("description/de")
    check("Price: $0" in en and "Monthly upkeep: none" in en, "PKG-030 English: $0, no upkeep")
    check("Preis: 0 €" in de and "Monatliche Unterhaltskosten: keine" in de, "PKG-030 German: 0 €, keine Unterhaltskosten")
    check(STORE.findtext("storeData/price") == "0" and STORE.findtext("storeData/dailyUpkeep") == "0", "PKG-030 as the store item has")


@test
def numbers_in_the_readme():
    readme = (MOD_DIR / "README.md").read_text(encoding="utf-8")
    MTE = load().globals().MassTreeExterminator
    check("charges 250 per tree" in readme and "last resort is 250 per tree" in readme and MTE.FALLBACK_TREE_FEE == 250,
          "PKG-031 the fallback fee of 250 per tree")
    check("At most 1000 m per side" in readme and MTE.MAX_SIDE == 1000, "PKG-031 at most 1000 m per side")
    check("(2 m resolution)" in readme and MTE.CELL == 2, "PKG-031 2 m resolution for bushes")


@test
def moddesc_version_and_author():
    check(MODDESC.get("descVersion") == "116", f"PKG-003 descVersion 116: {MODDESC.get('descVersion')}")
    check("descVersion 116" in (MOD_DIR / "PATCH_NOTES.md").read_text(encoding="utf-8"), "PKG-003 as PATCH_NOTES states")
    check(MODDESC.findtext("author") == "DTM Mods, Fennell", "PKG-003 the author")


@test
def version_in_the_docs():
    version = MODDESC.findtext("version")
    check(re.fullmatch(r"\d+\.\d+\.\d+\.\d+", version or "") is not None, f"PKG-032 modDesc version: {version}")
    modhub = (MOD_DIR / "modhub" / "README.md").read_text(encoding="utf-8")
    boxes = re.search(r"\| Version \| ((?:`\d+` ?)+)\|", modhub)
    shown = ".".join(re.findall(r"`(\d+)`", boxes.group(1))) if boxes else None
    check(shown == version, f"PKG-032 modhub/README.md gives the modDesc version: {shown} vs {version}")
    notes = (MOD_DIR / "PATCH_NOTES.md").read_text(encoding="utf-8")
    check(re.search(rf"^## {re.escape(version)}$", notes, re.M) is not None, f"PKG-032 PATCH_NOTES.md has a section for {version}")
    readme = (MOD_DIR / "README.md").read_text(encoding="utf-8")
    check(re.search(rf"^### {re.escape(version)}$", readme, re.M) is not None, f"PKG-032 the README's patch notes have a section for {version}")
    for lang in ("en", "de"):
        check(f"Changelog {version}:" in MODDESC.findtext(f"description/{lang}"), f"PKG-032 the {lang} description has the changelog for {version}")


@test
def store_item_other_data():
    sd = STORE.find("storeData")
    check(sd.findtext("brand") == "NONE" and sd.findtext("species") == "PLACEABLE" and sd.findtext("category") == "placeableMisc",
          f"PKG-012 brand, species, category: {sd.findtext('brand')} {sd.findtext('species')} {sd.findtext('category')}")
    check(sd.findtext("lifetime") == "1000", f"PKG-012 lifetime 1000: {sd.findtext('lifetime')}")
    check([f.text for f in sd.findall("functions/function")] == ["$l10n_function_massTreeExterminatorTool"], "PKG-012 the function text")
    base = STORE.find("base")
    check(base.findtext("filename") == "$data/shared/assets/constructionCursorSimple.i3d"
          and base.findtext("canBeRenamed") == "false" and base.findtext("boughtWithFarmland") == "false",
          "PKG-012 the game's cursor i3d as base, not renamable, not bought with farmland")
    check(STORE.find(".//i3dMappings") is None and not any(MOD_DIR.rglob("*.i3d")),
          "PKG-012 no i3d of its own, no i3dMappings")


if __name__ == "__main__":
    sys.exit(run_tests())
