"""Spec tests: the construction menu tool (docs/specs/tool.md, TOOL) and the console commands, map load and log
(docs/specs/console.md, CMD).

Usage: python tests/run_spec_tool_console.py
"""
import re
import sys

from spec_harness import MOD_DIR, check, load, log_lines, lua_list, near, run_tests, test, world

YELLOW, WHITE, RED, GRAY = (1, 0.85, 0), (1, 1, 1), (1, 0.15, 0.1), (0.6, 0.6, 0.6)


def brush_game(pre=""):
    lua = load(pre=pre)
    lua.execute("g_server = {}; CURSOR = makeRecCursor(); BRUSH = ConstructionBrushMassTreeExterminator.new(nil, CURSOR)")
    g = lua.globals()
    return lua, g, g.BRUSH, g.CURSOR


def lines(lua, color):
    return lua_list(lua.eval(f"linesWithColor({color[0]}, {color[1]}, {color[2]})"))


def last(t):
    items = lua_list(t)
    return items[-1] if items else None


# ------------------------------------------------------------------------------------------------- TOOL: the tool
@test
def brush_type_and_its_file():
    lua = load()
    g = lua.globals()
    b = g.BRUSH_TYPES.massTreeExterminator
    check(b.className == "ConstructionBrushMassTreeExterminator" and b.filename == "MODDIR/scripts/ConstructionBrushMassTreeExterminator.lua",
          f"TOOL-001 brush type, class and file: {b.className} {b.filename}")
    lua = load(pre="g_constructionBrushTypeManager = nil")
    check(any(line.startswith("W ") and "construction brush manager not found, the Shift-P tool is unavailable" in line
              for line in log_lines(lua)), "TOOL-001 without the brush type manager the log warns")


@test
def brush_buttons_and_permission():
    lua, g, brush, cursor = brush_game()
    check(brush.supportsPrimaryButton is True and brush.supportsSecondaryButton is True, "TOOL-002 primary and secondary button")
    check(brush.requiredPermission == "landscaping", "TOOL-002 needs the landscaping permission")


@test
def activate_and_deactivate():
    lua, g, brush, cursor = brush_game()
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    brush.activate(brush)
    check(len(MTE.corners) == 0, "TOOL-003 activating clears the area")
    check(cursor.rotation is False and cursor.shape == 1 and cursor.shapeSize == 1 and cursor.colorMode == 1 and cursor.terrainOnly is True,
          "TOOL-003 cursor: no rotation, circle, size 1, success color, terrain only")
    check(brush.isActive is True, "TOOL-003 the game's brush is activated too")
    MTE.addCorner(0, 100, 0)
    brush.deactivate(brush)
    check(len(MTE.corners) == 0 and cursor.terrainOnly is False and cursor.colorMode == 2 and brush.isActive is False,
          "TOOL-003 deactivating clears the area, select color, not terrain only")


@test
def cursor_color():
    lua, g, brush, cursor = brush_game()
    world(lua)
    brush.activate(brush)
    MTE = g.MassTreeExterminator
    MTE.addCorner(100, 100, 0)
    MTE.addCorner(150, 100, 50)           # only farm 2's tree
    brush.update(brush, 16)
    check(cursor.colorMode == 1, "TOOL-004 nothing to bulldoze: success color")
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    brush.update(brush, 16)
    check(cursor.colorMode == 2, "TOOL-004 something to bulldoze: select color")


