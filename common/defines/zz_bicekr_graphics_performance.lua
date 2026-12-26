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
