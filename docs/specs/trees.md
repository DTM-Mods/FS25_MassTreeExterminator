# Trees (TREE)
Which trees are in an area and whose they are, and how the server removes them: the way the game's stump cutter does,
a batch per frame, with the stump a removed tree leaves behind swept up too.

## Which trees
- **TREE-001** A tree counts only when it is a standing, never-cut tree (the test of the game's `gsTreeCut` command):
  an existing mesh split shape with a split type other than 0, a static rigid body, not split. Felled logs
  (dynamic), stumps and cut trees (split) and shapes without a split type don't count.
- **TREE-002** Trees are found with one `overlapBox` over the area: centered on the area at the terrain height, half
  the area's size wide on each axis (at least 0.1 m), 500 m high, with `CollisionFlag.TREE`, static bodies only.
- **TREE-003** Only trees whose trunk (the shape's position) stands in the area count, edges included; a tree outside
  whose crown reaches in doesn't. A shape the box hits twice counts once.
- **TREE-004** Without `overlapBox` or `CollisionFlag.TREE` the log warns and the area has no trees.
- **TREE-005** A tree whose trunk stands on the farm's own land is the farm's to remove; a tree on other land (another
  farm's, or land nobody owns) is counted apart as one that stays.
- **TREE-006** Own land is land whose farmland owner (`getOwnerIdAtWorldPosition`) is the farm; without that function
  the farmland manager's `getIsOwnedByFarmAtWorldPosition` decides; without a farmland manager, or for a position
  that is not a number, no land is own land.

## Removing
- **TREE-010** The server removes a tree with `deleteSplitShape` (a plain `delete` only when the engine has no
  `deleteSplitShape`) and tells `g_treePlantManager:removingSplitShape` about it, and only when it is still a
  standing tree at that moment; one that is gone or was cut meanwhile is skipped and not charged.
- **TREE-011** In the game `deleteSplitShape` removes the whole tree (the split shape and its far LOD model) and the
  removal reaches every client. [manual]
- **TREE-012** A removal is spread over frames: first the wood around the job's trees is recorded, 100 trees per
  frame, then the trees are deleted, 100 per frame.
- **TREE-013** When a job is done the collision map (`setCollisionMapAreaDirty`) and the AI system (`setAreaDirty`)
  are marked dirty over the area plus 10 m on every side.
- **TREE-014** One job runs at a time: a second request is queued and done after the first one is finished.
- **TREE-015** The jobs run only where the game is the server: a client's update never removes, sweeps or charges
  anything.

## Stumps
- **TREE-020** Static wood (a static split shape with a split type, cut or not) that is new within 1.5 m of a removed
  tree's base after the removal is the stump it left behind, and is removed too, the same way and free of charge.
- **TREE-021** Wood that was within 1.5 m of any tree of the job before the removal (a neighboring tree, an older
  stump) is never removed by the stump sweep.
- **TREE-022** The stumps are swept right after the last tree is deleted and once more 1,000 ms later; the job is
  done, charged and answered only after the second sweep.
- **TREE-023** The first stump the mod finds is logged once ("stump left at a removed tree") with its details.
- **TREE-024** A removed tree's own id doesn't count as wood that was there before: when the engine gives that id to
  new wood at the tree's base, the sweep removes it as the stump.
- **TREE-025** Without the engine's `overlapSphere` no stump is found or swept; the trees are still removed and
  charged.