# ------------------------------------------------------------------------------------------------- TOOL: buttons
@test
def left_click():
    lua, g, brush, cursor = brush_game()
    world(lua)
    brush.activate(brush)
    MTE = g.MassTreeExterminator
    cursor.x, cursor.z = None, None
    brush.onButtonPrimary(brush)
    check(len(MTE.corners) == 0, "TOOL-010 without a cursor position nothing happens")
    cursor.x, cursor.z = 100, 0
    brush.onButtonPrimary(brush)
    check(len(MTE.corners) == 1 and MTE.corners[1][1] == 100, "TOOL-010 a corner at the cursor")
    cursor.x, cursor.z = 150, 50
    brush.onButtonPrimary(brush)
    check(not MTE.hasWork() and brush.getButtonPrimaryText(brush) == "Start a new area",
          "TOOL-011 an area with nothing: Start a new area")
    cursor.x, cursor.z = 0, 0
    brush.onButtonPrimary(brush)
    check(len(MTE.corners) == 1 and MTE.corners[1][1] == 0, "TOOL-010 with nothing to bulldoze a left click starts a new area")
    cursor.x, cursor.z = 150, 50
    brush.onButtonPrimary(brush)
    check(MTE.hasWork() and len(g.DIALOGS) == 0, "TOOL-010 the second corner does not ask yet")
    brush.onButtonPrimary(brush)
    check(len(g.DIALOGS) == 1 and len(MTE.corners) == 2, "TOOL-010 with something to bulldoze it asks instead of setting a corner")


@test
def right_click_and_esc():
    lua, g, brush, cursor = brush_game()
    brush.activate(brush)
    MTE = g.MassTreeExterminator
    check(brush.getButtonSecondaryText(brush) is None, "TOOL-012 no label without a corner")
    check(not brush.canCancel(brush), "TOOL-013 Esc is not offered without a corner")
    brush.onButtonPrimary(brush)
    cursor.x = 30
    brush.onButtonPrimary(brush)
    brush.onButtonSecondary(brush)
    check(len(MTE.corners) == 1 and MTE.rect is None, "TOOL-012 right click removes the last corner")
    check(brush.getButtonSecondaryText(brush) == "Remove last corner" and brush.canCancel(brush), "TOOL-012 TOOL-013 with one corner")


@test
def labels_refreshed_on_change():
    lua, g, brush, cursor = brush_game()
    world(lua)
    brush.activate(brush)
    MTE = g.MassTreeExterminator

    def dirty_after(action):
        brush.update(brush, 16)
        brush.inputTextDirty = False
        action()
        brush.update(brush, 16)
        return brush.inputTextDirty

    check(not dirty_after(lambda: None), "TOOL-014 no change: no refresh")
    check(dirty_after(lambda: MTE.addCorner(0, 100, 0)), "TOOL-014 a corner: refreshed")
    check(dirty_after(lambda: MTE.addCorner(150, 100, 50)), "TOOL-014 the area counted: refreshed")
    check(dirty_after(lambda: lua.execute("addTree(30, 30, {price = 1}); MassTreeExterminator.refreshPreview()")),
          "TOOL-014 the cost changed: refreshed")
    check(not dirty_after(lambda: MTE.refreshPreview()), "TOOL-014 counted again with the same cost: no refresh")


# ------------------------------------------------------------------------------------------------- TOOL: confirmation
@test
def confirmation_dialogs():
    lua, g, brush, cursor = brush_game()
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.confirmAndRequest()
    check(len(g.DIALOGS) == 0, "TOOL-020 nothing to bulldoze: no question")
    lua.execute("addBushes(70, 0, 71.5, 1, 0.5)")       # 6 more pixels: 26.5 m2, shown rounded
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    lua.execute("DIALOG_ANSWER = false")
    MTE.confirmAndRequest()
    check(g.DIALOGS[1] == "Bulldoze 3 trees and 27 m² of bushes for $403?" and len(MTE.jobs) == 0,
          f"TOOL-020 the question, m2 rounded; no does nothing: {g.DIALOGS[1]}")
    lua.execute("YesNoDialog = nil; GUI = {}; g_gui = {showYesNoDialog = function(self, args) GUI[#GUI+1] = args.text; args.callback({}, true) end}")
    MTE.confirmAndRequest()
    check(lua.eval("GUI[1]") == "Bulldoze 3 trees and 27 m² of bushes for $403?" and len(MTE.jobs) == 1,
          "TOOL-020 else g_gui:showYesNoDialog; yes sends the request")
    lua.execute("finishJobs(); g_gui = nil; addTree(10, 30)")
    MTE.refreshPreview()
    MTE.confirmAndRequest()
    check(len(MTE.jobs) == 1, "TOOL-020 without a dialog the request is sent right away")


