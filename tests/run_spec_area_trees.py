"""Spec tests: marking an area (docs/specs/area.md, AREA) and the trees in it (docs/specs/trees.md, TREE).

Usage: python tests/run_spec_area_trees.py
"""
import sys

from spec_harness import check, load, log_lines, lua_list, near, run_tests, test, world


# ------------------------------------------------------------------------------------------------- AREA: corners
@test
def corners_make_a_normalized_area():
    lua = load()
    g = lua.globals()
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(150, 100, 50)
    check(len(MTE.corners) == 1 and MTE.corners[1][1] == 150 and MTE.corners[1][3] == 50 and MTE.rect is None
          and MTE.preview is None, "AREA-001 the first corner is kept at its position, no area yet")
    MTE.addCorner(0, 100, 0)
    r = MTE.rect
    check((r[1], r[2], r[3], r[4]) == (0, 0, 150, 50), f"AREA-002 smaller values first: {[r[i] for i in range(1, 5)]}")
    check(MTE.preview is not None and len(MTE.preview.trees) == 3, "AREA-002 the area is counted right away")
    MTE.addCorner(20, 100, 30)
    check(len(MTE.corners) == 1 and MTE.corners[1][1] == 20 and MTE.rect is None and MTE.preview is None,
          "AREA-003 a third corner starts a new area with it as the first corner")
    MTE.addCorner(10, 100, 5)
    r = MTE.rect
    check((r[1], r[2], r[3], r[4]) == (10, 5, 20, 30), "AREA-002 the new area is made of the new corners")


@test
def removing_and_clearing_corners():
    lua = load()
    g = lua.globals()
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.removeLastCorner()
    check(len(MTE.corners) == 0 and MTE.rect is None, "AREA-004 without a corner nothing changes")
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    MTE.removeLastCorner()
    check(len(MTE.corners) == 1 and MTE.corners[1][1] == 0 and MTE.rect is None and MTE.preview is None,
          "AREA-004 the last corner, the area and its counts are dropped")
    MTE.addCorner(150, 100, 50)
    MTE.clearSelection()
    check(len(MTE.corners) == 0 and MTE.rect is None and MTE.preview is None, "AREA-005 clearing drops everything")


@test
def corners_that_are_not_finite_make_no_area():
    lua = load()
    g = lua.globals()
    MTE = g.MassTreeExterminator
    nan, inf = float("nan"), float("inf")
    check(MTE.makeRect(0, 0, 10, 10) is not None, "AREA-006 finite corners make an area")
    for bad in ((nan, 0, 1, 1), (0, nan, 1, 1), (0, 0, inf, 1), (0, 0, 1, -inf), ("0", 0, 1, 1), (0, 0, 1, "1")):
        check(MTE.makeRect(*bad) is None, f"AREA-006 no area for {bad}")
    MTE.addCorner(nan, 100, 0)
    MTE.addCorner(10, 100, 10)
    check(MTE.rect is None, "AREA-006 a NaN corner makes no area")


# ------------------------------------------------------------------------------------------------- AREA: size limit
@test
def the_size_limit_is_1000_m_per_side():
    lua = load()
    g = lua.globals()
    world(lua)
    MTE = g.MassTreeExterminator
    check(MTE.MAX_SIDE == 1000, "AREA-010 the limit is 1000 m")
    check(not MTE.isRectTooLarge(lua.eval("{0, 0, 1000, 1000}")), "AREA-010 exactly 1000 m on both sides is allowed")
    check(MTE.isRectTooLarge(lua.eval("{0, 0, 1000.5, 10}")), "AREA-010 x side over 1000 m is too large")
    check(MTE.isRectTooLarge(lua.eval("{0, 0, 10, 1000.5}")), "AREA-010 z side over 1000 m is too large")
    MTE.addCorner(-500, 100, -10)
    MTE.addCorner(500, 100, 60)
    check(not MTE.preview.tooLarge and len(MTE.preview.trees) == 4, "AREA-010 a 1000 m area is counted")
    calls = g.OVERLAP_CALLS
    MTE.clearSelection()
    MTE.addCorner(-500.5, 100, 0)
    MTE.addCorner(500, 100, 50)
    p = MTE.preview
    check(p.tooLarge and len(p.trees) == 0 and len(p.denied) == 0 and p.bushM2 == 0 and p.cost == 0 and p.treeCost == 0
          and p.bushCost == 0, "AREA-011 a too-large area: no trees, 0 m2, cost 0, marked too large")
    check(g.OVERLAP_CALLS == calls, "AREA-011 a too-large area is not searched for trees")
    check(not MTE.hasWork(), "AREA-011 a too-large area has nothing to bulldoze")


