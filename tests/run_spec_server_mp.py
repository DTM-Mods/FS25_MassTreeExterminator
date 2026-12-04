"""Spec tests: the server's side of a removal (docs/specs/server.md, SRV) and the two network events
(docs/specs/multiplayer.md, MP).

Usage: python tests/run_spec_server_mp.py
"""
import sys

from spec_harness import check, load, log_lines, lua_list, near, run_tests, test, world

CONN = r"""
    SENT = {}
    CONN = {sendEvent = function(self, event) SENT[#SENT+1] = event end}
    PLAYERS[CONN] = {farmId = 1}
"""


def server_game(pre=""):
    lua = load(pre=pre)
    lua.execute("g_server = {}" + CONN)
    return lua, lua.globals()


def remove(lua, rect, bushes=True, farm=1, conn="CONN"):
    lua.execute(f"MassTreeExterminator.serverRemove({{farmId = {farm}, rect = {rect}, bushes = {str(bushes).lower()}}}, {conn})")


def last_result(g):
    return g.SENT[len(g.SENT)].result


# ------------------------------------------------------------------------------------------------- SRV: the request
@test
def the_request():
    lua = load()
    g = lua.globals()
    lua.execute("REQUESTS = {}; CLIENT_CONN.sendEvent = function(self, event) REQUESTS[#REQUESTS+1] = event end")
    world(lua)
    MTE = g.MassTreeExterminator
    MTE.requestRemove()
    check(len(g.REQUESTS) == 0, "SRV-001 without a marked area nothing is sent")
    lua.execute("g_localPlayer = {farmId = 2}")
    MTE.addCorner(150, 100, 50)
    MTE.addCorner(0, 100, 0)
    MTE.requestRemove()
    check(len(g.REQUESTS) == 1 and lua.eval("getmetatable(REQUESTS[1]).__index == MassTreeExterminatorRemoveEvent"),
          "SRV-001 a client sends the remove event to the server")
    req = g.REQUESTS[1].request
    check(req.farmId == 2 and lua_list(req.rect) == [0, 0, 150, 50] and req.bushes is True,
          f"SRV-001 the local farm, the area and bushes on: {req.farmId} {lua_list(req.rect)} {req.bushes}")
    check(req.rect != MTE.rect, "SRV-001 the area is sent as a copy")
    lua.execute("MassTreeExterminator.removeBushes = false")
    MTE.requestRemove()
    check(g.REQUESTS[2].request.bushes is False, "SRV-001 bushes off is sent along")
    lua.execute("g_server = {}")
    MTE.requestRemove()
    check(len(g.REQUESTS) == 2 and len(MTE.jobs) == 1, "SRV-001 on the server the request is handled right away")


@test
def farm_from_the_connection_or_the_request():
    lua, g = server_game()
    w = world(lua)
    remove(lua, "{100, 0, 150, 50}", farm=2, conn="nil")
    lua.execute("finishJobs()")
    check(g.TREES[w.other] is None and g.MONEY[1].farmId == 2 and near(g.MONEY[1].amount, -(500 + 10 * 2)),
          f"SRV-002 without a connection the request's farm: {g.MONEY[1].farmId} {g.MONEY[1].amount}")
    lua.execute("PLAYERS[CONN] = {farmId = 1}")
    remove(lua, "{0, 0, 150, 50}", farm=2)
    lua.execute("finishJobs()")
    check(g.MONEY[2].farmId == 1 and near(g.MONEY[2].amount, -400), "SRV-002 with a connection the player's farm, not the request's")