# ------------------------------------------------------------------------------------------------- TOOL: drawing
@test
def corner_posts_and_outlines():
    lua, g, brush, cursor = brush_game(pre="function getTerrainHeightAtWorldPos() return 100 end")
    MTE = g.MassTreeExterminator
    MTE.addCorner(10, 100, 20)
    MTE.drawSelection(40, 21)
    posts = [l for l in lines(lua, YELLOW) if l.x1 == l.x2 and l.z1 == l.z2]
    check(len(posts) == 1 and posts[0].x1 == 10 and posts[0].z1 == 20 and posts[0].y1 == 100 and posts[0].y2 == 104,
          "TOOL-030 a yellow post 4 m high at the corner")
    white = lines(lua, WHITE)
    check(len(white) == 10 + 1 + 10 + 1, f"TOOL-031 a white outline to the cursor, 30 m sides in 10 pieces, 1 m sides in 1: {len(white)}")
    check(all(near(l.y1, 100.3) and near(l.y2, 100.3) for l in white), "TOOL-031 0.3 m above the terrain")
    xs = sorted({round(v, 6) for l in white for v in (l.x1, l.x2)})
    check(xs[0] == 10 and xs[-1] == 40, "TOOL-031 from the corner to the cursor")
    lua.execute("LINES = {}")
    MTE.addCorner(400, 100, 21)
    MTE.drawSelection(None, None)
    outline = [l for l in lines(lua, YELLOW) if not (l.x1 == l.x2 and l.z1 == l.z2)]
    check(len(outline) == 64 + 1 + 64 + 1, f"TOOL-031 a yellow outline of the area, at most 64 pieces per side: {len(outline)}")
    check(len(lines(lua, WHITE)) == 0, "TOOL-031 no white outline with two corners")


@test
def tree_posts():
    lua, g, brush, cursor = brush_game()
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    lua.execute("LINES = {}")
    MTE.drawSelection(None, None)
    red, gray = lines(lua, RED), lines(lua, GRAY)
    check(len(red) == 3 and all(l.y2 - l.y1 == 3 for l in red), "TOOL-032 own trees: red posts 3 m high")
    check(len(gray) == 1 and gray[0].x1 == 120 and gray[0].y2 - gray[0].y1 == 1.5, "TOOL-032 trees on other land: gray, 1.5 m")

    lua, g, brush, cursor = brush_game()
    lua.execute("for i = 1, 2990 do addTree((i % 90) + 0.5, math.floor(i / 90) + 0.5, {price = 1}) end")
    lua.execute("for i = 1, 20 do addTree(100 + i, 45, {price = 1}) end")
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    lua.execute("LINES = {}")
    MTE.drawSelection(None, None)
    check(len(lines(lua, RED)) == 2990 and len(lines(lua, GRAY)) == 10, "TOOL-032 at most 3000 posts")


# ------------------------------------------------------------------------------------------------- TOOL: cursor text
@test
def cursor_texts():
    lua, g, brush, cursor = brush_game()
    world(lua)
    brush.activate(brush)
    MTE = g.MassTreeExterminator
    brush.draw(brush)
    check(last(cursor.messages) == "Click two opposite corners of the area to bulldoze", "TOOL-040 no corner: the hint")
    brush.onButtonPrimary(brush)
    brush.draw(brush)
    check(last(cursor.messages) == "Corner 1 set. Click the opposite corner.", "TOOL-040 one corner")
    MTE.addCorner(150, 100, 50)
    MTE.preview = None
    brush.draw(brush)
    check(last(cursor.messages) == "Counting trees...", "TOOL-040 not counted yet")
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(1001, 100, 5)
    brush.draw(brush)
    check(last(cursor.errors) == "The area is too large (at most 1000 m per side)", f"TOOL-040 too large as an error: {last(cursor.errors)}")