# ------------------------------------------------------------------------------------------------- AREA: counting
@test
def counted_for_the_local_farm():
    lua = load()
    g = lua.globals()
    w = world(lua)
    MTE = g.MassTreeExterminator
    check(MTE.getFarmId() == 1, "AREA-020 the local player's farm")
    lua.execute("g_localPlayer = {farmId = 2}")
    check(MTE.getFarmId() == 2, "AREA-020 the local player's farm (2)")
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    own = {t.shape for t in lua_list(MTE.preview.trees)}
    check(own == {w.other}, f"AREA-020 farm 2's trees are its own: {own}")
    check(near(MTE.preview.bushM2, 10), f"AREA-020 farm 2's bushes are counted: {MTE.preview.bushM2}")
    lua.execute("g_localPlayer = nil; g_currentMission.getFarmId = function() return 2 end")
    check(MTE.getFarmId() == 2, "AREA-020 without a local player: the mission's farm")
    lua.execute("g_currentMission.getFarmId = nil")
    check(MTE.getFarmId() == 1, "AREA-020 without either: farm 1")
    lua.execute("MassTreeExterminator.removeBushes = false")
    MTE.refreshPreview()
    check(MTE.preview.bushM2 == 0, "AREA-020 bushes are counted only while bush removal is on")


@test
def the_counts():
    lua = load()
    g = lua.globals()
    w = world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    p = MTE.preview
    check({t.shape for t in lua_list(p.trees)} == {w.own1, w.own2, w.own3}, "AREA-021 the own trees")
    check({t.shape for t in lua_list(p.denied)} == {w.other}, "AREA-021 the trees on other land")
    check(near(p.treeCost, 350) and near(p.bushM2, 25) and near(p.bushCost, 50) and near(p.cost, 400),
          f"AREA-021 tree cost, m2, bush cost, total: {p.treeCost} {p.bushM2} {p.bushCost} {p.cost}")


@test
def counted_again_every_5000_ms():
    lua = load()
    g = lua.globals()
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    lua.execute("addTree(70, 20, {price = 50})")
    MTE.update(MTE, 4999)
    check(len(MTE.preview.trees) == 3, "AREA-022 not counted again before 5000 ms")
    MTE.update(MTE, 1)
    check(len(MTE.preview.trees) == 4, "AREA-022 counted again after 5000 ms")
    lua.execute("addTree(71, 20, {price = 50})")
    MTE.update(MTE, 4999)
    check(len(MTE.preview.trees) == 4, "AREA-022 the timer starts over after a count")
    MTE.update(MTE, 1)
    check(len(MTE.preview.trees) == 5, "AREA-022 and counts again 5000 ms later")


@test
def counted_again_1500_ms_after_a_result():
    lua = load()
    g = lua.globals()
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    MTE.onResult(lua.eval("{reason = 1, numTrees = 0, numDenied = 0, bushM2 = 0, cost = 0}"))
    lua.execute("addTree(70, 20, {price = 50})")
    MTE.update(MTE, 1499)
    check(len(MTE.preview.trees) == 3, "AREA-023 not counted again before 1500 ms")
    MTE.update(MTE, 1)
    check(len(MTE.preview.trees) == 4 and MTE.recountTimer is None, "AREA-023 counted again 1500 ms after the result")