@test
def permission_first():
    lua, g = server_game()
    world(lua)
    lua.execute("PERMISSION = false")
    remove(lua, "{0, 0, 5000, 50}")
    check(last_result(g).reason == 3, "SRV-003 no permission comes before too large")
    remove(lua, "{0/0, 0, 10, 10}")
    check(last_result(g).reason == 3, "SRV-003 no permission comes before invalid")
    lua.execute("PERMISSION = true")
    remove(lua, "{0/0, 0, 10, 10}")
    check(last_result(g).reason == 5, "SRV-010 an invalid area")
    lua.execute("MassTreeExterminator.serverRemove({farmId = 1, bushes = true}, CONN)")
    check(last_result(g).reason == 5, "SRV-010 no area at all is invalid")
    remove(lua, "{0, 0, 1000.5, 50}")
    check(last_result(g).reason == 4 and len(g.DELETED) == 0, "SRV-010 over 1000 m per side: too large, nothing removed")
    lua.execute("PERMISSION = true; MassTreeExterminator.serverRemove({farmId = 1, rect = {0, 0, 150, 50}, bushes = true}, nil)")
    check(lua.eval("#MassTreeExterminator.jobs") == 1, "SRV-003 the server's own player (no connection) is not asked for permission")


@test
def nothing_on_own_land():
    lua, g = server_game()
    world(lua)
    remove(lua, "{100, 0, 150, 50}", bushes=False)
    r = last_result(g)
    check(r.reason == 1 and r.numDenied == 1 and r.cost == 0 and len(g.DELETED) == 0,
          f"SRV-011 nothing to do: reason 1 with 1 tree on other land: {r.reason} {r.numDenied}")


@test
def not_enough_money():
    lua, g = server_game(pre="FARM = {money = 399}; g_farmManager = {getFarmById = function(_, id) return FARM end}")
    world(lua)
    remove(lua, "{0, 0, 150, 50}")
    r = last_result(g)
    check(r.reason == 2 and near(r.cost, 400) and len(g.DELETED) == 0 and lua.eval("bushCount()") == 240,
          "SRV-012 the farm's money (no getBalance) below the cost: refused with the cost, nothing removed")
    lua.execute("FARM = {money = 400}")
    remove(lua, "{0, 0, 150, 50}")
    lua.execute("finishJobs()")
    check(last_result(g).reason == 0 and len(g.MONEY) == 1, "SRV-012 exactly enough money is enough")
    lua.execute("FARM = {money = 1000000, getBalance = function() return 10 end}")
    lua.execute("addTree(20, 20)")
    remove(lua, "{0, 0, 150, 50}")
    check(last_result(g).reason == 2, "SRV-012 getBalance comes before the money field")


@test
def bushes_now_trees_later_one_charge():
    lua, g = server_game()
    world(lua)
    lua.execute("for i = 1, 150 do addTree(i * 0.5, 45, {price = 10}) end")
    remove(lua, "{0, 0, 150, 50}")
    check(lua.eval("bushCount(function(p) return p.x >= 60 and p.x < 65 end)") == 0, "SRV-020 the bushes are cleared right away")
    check(len(g.DELETED) == 0 and len(g.MONEY) == 0 and len(g.SENT) == 0, "SRV-020 the trees later, nothing charged or answered yet")
    lua.execute("finishJobs()")
    check(len(g.MONEY) == 1 and near(g.MONEY[1].amount, -(350 + 1500 + 50)) and g.MONEY[1].farmId == 1,
          f"SRV-021 one charge: trees + bushes: {g.MONEY[1].amount}")
    check(g.MONEY[1].moneyType == "propertyBuy", "SRV-021 the money type falls back to SHOP_PROPERTY_BUY")
    r = last_result(g)
    check(lua.eval("getmetatable(SENT[1]).__index == MassTreeExterminatorResultEvent") and len(g.SENT) == 1,
          "SRV-024 one result event to the requesting connection")
    check(r.reason == 0 and r.numTrees == 153 and r.numDenied == 1 and near(r.bushM2, 25) and near(r.cost, 1900),
          f"SRV-024 reason, trees, trees on other land, m2, cost: {r.reason} {r.numTrees} {r.numDenied} {r.bushM2} {r.cost}")
    check(any("bulldozed 153 trees (153 stumps left behind removed too) and 25 m2 of bushes for farm 1, cost 1900 (1 trees on other land left)"
              in line for line in log_lines(lua)), "SRV-023 the finished job is logged")