@test
def counted_area_texts():
    lua = load()
    g = lua.globals()
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(0.4, 100, 0)
    MTE.addCorner(150.2, 100, 49.6)
    status = MTE.drawSelection(None, None)
    check(status == "Area 150 x 50 m: 3 trees, 25 m² bushes, cost $400 (1 tree left standing on land that is not yours)",
          f"TOOL-041 the counted area, rounded: {status}")
    lua.execute("MassTreeExterminator.removeBushes = false")
    MTE.refreshPreview()
    status = MTE.drawSelection(None, None)
    check(status == "Area 150 x 50 m: 3 trees, 0 m² bushes, cost $350 (1 tree left standing on land that is not yours) [bushes off]",
          f"TOOL-041 bushes off: {status}")
    MTE.clearSelection()
    MTE.addCorner(100, 100, 0)
    MTE.addCorner(150, 100, 50)
    status = MTE.drawSelection(None, None)
    check(status == "No trees or bushes on your land in this area (1 tree left standing on land that is not yours)", f"TOOL-042 {status}")
    MTE.clearSelection()
    MTE.addCorner(200, 100, 0)
    MTE.addCorner(250, 100, 50)
    check(MTE.drawSelection(None, None) == "No trees or bushes on your land in this area", "TOOL-042 without trees on other land")

    lua = load(pre="ConstructionBrushDestruct = nil")
    g = lua.globals()
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    status = MTE.drawSelection(None, None)
    check(status.endswith("cost $800 (tree fee estimated, see log.txt) (1 tree left standing on land that is not yours)"), f"TOOL-041 estimated: {status}")
    MTE.clearSelection()
    MTE.addCorner(55, 100, 0)
    MTE.addCorner(70, 100, 10)
    status = MTE.drawSelection(None, None)
    check(MTE.isFeeEstimated() and status == "Area 15 x 10 m: 0 trees, 25 m² bushes, cost $50", f"TOOL-041 no estimate note without own trees: {status}")


@test
def result_at_the_cursor_for_5000_ms():
    lua, g, brush, cursor = brush_game()
    MTE = g.MassTreeExterminator
    lua.execute("g_time = 500")
    MTE.notify("before")
    lua.execute("g_time = 1000")
    brush.activate(brush)
    brush.draw(brush)
    check(last(cursor.messages) == "Click two opposite corners of the area to bulldoze", "TOOL-043 a result from before the activation is not shown")
    MTE.notify("done!")
    lua.execute("g_time = 5999")
    brush.draw(brush)
    check(last(cursor.messages) == "done!", "TOOL-043 shown until 5000 ms")
    lua.execute("g_time = 6000")
    brush.draw(brush)
    check(last(cursor.messages) == "Click two opposite corners of the area to bulldoze", "TOOL-043 gone after 5000 ms")
    MTE.notify("careful", True)
    brush.draw(brush)
    check(last(cursor.errors) == "careful", "TOOL-043 a warning as an error message")


# ------------------------------------------------------------------------------------------------- TOOL: messages
@test
def result_messages():
    lua = load()
    g = lua.globals()
    MTE = g.MassTreeExterminator
    cases = (
        (0, "Bulldozed 3 trees and 26 m² of bushes for $401", False),
        (2, "Not enough money: bulldozing this area costs $401", True),
        (3, "You do not have permission to do landscaping", True),
        (4, "The area is too large (at most 1000 m per side)", True),
        (1, "Nothing to bulldoze on your land in this area", True),
        (5, "The marked area is not valid. Mark it again.", True),
        (6, "Nothing to bulldoze on your land in this area", True),
    )
    for reason, text, warning in cases:
        MTE.onResult(lua.eval(f"{{reason = {reason}, numTrees = 3, numDenied = 0, bushM2 = 25.6, cost = 400.6}}"))
        msg = MTE.lastMessage
        check(msg.text == text and msg.isWarning == warning, f"TOOL-050 reason {reason}: {msg.text!r} warning {msg.isWarning}")
    MTE.onResult(lua.eval("{reason = 0, numTrees = 3, numDenied = 2, bushM2 = 0, cost = 300}"))
    check(MTE.lastMessage.text == "Bulldozed 3 trees and 0 m² of bushes for $300 (2 trees left standing on land that is not yours)",
          "TOOL-050 done, with the note about trees on other land")