@test
def something_to_bulldoze():
    lua = load()
    g = lua.globals()
    MTE = g.MassTreeExterminator
    lua.execute("addBushes(10, 10, 10.5, 10.5, 0.5)")   # one pixel: 0.25 m2
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(50, 100, 50)
    check(near(MTE.preview.bushM2, 0.25) and not MTE.hasWork(), "AREA-024 0.25 m2 of bushes is not enough")
    lua.execute("addBushes(11, 10, 11.5, 10.5, 0.5)")
    MTE.refreshPreview()
    check(near(MTE.preview.bushM2, 0.5) and MTE.hasWork(), "AREA-024 0.5 m2 of bushes is something to bulldoze")
    lua.execute("BUSH = {}; addTree(5, 5)")
    MTE.refreshPreview()
    check(MTE.preview.bushM2 == 0 and MTE.hasWork(), "AREA-024 one own tree is something to bulldoze")
    MTE.preview = None
    check(not MTE.hasWork(), "AREA-024 an area not counted yet has nothing to bulldoze")


# ------------------------------------------------------------------------------------------------- TREE: which trees
@test
def standing_tree_test():
    lua = load(pre=r"""
        local hasClass = getHasClassId
        function getHasClassId(id, classId)
            if TREES[id] ~= nil and TREES[id].notSplitShape then return false end
            return hasClass(id, classId)
        end
    """)
    g = lua.globals()
    MTE = g.MassTreeExterminator
    t = lua.eval
    standing = t("addTree(1, 1)")
    check(MTE.isStandingTree(standing), "TREE-001 a standing tree counts")
    check(not MTE.isStandingTree(None) and not MTE.isStandingTree(0) and not MTE.isStandingTree(99999),
          "TREE-001 nil, 0 and a missing entity are no tree")
    check(not MTE.isStandingTree(t("addTree(1, 2, {rigid = RigidBodyType.DYNAMIC})")), "TREE-001 a felled log is no tree")
    check(not MTE.isStandingTree(t("addTree(1, 3, {rigid = RigidBodyType.KINEMATIC})")), "TREE-001 only static bodies")
    check(not MTE.isStandingTree(t("addTree(1, 4, {split = true})")), "TREE-001 a stump or cut tree is no tree")
    check(not MTE.isStandingTree(t("addTree(1, 5, {splitType = 0})")), "TREE-001 split type 0 is no tree")
    other = t("addTree(1, 6)")
    lua.execute(f"TREES[{other}].notSplitShape = true")
    check(not MTE.isStandingTree(other), "TREE-001 a shape that is not a mesh split shape is no tree")


@test
def one_overlap_box_over_the_area():
    lua = load(pre=r"""
        local box = overlapBox
        BOXES = {}
        function overlapBox(...)
            BOXES[#BOXES+1] = {...}
            return box(...)
        end
        function getTerrainHeightAtWorldPos(t, x, y, z) return 42 end
    """)
    g = lua.globals()
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 10)
    MTE.addCorner(150, 100, 50)
    check(lua.eval("#BOXES") == 1, "TREE-002 one overlapBox per count")
    a = lua_list(g.BOXES[1])
    check(a[0:9] == [75, 42, 30, 0, 0, 0, 75, 500, 20], f"TREE-002 center at terrain height, half sizes, 500 m: {a[0:9]}")
    check(a[9] == "onTreeOverlap" and a[11] == lua.eval("CollisionFlag.TREE") and a[12:16] == [False, False, True, False],
          f"TREE-002 tree collision flag, statics only: {a[9:16]}")
    MTE.clearSelection()
    MTE.addCorner(5, 100, 5)
    MTE.addCorner(5, 100, 5)
    a = lua_list(g.BOXES[2])
    check(near(a[6], 0.1) and near(a[8], 0.1), f"TREE-002 at least 0.1 m: {a[6]} {a[8]}")