@test
def add_money_arguments_and_money_types():
    lua, g = server_game(pre=r"""
        ADDS = {}
    """)
    lua.execute("g_currentMission.addMoney = function(_, ...) ADDS[#ADDS+1] = {...} end")
    world(lua)
    MTE = g.MassTreeExterminator
    remove(lua, "{0, 0, 150, 50}")
    lua.execute("finishJobs()")
    check(lua_list(g.ADDS[1]) == [-400, 1, "propertyBuy", True, True], f"SRV-021 addMoney(-cost, farm, type, true, true): {lua_list(g.ADDS[1])}")
    for types, want in (("{CONSTRUCTION = 'c', LANDSCAPING = 'l', SHOP_PROPERTY_BUY = 's', OTHER = 'o'}", "c"),
                        ("{LANDSCAPING = 'l', SHOP_PROPERTY_BUY = 's', OTHER = 'o'}", "l"),
                        ("{SHOP_PROPERTY_BUY = 's', OTHER = 'o'}", "s"), ("{OTHER = 'o'}", "o"), ("nil", None)):
        lua.execute(f"MoneyType = {types}")
        check(MTE.getMoneyType() == want, f"SRV-021 money type with {types}: {MTE.getMoneyType()}")


@test
def nothing_removed_is_nothing_and_free():
    lua, g = server_game()
    lua.execute("for i = 1, 150 do addTree(i * 0.5, 5, {price = 10}) end")
    remove(lua, "{0, 0, 99, 30}", bushes=False)
    lua.execute("for id, t in pairs(TREES) do t.split = true end")    # all cut meanwhile
    lua.execute("finishJobs()")
    r = last_result(g)
    check(len(g.MONEY) == 0, "SRV-021 a cost of 0 is not charged")
    check(r.reason == 1 and r.numTrees == 0, "SRV-022 nothing removed: the answer is nothing")


@test
def local_answer_without_connection():
    lua, g = server_game()
    world(lua)
    remove(lua, "{0, 0, 150, 50}", conn="nil")
    lua.execute("finishJobs()")
    MTE = g.MassTreeExterminator
    check(len(g.SENT) == 0 and MTE.lastMessage.text.startswith("Bulldozed 3 trees"), "SRV-024 without a connection straight to the local player")


# ------------------------------------------------------------------------------------------------- MP: events
def write_remove(lua, request):
    lua.execute(f"STREAMS.t = nil; STREAM_BITS = {{}}; MassTreeExterminatorRemoveEvent.new({request}):writeStream('t', nil)")
    return lua_list(lua.eval("STREAMS.t")), lua_list(lua.eval("STREAM_BITS"))


@test
def remove_event_stream():
    lua = load()
    values, bits = write_remove(lua, "{farmId = 3, rect = {1.5, 2.5, 30, 40}, bushes = true}")
    check(values == [3, True, 1.5, 2.5, 30, 40] and bits == [4], f"MP-001 farm (4 bits), bushes, minX, minZ, maxX, maxZ: {values} {bits}")
    values, _ = write_remove(lua, "{rect = {0, 0, 1, 1}}")
    check(values[0:2] == [0, False], "MP-001 no farm id: 0, bushes nil: false")
    lua = load(pre="FarmManager = {FARM_ID_SEND_NUM_BITS = 6}")
    _, bits = write_remove(lua, "{farmId = 40, rect = {0, 0, 1, 1}, bushes = false}")
    check(bits == [6], f"MP-001 FarmManager.FARM_ID_SEND_NUM_BITS bits: {bits}")
    lua = load(pre="FarmManager = nil")
    _, bits = write_remove(lua, "{farmId = 1, rect = {0, 0, 1, 1}, bushes = false}")
    check(bits == [4], f"MP-001 4 bits without FarmManager: {bits}")