def german_texts(lua):
    xml = (MOD_DIR / "translations" / "translation_de.xml").read_text(encoding="utf-8")
    texts = lua.globals().TEXTS
    for name, value in re.findall(r'<text name="([^"]+)" text="([^"]*)"', xml):
        texts[name] = value.replace("&amp;", "&")


@test
def one_tree_is_not_trees():
    lua = load()
    g = lua.globals()
    MTE = g.MassTreeExterminator
    check(MTE.treeCount(1) == "1 tree" and MTE.treeCount(0) == "0 trees" and MTE.treeCount(2) == "2 trees",
          f"TOOL-054 1 tree, 0 trees, 2 trees: {MTE.treeCount(1)} {MTE.treeCount(0)} {MTE.treeCount(2)}")
    MTE.onResult(lua.eval("{reason = 0, numTrees = 1, numDenied = 1, bushM2 = 0, cost = 250}"))
    check(MTE.lastMessage.text == "Bulldozed 1 tree and 0 m² of bushes for $250 (1 tree left standing on land that is not yours)",
          f"TOOL-054 TOOL-050 one tree removed, one left: {MTE.lastMessage.text}")
    world(lua)
    lua.execute("DIALOG_ANSWER = false; MassTreeExterminator.removeBushes = false")
    MTE.addCorner(0, 100, 39)
    MTE.addCorner(100, 100, 50)
    status = MTE.drawSelection(None, None)
    check(len(MTE.preview.trees) == 1 and status.startswith("Area 100 x 11 m: 1 tree, 0 m² bushes"), f"TOOL-054 TOOL-041 the counted area: {status}")
    MTE.confirmAndRequest()
    question = g.DIALOGS[len(g.DIALOGS)]
    check(question.startswith("Bulldoze 1 tree and 0 m² of bushes for "), f"TOOL-054 TOOL-020 the question: {question}")
    german_texts(lua)
    check(MTE.treeCount(1) == "1 Baum" and MTE.treeCount(3) == "3 Bäume", f"TOOL-054 German: {MTE.treeCount(1)} {MTE.treeCount(3)}")
    MTE.onResult(lua.eval("{reason = 0, numTrees = 1, numDenied = 2, bushM2 = 0, cost = 250}"))
    msg = MTE.lastMessage.text
    check(msg.startswith("1 Baum und 0 m² Büsche für ") and msg.endswith("(auf fremdem Land nicht abgerissen: 2 Bäume)"),
          f"TOOL-054 German result: {msg}")


@test
def messages_to_the_log_on_a_dedicated_server():
    lua = load()
    g = lua.globals()
    MTE = g.MassTreeExterminator
    lua.execute("g_dedicatedServer = {}")
    MTE.notify("hello there")
    check(MTE.lastMessage is None and "I [MassTreeExterminator] hello there" in log_lines(lua), "TOOL-051 dedicated server: to the log")
    lua.execute("g_dedicatedServer = nil; g_currentMission = nil")
    MTE.notify("no mission")
    check(MTE.lastMessage is None and "I [MassTreeExterminator] no mission" in log_lines(lua), "TOOL-051 no mission: to the log")


@test
def money_format():
    lua = load()
    g = lua.globals()
    MTE = g.MassTreeExterminator
    lua.execute("FM = {}; g_i18n.formatMoney = function(_, ...) FM[#FM+1] = {...}; return 'formatted' end")
    check(MTE.formatMoney(1234.4) == "formatted" and lua_list(g.FM[1]) == [1234.4, 0, True, True],
          f"TOOL-052 the game's formatMoney(amount, 0, true, true): {lua_list(g.FM[1])}")
    lua.execute("g_i18n.formatMoney = function() return nil end")
    check(MTE.formatMoney(1234.6) == "1235", "TOOL-052 a non-text answer: rounded whole number")
    lua.execute("g_i18n.formatMoney = nil")
    check(MTE.formatMoney(1234.4) == "1234" and MTE.formatMoney(None) == "0", "TOOL-052 without it: rounded whole number")


