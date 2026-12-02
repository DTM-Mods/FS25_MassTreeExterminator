"""Shared helpers for the spec tests (tests/run_spec_*.py): the engine stubs of run_stub.py, plus a loader that can
change the stubs before the mod's scripts load, recorders for drawing, the cursor and the network, and a tiny test
registry. The mod's real scripts are loaded unchanged, in the modDesc order, then the brush script.
"""
import sys

sys.dont_write_bytecode = True  # no __pycache__ in the repo

import run_stub  # noqa: E402
from run_stub import MOD_DIR, PRELUDE, check, load_texts, log_lines, raises, world  # noqa: E402,F401

SCRIPTS = ("scripts/events/MassTreeExterminatorRemoveEvent.lua", "scripts/events/MassTreeExterminatorResultEvent.lua",
           "scripts/MassTreeExterminator.lua", "scripts/ConstructionBrushMassTreeExterminator.lua")

# recorders put on top of the run_stub stubs
RECORDERS = r"""
LINES = {}
function drawDebugLine(x1, y1, z1, r1, g1, b1, x2, y2, z2, r2, g2, b2)
    LINES[#LINES+1] = {x1 = x1, y1 = y1, z1 = z1, r = r1, g = g1, b = b1, x2 = x2, y2 = y2, z2 = z2, r2 = r2, g2 = g2, b2 = b2}
end
function linesWithColor(r, g, b)
    local out = {}
    for _, l in ipairs(LINES) do
        if math.abs(l.r - r) < 1e-9 and math.abs(l.g - g) < 1e-9 and math.abs(l.b - b) < 1e-9 then out[#out+1] = l end
    end
    return out
end
function makeRecCursor()
    local c = makeCursor()
    c.calls = {}
    function c:setRotationEnabled(v) self.rotation = v end
    function c:setShape(s) self.shape = s end
    function c:setShapeSize(s) self.shapeSize = s end
    function c:setTerrainOnly(v) self.terrainOnly = v end
    function c:setColorMode(m) self.colorMode = m end
    return c
end
STREAM_BITS = {}
local writeUInt = streamWriteUIntN
function streamWriteUIntN(id, v, bits)
    STREAM_BITS[#STREAM_BITS+1] = bits
    writeUInt(id, v, bits)
end
"""


def load(pre="", post=""):
    """A fresh game with the mod loaded: `pre` runs after the stubs and before the scripts, `post` before loadMap."""
    lua = run_stub.lua51.LuaRuntime(unpack_returned_tuples=True)
    load_texts(lua)
    lua.execute(PRELUDE)
    lua.execute(RECORDERS)
    if pre:
        lua.execute(pre)
    for rel in SCRIPTS:
        lua.execute((MOD_DIR / rel).read_text(encoding="utf-8"))
    if post:
        lua.execute(post)
    lua.execute("MassTreeExterminator:loadMap('test')")
    return lua


def near(a, b, tol=1e-6):
    return a is not None and b is not None and abs(a - b) <= tol


def lua_list(t):
    """A Lua array as a Python list."""
    if t is None:
        return []
    return [t[i] for i in range(1, len(t) + 1)]


TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def run_tests():
    failed = 0
    for fn in TESTS:
        try:
            fn()
            print(f"ok      {fn.__name__}")
        except Exception as e:  # noqa: BLE001 - a Lua error in the mod is a failed test too
            failed += 1
            print(f"FAILED  {fn.__name__}: {e}")
    if failed:
        print(f"{failed} of {len(TESTS)} failed")
        return 1
    print(f"all {len(TESTS)} passed")
    return 0