@test
def remove_event_runs_only_on_the_server():
    lua = load()
    g = lua.globals()
    lua.execute("CALLS = {}; MassTreeExterminator.serverRemove = function(request, connection) CALLS[#CALLS+1] = {request = request, connection = connection} end")
    write_remove(lua, "{farmId = 3, rect = {1, 2, 3, 4}, bushes = true}")
    lua.execute("g_server = nil; E = MassTreeExterminatorRemoveEvent.emptyNew(); E:readStream('t', 'theConnection')")
    check(len(g.CALLS) == 0, "MP-002 on a client the event does nothing")
    check(g.E.request.farmId == 3 and lua_list(g.E.request.rect) == [1, 2, 3, 4] and g.E.request.bushes is True,
          "MP-001 read back in the same order")
    write_remove(lua, "{farmId = 3, rect = {1, 2, 3, 4}, bushes = true}")
    lua.execute("g_server = {}; E = MassTreeExterminatorRemoveEvent.emptyNew(); E:readStream('t', 'theConnection')")
    check(len(g.CALLS) == 1 and g.CALLS[1].connection == "theConnection" and lua_list(g.CALLS[1].request.rect) == [1, 2, 3, 4],
          "MP-002 on the server the request and the sender's connection go to the removal")


@test
def result_event_stream():
    lua = load()
    g = lua.globals()
    lua.execute("STREAM_BITS = {}; MassTreeExterminatorResultEvent.new({reason = 2, numTrees = 3.7, numDenied = 4, bushM2 = 12.5, cost = 999.5}):writeStream('r', nil)")
    check(lua_list(lua.eval("STREAMS.r")) == [2, 3, 4, 12.5, 999.5] and lua_list(g.STREAM_BITS) == [3, 20, 20],
          f"MP-010 reason (3 bits), trees (20), on other land (20), m2, cost: {lua_list(lua.eval('STREAMS.r'))} {lua_list(g.STREAM_BITS)}")
    lua.execute("STREAMS.r = nil; MassTreeExterminatorResultEvent.new({reason = 9, numTrees = 2^21, numDenied = -5}):writeStream('r', nil)")
    check(lua_list(lua.eval("STREAMS.r")) == [7, 1048575, 0, 0, 0], f"MP-010 held to 0..7 and 0..1,048,575: {lua_list(lua.eval('STREAMS.r'))}")
    lua.execute("STREAMS.r = nil; MassTreeExterminatorResultEvent.new({reason = 0, numTrees = 3, numDenied = 1, bushM2 = 25, cost = 400}):writeStream('r', nil)")
    lua.execute("MassTreeExterminatorResultEvent.emptyNew():readStream('r', nil)")
    msg = g.MassTreeExterminator.lastMessage
    check(msg is not None and msg.text == "Bulldozed 3 trees and 25 m² of bushes for $400 (1 tree left standing on land that is not yours)",
          f"MP-012 a received result is shown: {msg and msg.text}")


@test
def reasons():
    lua = load()
    MTE = lua.globals().MassTreeExterminator
    got = (MTE.REASON_OK, MTE.REASON_NOTHING, MTE.REASON_NO_MONEY, MTE.REASON_NO_PERMISSION, MTE.REASON_TOO_LARGE, MTE.REASON_INVALID)
    check(got == (0, 1, 2, 3, 4, 5), f"MP-011 0 done, 1 nothing, 2 money, 3 permission, 4 too large, 5 invalid: {got}")


@test
def unknown_player_uses_the_requests_farm():
    lua, g = server_game()
    w = world(lua)
    lua.execute("PLAYERS[CONN] = nil")
    remove(lua, "{100, 0, 150, 50}", farm=2, bushes=False)
    lua.execute("finishJobs()")
    check(g.TREES[w.other] is None and len(g.MONEY) == 1 and g.MONEY[1].farmId == 2,
          "SRV-002 a connection without a known player: the request's farm")
    lua.execute("PLAYERS[CONN] = {}; T2 = addTree(130, 20, {price = 70})")
    remove(lua, "{100, 0, 150, 50}", farm=2, bushes=False)
    lua.execute("finishJobs()")
    check(g.TREES[g.T2] is None and len(g.MONEY) == 2 and g.MONEY[2].farmId == 2 and near(g.MONEY[2].amount, -70),
          "SRV-002 a player without a farm: the request's farm")