@test
def translations_that_do_not_fit():
    lua = load()
    g = lua.globals()
    MTE = g.MassTreeExterminator
    lua.execute("TEXTS.mte_result_done = 'Bulldozed %s trees and %d m² for %d'")
    MTE.onResult(lua.eval("{reason = 0, numTrees = 3, numDenied = 0, bushM2 = 1, cost = 2}"))
    check(MTE.lastMessage.text == "Bulldozed %s trees and %d m² for %d", f"TOOL-053 a %d for a money text: shown as it is: {MTE.lastMessage.text}")
    check(MTE.text("mte_hud_tooLarge", 1000) == "The area is too large (at most 1000 m per side)", "TOOL-053 fitting values are formatted")
    check(MTE.canFormat("%5.1f%%", 3) and not MTE.canFormat("%x %y", 1, 2) and not MTE.canFormat(None, 1),
          "TOOL-053 canFormat: flags and %%, unknown conversions, no text")
    check(not MTE.canFormat("%s", lua.eval("{}")) and not MTE.canFormat("%d", "x") and MTE.canFormat("%s", 5),
          "TOOL-053 canFormat: %s takes a text or a number, %d a number")


# ------------------------------------------------------------------------------------------------- CMD
@test
def console_commands_added_and_removed():
    lua = load()
    g = lua.globals()
    names = sorted(k for k in g.CONSOLE)
    check(names == ["mteBushes", "mteDebug", "mteInfo", "mteTrace"], f"CMD-001 four commands: {names}")
    MTE = g.MassTreeExterminator
    lua.execute("ORIGINAL_SEND = CLIENT_CONN.sendEvent; ORIGINAL_ADD = g_currentMission.addMoney")
    trace = g.CONSOLE.mteTrace
    trace.target[trace.fn](trace.target)
    check(lua.eval("CLIENT_CONN.sendEvent ~= ORIGINAL_SEND and g_currentMission.addMoney ~= ORIGINAL_ADD"), "the trace wraps them")
    MTE.deleteMap(MTE)
    check(lua.eval("next(CONSOLE)") is None, "CMD-001 removed when the map is left")
    check(MTE.traceRestore is None and lua.eval("CLIENT_CONN.sendEvent == ORIGINAL_SEND and g_currentMission.addMoney == ORIGINAL_ADD"),
          "CMD-001 a running trace is turned off")


@test
def map_load_starts_fresh():
    lua = load()
    g = lua.globals()
    lua.execute("g_server = {}")
    world(lua)
    MTE = g.MassTreeExterminator
    check("I [MassTreeExterminator] loaded (client)" in log_lines(lua), "CMD-002 loaded (client)")
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    MTE.requestRemove()
    check(MTE.fee is not None and MTE.bushLayers is not None and len(MTE.jobs) == 1, "set up")
    MTE.loadMap(MTE, "again")
    check(len(MTE.corners) == 0 and MTE.rect is None and MTE.preview is None and MTE.fee is None and MTE.bushLayers is None
          and len(MTE.jobs) == 0 and MTE.probeBrush is None, "CMD-002 no area, fee, layers or jobs")
    check("I [MassTreeExterminator] loaded (server)" in log_lines(lua), "CMD-002 loaded (server)")
    lua.execute("g_dedicatedServer = {}")
    MTE.loadMap(MTE, "again")
    check("I [MassTreeExterminator] loaded (dedicated server)" in log_lines(lua), "CMD-002 loaded (dedicated server)")


@test
def event_listener():
    lua = load()
    g = lua.globals()
    check(lua.eval("#LISTENERS == 1 and LISTENERS[1] == MassTreeExterminator"), "CMD-003 the mod's event listener")
    listener = g.LISTENERS[1]
    check(all(lua.eval("type")(listener[k]) == "function" for k in ("loadMap", "deleteMap", "update")), "CMD-003 loadMap, deleteMap, update")


