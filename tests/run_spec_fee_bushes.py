"""Spec tests: the tree and bush fee (docs/specs/fee.md, FEE) and the bush layers (docs/specs/bushes.md, BUSH).

Usage: python tests/run_spec_fee_bushes.py
"""
import sys

from spec_harness import check, load, log_lines, lua_list, near, raises, run_tests, test, world

NO_GETTER = "ConstructionBrushDestruct.getTreeRemovalPrice = nil"


def mark(MTE, x0=0, z0=0, x1=150, z1=50):
    MTE.clearSelection()
    MTE.addCorner(x0, 100, z0)
    MTE.addCorner(x1, 100, z1)
    return MTE.preview


# ------------------------------------------------------------------------------------------------- FEE: sources
@test
def fee_source_decided_once_per_map():
    lua = load()
    g = lua.globals()
    world(lua)
    MTE = g.MassTreeExterminator
    check(MTE.fee is None, "FEE-001 not decided before a count")
    mark(MTE)
    check(MTE.fee.kind == "method" and MTE.fee.sample == 100, "FEE-001 decided with the first own tree (price 100)")
    lua.execute(NO_GETTER + "; ConstructionBrushDestruct.TREE_REMOVAL_PRICE = 300")
    p = mark(MTE)
    check(MTE.fee.kind == "method" and near(p.treeCost, 350), "FEE-001 kept: the getter found first is still used")
    MTE.loadMap(MTE, "again")
    world(lua)
    p = mark(MTE)
    check(MTE.fee.kind == "constant" and near(p.treeCost, 6 * 300) and len(lua_list(p.trees)) == 6,
          f"FEE-001 decided again after a map load (the world now has 6 own trees): {MTE.fee.kind} {p.treeCost}")


HOVER_FORMAT = r"""
    function ConstructionBrushDestruct:visualizeTreeMouseOver(tree)
        HOVERS = HOVERS or {}
        HOVERS[#HOVERS+1] = tree == nil and "nil" or tree
        if tree ~= nil and TREES[tree] ~= nil then
            g_i18n:formatMoney(0)                         -- not a valid fee: skipped
            local s = g_i18n:formatMoney(-TREES[tree].price * 3)
            self.cursor:setMessage("$ 1")                 -- a message counts only without a formatted amount
        end
    end
"""