@test
def only_a_yes_allows():
    lua, g = server_game()
    world(lua)
    lua.execute("PERMISSION = nil")
    remove(lua, "{0, 0, 150, 50}")
    check(lua.eval("#MassTreeExterminator.jobs") == 0 and len(g.MONEY) == 0,
          "SRV-003 no answer from the game about the permission refuses: nothing is queued or charged")
    check(last_result(g).reason == 3, "SRV-003 no answer is answered as 'no permission'")
    lua.execute("PERMISSION = true")
    remove(lua, "{0, 0, 150, 50}")
    check(lua.eval("#MassTreeExterminator.jobs") == 1, "SRV-003 a yes from the game allows")
    lua.execute("finishJobs()")
    check(last_result(g).reason == 0 and len(g.MONEY) == 1, "SRV-003 and the area is bulldozed")


@test
def money_check_edge_cases():
    lua, g = server_game(pre="FARM = {money = 10, getBalance = function() return nil end}; "
                             "g_farmManager = {getFarmById = function(_, id) return FARM end}")
    world(lua)
    remove(lua, "{0, 0, 150, 50}")
    check(last_result(g).reason == 2 and len(g.DELETED) == 0,
          "SRV-012 getBalance without a number: the farm's money (10) decides")
    lua.execute("g_farmManager = {getFarmById = function() return nil end}")
    remove(lua, "{0, 0, 150, 50}")
    lua.execute("finishJobs()")
    check(last_result(g).reason == 3 and len(g.MONEY) == 0 and len(g.DELETED) == 0 and lua.eval("#MassTreeExterminator.jobs") == 0,
          "SRV-013 a farm the farm manager doesn't know is refused as 'no permission': nothing removed or charged")


@test
def unknown_or_spectator_farm_is_refused():
    lua, g = server_game(pre="KNOWN = {[1] = {money = 1000000}, [0] = {money = 1000000}}; "
                             "g_farmManager = {getFarmById = function(_, id) return KNOWN[id] end}")
    world(lua)
    lua.execute("PERMISSION = false; PLAYERS[CONN] = {farmId = 7}")
    remove(lua, "{0, 0, 150, 50}")
    check(last_result(g).reason == 3, "SRV-013 the permission comes first")
    lua.execute("PERMISSION = true")
    remove(lua, "{0/0, 0, 10, 10}")
    check(last_result(g).reason == 3, "SRV-013 an unknown farm is refused before the area is checked (invalid area)")
    remove(lua, "{0, 0, 5000, 50}")
    check(last_result(g).reason == 3, "SRV-013 an unknown farm is refused before the area is checked (too large)")
    lua.execute("PLAYERS[CONN] = {farmId = 0}")
    remove(lua, "{0, 0, 150, 50}")
    lua.execute("finishJobs()")
    check(last_result(g).reason == 3 and len(g.MONEY) == 0 and len(g.DELETED) == 0,
          "SRV-013 the spectator farm 0, though the farm manager knows it, is refused: nothing removed or charged")
    lua.execute("PLAYERS[CONN] = nil")
    remove(lua, "{0, 0, 150, 50}", farm=-1)
    check(last_result(g).reason == 3, "SRV-013 a farm id below 0 is refused")
    remove(lua, "{0, 0, 150, 50}", farm=7, conn="nil")
    check(lua.eval("#MassTreeExterminator.jobs") == 0 and len(g.MONEY) == 0, "SRV-013 the server's own player with an unknown farm too")
    lua.execute("PLAYERS[CONN] = {farmId = 1}")
    remove(lua, "{0, 0, 150, 50}")
    lua.execute("finishJobs()")
    check(last_result(g).reason == 0 and len(g.MONEY) == 1 and g.MONEY[1].farmId == 1, "SRV-013 a known farm bulldozes")
    lua.execute("g_farmManager = nil; PLAYERS[CONN] = {farmId = 0}")
    remove(lua, "{0, 0, 150, 50}")
    check(last_result(g).reason == 3, "SRV-013 without a farm manager the spectator farm is still refused")
    lua.execute("PLAYERS[CONN] = {farmId = 1}; addTree(20, 20)")
    remove(lua, "{0, 0, 150, 50}")
    check(lua.eval("#MassTreeExterminator.jobs") == 1, "SRV-013 without a farm manager only the farm id is checked")


if __name__ == "__main__":
    sys.exit(run_tests())