@test
def mte_bushes():
    lua = load()
    g = lua.globals()
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    cmd = g.CONSOLE.mteBushes
    out = cmd.target[cmd.fn](cmd.target)
    check(out == "[MassTreeExterminator] bushes OFF: only trees are removed" and MTE.removeBushes is False, f"CMD-010 {out}")
    check(MTE.preview.bushM2 == 0, "CMD-010 the marked area is counted again")
    out = cmd.target[cmd.fn](cmd.target)
    check(out == "[MassTreeExterminator] bushes ON: trees and bushes are removed" and near(MTE.preview.bushM2, 25), f"CMD-010 {out}")


@test
def mte_info():
    lua = load(pre="EventIds = {TreeRemoveEvent = 41, OtherEvent = 3}; TreeThing = {}")
    g = lua.globals()
    lua.execute("ConstructionBrushDestruct.TREE_LIMIT = 3")
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    before = len(log_lines(lua))
    cmd = g.CONSOLE.mteInfo
    out = cmd.target[cmd.fn](cmd.target)
    new = log_lines(lua)[before:]
    check(out == "[MassTreeExterminator] details written to log.txt", f"CMD-020 {out}")
    want = ("ConstructionBrushDestruct functions: ", "ConstructionBrushDestruct values: TREE_LIMIT=3", "demolition brush instance fields: ",
            "fee getter candidates: ConstructionBrushDestruct:getTreeRemovalPrice", "fee constant candidates: none",
            "tree/demolition globals: ", "tree events in EventIds: EventIds.TreeRemoveEvent=41",
            "tree fee in use: ConstructionBrushDestruct:getTreeRemovalPrice (method, first tree 100)",
            "bush fee per m2: 2 (Landscaping.PAINT_BASE_COST_PER_M2), bushes on", "bush layers: decoBush")
    for w in want:
        check(any(w in line for line in new), f"CMD-020 the log has {w!r}")
    globals_line = next(line for line in new if "tree/demolition globals:" in line)
    check("TreeThing" in globals_line and "ConstructionBrushDestruct" in globals_line, f"CMD-020 {globals_line}")
    check("getTreeRemovalPrice" in next(line for line in new if "ConstructionBrushDestruct functions:" in line), "CMD-020 functions listed")


@test
def mte_trace():
    lua = load()
    g = lua.globals()
    lua.execute("function ConstructionBrushDestruct:update(dt) end; function ConstructionBrushDestruct:draw() end")
    world(lua)
    lua.execute("ORIGINAL_NEW = ConstructionBrushDestruct.new; ORIGINAL_PRICE = ConstructionBrushDestruct.getTreeRemovalPrice")
    cmd = g.CONSOLE.mteTrace
    out = cmd.target[cmd.fn](cmd.target)
    check(out.startswith("[MassTreeExterminator] trace ON: "), f"CMD-030 {out}")
    check(lua.eval("ConstructionBrushDestruct.new == ORIGINAL_NEW and ConstructionBrushDestruct.getTreeRemovalPrice ~= ORIGINAL_PRICE"), "CMD-030 new is not wrapped, the others are")
    before = len(log_lines(lua))
    lua.execute("B = ConstructionBrushDestruct.new(nil, makeCursor()); B:update(16); B:draw()")
    lua.execute("T = addTree(5, 5, {price = 77}); B:getTreeRemovalPrice(T); B:getTreeRemovalPrice(T)")
    lua.execute("B:getTreeRemovalPrice(nil)")
    new = [line for line in log_lines(lua)[before:] if "trace destruct:" in line]
    check(not any(":update(" in line or ":draw(" in line for line in new), f"CMD-030 update and draw are silent: {new}")
    check(len(new) == 2 and f"getTreeRemovalPrice({g.T}) -> 77" in new[0] and "getTreeRemovalPrice(nil) -> nil" in new[1], f"CMD-030 a repeated line once, with arguments and results: {new}")
    out = cmd.target[cmd.fn](cmd.target)
    check(out == "[MassTreeExterminator] trace OFF", f"CMD-030 {out}")
    check(lua.eval("ConstructionBrushDestruct.getTreeRemovalPrice == ORIGINAL_PRICE"), "CMD-030 the brush's functions are put back")
    lua.execute("g_currentMission:addMoney(-5, 1, MoneyType.OTHER)")
    check(not any("trace addMoney" in line for line in log_lines(lua)), "CMD-030 addMoney is put back")