@test
def trunk_in_the_area_counts_once():
    lua = load(pre=r"""
        local box = overlapBox
        function overlapBox(cx, cy, cz, rx, ry, rz, ex, ey, ez, cbName, target, ...)
            box(cx, cy, cz, rx, ry, rz, ex, ey, ez, cbName, target, ...)
            return box(cx, cy, cz, rx, ry, rz, ex, ey, ez, cbName, target, ...)   -- every shape is hit twice
        end
    """)
    g = lua.globals()
    MTE = g.MassTreeExterminator
    edge = lua.eval("addTree(50, 20)")
    corner = lua.eval("addTree(0, 0)")
    lua.execute("addTree(50.01, 20, {crown = 5})")     # crown reaches in, trunk just outside
    lua.execute("addTree(20, -0.01, {crown = 5})")
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(50, 100, 50)
    got = [t.shape for t in lua_list(MTE.preview.trees)]
    check(sorted(got) == sorted([edge, corner]), f"TREE-003 trunks on the edges count, crowns reaching in don't, each once: {got}")


@test
def no_overlap_box_no_trees():
    for pre in ("overlapBox = nil", "CollisionFlag = {}"):
        lua = load(pre=pre)
        g = lua.globals()
        world(lua)
        MTE = g.MassTreeExterminator
        trees = MTE.findTrees(lua.eval("{0, 0, 150, 50}"))
        check(len(trees) == 0, f"TREE-004 no trees with {pre}")
        check(any(line.startswith("W ") and "overlapBox or CollisionFlag.TREE not available" in line for line in log_lines(lua)),
              f"TREE-004 the log warns ({pre})")


@test
def trees_on_land_nobody_owns_stay():
    lua = load(pre="""g_farmlandManager = {getOwnerIdAtWorldPosition = function(_, x, z)
        if x >= 50 and x < 60 then return 0 end if x < 100 then return 1 end return 2 end}""")
    g = lua.globals()
    MTE = g.MassTreeExterminator
    own = lua.eval("addTree(10, 10)")
    nobody = lua.eval("addTree(55, 10)")
    other = lua.eval("addTree(120, 10)")
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    check([t.shape for t in lua_list(MTE.preview.trees)] == [own], "TREE-005 only the tree on own land is the farm's")
    check(sorted(t.shape for t in lua_list(MTE.preview.denied)) == sorted([nobody, other]),
          "TREE-005 trees on nobody's and another farm's land stay")


@test
def own_land():
    lua = load()
    g = lua.globals()
    MTE = g.MassTreeExterminator
    check(MTE.isOwnLand(1, 10, 10) and not MTE.isOwnLand(1, 150, 10) and MTE.isOwnLand(2, 150, 10),
          "TREE-006 the farmland owner decides")
    lua.execute("g_farmlandManager = {getIsOwnedByFarmAtWorldPosition = function(_, farmId, x, z) return farmId == 3 and x > 0 end}")
    check(MTE.isOwnLand(3, 10, 10) and not MTE.isOwnLand(3, -10, 10) and not MTE.isOwnLand(1, 10, 10),
          "TREE-006 without the owner function, getIsOwnedByFarmAtWorldPosition decides")
    lua.execute("g_farmlandManager = {}")
    check(not MTE.isOwnLand(1, 10, 10), "TREE-006 a manager without either function: no own land")
    lua.execute("g_farmlandManager = {getOwnerIdAtWorldPosition = function() return 1 end}")
    check(not MTE.isOwnLand(1, None, 10) and not MTE.isOwnLand(1, 10, "5"), "TREE-006 a position that is not a number")
    lua.execute("g_farmlandManager = nil")
    check(not MTE.isOwnLand(1, 10, 10), "TREE-006 without a farmland manager no land is own land")


