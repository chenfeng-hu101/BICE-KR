-- BICE-KR Clausewitz CPU Draw-Call & GPU Culling Defines (macOS Metal/OpenGL & Windows DX11)
-- Verified verbatim against live BICE 12.10.1 `00_graphics.lua`.
-- Cuts main-thread mesh streaming hitches, frontline/border spline CPU tests, and zoomed-out shadow/refraction passes.

NDefines_Graphics.NGraphics.MAX_MESHES_LOADED_PER_FRAME = 5
NDefines_Graphics.NGraphics.DRAW_SHADOWS_CUTOFF = 320
NDefines_Graphics.NGraphics.DRAW_REFRACTIONS_CUTOFF = 200
NDefines_Graphics.NGraphics.ROOT_FRONT_MAX_INTERSECTION_TESTS_FRONT = 20
NDefines_Graphics.NGraphics.ROOT_FRONT_MAX_INTERSECTION_TESTS_ORDER = 18
NDefines_Graphics.NGraphics.GRADIENT_BORDERS_FIELD_COUNTRY_REFRESH = 18
NDefines_Graphics.NGraphics.RAID_ARROW_NAVAL_SUBDIVISIONS = 12
NDefines_Graphics.NGraphics.RAID_ARROW_LAND_SUBDIVISIONS = 12

-- High-concurrency global naval battle & ocean entity GPU / main-render-thread culling:
-- Cuts zoomed-out naval battle FX, stacked coalition task-force icons, 3D convoy ship spam,
-- floating combat damage text layout, and 3D carrier/nav-bomber swarm draw calls (macOS Metal & Windows DX11).
NDefines_Graphics.NGraphics.NAVAL_COMBAT_DISTANCE_CUTOFF = 1100
NDefines_Graphics.NGraphics.NAVAL_MISSION_ICONS_DISTANCE_CUTOFF = 1200
NDefines_Graphics.NGraphics.NAVAL_MISSION_TASK_FORCES_GROUP_BY_ALLEGIANCE_CUTOFF = 300
NDefines_Graphics.NGraphics.SHIPS_DISTANCE_CUTOFF = 180
NDefines_Graphics.NGraphics.NAVAL_MINES_DISTANCE_CUTOFF = 500
NDefines_Graphics.NGraphics.NAVAL_DOMINANCE_ICON_MAX_DRAW_DISTANCE = 750.0
NDefines_Graphics.NGraphics.TRADE_ROUTE_MAX_NUM_CONVOYS = 2
NDefines_Graphics.NGraphics.TRADE_ROUTE_NUM_CONVOYS_SCALE_FACTOR = 0.2
NDefines_Graphics.NGraphics.TRADE_ROUTE_CONVOY_SLEEP_TIME = 5.0
NDefines_Graphics.NGraphics.PROVINCE_ANIM_TEXT_DISTANCE_CUTOFF = 400
NDefines_Graphics.NAirGfx.BOMBERS_DIVISION_FACTOR = 80
NDefines_Graphics.NAirGfx.FIGHTERS_DIVISION_FACTOR = 80
NDefines_Graphics.NAirGfx.MAX_BOMBING_SCENARIOS = 1
NDefines_Graphics.NAirGfx.MAX_PATROL_SCENARIOS = 1
NDefines_Graphics.NAirGfx.MAX_DOGFIGHTS_SCENARIOS = 2