@test
def mte_debug():
    lua = load()
    g = lua.globals()
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    check(not any("preview:" in line for line in log_lines(lua)), "CMD-040 off by default: no debug lines")
    cmd = g.CONSOLE.mteDebug
    out = cmd.target[cmd.fn](cmd.target)
    check(out == "[MassTreeExterminator] debug ON" and MTE.DEBUG is True, f"CMD-040 {out}")
    MTE.refreshPreview()
    MTE.notify("hi")
    lines = log_lines(lua)
    check("I [MassTreeExterminator] preview: 3 trees (1 on other land), 25 m2 bushes, cost 400" in lines, "CMD-040 counts are logged")
    check("I [MassTreeExterminator] notify: hi" in lines, "CMD-040 messages are logged")
    out = cmd.target[cmd.fn](cmd.target)
    check(out == "[MassTreeExterminator] debug OFF" and MTE.DEBUG is False, f"CMD-040 {out}")


@test
def every_log_line_has_the_prefix():
    lua = load()
    g = lua.globals()
    lua.execute("g_server = {}")
    world(lua)
    MTE = g.MassTreeExterminator
    for name in ("mteDebug", "mteInfo", "mteTrace"):
        cmd = g.CONSOLE[name]
        cmd.target[cmd.fn](cmd.target)
    MTE.addCorner(0, 100, 0)
    MTE.addCorner(150, 100, 50)
    MTE.requestRemove()
    lua.execute("finishJobs()")
    lines = log_lines(lua)
    check(len(lines) > 20 and all(line[2:].startswith("[MassTreeExterminator] ") for line in lines),
          f"CMD-050 every line starts with the prefix: {[line for line in lines if not line[2:].startswith('[MassTreeExterminator] ')]}")


@test
def one_corner_without_a_cursor_position():
    lua, g, brush, cursor = brush_game()
    MTE = g.MassTreeExterminator
    MTE.addCorner(10, 100, 20)
    lua.execute("LINES = {}")
    status = MTE.drawSelection(None, None)
    check(len(lines(lua, WHITE)) == 0 and len(lines(lua, YELLOW)) == 1 and status == "Corner 1 set. Click the opposite corner.",
          "TOOL-031 one corner and no cursor position: the post, no outline")


@test
def trace_off_leaves_a_class_method_alone():
    lua = load()
    g = lua.globals()
    lua.execute(r"""
        CLASS_SENT = 0
        ConnClass = {sendEvent = function(self, event) CLASS_SENT = CLASS_SENT + 1 end}
        CONN2 = setmetatable({}, {__index = ConnClass})
        g_client = {getServerConnection = function() return CONN2 end}
    """)
    cmd = g.CONSOLE.mteTrace
    cmd.target[cmd.fn](cmd.target)
    lua.execute("CONN2:sendEvent(MassTreeExterminatorRemoveEvent.new({farmId = 1, rect = {0, 0, 1, 1}, bushes = false}))")
    check(g.CLASS_SENT == 1 and any("trace sendEvent <MassTreeExterminatorRemoveEvent>" in line for line in log_lines(lua)),
          "CMD-030 the class's sendEvent is traced and still sends")
    cmd.target[cmd.fn](cmd.target)
    check(lua.eval("rawget(CONN2, 'sendEvent') == nil and CONN2.sendEvent == ConnClass.sendEvent"),
          "CMD-030 trace off: the connection has no sendEvent of its own left, the class's is used again")


if __name__ == "__main__":
    sys.exit(run_tests())