# ------------------------------------------------------------------------------------------------- TREE: removing
@test
def plain_delete_without_delete_split_shape():
    lua = load(pre="deleteSplitShape = nil; PLAIN = {}; function delete(id) PLAIN[#PLAIN+1] = id; TREES[id] = nil end")
    g = lua.globals()
    lua.execute("g_server = {}")
    w = world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    MTE.requestRemove()
    lua.execute("finishJobs()")
    check(set(lua_list(g.PLAIN)) == {w.own1, w.own2, w.own3}, "TREE-010 a plain delete when the engine has no deleteSplitShape")
    check(set(lua_list(g.REMOVING)) == {w.own1, w.own2, w.own3}, "TREE-010 the tree plant manager is told")
    check(MTE.deleteTree(w.other) and g.TREES[w.other] is None, "TREE-010 deleteTree removes a standing tree")
    check(not MTE.deleteTree(w.log) and g.TREES[w.log] is not None, "TREE-010 deleteTree leaves what is not a standing tree")


@test
def a_tree_cut_meanwhile_is_skipped_and_not_charged():
    lua = load()
    g = lua.globals()
    lua.execute("g_server = {}; for i = 1, 150 do addTree(i * 0.5, 5, {price = 10}) end")
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(99, 100, 30)
    cut = MTE.preview.trees[150].shape
    MTE.requestRemove()
    check(len(g.DELETED) == 0, "TREE-012 first frame: 100 trees' wood recorded, nothing deleted yet")
    lua.execute(f"TREES[{cut}].split = true")      # cut by someone meanwhile
    lua.execute("finishJobs()")
    check(g.TREES[cut] is not None and cut not in set(lua_list(g.DELETED)), "TREE-010 a tree cut meanwhile is skipped")
    check(len(g.MONEY) == 1 and g.MONEY[1].amount == -1490, f"TREE-010 SRV-021 only the removed trees are charged: {g.MONEY[1].amount}")
    check(MTE.lastMessage.text.startswith("Bulldozed 149 trees"), "TREE-010 149 trees removed")


@test
def areas_marked_dirty():
    lua = load(pre=r"""
        DIRTY_ARGS = {}
        g_densityMapHeightManager = {setCollisionMapAreaDirty = function(_, ...) DIRTY_ARGS.collision = {...} end}
    """, post="g_currentMission.aiSystem = {setAreaDirty = function(_, ...) DIRTY_ARGS.ai = {...} end}")
    g = lua.globals()
    lua.execute("g_server = {}")
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    MTE.requestRemove()
    check(g.DIRTY_ARGS.collision is None, "TREE-013 nothing marked before the job is done")
    lua.execute("finishJobs()")
    check(lua_list(g.DIRTY_ARGS.collision) == [-10, -10, 160, 60, True], f"TREE-013 collision map: {lua_list(g.DIRTY_ARGS.collision)}")
    check(lua_list(g.DIRTY_ARGS.ai) == [-10, 160, -10, 60], f"TREE-013 AI system (x from, x to, z from, z to): {lua_list(g.DIRTY_ARGS.ai)}")


@test
def one_job_at_a_time():
    lua = load()
    g = lua.globals()
    lua.execute("g_server = {}")
    a = lua.eval("addTree(10, 10, {price = 100})")
    b = lua.eval("addTree(60, 10, {price = 200})")
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(20, 100, 20)
    MTE.requestRemove()
    MTE.addCorner(50, 100, 0)
    MTE.addCorner(70, 100, 20)
    MTE.requestRemove()
    check(len(MTE.jobs) == 2, "TREE-014 the second request is queued")
    check(g.TREES[a] is None and g.TREES[b] is not None, "TREE-014 the second job waits until the first is finished")
    lua.execute("g_time = g_time + 1000; MassTreeExterminator:update(16)")
    check(len(MTE.jobs) == 1 and len(g.MONEY) == 1 and g.MONEY[1].amount == -100, "TREE-014 the first job finishes first")
    lua.execute("finishJobs()")
    check(g.TREES[b] is None and len(g.MONEY) == 2 and g.MONEY[2].amount == -200, "TREE-014 then the second one")