@test
def hover_price_from_format_money():
    lua = load()
    g = lua.globals()
    lua.execute(NO_GETTER + HOVER_FORMAT + "ORIGINAL_FORMAT = g_i18n.formatMoney")
    world(lua)
    MTE = g.MassTreeExterminator
    p = mark(MTE)
    check(MTE.fee.kind == "hover" and near(p.treeCost, 3 * 350), f"FEE-002 the first valid formatted amount: {p.treeCost}")
    check(MTE.probeBrush.isActive is False and MTE.probeBrush.cursor.isProbeCursor,
          "FEE-002 the probe brush is never activated and has the mod's own cursor")
    hovers = lua_list(g.HOVERS)
    check(hovers[-1] == "nil" and hovers.count("nil") == len(hovers) // 2, f"FEE-003 every hover is followed by hovering nothing: {hovers}")
    check(lua.eval("g_i18n.formatMoney == ORIGINAL_FORMAT"), "FEE-003 formatMoney is back as it was")


@test
def hover_price_through_the_brush_type_manager():
    lua = load(pre=r"""
        local cls = ConstructionBrushDestruct
        ConstructionBrushDestruct = nil
        g_constructionBrushTypeManager.getClassObjectByTypeName = function(_, name) if name == "destruct" then return cls end end
        cls.getTreeRemovalPrice = nil
        function cls:visualizeTreeMouseOver(tree)
            if tree ~= nil then self.cursor:setMessage(string.format("$ %d", TREES[tree].price + 1)) end
        end
    """)
    g = lua.globals()
    world(lua)
    MTE = g.MassTreeExterminator
    p = mark(MTE)
    check(MTE.fee.kind == "hover" and near(p.treeCost, 353),
          f"FEE-002 the demolition brush from the brush type manager, price read from the cursor message: {p.treeCost}")


@test
def fee_function_names():
    lua = load()
    g = lua.globals()
    lua.execute(NO_GETTER + r"""
        function ConstructionBrushDestruct:getDemolishCost(tree) return 7 end      -- not tree-named: brush only
        function ConstructionBrushDestruct:treePrice(tree) return 1 end            -- no get/calc/compute
        function ConstructionBrushDestruct:getTreeName(tree) return 1 end          -- no fee word
        g_treePlantManager.computeTreeCharge = function(self, tree) return TREES[tree].price + 5 end
        g_treePlantManager.getPriceOfSomething = function() return 3 end          -- not tree-named, not the brush
        g_splitShapeManager = {calcTreeFee = function(self, tree) return 9 end}
    """)
    world(lua)
    MTE = g.MassTreeExterminator
    labels = [c.label for c in lua_list(MTE.findFeeMethods())]
    check(labels == ["g_treePlantManager:computeTreeCharge", "g_splitShapeManager:calcTreeFee", "ConstructionBrushDestruct:getDemolishCost"],
          f"FEE-004 tree-named getters first, other price getters only from the brush: {labels}")
    p = mark(MTE)
    check(MTE.fee.label == "g_treePlantManager:computeTreeCharge" and near(p.treeCost, 350 + 15),
          f"FEE-004 the first candidate prices every tree with the tree: {p.treeCost}")
    lua.execute("g_treePlantManager.computeTreeCharge = nil; g_splitShapeManager = nil")
    MTE.loadMap(MTE, "again")
    p = mark(MTE)
    check(MTE.fee.label == "ConstructionBrushDestruct:getDemolishCost" and near(p.treeCost, 7 * 3),
          f"FEE-004 without tree-named getters the brush's price getter: {MTE.fee.label}")


@test
def fee_constants():
    lua = load()
    g = lua.globals()
    lua.execute(NO_GETTER + "; Landscaping.TREE_REMOVAL_COST = 0; EconomyManager = {TREE_FEE = 77, TREE_COUNT = 5, FEE = 9}")
    world(lua)
    MTE = g.MassTreeExterminator
    p = mark(MTE)
    check(MTE.fee.kind == "constant" and MTE.fee.label == "EconomyManager.TREE_FEE" and near(p.treeCost, 3 * 77),
          f"FEE-005 a positive tree fee constant, the same for every tree: {MTE.fee.label} {p.treeCost}")
    lua.execute("TreePlantManager = {TREE_PRICE = 5}")
    MTE.loadMap(MTE, "again")
    mark(MTE)
    check(MTE.fee.label == "TreePlantManager.TREE_PRICE", f"FEE-005 TreePlantManager before EconomyManager: {MTE.fee.label}")
    lua.execute("ConstructionBrushDestruct.TREE_CHARGE = 11")
    MTE.loadMap(MTE, "again")
    mark(MTE)
    check(MTE.fee.label == "ConstructionBrushDestruct.TREE_CHARGE", f"FEE-005 the demolition brush first: {MTE.fee.label}")


@test
def fallback_250_per_tree():
    lua = load()
    g = lua.globals()
    lua.execute("ConstructionBrushDestruct = nil")
    world(lua)
    MTE = g.MassTreeExterminator
    p = mark(MTE)
    check(MTE.FALLBACK_TREE_FEE == 250 and MTE.fee.kind == "fallback" and near(p.treeCost, 750), f"FEE-006 250 per tree: {p.treeCost}")
    check(MTE.isFeeEstimated(), "FEE-006 the fallback is an estimate")
    lines = log_lines(lua)
    check(any(line.startswith("W ") and "tree fee was not found" in line for line in lines), "FEE-006 the log warns")
    check(any("fee getter candidates: none" in line for line in lines) and any("bush fee per m2:" in line for line in lines),
          "FEE-006 the mteInfo details are written")


@test
def valid_fees():
    lua = load()
    g = lua.globals()
    MTE = g.MassTreeExterminator
    shape = lua.eval("addTree(1, 1)")
    nan = float("nan")
    for value, ok in ((1, True), (9999999, True), (0.5, True), (0, False), (-5, False), (nan, False), (1e7, False),
                      ("100", False), (None, False)):
        g.VALUE = value
        got = MTE.callFeeMethod(lua.eval("{label = 'x', fn = function() return VALUE end, selfObj = {}}"), shape)
        check((got == value) if ok else (got is None), f"FEE-007 {value!r} valid: {ok}, got {got!r}")


@test
def a_tree_without_a_valid_price_costs_the_first_trees():
    lua = load()
    g = lua.globals()
    lua.execute("g_server = {}")
    w = world(lua)
    lua.execute(f"TREES[{w.own2}].price = 0")
    MTE = g.MassTreeExterminator
    p = mark(MTE)
    fees = {t.shape: t.fee for t in lua_list(p.trees)}
    check(fees[w.own2] == 100 and near(p.treeCost, 330), f"FEE-008 getter: the tree without a price costs the first tree's 100: {fees}")
    lua = load()
    g = lua.globals()
    lua.execute(NO_GETTER + r"""
        function ConstructionBrushDestruct:visualizeTreeMouseOver(tree)
            if tree ~= nil and TREES[tree].price > 0 then self.cursor:setMessage("$ " .. TREES[tree].price) end
        end
    """)
    w = world(lua)
    lua.execute(f"TREES[{w.own3}].price = 0")
    MTE = g.MassTreeExterminator
    p = mark(MTE)
    check(MTE.fee.kind == "hover" and near(p.treeCost, 320), f"FEE-008 hover: the tree without a price costs the first tree's 100: {p.treeCost}")


@test
def money_text_amounts():
    lua = load()
    MTE = lua.globals().MassTreeExterminator
    for text, value in (("1 818 €", 1818), ("1 818 €", 1818), ("Price 12 and 34", 12), ("", None),
                        ("$ 1,234.567", 1234567)):
        got = MTE.parseMoneyText(text)
        check(got == value, f"FEE-010 parseMoneyText({text!r}) = {got}, expected {value}")
    check(MTE.parseMoneyText(None) is None and MTE.parseMoneyText(5) is None, "FEE-010 not a text: no amount")


@test
def errors_warn_once():
    lua = load()
    g = lua.globals()
    lua.execute("g_server = {}; function ConstructionBrushDestruct:visualizeTreeMouseOver(tree) if tree ~= nil then error('hover broke') end end")
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    check(raises(lambda: MTE.addCorner(150, 100, 50), "hover broke"), "FEE-020 the error is not hidden")
    for _ in range(3):
        MTE.refreshPreview()
    warnings = [line for line in log_lines(lua) if "hover price raised an error" in line]
    check(len(warnings) == 1 and MTE.hoverFailed, f"FEE-020 warned once, hover price never used again: {len(warnings)}")
    check(MTE.priceByHover(MTE.preview.trees[1].shape, False) is None, "FEE-020 the hover price is not asked again")

    lua = load()
    g = lua.globals()
    lua.execute("g_server = {}; CALLS = 0; function ConstructionBrushDestruct:getTreeRemovalPrice(tree) CALLS = CALLS + 1; error('getter broke') end")
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    check(raises(lambda: MTE.addCorner(150, 100, 50), "getter broke"), "FEE-021 the error is not hidden")
    for _ in range(3):
        MTE.refreshPreview()
    warnings = [line for line in log_lines(lua) if "raised an error (see above), not used" in line]
    check(len(warnings) == 1 and g.CALLS == 1, f"FEE-021 warned once, never called again: {len(warnings)} warnings, {g.CALLS} calls")
    check(MTE.fee.kind == "fallback", f"FEE-021 the next source is used: {MTE.fee.kind}")


# ------------------------------------------------------------------------------------------------- FEE: bushes
@test
def bush_rate():
    lua = load()
    g = lua.globals()
    MTE = g.MassTreeExterminator
    rate, source = MTE.getBushFeePerM2()
    check(rate == 2 and source == "Landscaping.PAINT_BASE_COST_PER_M2", "FEE-030 the paint rate")
    lua.execute("Landscaping = {PAINT_BASE_COST_PER_M2 = 0, FOLIAGE_BASE_COST_PER_M2 = 3}")
    rate, source = MTE.getBushFeePerM2()
    check(rate == 3 and source == "Landscaping.FOLIAGE_BASE_COST_PER_M2", "FEE-030 else the foliage rate")
    lua.execute("Landscaping = nil")
    rate, source = MTE.getBushFeePerM2()
    check(rate == 0.5 and source == "fallback", "FEE-030 else 0.5")
    lua.execute("addBushes(10, 10, 15, 15, 0.5); addTree(30, 30, {price = 40})")
    p = mark(MTE, 0, 0, 50, 50)
    check(near(p.cost, 40 + 25 * 0.5) and near(p.bushCost, 12.5), f"FEE-031 trees plus m2 times the rate: {p.cost}")


# ------------------------------------------------------------------------------------------------- BUSH: layers
LAYER_WORLD = r"""
    ASKED = {}
    LAYER_IDS = {decoBush = 77, decoBushUS = 77, DecoBushTall = 78, decoBushDeep3 = 79, decoBushDeep4 = 80, myDecoBush = 81}
    function getTerrainDataPlaneByName(terrain, name) ASKED[#ASKED+1] = name; return LAYER_IDS[name] or 0 end
"""
FOLIAGE = """g_currentMission.foliageSystem = {
    paintable = {{layerName = "meadow"}, {layerName = "DecoBushTall"}, {layerName = "myDecoBush"}},
    a = {b = {c = {name = "decoBushDeep3", d = {name = "decoBushDeep4"}}}},
}"""


@test
def bush_layer_names():
    lua = load(pre=LAYER_WORLD, post=FOLIAGE)
    g = lua.globals()
    MTE = g.MassTreeExterminator
    MTE.bushLayers = None
    layers = [layer.name for layer in lua_list(MTE.getBushLayers())]
    asked = lua_list(g.ASKED)
    check(asked[:4] == ["decoBush", "decoBushUS", "decoBushEU", "decoBushAS"], f"BUSH-001 the four base layers: {asked}")
    check("DecoBushTall" in asked and "decoBushDeep3" in asked, f"BUSH-001 deco...bush names in the foliage system: {asked}")
    check("decoBushDeep4" not in asked, "BUSH-001 not deeper than 3 levels")
    check("myDecoBush" not in asked and "meadow" not in asked, "BUSH-001 only names that start with deco and contain bush")
    check(layers == ["decoBush", "DecoBushTall", "decoBushDeep3"], f"BUSH-001 each layer id once, missing layers skipped: {layers}")


@test
def bush_pixel_area_and_channels():
    lua = load(pre=r"""
        function getDensityMapSize(id) return 1024 end
        function getTerrainDetailNumChannels(id) return 8 end
        DensityMapModifier.new = function(id, first, num, terrain)
            MOD_ARGS = {id, first, num, terrain}
            return setmetatable({}, DensityMapModifier)
        end
    """)
    g = lua.globals()
    MTE = g.MassTreeExterminator
    layer = MTE.getBushLayers()[1]
    check(near(layer.pixelArea, 4) and layer.numChannels == 8, f"BUSH-002 (2048 / 1024)^2 = 4 m2, 8 channels: {layer.pixelArea}")
    lua.execute("addBushes(10, 10, 15, 15, 0.5)")    # 100 pixels
    p = mark(MTE, 0, 0, 50, 50)
    check(near(p.bushM2, 400), f"BUSH-010 m2 = pixels x pixel area: {p.bushM2}")
    check(lua_list(g.MOD_ARGS) == [77, 0, 8, 1], f"BUSH-010 a modifier over all channels: {lua_list(g.MOD_ARGS)}")

    lua = load(pre="getDensityMapSize = nil; function getTerrainDetailNumChannels() return 0 end", post="g_currentMission.terrainSize = nil")
    layer = lua.globals().MassTreeExterminator.getBushLayers()[1]
    check(near(layer.pixelArea, 0.25) and layer.numChannels == 4, "BUSH-002 0.25 m2 and 4 channels when unknown")
    lua = load(post="g_currentMission.terrainSize = nil")
    layer = lua.globals().MassTreeExterminator.getBushLayers()[1]
    check(near(layer.pixelArea, 0.25), f"BUSH-002 terrain size 2048 when the mission has none: {layer.pixelArea}")
    lua = load(pre="function getDensityMapSize() return 2048 end", post="g_currentMission.terrainSize = 4096")
    layer = lua.globals().MassTreeExterminator.getBushLayers()[1]
    check(near(layer.pixelArea, 4), f"BUSH-002 the mission's terrain size: {layer.pixelArea}")


@test
def bush_layers_once_per_map():
    lua = load(pre=LAYER_WORLD)
    g = lua.globals()
    MTE = g.MassTreeExterminator
    MTE.getBushLayers()
    n = lua.eval("#ASKED")
    MTE.getBushLayers()
    lua.execute("addBushes(10, 10, 11, 11, 0.5)")
    mark(MTE, 0, 0, 50, 50)
    check(lua.eval("#ASKED") == n, "BUSH-003 looked up once")
    check(any("bush layers: decoBush (0.25 m2/pixel)" in line for line in log_lines(lua)), "BUSH-003 logged")
    MTE.loadMap(MTE, "again")
    MTE.getBushLayers()
    check(lua.eval("#ASKED") == 2 * n, "BUSH-003 looked up again on the next map")

    lua = load(pre="function getTerrainDataPlaneByName() return 0 end")
    check(len(lua.globals().MassTreeExterminator.getBushLayers()) == 0, "BUSH-003 a map without bush layers")
    check(any("no bush foliage layers on this map" in line for line in log_lines(lua)), "BUSH-003 logged as none")

    lua = load(pre="g_terrainNode = nil")
    MTE = lua.globals().MassTreeExterminator
    check(len(MTE.getBushLayers()) == 0 and MTE.bushLayers is None, "BUSH-003 without a terrain: none (asked again later)")


# ------------------------------------------------------------------------------------------------- BUSH: counting
@test
def own_land_strips():
    lua = load(pre=r"""
        STRIPS = {}
        local set = DensityMapModifier.setParallelogramWorldCoords
        function DensityMapModifier:setParallelogramWorldCoords(sx, sz, wx, wz, hx, hz, t)
            STRIPS[#STRIPS+1] = string.format("%g,%g-%g,%g", sx, sz, wx, hz)
            return set(self, sx, sz, wx, wz, hx, hz, t)
        end
        g_farmlandManager = {getOwnerIdAtWorldPosition = function(_, x, z) if x < 3 or x > 7 then return 1 end return 2 end}
    """)
    g = lua.globals()
    MTE = g.MassTreeExterminator
    check(MTE.CELL == 2, "BUSH-011 2 m cells")
    MTE.bushesInRect(lua.eval("{0, 0, 10, 3}"), 1, False)
    strips = lua_list(g.STRIPS)
    check(strips == ["0,0-2,2", "8,0-10,2", "0,2-2,3", "8,2-10,3"],
          f"BUSH-011 cells with centers 1 and 9 are own land, 3, 5 and 7 not; rows of 2 m and the rest: {strips}")
    lua.execute("STRIPS = {}; g_farmlandManager = {getOwnerIdAtWorldPosition = function(_, x, z) if x < 5 then return 1 end return 2 end}")
    MTE.bushesInRect(lua.eval("{0, 0, 5, 2}"), 1, False)
    check(lua_list(g.STRIPS) == ["0,0-5,2"], f"BUSH-011 own cells next to each other are one strip: {lua_list(g.STRIPS)}")


@test
def no_density_map_modifier():
    lua = load(pre="DensityMapModifier = nil")
    g = lua.globals()
    lua.execute("addBushes(10, 10, 15, 15, 0.5)")
    MTE = g.MassTreeExterminator
    p = mark(MTE, 0, 0, 50, 50)
    mark(MTE, 0, 0, 50, 50)
    warnings = [line for line in log_lines(lua) if line.startswith("W ") and "no DensityMapModifier for decoBush" in line]
    check(p.bushM2 == 0 and len(warnings) == 1, f"BUSH-013 0 m2, warned once: {p.bushM2} {len(warnings)}")


@test
def bush_removal_on_by_default():
    lua = load()
    g = lua.globals()
    lua.execute("g_server = {}")
    MTE = g.MassTreeExterminator
    check(MTE.removeBushes is True, "BUSH-014 on when a game starts")
    lua.execute("addBushes(10, 10, 15, 15, 0.5)")
    MTE.serverRemove(lua.eval("{farmId = 1, rect = {0, 0, 50, 50}, bushes = false}"), None)
    check(lua.eval("bushCount()") == 100 and len(g.MONEY) == 0 and MTE.lastMessage.text.startswith("Nothing"),
          "BUSH-014 a request with bushes off: not cleared, not charged")


@test
def probe_cursor_answers():
    lua = load()
    g = lua.globals()
    MTE = g.MassTreeExterminator
    shape = lua.eval("addTree(12, 34)")
    lua.execute("PROBE = MassTreeExterminator.makeProbeCursor()")
    ask = lua.eval("function(name) return PROBE[name](PROBE) end")
    check(ask("getHitNode") is None, "FEE-004 no tree being priced: the cursor hits nothing")
    MTE.probeShape = shape
    check(ask("getHitNode") == shape and ask("getHitTree") == shape, "FEE-004 every getHit query answers with the tree")
    check(ask("getHitPlaceable") is None and ask("getHitPlaceableId") is None, "FEE-004 placeable queries get nothing")
    check(tuple(ask("getPosition")) == (12, 100, 34) and tuple(ask("getHitTerrainPosition")) == (12, 100, 34),
          "FEE-004 position queries answer with the tree's position")
    check(ask("isActive") is None, "FEE-004 other queries get nothing")


@test
def fee_source_logged_once():
    lua = load()
    g = lua.globals()
    world(lua)
    MTE = g.MassTreeExterminator
    mark(MTE)
    mark(MTE)
    lines = [line for line in log_lines(lua) if "tree fee from the game" in line]
    check(lines == ["I [MassTreeExterminator] tree fee from the game: ConstructionBrushDestruct:getTreeRemovalPrice (100 for the first tree)"],
          f"FEE-040 a fee function with its name and the first tree's price, once: {lines}")

    lua = load()
    g = lua.globals()
    lua.execute(NO_GETTER + "; EconomyManager = {TREE_FEE = 77}")
    world(lua)
    mark(g.MassTreeExterminator)
    check(any(line == "I [MassTreeExterminator] tree fee from the game: EconomyManager.TREE_FEE = 77 per tree" for line in log_lines(lua)),
          "FEE-040 a constant with its name and value")

    lua = load()
    g = lua.globals()
    lua.execute(NO_GETTER + r"""
        function ConstructionBrushDestruct:visualizeTreeMouseOver(tree)
            if tree ~= nil then self.cursor:setMessage("$ " .. TREES[tree].price) end
        end
    """)
    world(lua)
    MTE = g.MassTreeExterminator
    mark(MTE)
    mark(MTE)
    lines = log_lines(lua)
    fee_lines = [line for line in lines if "tree fee from the game's bulldozer" in line]
    probes = [line for line in lines if "hover price probe:" in line]
    check(len(fee_lines) == 1 and "tree fee from the game's bulldozer: 100 for the first tree" in fee_lines[0],
          f"FEE-040 the hover price with the first tree's price, once: {fee_lines}")
    check(len(probes) == 1 and "cursor:setMessage($ 100)" in probes[0],
          f"FEE-040 the first hover logs what the brush did, later hovers nothing: {len(probes)}")


@test
def first_fee_function_with_a_valid_fee():
    lua = load()
    g = lua.globals()
    lua.execute(r"""
        function ConstructionBrushDestruct:getTreeRemovalPrice(tree) return 0 end   -- first candidate, no valid fee
        g_treePlantManager.getTreeCost = function(self, tree) return TREES[tree].price * 2 end
    """)
    world(lua)
    MTE = g.MassTreeExterminator
    p = mark(MTE)
    check(MTE.fee.label == "g_treePlantManager:getTreeCost" and near(p.treeCost, 700),
          f"FEE-004 a candidate without a valid fee for the tree is passed over: {MTE.fee.label} {p.treeCost}")


if __name__ == "__main__":
    sys.exit(run_tests())