# ------------------------------------------------------------------------------------------------- TREE: stumps
STUMP_WORLD = r"""
    -- deleting a whole standing tree leaves new wood around it: a stump 1.4 m away, wood 1.6 m away, a dynamic log
    -- and a shape without split type right next to it
    NEW = {}
    function deleteSplitShape(id)
        local t = TREES[id]
        DELETED[#DELETED+1] = id
        TREES[id] = nil
        if not t.split and not t.spawned then
            NEW.near = addTree(t.x + 1.4, t.z, {split = true, crown = 0.4})
            NEW.far = addTree(t.x + 1.6, t.z, {split = true, crown = 0.4})
            NEW.log = addTree(t.x + 0.5, t.z, {rigid = RigidBodyType.DYNAMIC, crown = 0.4})
            NEW.noSplit = addTree(t.x, t.z + 0.5, {splitType = 0, crown = 0.4})
            for _, s in pairs(NEW) do TREES[s].spawned = true end
        end
    end
"""


@test
def stumps_within_1_5_m_are_swept_free():
    lua = load(pre=STUMP_WORLD)
    g = lua.globals()
    lua.execute("g_server = {}")
    tree = lua.eval("addTree(20, 20, {price = 100})")
    MTE = g.MassTreeExterminator
    check(MTE.STUMP_RADIUS == 1.5, "TREE-020 the sweep radius is 1.5 m")
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(30, 100, 30)
    MTE.requestRemove()
    lua.execute("finishJobs()")
    new = g.NEW
    check(g.TREES[tree] is None and g.TREES[new.near] is None, "TREE-020 the new wood 1.4 m from the base is removed")
    check(new.near in set(lua_list(g.DELETED)) and new.near in set(lua_list(g.REMOVING)),
          "TREE-020 removed the same way (deleteSplitShape, tree plant manager)")
    check(g.TREES[new.far] is not None, "TREE-020 wood 1.6 m away stays")
    check(g.TREES[new.log] is not None and g.TREES[new.noSplit] is not None,
          "TREE-020 only static wood with a split type is a stump")
    check(len(g.MONEY) == 1 and g.MONEY[1].amount == -100, "TREE-020 the stump is free")


@test
def wood_there_before_stays():
    lua = load()
    g = lua.globals()
    lua.execute("g_server = {}")
    a = lua.eval("addTree(10, 10, {price = 100})")
    b = lua.eval("addTree(11, 10, {price = 100})")       # its neighbor, also in the job
    old = lua.eval("addTree(10.5, 11, {split = true})")  # an old stump between them
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(10.5, 100, 20)                         # only a is in the area
    check([t.shape for t in lua_list(MTE.preview.trees)] == [a], "TREE-021 only tree a is in the job")
    MTE.requestRemove()
    lua.execute("finishJobs()")
    check(g.TREES[a] is None and g.TREES[b] is not None and g.TREES[old] is not None,
          "TREE-021 the neighboring tree and the old stump within 1.5 m stay")


@test
def second_sweep_after_1000_ms():
    lua = load(pre="function deleteSplitShape(id) DELETED[#DELETED+1] = id; TREES[id] = nil end")   # no stump at once
    g = lua.globals()
    lua.execute("g_server = {}; g_time = 5000")
    lua.execute("addTree(20, 20, {price = 100})")
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(30, 100, 30)
    MTE.requestRemove()
    late = lua.eval("addTree(20.3, 20, {split = true, crown = 0.4})")    # the stump shows up later
    lua.execute("g_time = 5999; MassTreeExterminator:update(16)")
    check(g.TREES[late] is not None and len(g.MONEY) == 0 and MTE.lastMessage is None and len(MTE.jobs) == 1,
          "TREE-022 before 1000 ms: no second sweep, not charged, no answer")
    lua.execute("g_time = 6000; MassTreeExterminator:update(16)")
    check(g.TREES[late] is None, "TREE-022 the second sweep 1000 ms later removes the late stump")
    check(len(g.MONEY) == 1 and MTE.lastMessage is not None and len(MTE.jobs) == 0, "TREE-022 then charged and answered")


@test
def first_stump_logged_once():
    lua = load()
    g = lua.globals()
    lua.execute("g_server = {}; addTree(10, 10); addTree(30, 10)")
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(50, 100, 50)
    MTE.requestRemove()
    lua.execute("finishJobs()")
    lines = [line for line in log_lines(lua) if "stump left at a removed tree" in line]
    check(lua.eval("#STUMPS") == 2 and len(lines) == 1, f"TREE-023 two stumps, logged once: {lines}")
    check("splitType 3" in lines[0] and "0.20 m from the tree" in lines[0], f"TREE-023 with its details: {lines[0]}")


@test
def jobs_run_only_on_the_server():
    lua = load()
    g = lua.globals()
    lua.execute("g_server = {}")
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    MTE.requestRemove()
    check(len(MTE.jobs) == 1 and len(g.MONEY) == 0, "set up: a job waiting for its second sweep")
    lua.execute("g_server = nil; late = addTree(10.3, 10, {split = true, crown = 0.4})")
    for _ in range(5):
        lua.execute("g_time = g_time + 1000")
        MTE.update(MTE, 1000)
    check(len(MTE.jobs) == 1 and len(g.MONEY) == 0 and g.TREES[g.late] is not None and MTE.lastMessage is None,
          "TREE-015 a client's update doesn't sweep, charge or answer")
    lua.execute("g_server = {}")
    MTE.update(MTE, 16)
    check(len(MTE.jobs) == 0 and len(g.MONEY) == 1 and g.TREES[g.late] is None, "TREE-015 the server's update does")


@test
def a_reused_id_is_a_stump():
    lua = load(pre=r"""
        -- the engine hands the removed tree's id to the stump it leaves
        function deleteSplitShape(id)
            local t = TREES[id]
            DELETED[#DELETED+1] = id
            if t.split then TREES[id] = nil return end
            TREES[id] = {x = t.x + 0.2, y = t.y, z = t.z, splitType = 3, rigid = RigidBodyType.STATIC, split = true,
                         crown = 0.4, price = 0}
        end
    """)
    g = lua.globals()
    lua.execute("g_server = {}")
    tree = lua.eval("addTree(20, 20, {price = 100})")
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(30, 100, 30)
    MTE.requestRemove()
    lua.execute("finishJobs()")
    check(g.TREES[tree] is None and lua_list(g.DELETED).count(tree) == 2,
          "TREE-024 new wood under the removed tree's id is swept as its stump")
    check(len(g.MONEY) == 1 and g.MONEY[1].amount == -100, "TREE-024 the tree is charged once, the stump is free")


@test
def no_overlap_sphere_no_stump_sweep():
    lua = load(pre="overlapSphere = nil")
    g = lua.globals()
    lua.execute("g_server = {}")
    w = world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    MTE.requestRemove()
    lua.execute("finishJobs()")
    check(all(g.TREES[s] is None for s in (w.own1, w.own2, w.own3)) and lua.eval("stumpsLeft()") == 3,
          "TREE-025 without overlapSphere the trees go and their stumps stay")
    check(len(g.MONEY) == 1 and g.MONEY[1].amount == -400 and MTE.lastMessage.text.startswith("Bulldozed 3 trees"),
          "TREE-025 still charged and answered")


if __name__ == "__main__":
    sys.exit(run_tests())
