/* ==========================================================================
   The University of Manchester · Core 3D Architectural Engine & PBR Studio
   - Rice-Caliber Restrained 512x512 PBR Textures (Diffuse + Bump + Roughness + Night Emissive)
   - Driven by Verified 98-Building Ground-Truth Specs (real WWR, bay_width_m, hexes, roofs)
   - 5-Material Standard (Wall, Roof, Trim, Accent, Solid Blank Wall) + Dynamic Custom Slots (5+)
   - Shared Outward-Normal-Verified 3D Geometry Toolkit (window.UOM_GEO)
   - Real OSM building:part Multi-Volume Builder + Verified-Spec Default Builder
   - Photo-Accurate Elevation Banner SVGs (window.UOM_ARCH.makeBannerSVG)
   ========================================================================== */
(function (global) {
  'use strict';

  const DEG = Math.PI / 180;
  const RAD = 180 / Math.PI;

  const SLOT_WALL = 0;
  const SLOT_ROOF = 1;
  const SLOT_TRIM = 2;
  const SLOT_ACCENT = 3;
  const SLOT_SOLID = 4;

  let _maxAnisotropy = 8;
  let _isNight = false;

  // Texture, Material & Per-Building Caches (Zero per-frame allocation)
  const _texCache = Object.create(null);
  const _structTexCache = Object.create(null);
  const _solidTexCache = Object.create(null);
  const _roofTexCache = Object.create(null);
  const _customMatCache = Object.create(null);
  const _archMatCache = Object.create(null);
  const _zoningMatCache = Object.create(null);
  const _extraMatDefsById = Object.create(null);
  const _buildingTopY = Object.create(null);
  const _nightMats = []; // { mat, dayInt, nightInt, dayEnv, nightEnv }

  // Synced verbatim (compact runtime fields) from verified_98_specs.json
  // (Auto-refreshed from verified_98_specs.json by bundle.py between the SPECS markers below.)
  const EMBEDDED_SPECS = /*__SPECS_BEGIN__*/{"M01":{"name":"Weston Hall","massing_type":"domestic_brick_courtyard_pitched","use_osm_parts":false,"facade":{"primary_material":"light_buff_red_brick","wall_hex":"#B88468","wall_hex2":"#A36F55","trim_hex":"#D4C6B4","plinth_hex":"#7D594A","glass_hex":"#3B4B59","mullion_hex":"#E2DFD9","wwr":0.26,"bay_width_m":3.6,"floors_visible":4,"window_style":"sparse_punched_rect","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"Domestic-scale 1991/2000 residential brickwork in warm pale buff-red tones with projecting brick bays, white/cream window frames, pitched gables, and low-rise human scale contrasting with adjacent Sackville St towers."},"roof":{"shape":"pitched_slate","roof_hex":"#4B525B","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M02":{"name":"Manchester Conference Centre and Pendulum Hotel","massing_type":"modern_brick_hotel_conservatory","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#A25341","wall_hex2":"#8C4536","trim_hex":"#CFC8BE","plinth_hex":"#6E4B42","glass_hex":"#3C5162","mullion_hex":"#4B5056","wwr":0.34,"bay_width_m":4.0,"floors_visible":6,"window_style":"sparse_punched_rect","ground_floor":"recessed_glass","solid_end_walls":true,"special_details":"1990s institutional red-brick cladding with subtle horizontal string courses, glazed ground-level conservatory bar facing the courtyard garden, and glazed main conference entrance canopy on Sackville Street."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#7B7F82","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M03":{"name":"John Garside Building","massing_type":"split_limestone_copper_biotech","use_osm_parts":false,"facade":{"primary_material":"buff_limestone","wall_hex":"#D2C8B6","wall_hex2":"#6B5242","trim_hex":"#5C646B","plinth_hex":"#8B847B","glass_hex":"#466378","mullion_hex":"#3B4046","wwr":0.38,"bay_width_m":4.8,"floors_visible":6,"window_style":"electrophoretic_band_slits","ground_floor":"recessed_glass","solid_end_walls":true,"special_details":"Dual-material civic science facade: pale buff limestone cladding on street-facing offices contrasted against weathered brown-bronze copper rainscreen panels on the laboratory block, with DNA electrophoretic-band slit windows on the north elevation."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#6E7377","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M04":{"name":"George Begg Building","massing_type":"brutalist_concrete_lab_block","use_osm_parts":false,"facade":{"primary_material":"precast_concrete","wall_hex":"#A9A59B","wall_hex2":"#8E8A81","trim_hex":"#74716B","plinth_hex":"#6A6864","glass_hex":"#2D3842","mullion_hex":"#33363A","wwr":0.28,"bay_width_m":5.5,"floors_visible":3,"window_style":"horizontal_ribbon_band","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"Utilitarian 1974 Fairhurst brutalist concrete box with heavy exposed-aggregate precast panels, deep concrete floor spandrels, high solid-to-void ratio over basement/ground engineering labs, and stark rectilinear massing."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#7D7F80","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M05":{"name":"Masdar Building（石墨烯工程创新中心）","massing_type":"glazed_industrial_lab_box","use_osm_parts":false,"facade":{"primary_material":"curtain_wall_glass","wall_hex":"#2A2F37","wall_hex2":"#8C939C","trim_hex":"#D8DCE0","plinth_hex":"#6E7175","glass_hex":"#4E6E85","mullion_hex":"#2B3036","wwr":0.42,"bay_width_m":6.0,"floors_visible":3,"window_style":"horizontal_ribbon_band","ground_floor":"double_height_showcase","solid_end_walls":true,"special_details":"Rafael Vinoly high-tech modular lab box: tall double-height clear glass showcase front revealing cleanroom/pilot-plant interiors along Mancunian Way, framed by crisp dark charcoal/silver-grey metal cladding panels and precast concrete base."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#6E747C","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M06":{"name":"Sugden Sports Centre","massing_type":"solid_brick_sports_hall","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#9E5544","wall_hex2":"#545C66","trim_hex":"#454D56","plinth_hex":"#6E483E","glass_hex":"#3B5263","mullion_hex":"#32383F","wwr":0.16,"bay_width_m":6.5,"floors_visible":2,"window_style":"solid_cladding_slits","ground_floor":"recessed_glass","solid_end_walls":true,"special_details":"Mostly windowless large-span 1998 red-brick sports hall volume with dark grey-blue metal fascia trim and recessed glazed lobby along Grosvenor Street (avoid fake multi-storey office window grids!)."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#757A80","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M07":{"name":"Oddfellows Hall","massing_type":"edwardian_white_terracotta_baroque","use_osm_parts":false,"facade":{"primary_material":"glazed_white_terracotta","wall_hex":"#EAE3D2","wall_hex2":"#DDD4C0","trim_hex":"#F4EFE4","plinth_hex":"#C8BFA9","glass_hex":"#2E3C47","mullion_hex":"#EAE3D2","wwr":0.28,"bay_width_m":4.5,"floors_visible":3,"window_style":"edwardian_arched_sash","ground_floor":"stone_arcade","solid_end_walls":false,"special_details":"CORRECTION from v2 red-brick error: glistening cream-white glazed terracotta/faience Edwardian Baroque palace with rusticated base, giant fluted Ionic colonnade, carved swags, balustraded parapet, and domed 3-bay open Ionic corner pavilion."},"roof":{"shape":"pitched_slate","roof_hex":"#444B52","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M08":{"name":"Nancy Rothwell Building","massing_type":"mecd_charcoal_fin_terrace","use_osm_parts":false,"facade":{"primary_material":"dark_metal_vertical_fins","wall_hex":"#2A2D32","wall_hex2":"#3B3E44","trim_hex":"#1E2126","plinth_hex":"#3A3735","glass_hex":"#4B687D","mullion_hex":"#1D2024","wwr":0.48,"bay_width_m":6.0,"floors_visible":7,"window_style":"vertical_fin_screened_ribbons","ground_floor":"double_height_showcase","solid_end_walls":false,"special_details":"PHOTO-VERIFIED CORRECTION from v2: matte charcoal-black metal envelope with dense rhythmic vertical black aluminium fins over horizontal glass bands, double-height transparent ground maker-space plinth, dark brick secondary plinth accents, and long open black steel space-frame rooftop pergola."},"roof":{"shape":"stepped_terrace","roof_hex":"#5E6B58","has_penthouses":true,"has_skylights":true,"has_green_roof":true}},"M09":{"name":"Engineering Building B","massing_type":"mecd_dark_brick_lab_block","use_osm_parts":false,"facade":{"primary_material":"dark_waterstruck_brick","wall_hex":"#453E3B","wall_hex2":"#353231","trim_hex":"#282A2E","plinth_hex":"#332F2D","glass_hex":"#3E5668","mullion_hex":"#22252A","wwr":0.3,"bay_width_m":6.5,"floors_visible":5,"window_style":"sparse_punched_rect","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"Heavy-duty MECD laboratory block in dark textured charcoal-brown brick with oversized masonry piers, deep spandrel bands, integrated dark metallic ventilation louvre panels, and flat green/plant roof (NO sawtooth domes)."},"roof":{"shape":"flat_green_sedum","roof_hex":"#626E5B","has_penthouses":true,"has_skylights":false,"has_green_roof":true}},"M10":{"name":"Booth Street East Building","massing_type":"modern_steel_glass_atrium","use_osm_parts":false,"facade":{"primary_material":"curtain_wall_glass","wall_hex":"#AEB5BC","wall_hex2":"#7E8790","trim_hex":"#4B525A","plinth_hex":"#6E7379","glass_hex":"#4B6D84","mullion_hex":"#3B424A","wwr":0.52,"bay_width_m":4.8,"floors_visible":5,"window_style":"curtain_wall_mullions","ground_floor":"recessed_glass","solid_end_walls":false,"special_details":"CORRECTION from v2 midcentury_stone: 1997 ORMS late-modernist steel-and-glass composition with crisp silver-grey metal panels, expressed steel mullions, and roof-mounted zero-carbon air-source heat pumps."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#7E8387","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M11":{"name":"York Street Building","massing_type":"mecd_brick_hv_showcase_box","use_osm_parts":false,"facade":{"primary_material":"dark_waterstruck_brick","wall_hex":"#4B3F3B","wall_hex2":"#313439","trim_hex":"#25282D","plinth_hex":"#36312F","glass_hex":"#3D5566","mullion_hex":"#23262B","wwr":0.22,"bay_width_m":7.0,"floors_visible":4,"window_style":"double_height_glazed_front","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"Monumental high-voltage laboratory hall in dark industrial brick with very low overall window density (predominantly solid brick Faraday cage walls) punctuated by massive showcase lab windows with retractable steel RF shutters."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#666B70","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M12":{"name":"Alliance Manchester Business School","massing_type":"ambs_glass_fins_and_redbrick_wings","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#B45A42","wall_hex2":"#2E333A","trim_hex":"#8B3B6B","plinth_hex":"#5E433B","glass_hex":"#3E5D73","mullion_hex":"#252930","wwr":0.48,"bay_width_m":5.2,"floors_visible":7,"window_style":"horizontal_ribbon_band","ground_floor":"double_height_showcase","solid_end_walls":true,"special_details":"PHOTO-VERIFIED CORRECTION (NOT pale limestone!): front Oxford Rd 4F cantilevered dark-framed glass box (~80% glass) with colourful vertical purple (#7B3B7E), magenta (#A83268), amber (#D48A2C) & orange-red (#C94C32) translucent glass fins, fused to 1970s warm orange-red brick wings (~36% ribbon windows) and an 8-10F red-brick rear tower with a cylindrical red-brick roof drum."},"roof":{"shape":"stepped_terrace","roof_hex":"#72767A","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M13":{"name":"Crawford House","massing_type":"brutalist_redbrick_podium_tower","use_osm_parts":true,"facade":{"primary_material":"red_accrington_brick","wall_hex":"#9E4637","wall_hex2":"#863A2D","trim_hex":"#B5ADA2","plinth_hex":"#6E352B","glass_hex":"#2F3D48","mullion_hex":"#303338","wwr":0.32,"bay_width_m":4.8,"floors_visible":7,"window_style":"horizontal_ribbon_band","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"CORRECTION from v2 midcentury_stone: Wilson & Womersley 1970s Precinct architecture clad in rich red Accrington brickwork and red ceramic tiles (matching OSM building:colour=red) with deep recessed dark horizontal strip windows and solid brick stair towers."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#76797B","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M14":{"name":"Crawford House Lecture Theatres","massing_type":"solid_redbrick_lecture_box","use_osm_parts":false,"facade":{"primary_material":"red_accrington_brick","wall_hex":"#9B4435","wall_hex2":"#82382C","trim_hex":"#ADA59B","plinth_hex":"#6B342A","glass_hex":"#2D3944","mullion_hex":"#2E3136","wwr":0.15,"bay_width_m":6.0,"floors_visible":2,"window_style":"solid_cladding_slits","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"CORRECTION from v2 midcentury_stone: matches M13's Wilson & Womersley red Accrington brick & red ceramic tile palette; almost completely solid windowless upper walls enclosing tiered auditoria."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#75787A","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M15":{"name":"Prospect House","massing_type":"midcentury_grey_curtain_block","use_osm_parts":false,"facade":{"primary_material":"precast_concrete","wall_hex":"#A6ABB0","wall_hex2":"#8B9197","trim_hex":"#C4C8CC","plinth_hex":"#70757B","glass_hex":"#3C5364","mullion_hex":"#343940","wwr":0.44,"bay_width_m":4.2,"floors_visible":4,"window_style":"horizontal_ribbon_band","ground_floor":"recessed_glass","solid_end_walls":true,"special_details":"MAJOR CORRECTION from v2 edwardian_redbrick: mid-late 20th-century grey concrete & curtain-wall glazed office block (verified via OSM building:colour=grey and Manchester planning ref 143983/FO/2025)."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#7D8287","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M68":{"name":"James Chadwick Building","massing_type":"modern_brick_metal_pilot_plant","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#9C5B4B","wall_hex2":"#8C939B","trim_hex":"#454B52","plinth_hex":"#5E5A58","glass_hex":"#3F5A6E","mullion_hex":"#2B3036","wwr":0.32,"bay_width_m":5.0,"floors_visible":5,"window_style":"tall_vertical_slits","ground_floor":"recessed_glass","solid_end_walls":true,"special_details":"Halliday Meecham 2011 industrial-academic hybrid: warm contemporary brickwork paired with muted silver-grey rainscreen panels, dark anthracite vertical window frames, and prominent mechanical ventilation louvres for chemical engineering pilot plants."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#72777C","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M69":{"name":"National Graphene Institute","massing_type":"ngi_black_veil_glass","use_osm_parts":false,"facade":{"primary_material":"perforated_black_steel","wall_hex":"#1B1E22","wall_hex2":"#B8BEC5","trim_hex":"#121417","plinth_hex":"#22252A","glass_hex":"#3B5E78","mullion_hex":"#181B1F","wwr":0.28,"bay_width_m":6.0,"floors_visible":5,"window_style":"black_veil_cutouts","ground_floor":"double_height_showcase","solid_end_walls":true,"special_details":"PHOTO-VERIFIED: predominantly solid glossy jet-black Rimex stainless steel veil (only ~28% glazing in crisp horizontal slot cutouts + angled street-level cleanroom window), topped by a contrasting diagonally sloping pale silver-grey perforated steel roof veil and silver exhaust stacks."},"roof":{"shape":"flat_green_sedum","roof_hex":"#667A59","has_penthouses":true,"has_skylights":true,"has_green_roof":true}},"M76":{"name":"Hyatt Regency Manchester","massing_type":"stepped_highrise_tower","use_osm_parts":false,"facade":{"primary_material":"dark_grey_rainscreen_bronze_glass","wall_hex":"#3B4048","wall_hex2":"#A86C4A","trim_hex":"#A86C4A","plinth_hex":"#3B3E44","glass_hex":"#455B6C","mullion_hex":"#6E6054","wwr":0.38,"bay_width_m":4.2,"floors_visible":19,"window_style":"curtain_wall_mullions","ground_floor":"recessed_glass","solid_end_walls":false,"special_details":"Verified from Manchester City Council planning spec: dark-grey lower rainscreen panels and lighter opaque grey fritted upper panels combined with bronze-toned curtain walling and projecting aluminium mullion caps across 19 storeys."},"roof":{"shape":"stepped_terrace","roof_hex":"#9A6242","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M77":{"name":"Alliance Manchester Business School Executive Education Centre","massing_type":"modern_curtain_fins","use_osm_parts":false,"facade":{"primary_material":"curtain_wall_glass","wall_hex":"#5E636A","wall_hex2":"#8A8D91","trim_hex":"#7D6F62","plinth_hex":"#45484E","glass_hex":"#466073","mullion_hex":"#33373D","wwr":0.52,"bay_width_m":4.8,"floors_visible":5,"window_style":"curtain_wall_mullions","ground_floor":"double_height_showcase","solid_end_walls":false,"special_details":"Matches the 2019 Booth Street West Hyatt/AMBS architectural palette: mid/dark-grey rainscreen panels, warm bronze-grey metal trim, expansive glazed seminar bays, and acoustic-louvred roof plant screen."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#6E7277","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M78":{"name":"Royce Hub Building","massing_type":"royce_barcode_vertical_tower","use_osm_parts":false,"facade":{"primary_material":"white_composite_dark_glass_stripes","wall_hex":"#E3E6EA","wall_hex2":"#252930","trim_hex":"#C8CDD4","plinth_hex":"#2A2E35","glass_hex":"#263645","mullion_hex":"#1E2228","wwr":0.5,"bay_width_m":4.5,"floors_visible":9,"window_style":"barcode_vertical_stripes","ground_floor":"piloti_stilts","solid_end_walls":false,"special_details":"PHOTO-VERIFIED: stark vertical black-and-white 'barcode' striping alternating pale silver-white solid composite metal fins/panels (#E3E6EA) with dark charcoal vertical glazed/louvred strips (#252930), plus undercut double-height glazed entrance corner on white cylindrical columns."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#6E7378","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M80":{"name":"Sackville Street Building","massing_type":"edwardian_palace_domes","use_osm_parts":false,"facade":{"primary_material":"edwardian_red_brick_terracotta","wall_hex":"#A84A34","wall_hex2":"#C46D48","trim_hex":"#D8B68C","plinth_hex":"#7A3D31","glass_hex":"#2B3A47","mullion_hex":"#E2DACB","wwr":0.32,"bay_width_m":4.6,"floors_visible":5,"window_style":"edwardian_arched_sash","ground_floor":"stone_arcade","solid_end_walls":false,"special_details":"PHOTO-VERIFIED: deep warm red-orange brick and ornate moulded red/buff Burmantofts terracotta with paired/tripled vertical sash windows, steep dark blue-grey Welsh slate mansard/pitched roofs, gabled red-brick dormers, pale-green verdigris copper Godlee Observatory cupola (#7EA695), and flat-capped stepped square tower."},"roof":{"shape":"copper_domes_pitched","roof_hex":"#454D57","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M81":{"name":"Renold Building","massing_type":"brutalist_stilts_zigzag","use_osm_parts":true,"facade":{"primary_material":"off_white_precast_concrete","wall_hex":"#E2DFD7","wall_hex2":"#CFCBC2","trim_hex":"#F0EDE6","plinth_hex":"#B8B4AC","glass_hex":"#3B5263","mullion_hex":"#3C4045","wwr":0.34,"bay_width_m":5.2,"floors_visible":7,"window_style":"zigzag_concrete_bays","ground_floor":"piloti_stilts","solid_end_walls":true,"special_details":"PHOTO-VERIFIED: smooth off-white/pale grey-white precast concrete tower with 7-bay gridded windows & faceted zigzag acoustic east bays, WIDE SOLID WINDOWLESS white end walls, all-glass corner stair shaft, wide blank elevated horizontal podium (~10% glass) on open piloti stilts, and concave butterfly 'bow-tie' concrete shell roof."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#CCC9C0","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M82":{"name":"Manchester Aquatics Centre","massing_type":"curved_wave_aquatics","use_osm_parts":true,"facade":{"primary_material":"standing_seam_metal_glass","wall_hex":"#B4BCC4","wall_hex2":"#C97553","trim_hex":"#8B949E","plinth_hex":"#7D8287","glass_hex":"#4B738C","mullion_hex":"#4D545C","wwr":0.42,"bay_width_m":6.5,"floors_visible":2,"window_style":"parabolic_arched_glass_gable","ground_floor":"double_height_showcase","solid_end_walls":true,"special_details":"PHOTO-VERIFIED: giant asymmetrical parabolic arched glass gable (~70% glass) beneath sweeping double-curved standing-seam silver-grey metal wave roof, flanked at Oxford Road entrance by TWIN warm salmon-orange/terracotta brick vertical pylons (#C97553), with solid pale-grey metal cladding & concrete plinth along flank walls."},"roof":{"shape":"curved_wave_metal","roof_hex":"#A9B2BC","has_penthouses":false,"has_skylights":true,"has_green_roof":false}},"M16":{"name":"Humanities Bridgeford Street","massing_type":"brutalist_concrete_courtyard","use_osm_parts":false,"facade":{"primary_material":"textured_precast_concrete","wall_hex":"#9E9D98","wall_hex2":"#888782","trim_hex":"#B4B3AE","plinth_hex":"#75746F","glass_hex":"#2A363E","mullion_hex":"#3B3F44","wwr":0.28,"bay_width_m":5.5,"floors_visible":2,"window_style":"horizontal_ribbon_band","ground_floor":"recessed_glass","solid_end_walls":true,"special_details":"Uncompromising 1970 brutalist board-marked/exposed-aggregate grey concrete panels with strong horizontal slab bands, deeply recessed dark-framed windows, and generous blank concrete stretches around an internal courtyard."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#7B7D80","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M17":{"name":"Arthur Lewis Building","massing_type":"modern_curtain_louvres","use_osm_parts":false,"facade":{"primary_material":"rainscreen_panel_and_curtain_wall","wall_hex":"#B65B40","wall_hex2":"#3C424A","trim_hex":"#ECEEEB","plinth_hex":"#5E646B","glass_hex":"#4B7E84","mullion_hex":"#7A828A","wwr":0.4,"bay_width_m":4.8,"floors_visible":4,"window_style":"sparse_punched_rect","ground_floor":"double_height_showcase","solid_end_walls":false,"special_details":"BREEAM Very Good 2007 facade with prominent external silver-aluminium horizontal brise-soleil solar shading louvres projecting across the main glazed curtain-wall elevations, balanced by solid pale stone-grey cladding bays."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#B4BEB9","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M18":{"name":"University Place","massing_type":"uniplace_zinc_drum_terracotta","use_osm_parts":true,"facade":{"primary_material":"ribbed_zinc_drum_and_terracotta_brick","wall_hex":"#B4BBC2","wall_hex2":"#D69B72","trim_hex":"#CFD5DB","plinth_hex":"#3B434B","glass_hex":"#2F4554","mullion_hex":"#4B525A","wwr":0.25,"bay_width_m":4.8,"floors_visible":5,"window_style":"solid_drum_and_punched_rear","ground_floor":"glazed_drum_plinth","solid_end_walls":true,"special_details":"CRITICAL PHOTO-VERIFIED RULE: The cylindrical brushed pewter/silver-grey ribbed zinc 'Tin Can' drum has ZERO upper windows (solid vertical/ribbed metallic cladding above a fully glazed 1F circular plinth); only the taller warm buff/orange-brown brick rear wings have punched rectangular windows (~35% WWR)."},"roof":{"shape":"drum_flat_silver","roof_hex":"#9FA6AD","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M19":{"name":"Waterloo Place","massing_type":"georgian_redbrick_terrace","use_osm_parts":false,"facade":{"primary_material":"georgian_red_brick","wall_hex":"#9B503E","wall_hex2":"#844233","trim_hex":"#E2DDD2","plinth_hex":"#6E5D50","glass_hex":"#253038","mullion_hex":"#ECE8DF","wwr":0.24,"bay_width_m":4.0,"floors_visible":3,"window_style":"georgian_sash_grid","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"Grade II listed 1832 domestic Georgian terrace: crisp white-painted timber sash windows with stone lintels/sills, classical white Doric-columned entrance doorcases with semi-circular fanlights, and regular red-brick chimney stacks."},"roof":{"shape":"pitched_slate","roof_hex":"#4B535B","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M20":{"name":"Kilburn Building","massing_type":"brutalist_brick_fins","use_osm_parts":true,"facade":{"primary_material":"rust_red_brick_piers","wall_hex":"#9C4D3B","wall_hex2":"#823D2E","trim_hex":"#2D3136","plinth_hex":"#4B3A34","glass_hex":"#222E36","mullion_hex":"#2A2E33","wwr":0.27,"bay_width_m":3.6,"floors_visible":4,"window_style":"tall_vertical_slits","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"PHOTO-VERIFIED (#22): Deep vertical rust-red/terracotta brick fins ('CPU heatsink' rhythm) with narrow recessed vertical slit windows, heavy overhanging dark charcoal-black roof fascia band, and a projecting white-framed 2F box window on the Oxford Rd frontage."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#7D7B78","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M21":{"name":"Information Technology Building","massing_type":"brutalist_brick_fins","use_osm_parts":false,"facade":{"primary_material":"rust_red_brick_piers","wall_hex":"#994B3A","wall_hex2":"#7F3B2D","trim_hex":"#30343A","plinth_hex":"#4E3C35","glass_hex":"#232F38","mullion_hex":"#2E3238","wwr":0.24,"bay_width_m":4.2,"floors_visible":4,"window_style":"tall_vertical_slits","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"Sister BDP 1970s UMRCC brutalist block to Kilburn: heavy rust-red brick walls with narrow vertical recessed glazing strips, large windowless server/plant wall expanses, and dark charcoal roof edge fascia."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#8A4D3E","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M22":{"name":"Dental Hospital","massing_type":"interwar_redbrick_stone_bands","use_osm_parts":false,"facade":{"primary_material":"red_brick_with_stone_bands","wall_hex":"#9C503C","wall_hex2":"#E5DEC9","trim_hex":"#EAE4D3","plinth_hex":"#E3DCC8","glass_hex":"#2B3A45","mullion_hex":"#D8D4CA","wwr":0.36,"bay_width_m":4.2,"floors_visible":5,"window_style":"sparse_punched_rect","ground_floor":"stone_arcade","solid_end_walls":true,"special_details":"Hubert Worthington 1939-40 civic red-brick architecture accented with bold horizontal white Portland stone cornice/sill bands, pale stone entrance portico, and clean punched clinic windows."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#8B8A84","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M23":{"name":"Martin Harris Centre for Music and Drama","massing_type":"edwardian_redbrick_zinc_infill","use_osm_parts":false,"facade":{"primary_material":"red_brick_terracotta_and_zinc","wall_hex":"#9C493A","wall_hex2":"#9AA2AA","trim_hex":"#C9AF91","plinth_hex":"#785D4C","glass_hex":"#283842","mullion_hex":"#4A4F55","wwr":0.26,"bay_width_m":4.8,"floors_visible":3,"window_style":"edwardian_arched_sash","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"Architectural hybrid: Edwardian red-brick facades with buff terracotta/sandstone bands and arched windows flanking a modern silver-grey zinc standing-seam acoustic performance hall block."},"roof":{"shape":"pitched_slate","roof_hex":"#4E565E","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M24":{"name":"Coupland Building 1","massing_type":"edwardian_redbrick_terracotta","use_osm_parts":false,"facade":{"primary_material":"edwardian_red_brick","wall_hex":"#9E4A3A","wall_hex2":"#863E30","trim_hex":"#CFC2AE","plinth_hex":"#7D6A5A","glass_hex":"#25333C","mullion_hex":"#D8D3C8","wwr":0.28,"bay_width_m":4.2,"floors_visible":4,"window_style":"edwardian_arched_sash","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"1901-1912 J.W. Beaumont Edwardian academic red brick with crisp pale sandstone lintels, keystones, horizontal stone stringcourses, and historic computing heritage plaque."},"roof":{"shape":"pitched_slate","roof_hex":"#4B525A","has_penthouses":false,"has_skylights":true,"has_green_roof":false}},"M25":{"name":"Manchester Museum","massing_type":"waterhouse_gothic_green_terracotta","use_osm_parts":true,"facade":{"primary_material":"darley_dale_sandstone","wall_hex":"#BEA890","wall_hex2":"#3E7058","trim_hex":"#D6C2A2","plinth_hex":"#857462","glass_hex":"#253439","mullion_hex":"#8E7B68","wwr":0.28,"bay_width_m":4.8,"floors_visible":4,"window_style":"gothic_lancet_mullioned","ground_floor":"gothic_arched_base","solid_end_walls":true,"special_details":"PHOTO-VERIFIED: Warm golden-buff Darley Dale sandstone (68-75% solid masonry) with stepped buttresses, pinnacle finials, pointed Gothic arches, terracotta-red clay tile roof with continuous glass ridge lantern, PLUS Purcell's 2023 emerald green-glazed terracotta courtyard wing (#3E7058)."},"roof":{"shape":"pitched_terracotta","roof_hex":"#B1573C","has_penthouses":false,"has_skylights":true,"has_green_roof":false}},"M26":{"name":"Rutherford Building","massing_type":"edwardian_redbrick_terracotta","use_osm_parts":false,"facade":{"primary_material":"edwardian_red_brick","wall_hex":"#9E4A3A","wall_hex2":"#883F31","trim_hex":"#D0C0A8","plinth_hex":"#7D6A59","glass_hex":"#25333B","mullion_hex":"#DAD5C9","wwr":0.28,"bay_width_m":4.5,"floors_visible":4,"window_style":"edwardian_arched_sash","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"Grade II listed 1900 J.W. Beaumont red-brick laboratory with generous buff sandstone & terracotta quoins, stringcourses, arched doorway hood, and tall white-framed multi-pane sash windows."},"roof":{"shape":"pitched_slate","roof_hex":"#4B535B","has_penthouses":false,"has_skylights":true,"has_green_roof":false}},"M27":{"name":"Alan Turing Building","massing_type":"turing_gunmetal_fingers_pergola","use_osm_parts":false,"facade":{"primary_material":"gunmetal_zinc_cladding","wall_hex":"#5C646D","wall_hex2":"#484F57","trim_hex":"#B8C0C8","plinth_hex":"#373B41","glass_hex":"#2A3D4A","mullion_hex":"#3C4249","wwr":0.33,"bay_width_m":5.0,"floors_visible":4,"window_style":"horizontal_ribbon_band","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"PHOTO-VERIFIED (#22): Three bold cantilevered gunmetal/slate-grey metallic zinc finger blocks (NOT ochre brick/terracotta!), flush narrow horizontal ribbon windows, dark charcoal brick ground plinth, and iconic pale silver-grey skeletal steel oversailing roof pergola."},"roof":{"shape":"flat_pergola_pv","roof_hex":"#6E757D","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M28":{"name":"Coupland Building 3","massing_type":"waterhouse_buffbrick_gothic","use_osm_parts":false,"facade":{"primary_material":"pale_buff_brick_and_sandstone","wall_hex":"#C8B594","wall_hex2":"#B79E82","trim_hex":"#D8C5A6","plinth_hex":"#877664","glass_hex":"#253439","mullion_hex":"#8D7B68","wwr":0.27,"bay_width_m":4.6,"floors_visible":4,"window_style":"gothic_lancet_mullioned","ground_floor":"gothic_arched_base","solid_end_walls":true,"special_details":"MAJOR CORRECTION: Grade II listed 1874-94 Waterhouse Old Medical School (not mid-century brick!) — pale yellow/buff brick with rich sandstone cill/head bands, cusped Gothic tracery, corner entrance tower, pinnacled gables, and warm red-tiled pitched roofs."},"roof":{"shape":"pitched_terracotta","roof_hex":"#B1573C","has_penthouses":false,"has_skylights":true,"has_green_roof":false}},"M29":{"name":"John Owens Building","massing_type":"waterhouse_gothic_quad","use_osm_parts":false,"facade":{"primary_material":"darley_dale_sandstone","wall_hex":"#BEA890","wall_hex2":"#A98C79","trim_hex":"#D6C2A2","plinth_hex":"#857462","glass_hex":"#253439","mullion_hex":"#8D7A67","wwr":0.28,"bay_width_m":4.6,"floors_visible":3,"window_style":"gothic_lancet_mullioned","ground_floor":"gothic_arched_base","solid_end_walls":true,"special_details":"PHOTO-VERIFIED (#16 + Quad.png): Golden-buff Darley Dale sandstone, steep warm terracotta-red clay tile roofs (#B1573C, confirmed in OSM roof:colour=red), projecting courtyard gable carrying the REAL Old Quad clock face, slender grey slate flèche spire, and tall clustered stone chimney stacks."},"roof":{"shape":"pitched_terracotta","roof_hex":"#B1573C","has_penthouses":false,"has_skylights":true,"has_green_roof":false}},"M30":{"name":"Beyer Building","massing_type":"waterhouse_gothic_quad","use_osm_parts":false,"facade":{"primary_material":"darley_dale_sandstone","wall_hex":"#BEA890","wall_hex2":"#A98C79","trim_hex":"#D6C2A2","plinth_hex":"#857462","glass_hex":"#253439","mullion_hex":"#8D7A67","wwr":0.28,"bay_width_m":4.5,"floors_visible":4,"window_style":"gothic_lancet_mullioned","ground_floor":"gothic_arched_base","solid_end_walls":true,"special_details":"PHOTO-VERIFIED (#16 + Quad.png): Harmonious Alfred Waterhouse Darley Dale sandstone ashlar, stone mullioned & transomed windows, gabled quad entrance, and steep terracotta-red clay tile pitched roof."},"roof":{"shape":"pitched_terracotta","roof_hex":"#B1573C","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M31":{"name":"Whitworth Hall","massing_type":"waterhouse_gothic_hall","use_osm_parts":false,"facade":{"primary_material":"darley_dale_sandstone","wall_hex":"#C4AE90","wall_hex2":"#B39B7C","trim_hex":"#D4C1A5","plinth_hex":"#857462","glass_hex":"#253439","mullion_hex":"#8E7B68","wwr":0.34,"bay_width_m":5.6,"floors_visible":2,"window_style":"waterhouse_hall_tall_bays","ground_floor":"gothic_arched_base","solid_end_walls":true,"special_details":"PHOTO-VERIFIED (#16 + Street.png/Quad.png): 7 tall arched Gothic lancet bays separated by pinnacled stone buttresses, twin octagonal corner turrets with cool grey slate/lead conical spires at the south gable end, and full-coverage warm terracotta-red clay tile roof."},"roof":{"shape":"pitched_terracotta","roof_hex":"#B2563B","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M32":{"name":"Whitworth Building","massing_type":"waterhouse_gothic_tower_arch","use_osm_parts":false,"facade":{"primary_material":"darley_dale_sandstone","wall_hex":"#C4AE90","wall_hex2":"#B39B7C","trim_hex":"#D4C1A5","plinth_hex":"#857462","glass_hex":"#253439","mullion_hex":"#8E7B68","wwr":0.28,"bay_width_m":5.2,"floors_visible":4,"window_style":"waterhouse_gothic_bays","ground_floor":"gothic_arched_base","solid_end_walls":true,"special_details":"PHOTO-VERIFIED (#16 + Street.png): NO clock dial on Whitworth Tower! 7 Gothic stone tiers + two-tone grey-skirted/terracotta-red pyramidal spire + Queen's Arch inscribed 'THE UNIVERSITY OF MANCHESTER' + north wing terracotta tile roof with glazed ridge lantern."},"roof":{"shape":"pitched_terracotta","roof_hex":"#B2563B","has_penthouses":false,"has_skylights":true,"has_green_roof":false}},"M33":{"name":"Williamson Building","massing_type":"midcentury_brick_concrete_multi","use_osm_parts":true,"facade":{"primary_material":"red_brown_brick_and_concrete_frame","wall_hex":"#944E3D","wall_hex2":"#844334","trim_hex":"#8FB8AD","plinth_hex":"#6E6D6A","glass_hex":"#2A3944","mullion_hex":"#5C6066","wwr":0.44,"bay_width_m":4.5,"floors_visible":5,"window_style":"horizontal_ribbon_band","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"1957-66 Harry S. Fairhurst mid-century fusion of warm red-brown brickwork and sculptural pale-grey precast concrete frame, showcasing Lynn Chadwick's 1963 circular fibreglass-and-gold-leaf 'Manchester Sun' exterior mural."},"roof":{"shape":"pitched_slate","roof_hex":"#7D8287","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M34":{"name":"Roscoe Building","massing_type":"modernist_concrete_glass_podium","use_osm_parts":true,"facade":{"primary_material":"precast_concrete_brick_and_glass","wall_hex":"#E6E4DF","wall_hex2":"#31363D","trim_hex":"#EAE8E3","plinth_hex":"#2F343B","glass_hex":"#2E4352","mullion_hex":"#545A62","wwr":0.6,"bay_width_m":4.8,"floors_visible":5,"window_style":"curtain_wall_mullions","ground_floor":"piloti_stilts","solid_end_walls":true,"special_details":"1964 Cruickshank & Seward modernist concrete frame and brick wings combined with a sleek modern steel-and-glass central reclad elevation sitting beside a low solid-walled 1.5F tiered lecture-theatre podium."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#C8C6C0","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M35":{"name":"Schuster Building","massing_type":"midcentury_slab_copper_drum","use_osm_parts":true,"facade":{"primary_material":"precast_concrete_and_brick","wall_hex":"#85483A","wall_hex2":"#78A092","trim_hex":"#7BA899","plinth_hex":"#6E6C68","glass_hex":"#2B3D4A","mullion_hex":"#4C5258","wwr":0.48,"bay_width_m":4.8,"floors_visible":8,"window_style":"horizontal_ribbon_band","ground_floor":"recessed_glass","solid_end_walls":true,"special_details":"1967 H.M. Fairhurst brutalist/modernist physics slab with crisp horizontal lab window bands, solid end cores, iconic weathered green-copper hipped octagonal lecture theatre topped by Michael Piper sculpture, relocated Hans Tisdall mosaics, and 2018 glazed Voronoi-patterned Schuster Annexe."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#7EA798","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M36":{"name":"Main Library","massing_type":"midcentury_brick_pyramid_courtyard","use_osm_parts":true,"facade":{"primary_material":"warm_brown_red_brick","wall_hex":"#925240","wall_hex2":"#7E4434","trim_hex":"#D5CEC2","plinth_hex":"#62463D","glass_hex":"#283742","mullion_hex":"#3B3734","wwr":0.28,"bay_width_m":5.4,"floors_visible":4,"window_style":"tall_vertical_slits","ground_floor":"recessed_glass","solid_end_walls":true,"special_details":"Deeply recessed horizontal dark-bronze ribbon windows set into heavy brown-red brick bands (1981 North Extension) and traditional 1936/56 brick bays, contemporary glazed Burlington St entrance, and iconic brown pyramidal-roofed Muriel Stott hall in the central court."},"roof":{"shape":"pyramidal_courtyard_flat","roof_hex":"#7D7A77","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M37":{"name":"Eddie Newcomb Building","massing_type":"edwardian_redbrick_terracotta","use_osm_parts":false,"facade":{"primary_material":"heritage_red_brick_and_sandstone","wall_hex":"#9E5340","wall_hex2":"#BFA98E","trim_hex":"#CFC0A8","plinth_hex":"#7C6B5B","glass_hex":"#25333B","mullion_hex":"#DCD6CA","wwr":0.27,"bay_width_m":4.4,"floors_visible":3,"window_style":"edwardian_arched_sash","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"Listed heritage administrative wing on Burlington Street blending red brickwork and Darley Dale sandstone dressings to mediate between Waterhouse's John Owens and Coupland 3 buildings."},"roof":{"shape":"pitched_slate","roof_hex":"#4E555D","has_penthouses":false,"has_skylights":true,"has_green_roof":false}},"M38":{"name":"Christie Building","massing_type":"waterhouse_gothic_quad","use_osm_parts":false,"facade":{"primary_material":"darley_dale_sandstone","wall_hex":"#BEA890","wall_hex2":"#A98C79","trim_hex":"#D6C2A2","plinth_hex":"#857462","glass_hex":"#253439","mullion_hex":"#8D7A67","wwr":0.3,"bay_width_m":4.8,"floors_visible":3,"window_style":"gothic_lancet_mullioned","ground_floor":"gothic_arched_base","solid_end_walls":true,"special_details":"PHOTO-VERIFIED (#16 + Quad.png): Alfred Waterhouse Darley Dale sandstone ashlar, tall Gothic arched upper reading-room windows, pitched gables, and steep warm terracotta-red clay tile roof with glazed roof lights."},"roof":{"shape":"pitched_terracotta","roof_hex":"#B1573C","has_penthouses":false,"has_skylights":true,"has_green_roof":false}},"M39":{"name":"Simon Building","massing_type":"midcentury_concrete_copper_slab","use_osm_parts":true,"facade":{"primary_material":"concrete_frame_brick_and_copper","wall_hex":"#964E3D","wall_hex2":"#834233","trim_hex":"#9BC2B6","plinth_hex":"#6B6B68","glass_hex":"#2B3D4A","mullion_hex":"#4B535A","wwr":0.44,"bay_width_m":4.6,"floors_visible":8,"window_style":"horizontal_ribbon_band","ground_floor":"recessed_glass","solid_end_walls":true,"special_details":"1957-67 Harry S. Fairhurst monolithic concrete frame + warm brown-red brick piers + distinctive weathered pale blue-green verdigris copper cladding panels & roof fascia (matching OSM roof:colour=#b3ffff)."},"roof":{"shape":"flat_copper_fascia_plant","roof_hex":"#9BC2B6","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M40":{"name":"Zochonis Building","massing_type":"early50s_brick_box","use_osm_parts":false,"facade":{"primary_material":"red_brown_cavity_brick","wall_hex":"#965242","wall_hex2":"#804537","trim_hex":"#CFC7BA","plinth_hex":"#75685E","glass_hex":"#283640","mullion_hex":"#D2D0CA","wwr":0.29,"bay_width_m":4.2,"floors_visible":4,"window_style":"sparse_punched_rect","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"1953 Beaumont early post-war red-brown cavity brick block with restrained pale stone lintels/cill courses, clean rectangular institutional windows, and net-zero solar roof retrofit."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#6E7378","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M41":{"name":"Chemistry Building","massing_type":"midcentury_concrete_copper_slab","use_osm_parts":false,"facade":{"primary_material":"concrete_frame_brick_and_copper","wall_hex":"#954E3E","wall_hex2":"#B83B2E","trim_hex":"#9BC2B6","plinth_hex":"#5E5D5A","glass_hex":"#2A3D4B","mullion_hex":"#4B525A","wwr":0.44,"bay_width_m":4.5,"floors_visible":8,"window_style":"horizontal_ribbon_band","ground_floor":"piloti_stilts","solid_end_walls":true,"special_details":"1967 H.S. Fairhurst 8F science block: strong concrete structural grid + brown-red brick solid end walls + weathered verdigris copper cladding trim + Hans Tisdall 1967 colourful mosaic mural near entrance + prominent rooftop lab exhaust ductwork."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#9AC0B4","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M43":{"name":"Alan Gilbert Learning Commons","massing_type":"aglc_silver_cantilever_rainbow_fins","use_osm_parts":false,"facade":{"primary_material":"brushed_aluminium_and_glass","wall_hex":"#C8CDD2","wall_hex2":"#B4BBC2","trim_hex":"#D6DBE0","plinth_hex":"#2B313A","glass_hex":"#5E7B90","mullion_hex":"#2C323B","wwr":0.48,"bay_width_m":4.2,"floors_visible":4,"window_style":"curtain_wall_mullions","ground_floor":"recessed_glass","solid_end_walls":false,"special_details":"PHOTO-VERIFIED (#16): Pale-silver brushed aluminium cantilevered box (ZERO gold diagrid!), recessed 85% glass ground floor, raked roof sloping UP to a sharp 90-degree 3x4-bay clear corner window, vibrant rainbow vertical glass fins (#D12C7A, #D93B3B, #E87A24, #E5C12A, #1E9B8A, #6A3D9A), 3 horizontal silver brise-soleil shelves, and taller dark-grey glazed rear core."},"roof":{"shape":"raked_cantilever_modern","roof_hex":"#4E555E","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M71":{"name":"Jean McFarlane Building","massing_type":"modern_redbrick_block","use_osm_parts":true,"facade":{"primary_material":"warm_red_brick","wall_hex":"#C8B392","wall_hex2":"#4B5662","trim_hex":"#D5C4A6","plinth_hex":"#4B4E54","glass_hex":"#2A3D4A","mullion_hex":"#3B4046","wwr":0.36,"bay_width_m":4.4,"floors_visible":6,"window_style":"sparse_punched_rect","ground_floor":"recessed_glass","solid_end_walls":true,"special_details":"John McAslan 2009 sister block to University Place: crisp modern warm red/terracotta-orange brick envelope with deeply revealed dark-grey aluminium windows and clean glazed ground entrance."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#8B8882","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M72":{"name":"George Kenyon Building and Hall","massing_type":"modern_highrise_banded_tower","use_osm_parts":false,"facade":{"primary_material":"rainscreen_cladding_and_glass","wall_hex":"#3B4048","wall_hex2":"#C4A882","trim_hex":"#525862","plinth_hex":"#454A52","glass_hex":"#2A3E4C","mullion_hex":"#3B4048","wwr":0.34,"bay_width_m":4.0,"floors_visible":15,"window_style":"sparse_punched_rect","ground_floor":"double_height_showcase","solid_end_walls":true,"special_details":"Tallest residential tower in the central campus core (15F, 48m): strong horizontal contrast between pale architectural cladding spandrel bands and dark glazed bays, topped by a panoramic full-height glazed penthouse floor."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#5C6066","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M42":{"name":"Dryden Street Nursery","massing_type":"redbrick_nursery_lowrise","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#9E5341","wall_hex2":"#8B4636","trim_hex":"#CFC8BC","plinth_hex":"#6E4A3E","glass_hex":"#334452","mullion_hex":"#E2E0DA","wwr":0.26,"bay_width_m":4.2,"floors_visible":2,"window_style":"sparse_punched_rect","ground_floor":"standard","solid_end_walls":true,"special_details":"Domestic-scale red brick nursery matching adjacent Victorian Chorlton-on-Medlock housing stock, with white-framed punched casement windows and level ground-floor garden doors."},"roof":{"shape":"pitched_slate","roof_hex":"#4F545B","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M44":{"name":"Environmental Services Unit","massing_type":"utility_brick_depot","use_osm_parts":false,"facade":{"primary_material":"red_brown_brick","wall_hex":"#8F4E3E","wall_hex2":"#7A4336","trim_hex":"#B5B2AA","plinth_hex":"#66625D","glass_hex":"#2D3B45","mullion_hex":"#3E4348","wwr":0.2,"bay_width_m":5.2,"floors_visible":2,"window_style":"sparse_punched_rect","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"Functional estates depot with high-solid brick masonry, concrete lintels, minimal upper-floor windows, and ground-level maintenance roller shutters."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#7A7D80","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M45":{"name":"Mansfield Cooper Building","massing_type":"brutalist_brick_concrete_slabs","use_osm_parts":false,"facade":{"primary_material":"red_brick_and_concrete","wall_hex":"#8B4D3D","wall_hex2":"#784234","trim_hex":"#BEB9AE","plinth_hex":"#6E6A63","glass_hex":"#2B3A45","mullion_hex":"#3B3F44","wwr":0.28,"bay_width_m":5.0,"floors_visible":4,"window_style":"horizontal_ribbon_concrete","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"1975-77 Cruikshank & Seward brutalist-modernist massing with thick light-grey precast concrete slab fascias/lintels, warm brown-red brick walls, and largely windowless lecture-hall boxes."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#7D8083","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M46":{"name":"Stephen Joseph Studio","massing_type":"victorian_gothic_church_hall","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#974838","wall_hex2":"#803D30","trim_hex":"#C8BEA8","plinth_hex":"#6E4A3E","glass_hex":"#2A353E","mullion_hex":"#524C46","wwr":0.18,"bay_width_m":4.6,"floors_visible":2,"window_style":"gothic_paired_lancets","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"Victorian Neo-Gothic red-brick chapel converted to theatre-in-the-round studio, preserving steep gables, stone hood-moulded lancets, and a distinctive east-wall circular rose window with very high solid masonry ratio."},"roof":{"shape":"pitched_slate","roof_hex":"#474D55","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M47":{"name":"Samuel Alexander Building","massing_type":"neoclassical_portico_courtyard","use_osm_parts":false,"facade":{"primary_material":"red_ruabon_brick","wall_hex":"#9E4A39","wall_hex2":"#8B3E30","trim_hex":"#D8D0C0","plinth_hex":"#CFC7B6","glass_hex":"#2E404D","mullion_hex":"#EAE6DC","wwr":0.28,"bay_width_m":4.6,"floors_visible":4,"window_style":"neoclassical_sash_portico","ground_floor":"rusticated_stone_plinth","solid_end_walls":false,"special_details":"Grade II Percy Worthington Neo-Classical frontage combining warm Ruabon red brick with prominent Portland stone ground plinth, projecting Roman Doric columned portico, crisp white multi-pane sash windows, and glazed South Atrium."},"roof":{"shape":"pitched_slate","roof_hex":"#4B5159","has_penthouses":false,"has_skylights":true,"has_green_roof":false}},"M48":{"name":"Students’ Union","massing_type":"midcentury_concrete_glass_union","use_osm_parts":false,"facade":{"primary_material":"concrete_curtain_wall","wall_hex":"#E4DFD3","wall_hex2":"#9A5240","trim_hex":"#EDE8DC","plinth_hex":"#4A4E54","glass_hex":"#2D4250","mullion_hex":"#343940","wwr":0.42,"bay_width_m":4.5,"floors_visible":3,"window_style":"edwardian_arched_sash","ground_floor":"double_height_showcase","solid_end_walls":true,"special_details":"Wilson Mason 2023 facade refurbishment retaining Beaumont's 1956 3-storey rhythm while adding deep-set Aluprof dark-aluminium mullion-transom glazing bays, active glazed street frontage, and clean stone/concrete piers."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#7D7870","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M49":{"name":"William Kay House","massing_type":"regency_stucco_terrace","use_osm_parts":false,"facade":{"primary_material":"white_painted_stucco","wall_hex":"#E8E3D8","wall_hex2":"#D8D1C4","trim_hex":"#F2EEE6","plinth_hex":"#BEB7AA","glass_hex":"#2E3D49","mullion_hex":"#F0ECE4","wwr":0.28,"bay_width_m":4.0,"floors_visible":3,"window_style":"georgian_regency_sash","ground_floor":"standard","solid_end_walls":true,"special_details":"Grade II listed 327-333 Oxford Road terrace in painted white-cream stucco matching OSM building:colour=white, featuring Doric column porches, rectangular fanlights, and ordered Georgian/Victorian sash windows."},"roof":{"shape":"pitched_slate","roof_hex":"#525861","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M50":{"name":"Dover Street Building","massing_type":"victorian_gothic_redbrick","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#9C493A","wall_hex2":"#863E31","trim_hex":"#CFC4AD","plinth_hex":"#7D7466","glass_hex":"#2D3B46","mullion_hex":"#C8BEA8","wwr":0.28,"bay_width_m":4.4,"floors_visible":4,"window_style":"victorian_gothic_sash","ground_floor":"stone_arcade","solid_end_walls":false,"special_details":"1879-81 Mills & Murgatroyd Victorian Gothic red-brick facade with weathered sandstone string courses, Gothic pointed/mullioned tall windows, and gabled attic dormers."},"roof":{"shape":"pitched_slate","roof_hex":"#4A5058","has_penthouses":false,"has_skylights":true,"has_green_roof":false}},"M51":{"name":"Michael Smith Building","massing_type":"aluminium_patchwork_quad","use_osm_parts":false,"facade":{"primary_material":"anodised_aluminium_tiles","wall_hex":"#C2C8CE","wall_hex2":"#B85D43","trim_hex":"#B85D43","plinth_hex":"#525860","glass_hex":"#2F4758","mullion_hex":"#464E56","wwr":0.44,"bay_width_m":5.0,"floors_visible":4,"window_style":"horizontal_ribbon_band","ground_floor":"recessed_glass","solid_end_walls":false,"special_details":"Sheppard Robson & James & Taylor Senses rainscreen: ~7,500 individual silver anodised aluminium square/rectangular tiles in 4 randomized mirror-to-matte reflectivity finishes creating a shimmering metallic patchwork around clean lab window bays."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#454B52","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M52":{"name":"Vaughan House","massing_type":"victorian_gothic_redbrick","use_osm_parts":true,"facade":{"primary_material":"red_brown_brick","wall_hex":"#944A3C","wall_hex2":"#7E3E32","trim_hex":"#C7BDA8","plinth_hex":"#6E5A4C","glass_hex":"#2C3944","mullion_hex":"#DCD6C9","wwr":0.26,"bay_width_m":4.0,"floors_visible":3,"window_style":"victorian_gothic_sash","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"1875 Grade II Victorian presbytery in load-bearing red-brown brick with stone sills, Gothic arched/vertical sash openings, lead gutters, and sensitive 2014 upper extension."},"roof":{"shape":"pitched_slate","roof_hex":"#4A5058","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M53":{"name":"Avila House（大学天主教牧灵中心）","massing_type":"sawtooth_modernist_chapel","use_osm_parts":false,"facade":{"primary_material":"red_brick_and_concrete","wall_hex":"#9B5845","wall_hex2":"#B8B3A9","trim_hex":"#CBC6BC","plinth_hex":"#6E6A63","glass_hex":"#304452","mullion_hex":"#464C52","wwr":0.32,"bay_width_m":4.5,"floors_visible":3,"window_style":"industrial_northlight_ribbon","ground_floor":"recessed_glass","solid_end_walls":true,"special_details":"1960 Mather & Nutter modernist RC Chaplaincy featuring clean concrete frame slabs, warm exposed brickwork, recessed modernist windows, and unmistakable jagged sawtooth roofline."},"roof":{"shape":"sawtooth_northlight","roof_hex":"#5E646C","has_penthouses":false,"has_skylights":true,"has_green_roof":false}},"M54":{"name":"Holy Name Church","massing_type":"gothic_church_octagonal_tower","use_osm_parts":true,"facade":{"primary_material":"buff_ochre_sandstone","wall_hex":"#B8A27A","wall_hex2":"#7E7466","trim_hex":"#C9B692","plinth_hex":"#8B7D68","glass_hex":"#242D35","mullion_hex":"#9E8D6B","wwr":0.16,"bay_width_m":5.8,"floors_visible":1,"window_style":"church_sparse_lancets","ground_floor":"stone_arcade","solid_end_walls":true,"special_details":"Photo-verified (#16): 80-85% solid warm buff-ochre sandstone lower block (#A29467-#B59E74) with ONLY 2+2 tall paired lancets above pointed portal gable, front-left 5-sided baptistery + conical slate turret, and contrasting darker grey-brown 1928 octagonal tower (#7D7466) with flat crenellated parapet + 8 corner pinnacles + Crucifixion/rose window."},"roof":{"shape":"pitched_slate","roof_hex":"#3B4047","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M55":{"name":"AV Hill Building","massing_type":"modern_zinc_atrium_lab","use_osm_parts":false,"facade":{"primary_material":"zinc_metal_cladding","wall_hex":"#6F7982","wall_hex2":"#8B949C","trim_hex":"#B5BCC2","plinth_hex":"#4E555C","glass_hex":"#2D4657","mullion_hex":"#3C444C","wwr":0.38,"bay_width_m":4.8,"floors_visible":5,"window_style":"curtain_wall_mullions","ground_floor":"recessed_glass","solid_end_walls":true,"special_details":"Wilson Mason 2008 biomedical lab clad in cool blue-grey zinc rainscreen panels with crisp dark curtain-wall bands, central skylight atrium, and elevated 3F link bridges."},"roof":{"shape":"flat_atrium_skylight","roof_hex":"#7A8188","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M56":{"name":"AQA","massing_type":"octagonal_pyramidal_roof","use_osm_parts":true,"facade":{"primary_material":"red_brick_and_concrete","wall_hex":"#9C5442","wall_hex2":"#C4BEB2","trim_hex":"#D2CCC0","plinth_hex":"#6E6A63","glass_hex":"#304452","mullion_hex":"#454A50","wwr":0.32,"bay_width_m":4.6,"floors_visible":5,"window_style":"horizontal_ribbon_concrete","ground_floor":"recessed_glass","solid_end_walls":false,"special_details":"1962 Playne & Lacey octagonal mid-century exam-board HQ featuring 8 faceted brick-and-concrete faces, regular banded office glazing, and signature olive-green pointed pyramidal roof."},"roof":{"shape":"pyramidal_olive","roof_hex":"#6B7352","has_penthouses":false,"has_skylights":true,"has_green_roof":false}},"M57":{"name":"Ellen Wilkinson Building","massing_type":"brutalist_textured_concrete","use_osm_parts":false,"facade":{"primary_material":"pink_grey_bushhammered_concrete","wall_hex":"#CFCAC0","wall_hex2":"#46494E","trim_hex":"#DCD8CF","plinth_hex":"#45484E","glass_hex":"#283640","mullion_hex":"#2E3236","wwr":0.48,"bay_width_m":4.8,"floors_visible":5,"window_style":"horizontal_ribbon_band","ground_floor":"piloti_stilts","solid_end_walls":true,"special_details":"BDP 1960s pink-grey bush-hammered concrete exposing Derbyshire gravel aggregate, dark-charcoal framed clear/tinted modular windows, and landmark William Mitchell moulded abstract concrete reliefs on gable ends and plinth walls."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#928F89","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M58":{"name":"The Academy（Manchester Academy）","massing_type":"music_venue_multipart_box","use_osm_parts":true,"facade":{"primary_material":"red_brick_and_metal_cladding","wall_hex":"#A34C3B","wall_hex2":"#469A9C","trim_hex":"#BBBBBB","plinth_hex":"#7D3E32","glass_hex":"#2E4554","mullion_hex":"#3B4248","wwr":0.2,"bay_width_m":6.0,"floors_visible":2,"window_style":"acoustic_solid_box_foyer","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"1990 purpose-built live music venue with largely windowless sound-insulated red-brick lower walls, contrasting turquoise and pale-grey upper metal-clad hall boxes, and small glazed Oxford Road ticket foyer."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#D8DCE0","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M59":{"name":"Stopford Building","massing_type":"brutalist_brick_concrete_slabs","use_osm_parts":false,"facade":{"primary_material":"brown_red_brick","wall_hex":"#7E4538","wall_hex2":"#6B392E","trim_hex":"#DDD9D1","plinth_hex":"#DFDCD5","glass_hex":"#283640","mullion_hex":"#363A3E","wwr":0.23,"bay_width_m":4.8,"floors_visible":4,"window_style":"tall_vertical_slits","ground_floor":"piloti_stilts","solid_end_walls":true,"special_details":"Fairhurst 1972 monumental brown-brick facades (OSM building:colour=brown) with chamfered brick jambs, deep horizontal shadow slots, bold projecting light concrete floor bands, and Antony Holloway's sculpted rooftop concrete frieze."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#C8C5BE","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M60":{"name":"Horniman House","massing_type":"simple_box_brick","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#9E4F3E","wall_hex2":"#8A4335","trim_hex":"#C8C2B8","plinth_hex":"#6E4A3E","glass_hex":"#2E3F4C","mullion_hex":"#E0DDD6","wwr":0.28,"bay_width_m":3.8,"floors_visible":4,"window_style":"sparse_punched_rect","ground_floor":"standard","solid_end_walls":true,"special_details":"Understated 4-storey postgraduate residential red-brick block (OSM building:colour=red, levels=4) with modest domestic windows and plain parapet roofline."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#7B7E82","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M61":{"name":"Manchester Incubator Building","massing_type":"biotech_brick_turquoise_wing","use_osm_parts":true,"facade":{"primary_material":"brick_and_curtain_wall","wall_hex":"#A65B46","wall_hex2":"#C4C8CC","trim_hex":"#CFD4D8","plinth_hex":"#5E646B","glass_hex":"#2E7B82","mullion_hex":"#505860","wwr":0.42,"bay_width_m":4.8,"floors_visible":5,"window_style":"curtain_wall_mullions","ground_floor":"double_height_showcase","solid_end_walls":false,"special_details":"Fairhursts Design Group biotech hub combining warm brick & light-grey rainscreen bays with a standout 1-storey turquoise-glazed entrance/atrium wing facing Grafton Street (OSM w/1352219629)."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#82878C","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M62":{"name":"Whitworth Park","massing_type":"whitworth_toblerone_aframe","use_osm_parts":false,"facade":{"primary_material":"red_brown_brick_and_slate_aframe","wall_hex":"#9D5540","wall_hex2":"#8A4936","trim_hex":"#D9CFAF","plinth_hex":"#7A4537","glass_hex":"#2A3944","mullion_hex":"#3E4348","wwr":0.14,"bay_width_m":5.0,"floors_visible":3,"window_style":"sparse_punched_rect","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"BDP 1973-74 iconic 'Toblerone' triangular prism halls: sweeping ~60-degree dark charcoal slate A-frame slopes replace upper walls (punctuated by recessed dormer slits), terminating in solid brown-red brick triangular gable ends; Thorncliffe House on Oxford Rd is 2F red brick."},"roof":{"shape":"toblerone_aframe","roof_hex":"#2F3338","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M63":{"name":"Grove House","massing_type":"regency_stucco_villa","use_osm_parts":false,"facade":{"primary_material":"scored_cream_stucco","wall_hex":"#E7DFCE","wall_hex2":"#8F503F","trim_hex":"#F3EFE5","plinth_hex":"#C8BFA8","glass_hex":"#2D3C47","mullion_hex":"#F2EFE8","wwr":0.26,"bay_width_m":4.2,"floors_visible":2,"window_style":"georgian_regency_sash","ground_floor":"standard","solid_end_walls":false,"special_details":"Grade II* 1838-40 Regency villa in scored cream stucco (OSM building:colour=cream) with symmetrical Georgian sash windows, classical central arched doorway + fanlight, and hipped Welsh slate roof."},"roof":{"shape":"hipped_slate","roof_hex":"#4C525A","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M64":{"name":"The Whitworth","massing_type":"victorian_gallery_glass_wings","use_osm_parts":false,"facade":{"primary_material":"accrington_red_brick","wall_hex":"#9C4535","wall_hex2":"#863B2E","trim_hex":"#B45643","plinth_hex":"#7D372A","glass_hex":"#335264","mullion_hex":"#C8CED4","wwr":0.26,"bay_width_m":4.8,"floors_visible":3,"window_style":"edwardian_arched_sash","ground_floor":"stone_arcade","solid_end_walls":true,"special_details":"Split heritage/contemporary landmark: ornate Neo-Jacobean Accrington red brick & sculpted terracotta Oxford Rd front with blind upper gallery walls, paired on the park side with MUMA's 2015 staggered-pattern red-brick wing and gleaming stainless-steel + full-height glass café promenade."},"roof":{"shape":"pitched_slate","roof_hex":"#444A52","has_penthouses":false,"has_skylights":true,"has_green_roof":false}},"M65":{"name":"Core Technology Facility","massing_type":"biotech_brick_green_atrium","use_osm_parts":true,"facade":{"primary_material":"rainscreen_and_red_brick","wall_hex":"#DCE0E3","wall_hex2":"#A34C3B","trim_hex":"#C4C9CE","plinth_hex":"#5E646B","glass_hex":"#3B8B6C","mullion_hex":"#4A5258","wwr":0.4,"bay_width_m":5.0,"floors_visible":4,"window_style":"curtain_wall_mullions","ground_floor":"double_height_showcase","solid_end_walls":false,"special_details":"Fairhurst Design Group biotech hub combining crisp white/silver cladding, a red-brick east wing (OSM w/1353216825), and a standout green-glass skillion-roofed atrium/auditorium projecting toward Grafton Street (OSM w/1353216824)."},"roof":{"shape":"skillion_green_atrium_flat","roof_hex":"#858B92","has_penthouses":true,"has_skylights":true,"has_green_roof":false}},"M66":{"name":"Denmark Road Building","massing_type":"redbrick_cinema_reuse","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#9C4B3B","wall_hex2":"#874032","trim_hex":"#C8C0B2","plinth_hex":"#6E4438","glass_hex":"#2D3B46","mullion_hex":"#D8D4CC","wwr":0.2,"bay_width_m":5.5,"floors_visible":3,"window_style":"sparse_punched_rect","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"Converted former Rivoli Cinema retaining heavy, sparsely fenestrated red-brick auditorium walls (OSM building:colour=red, material=brick) and utilitarian brick parapets."},"roof":{"shape":"barrel_truss_parapet","roof_hex":"#676C73","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M67":{"name":"Carys Bannister Building","massing_type":"midcentury_white_concrete_brick","use_osm_parts":false,"facade":{"primary_material":"white_precast_concrete_brick","wall_hex":"#DDD9CE","wall_hex2":"#9E5342","trim_hex":"#EAE6DC","plinth_hex":"#7D7A74","glass_hex":"#2E4352","mullion_hex":"#3D434A","wwr":0.36,"bay_width_m":4.6,"floors_visible":5,"window_style":"horizontal_ribbon_concrete","ground_floor":"recessed_glass","solid_end_walls":true,"special_details":"1967 Cruikshank & Seward white precast concrete & brick slab refurbished 2010-11 by Wilson Mason, featuring crisp horizontal concrete spandrel bands and modernized thermal ribbon windows."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#7E8185","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M70":{"name":"McDougall Centre","massing_type":"artdeco_drill_hall_brick","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#9A4A3B","wall_hex2":"#853E31","trim_hex":"#D4CCB8","plinth_hex":"#786E62","glass_hex":"#2D3B46","mullion_hex":"#E2DED4","wwr":0.22,"bay_width_m":5.2,"floors_visible":3,"window_style":"artdeco_vertical_bays","ground_floor":"stone_arcade","solid_end_walls":true,"special_details":"1938 rebuilt Burlington Street Drill Hall in robust interwar/Art Deco red brick with pale stone trim, restrained vertical multi-pane windows, and large solid side walls enclosing the main hall."},"roof":{"shape":"barrel_truss_parapet","roof_hex":"#656A70","has_penthouses":false,"has_skylights":true,"has_green_roof":false}},"M73":{"name":"Denmark Road Hall","massing_type":"modern_redbrick_student_hall","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#A04E3C","wall_hex2":"#8B4232","trim_hex":"#52585E","plinth_hex":"#6E4A3E","glass_hex":"#2E404D","mullion_hex":"#3B4046","wwr":0.3,"bay_width_m":4.2,"floors_visible":6,"window_style":"modern_recessed_punch","ground_floor":"standard","solid_end_walls":true,"special_details":"Hodder + Partners contextual Manchester red-brick PBSA block with disciplined dark-grey metal window surrounds, vertical brick circulation cores, and crisp parapet coping."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#7A7D82","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M75":{"name":"NIHR / Wellcome Trust Clinical Research Facility","massing_type":"clinical_brick_glass_hub","use_osm_parts":false,"facade":{"primary_material":"brick_and_cladding","wall_hex":"#B68468","wall_hex2":"#CFD2D4","trim_hex":"#D8DCDE","plinth_hex":"#6E6A64","glass_hex":"#304858","mullion_hex":"#4B525A","wwr":0.36,"bay_width_m":4.6,"floors_visible":3,"window_style":"curtain_wall_mullions","ground_floor":"recessed_glass","solid_end_walls":false,"special_details":"Early-2000s NHS/UoM clinical research block combining warm institutional brick, light grey composite panels, large clinical glazing, and functional external brise-soleil canopies."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#80848A","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M79":{"name":"Christabel Pankhurst Institute","massing_type":"modern_redbrick_innovation_hub","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#9E4838","wall_hex2":"#8A3E30","trim_hex":"#464B52","plinth_hex":"#4A4E54","glass_hex":"#2E4656","mullion_hex":"#363B42","wwr":0.38,"bay_width_m":4.5,"floors_visible":4,"window_style":"modern_recessed_punch","ground_floor":"double_height_showcase","solid_end_walls":false,"special_details":"ADP Architecture 2021 contemporary red-brick innovation building (OSM building:colour=red, levels=4) balancing heritage red masonry with crisp deep-set charcoal-framed glazing and open glazed ground lobby."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#7A7F85","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"M74":{"name":"Brook Hall","massing_type":"stepped_modern_brick_courtyard","use_osm_parts":true,"facade":{"primary_material":"red_brick","wall_hex":"#A35844","wall_hex2":"#8B4938","trim_hex":"#C9C4BC","plinth_hex":"#6E5247","glass_hex":"#3D5263","mullion_hex":"#434952","wwr":0.3,"bay_width_m":4.2,"floors_visible":6,"window_style":"sparse_punched_rect","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"Stepped 3/4/5/6-storey courtyard massing (explicitly mapped in brook.osm building:parts); dark-framed rectangular student-bedroom casements separated by generous solid brick piers and pale precast lintels; small glazed reception entrance off Upper Brook Street."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#5E646B","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"M83":{"name":"John Rylands Research Institute and Library","massing_type":"rylands_gothic_cathedral","use_osm_parts":true,"facade":{"primary_material":"red_sandstone","wall_hex":"#8A4C3E","wall_hex2":"#6B3B31","trim_hex":"#A25E4D","plinth_hex":"#5E342B","glass_hex":"#2D3B47","mullion_hex":"#945445","wwr":0.22,"bay_width_m":6.2,"floors_visible":4,"window_style":"gothic_lancet_tracery","ground_floor":"stone_arcade","solid_end_walls":true,"special_details":"Deep Cumbrian/Penrith red sandstone (75-80% solid carved stonework); recessed arched Deansgate entrance porch with wrought-iron railings; tall stone-traceried Gothic reading-room windows & carved oriels; openwork tracery screen gables, flying buttresses, gargoyles, and twin square lantern towers with crocketed pinnacles; contrasting modern glass-and-steel rear extension on the Spinningfields side."},"roof":{"shape":"pitched_slate","roof_hex":"#4A5652","has_penthouses":false,"has_skylights":true,"has_green_roof":false}},"M84":{"name":"Armitage Sports Centre","massing_type":"sports_hall_exoskeleton_box","use_osm_parts":false,"facade":{"primary_material":"metal_cladding","wall_hex":"#9C5543","wall_hex2":"#7C858E","trim_hex":"#B8C0C8","plinth_hex":"#734237","glass_hex":"#3E5668","mullion_hex":"#3A414A","wwr":0.15,"bay_width_m":6.8,"floors_visible":2,"window_style":"solid_cladding_slits","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"85% solid brick-and-metal-cladding sports hall enclosure with external steel exoskeleton portal bracing; three flank/rear elevations are virtually windowless with only narrow high clerestory bands, while glass is concentrated at the reception lobby and split-level gym front."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#69727B","has_penthouses":true,"has_skylights":false,"has_green_roof":false}},"VP01":{"name":"Hulme Hall","massing_type":"arts_crafts_redbrick_quad","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#9E4B3B","wall_hex2":"#5E3832","trim_hex":"#D5C7AE","plinth_hex":"#723A30","glass_hex":"#364957","mullion_hex":"#D8CEBC","wwr":0.26,"bay_width_m":4.4,"floors_visible":3,"window_style":"edwardian_mullioned_casement","ground_floor":"stone_arcade","solid_end_walls":true,"special_details":"1907 Houldsworth features Alderley sandstone window mullions, transomed casements, 2-storey stone oriels, ground-floor cloister arcade, embattled tower parapet, and tall brick chimney stacks; 1968 Chapel (Outer #0) is almost completely blank curvilinear dark engineering brick."},"roof":{"shape":"pitched_slate","roof_hex":"#5A6B5E","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"VP02":{"name":"Dalton-Ellis Hall","massing_type":"victorian_gabled_hall_compound","use_osm_parts":true,"facade":{"primary_material":"red_brick","wall_hex":"#A8543F","wall_hex2":"#B88B68","trim_hex":"#D8CEBC","plinth_hex":"#7A4235","glass_hex":"#364857","mullion_hex":"#DFD9CE","wwr":0.26,"bay_width_m":4.2,"floors_visible":3,"window_style":"victorian_sash_stone_lintels","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"Stock-and-red brick polychromy with terracotta relief panels, moulded brick sill bands, pale stone dressings, pointed-arch doorway with inscribed stone lintel, and eight gables along Dalton Hall; windowless brick walls on the 2F squash court."},"roof":{"shape":"pitched_slate","roof_hex":"#4A5058","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"VP03":{"name":"Saint Anselm Hall","massing_type":"stucco_villa_brick_wings_chapel","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#A15342","wall_hex2":"#E6E0D3","trim_hex":"#DDD5C7","plinth_hex":"#7A463B","glass_hex":"#394C5C","mullion_hex":"#E5E2DA","wwr":0.26,"bay_width_m":4.4,"floors_visible":3,"window_style":"georgian_sash_and_collegiate_brick","ground_floor":"standard","solid_end_walls":true,"special_details":"Key two-material contrast: Grade II c. 1840 Kent House core is white-painted stucco (#E6E0D3) with hipped slate roof, while 1927 Dewar and 1958-61 Fairhurst wings are warm collegiate red-brown brick (#A15342); projecting 1961 octagonal Chapel features continuous clerestory glass below its octagonal roof."},"roof":{"shape":"hipped_slate","roof_hex":"#4D535B","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"VP04":{"name":"Canterbury Court","massing_type":"modern_redbrick_pitched_blocks","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#AC5C48","wall_hex2":"#934E3D","trim_hex":"#DBD4C8","plinth_hex":"#78463B","glass_hex":"#3E5365","mullion_hex":"#DCDAD4","wwr":0.28,"bay_width_m":4.0,"floors_visible":3,"window_style":"sparse_punched_rect","ground_floor":"standard","solid_end_walls":true,"special_details":"Strictly 3 storeys (G-2 verified via AccessAble, correcting earlier 4F assumption); restrained early-1990s domestic red brick with pale stone lintel/sill bands, white-framed casements, and blank brick gable ends."},"roof":{"shape":"pitched_slate","roof_hex":"#535860","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"VP05":{"name":"Burkhardt House","massing_type":"modern_redbrick_pitched_blocks","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#A65643","wall_hex2":"#8D4838","trim_hex":"#D7CFC2","plinth_hex":"#734237","glass_hex":"#3D5263","mullion_hex":"#D8D6D0","wwr":0.28,"bay_width_m":4.0,"floors_visible":3,"window_style":"sparse_punched_rect","ground_floor":"standard","solid_end_walls":true,"special_details":"Confirmed 3 full storeys in brook.osm (built 1992, contemporary with Canterbury Court); warm reddish-brown contextual brick with subtle brick string courses, pale lintels, and domestic white-framed casements."},"roof":{"shape":"pitched_slate","roof_hex":"#50565E","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"FF01":{"name":"Ashburne Hall","massing_type":"edwardian_redbrick_villa_quad","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#A14E3D","wall_hex2":"#E3DAC9","trim_hex":"#DCD1BF","plinth_hex":"#784034","glass_hex":"#364857","mullion_hex":"#EAE6DD","wwr":0.26,"bay_width_m":4.5,"floors_visible":3,"window_style":"edwardian_sash_mullioned","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"Thin warm Edwardian red-brown brick with pale stone quoins/bands, crisp white multi-pane sliding sash windows, stone-mullioned hall bays, tall clustered brick chimneys, and Regency cream-stucco villa with classical Ionic portico on Behrens House (Outer #1)."},"roof":{"shape":"pitched_slate","roof_hex":"#4C525A","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"FF02":{"name":"Sheavyn House","massing_type":"modern_redbrick_pitched_blocks","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#A85542","wall_hex2":"#914837","trim_hex":"#DDD5C7","plinth_hex":"#7A4437","glass_hex":"#3E5365","mullion_hex":"#E0DDD6","wwr":0.28,"bay_width_m":4.2,"floors_visible":3,"window_style":"sparse_punched_rect","ground_floor":"standard","solid_end_walls":true,"special_details":"1994 contextual warm red-brown facing brick harmonizing with Ashburne Hall; regular domestic white-framed casement windows with pale stone lintel/sill detailing and pitched gable breaks."},"roof":{"shape":"pitched_slate","roof_hex":"#50565E","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"FF03":{"name":"Unsworth Park Residences","massing_type":"cream_brick_courtyard_blocks","use_osm_parts":true,"facade":{"primary_material":"cream_brick","wall_hex":"#D8CCB5","wall_hex2":"#C4B69D","trim_hex":"#3A3F46","plinth_hex":"#A89C87","glass_hex":"#384E60","mullion_hex":"#2D3238","wwr":0.36,"bay_width_m":4.2,"floors_visible":4,"window_style":"contemporary_anthracite_punched","ground_floor":"standard","solid_end_walls":false,"special_details":"Verified Wienerberger 'St Ives Cream Rustica' pale textured cream-buff brick (#D8CCB5) — NOT red brick! Features double-stacked brick soldier courses, projecting headers, tall punched windows with dark anthracite-grey metal reveals/spandrel panels, and crisp anthracite parapet coping."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#626870","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"FF04":{"name":"Richmond Park Residences","massing_type":"modern_redbrick_pitched_blocks","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#AD5B47","wall_hex2":"#C8B093","trim_hex":"#DAD3C7","plinth_hex":"#7B463A","glass_hex":"#3E5365","mullion_hex":"#E0DDD7","wwr":0.28,"bay_width_m":4.0,"floors_visible":4,"window_style":"sparse_punched_rect","ground_floor":"standard","solid_end_walls":true,"special_details":"Outer #0 (Reception/Amenity) is strictly 1 storey (OSM building:levels=1), while Outers #1-#6 (Willow & Poplar Courts) are 3-4 storey 1994 warm red-orange brick blocks with buff brick accent bands and white-framed domestic casements."},"roof":{"shape":"pitched_slate","roof_hex":"#52575F","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"FF05":{"name":"Uttley House & Woolton Residences","massing_type":"victorian_villa_redbrick_quad","use_osm_parts":false,"facade":{"primary_material":"red_brick","wall_hex":"#A15342","wall_hex2":"#E3DAC8","trim_hex":"#DCD3C3","plinth_hex":"#784337","glass_hex":"#394C5C","mullion_hex":"#E8E4DC","wwr":0.26,"bay_width_m":4.4,"floors_visible":3,"window_style":"georgian_sash_collegiate","ground_floor":"standard","solid_end_walls":true,"special_details":"Two-material historical pairing: Grade II 1850 Edward Walters Italianate villa core of Uttley House is pale cream stucco (#E3DAC8) with bracketed eaves & hipped slate roof, while 1997 Uttley wings and 1959 Hubert Worthington Woolton Hall blocks are warm red-brown brick (#A15342) with white multi-pane timber sashes and stone sills."},"roof":{"shape":"pitched_slate","roof_hex":"#4D535B","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"FF06":{"name":"Oak House Courts (Redevelopment Site)","massing_type":"brutalist_1970s_brick_courts","use_osm_parts":false,"facade":{"primary_material":"brown_red_brick","wall_hex":"#8F4E3E","wall_hex2":"#794235","trim_hex":"#C8C0B4","plinth_hex":"#6C453B","glass_hex":"#384A58","mullion_hex":"#3C4047","wwr":0.3,"bay_width_m":4.2,"floors_visible":4,"window_style":"horizontal_ribbon_band","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"1973 utilitarian functionalist architecture: muted brown-red brick spandrels and piers, continuous exposed pale concrete floor-slab string bands, dark brown/charcoal horizontal window frames, and completely blank brick end gable/staircase walls."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#5E6268","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"FF07":{"name":"Squirrels Bar & Student Hub","massing_type":"lowrise_1970s_brick_hub","use_osm_parts":false,"facade":{"primary_material":"brown_red_brick","wall_hex":"#935140","wall_hex2":"#7C4436","trim_hex":"#CCC4B7","plinth_hex":"#6D463B","glass_hex":"#3D5162","mullion_hex":"#383D44","wwr":0.28,"bay_width_m":5.0,"floors_visible":2,"window_style":"horizontal_ribbon_concrete","ground_floor":"solid_brick_plinth","solid_end_walls":true,"special_details":"Matching 1970s Oak House muted brown-red brick with bold projecting precast concrete roof fascia/beams; solid brick service/launderette side walls and horizontal glazed bar front."},"roof":{"shape":"flat_gravel_plant","roof_hex":"#5C6168","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"FF08":{"name":"Firs Pavilion","massing_type":"edwardian_halftimber_pavilion","use_osm_parts":false,"facade":{"primary_material":"red_brick_and_halftimber","wall_hex":"#A84E3B","wall_hex2":"#EAE3D4","trim_hex":"#3A2B22","plinth_hex":"#7B3D30","glass_hex":"#394D5C","mullion_hex":"#E5E1D8","wwr":0.24,"bay_width_m":4.6,"floors_visible":2,"window_style":"edwardian_timber_casement","ground_floor":"stone_arcade","solid_end_walls":true,"special_details":"Major correction: authentic 1900 J.W. Beaumont 'Magpie' pavilion featuring red brick ground storey, covered spectator veranda, cream-plaster & dark-oak half-timbered upper floor/gables, red clay tiled roof, and central octagonal clock cupola."},"roof":{"shape":"pitched_terracotta","roof_hex":"#9C4C38","has_penthouses":false,"has_skylights":false,"has_green_roof":false}},"FF09":{"name":"Firs Botanical Grounds & Greenhouses","massing_type":"botanical_glasshouse_range","use_osm_parts":false,"facade":{"primary_material":"greenhouse_glass","wall_hex":"#BBD7E2","wall_hex2":"#9AC2D1","trim_hex":"#E5ECEB","plinth_hex":"#9C5340","glass_hex":"#AED1DE","mullion_hex":"#DFE7E6","wwr":0.82,"bay_width_m":3.8,"floors_visible":1,"window_style":"botanical_glasshouse_grid","ground_floor":"solid_brick_plinth","solid_end_walls":false,"special_details":"Authentic transparent botanical research greenhouses with fine white/silver aluminium glazing bars, opening roof ridge vents, fully glazed gable ends, and low ~0.9m red-brick dwarf base walls."},"roof":{"shape":"pitched_glass_greenhouse","roof_hex":"#C5E0EA","has_penthouses":false,"has_skylights":true,"has_green_roof":false}}}/*__SPECS_END__*/;

  function getSpecsTable() {
    return (global && global.__UOM_VERIFIED_SPECS__) || EMBEDDED_SPECS;
  }

  function getSpec(bOrId) {
    const id = typeof bOrId === 'string' ? bOrId : (bOrId && bOrId.id);
    const tbl = getSpecsTable();
    if (id && tbl[id]) return tbl[id];
    return {
      massing_type: 'standard_brick_block',
      use_osm_parts: false,
      facade: {
        primary_material: 'red_brick',
        wall_hex: '#9E5846',
        wall_hex2: '#884A3A',
        trim_hex: '#DDD5C7',
        plinth_hex: '#7A6B60',
        glass_hex: '#4A6274',
        mullion_hex: '#3E4650',
        wwr: 0.28,
        bay_width_m: 4.6,
        floors_visible: 4,
        window_style: 'sparse_punched_rect',
        ground_floor: 'solid_brick_plinth',
        solid_end_walls: true,
        special_details: ''
      },
      roof: {
        shape: 'flat_gravel_plant',
        roof_hex: '#72777C',
        has_penthouses: true,
        has_skylights: false,
        has_green_roof: false
      }
    };
  }

  // ==========================================================================
  // 1. Color, PRNG & Texture Utilities
  // ==========================================================================
  function makeRng(seedStr) {
    let s = 2166136261 >>> 0;
    const str = String(seedStr || 'uom');
    for (let i = 0; i < str.length; i++) {
      s ^= str.charCodeAt(i);
      s = Math.imul(s, 16777619) >>> 0;
    }
    return function () {
      s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
      return (s >>> 8) / 16777216;
    };
  }

  function clamp(v, lo, hi) {
    return v < lo ? lo : (v > hi ? hi : v);
  }

  function hexToRgb(hex) {
    const clean = String(hex || '#888888').replace('#', '').trim();
    const full = clean.length === 3
      ? clean[0] + clean[0] + clean[1] + clean[1] + clean[2] + clean[2]
      : clean.padEnd(6, '8');
    const n = parseInt(full.slice(0, 6), 16);
    if (!Number.isFinite(n)) return [136, 136, 136];
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }

  function rgbToHex(r, g, b) {
    const c = (v) => clamp(Math.round(v), 0, 255).toString(16).padStart(2, '0');
    return '#' + c(r) + c(g) + c(b);
  }

  function shadeHex(hex, delta) {
    const [r, g, b] = hexToRgb(hex);
    return rgbToHex(r + delta, g + delta, b + delta);
  }

  function mixHex(h1, h2, t) {
    const [r1, g1, b1] = hexToRgb(h1);
    const [r2, g2, b2] = hexToRgb(h2);
    return rgbToHex(r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t);
  }

  function liftGlassHex(hex) {
    // Prevent harsh cartoon black holes: ensure glazing has soft, architectural luminance
    const [r, g, b] = hexToRgb(hex);
    const lum = 0.299 * r + 0.587 * g + 0.114 * b;
    if (lum < 84) {
      const t = clamp((88 - lum) / 120, 0.12, 0.45);
      return mixHex(hex, '#7A96AD', t);
    }
    return hex;
  }

  function configureTex(tex, isSRGB) {
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.generateMipmaps = true;
    tex.minFilter = THREE.LinearMipmapLinearFilter;
    tex.magFilter = THREE.LinearFilter;
    tex.anisotropy = _maxAnisotropy;
    if (isSRGB && THREE.SRGBColorSpace) {
      tex.colorSpace = THREE.SRGBColorSpace;
    }
    tex.needsUpdate = true;
    return tex;
  }

  function makeCanvas(w, h) {
    const cv = document.createElement('canvas');
    cv.width = w;
    cv.height = h;
    return cv;
  }

  // Classify spec.facade.primary_material into tactile substrate families
  function classifySubstrate(matStr) {
    const m = String(matStr || '').toLowerCase();
    if (m.includes('greenhouse') || m.includes('curtain_wall_glass')) return 'glass_panel';
    if (m.includes('perforated_black_steel')) return 'black_steel';
    if (m.includes('dark_metal_vertical_fins')) return 'dark_fins';
    if (m.includes('ribbed_zinc') || m.includes('gunmetal_zinc') || m.includes('zinc') || m.includes('standing_seam')) return 'ribbed_metal';
    if (m.includes('aluminium') || m.includes('aluminum') || m.includes('metal_cladding') || m.includes('rainscreen')) return 'metal_panel';
    if (m.includes('white_composite_dark_glass')) return 'barcode_composite';
    if (m.includes('glazed_white_terracotta') || m.includes('faience')) return 'glazed_terracotta';
    if (m.includes('stucco')) return 'stucco';
    if (m.includes('sandstone') || m.includes('limestone')) return 'ashlar_stone';
    if (m.includes('precast') || m.includes('concrete')) return 'concrete';
    if (m.includes('halftimber')) return 'halftimber';
    if (m.includes('brick') || m.includes('terracotta')) return 'brick';
    return 'brick';
  }

  // ==========================================================================
  // 2. Restrained Rice-Caliber 512x512 PBR Substrate & Facade Generators
  // ==========================================================================
  function drawSubstrate(ctx, bctx, rctx, W, H, substrate, wallHex, wallHex2, trimHex, seed) {
    const rng = makeRng(seed + '_' + substrate);
    const c1 = wallHex || '#9E5846';
    const c2 = wallHex2 || shadeHex(c1, -14);

    // Base diffuse fill
    ctx.fillStyle = c1;
    ctx.fillRect(0, 0, W, H);

    // Base neutral bump (146) & matte roughness (218 = ~0.85 roughness)
    if (bctx) {
      bctx.fillStyle = 'rgb(146,146,146)';
      bctx.fillRect(0, 0, W, H);
    }
    if (rctx) {
      const baseR = (substrate === 'metal_panel' || substrate === 'ribbed_metal' || substrate === 'black_steel' || substrate === 'barcode_composite')
        ? 98
        : (substrate === 'glazed_terracotta' ? 118 : (substrate === 'glass_panel' ? 48 : 216));
      rctx.fillStyle = `rgb(${baseR},${baseR},${baseR})`;
      rctx.fillRect(0, 0, W, H);
    }

    if (substrate === 'brick') {
      // Crisp, calm architectural brick coursing: 36 courses / 512px (zero moire!)
      const rows = 36;
      const rowH = H / rows;
      const cols = 16;
      const colW = W / cols;
      const mortarCol = mixHex(c1, '#D9D2C5', 0.48);

      // Subtle brick variation
      for (let r = 0; r < rows; r++) {
        const y = r * rowH;
        const offset = (r % 2) * (colW * 0.5);
        for (let c = -1; c <= cols; c++) {
          const x = c * colW + offset;
          const v = rng();
          let bc = c1;
          if (v < 0.24) bc = mixHex(c1, c2, 0.35 + rng() * 0.45);
          else if (v > 0.78) bc = shadeHex(c1, 5 + rng() * 9);
          else bc = shadeHex(c1, -4 + rng() * 8);
          ctx.fillStyle = bc;
          ctx.fillRect(x + 1, y + 1, colW - 1.4, rowH - 1.3);
        }
        // Soft lime mortar bed joint
        ctx.fillStyle = mortarCol;
        ctx.globalAlpha = 0.28;
        ctx.fillRect(0, y, W, 1.3);
        ctx.globalAlpha = 1.0;

        if (bctx) {
          bctx.fillStyle = 'rgb(112,112,112)';
          bctx.fillRect(0, y, W, 1.4);
        }
        if (rctx) {
          rctx.fillStyle = 'rgb(232,232,232)';
          rctx.fillRect(0, y, W, 1.4);
        }
      }
      // Subtle vertical perpends
      ctx.fillStyle = mortarCol;
      ctx.globalAlpha = 0.18;
      for (let r = 0; r < rows; r++) {
        const y = r * rowH;
        const offset = (r % 2) * (colW * 0.5);
        for (let c = 0; c <= cols; c++) {
          ctx.fillRect(c * colW + offset, y, 1.1, rowH);
        }
      }
      ctx.globalAlpha = 1.0;

    } else if (substrate === 'ashlar_stone' || substrate === 'glazed_terracotta') {
      // Sunlit dressed Darley Dale / Portland / Penrith ashlar blocks (15 courses / 512px)
      const rows = 15;
      const rowH = H / rows;
      const cols = 6;
      const colW = W / cols;
      const jointCol = shadeHex(c1, substrate === 'glazed_terracotta' ? -22 : -28);

      for (let r = 0; r < rows; r++) {
        const y = r * rowH;
        const off = (r % 2) * (colW * 0.5);
        for (let c = -1; c <= cols; c++) {
          const x = c * colW + off;
          const v = rng();
          const sc = v < 0.3 ? mixHex(c1, c2, 0.25 + rng() * 0.35) : shadeHex(c1, -6 + rng() * 13);
          ctx.fillStyle = sc;
          ctx.fillRect(x + 1, y + 1, colW - 1.6, rowH - 1.6);

          // Delicate top bevel highlight on dressed stone
          ctx.fillStyle = 'rgba(255,255,255,0.06)';
          ctx.fillRect(x + 1, y + 1.5, colW - 2, 2);
        }
        ctx.fillStyle = jointCol;
        ctx.globalAlpha = 0.32;
        ctx.fillRect(0, y, W, 1.4);
        ctx.globalAlpha = 1.0;

        if (bctx) {
          bctx.fillStyle = 'rgb(110,110,110)';
          bctx.fillRect(0, y, W, 1.8);
        }
      }
      // Subtle vertical ashlar joints
      ctx.fillStyle = jointCol;
      ctx.globalAlpha = 0.24;
      for (let r = 0; r < rows; r++) {
        const y = r * rowH;
        const off = (r % 2) * (colW * 0.5);
        for (let c = 0; c <= cols; c++) {
          ctx.fillRect(c * colW + off, y, 1.3, rowH);
          if (bctx) {
            bctx.fillStyle = 'rgb(118,118,118)';
            bctx.fillRect(c * colW + off, y, 1.4, rowH);
          }
        }
      }
      ctx.globalAlpha = 1.0;

    } else if (substrate === 'concrete' || substrate === 'stucco') {
      // Architectural precast concrete or scored Regency stucco panels
      const rows = substrate === 'stucco' ? 12 : 9;
      const cols = substrate === 'stucco' ? 4 : 6;
      const rowH = H / rows;
      const colW = W / cols;
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          ctx.fillStyle = shadeHex(c1, -4 + rng() * 8);
          ctx.fillRect(c * colW + 1, r * rowH + 1, colW - 2, rowH - 2);
        }
      }
      ctx.fillStyle = shadeHex(c1, -24);
      ctx.globalAlpha = substrate === 'stucco' ? 0.22 : 0.30;
      for (let r = 0; r < rows; r++) {
        ctx.fillRect(0, r * rowH, W, 1.5);
        if (bctx) {
          bctx.fillStyle = 'rgb(115,115,115)';
          bctx.fillRect(0, r * rowH, W, 2);
        }
      }
      for (let c = 0; c < cols; c++) {
        ctx.fillRect(c * colW, 0, 1.4, H);
      }
      ctx.globalAlpha = 1.0;

      // Subtle precast form-tie dimples on concrete
      if (substrate === 'concrete') {
        ctx.fillStyle = 'rgba(0,0,0,0.09)';
        for (let r = 0; r < rows; r++) {
          for (let c = 0; c < cols; c++) {
            ctx.beginPath();
            ctx.arc(c * colW + colW * 0.22, r * rowH + rowH * 0.5, 1.6, 0, Math.PI * 2);
            ctx.arc(c * colW + colW * 0.78, r * rowH + rowH * 0.5, 1.6, 0, Math.PI * 2);
            ctx.fill();
          }
        }
      }

    } else if (substrate === 'ribbed_metal' || substrate === 'metal_panel' || substrate === 'barcode_composite') {
      // Sleek architectural brushed metal / zinc / rainscreen cladding
      const isRib = substrate === 'ribbed_metal';
      const panelCols = isRib ? 24 : 6;
      const panelRows = isRib ? 6 : 9;
      const pw = W / panelCols;
      const ph = H / panelRows;

      for (let r = 0; r < panelRows; r++) {
        for (let c = 0; c < panelCols; c++) {
          const v = -5 + rng() * 10;
          ctx.fillStyle = shadeHex(c1, v);
          ctx.fillRect(c * pw, r * ph, pw, ph);
          if (isRib) {
            // Subtle standing-seam metallic highlight + shadow rib
            ctx.fillStyle = 'rgba(255,255,255,0.14)';
            ctx.fillRect(c * pw + 1, r * ph, 2.2, ph);
            ctx.fillStyle = 'rgba(0,0,0,0.16)';
            ctx.fillRect(c * pw, r * ph, 1.2, ph);
            if (bctx) {
              bctx.fillStyle = 'rgb(190,190,190)';
              bctx.fillRect(c * pw + 1, r * ph, 2.2, ph);
              bctx.fillStyle = 'rgb(104,104,104)';
              bctx.fillRect(c * pw, r * ph, 1.2, ph);
            }
          }
        }
      }
      // Crisp horizontal panel shadow joints
      ctx.fillStyle = 'rgba(0,0,0,0.22)';
      for (let r = 0; r < panelRows; r++) {
        ctx.fillRect(0, r * ph, W, 1.8);
        if (bctx) {
          bctx.fillStyle = 'rgb(96,96,96)';
          bctx.fillRect(0, r * ph, W, 2);
        }
      }
      if (!isRib) {
        ctx.fillStyle = 'rgba(0,0,0,0.18)';
        for (let c = 0; c < panelCols; c++) {
          ctx.fillRect(c * pw, 0, 1.6, H);
        }
      }

    } else if (substrate === 'black_steel' || substrate === 'dark_fins') {
      // NGI perforated satin jet-black steel OR MECD charcoal vertical fin cladding
      const cols = substrate === 'dark_fins' ? 36 : 8;
      const rows = 6;
      const cw = W / cols;
      const rh = H / rows;
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          ctx.fillStyle = shadeHex(c1, -3 + rng() * 7);
          ctx.fillRect(c * cw, r * rh, cw, rh);
        }
      }
      if (substrate === 'dark_fins') {
        for (let c = 0; c < cols; c++) {
          ctx.fillStyle = 'rgba(255,255,255,0.08)';
          ctx.fillRect(c * cw + 1, 0, 2, H);
          ctx.fillStyle = 'rgba(0,0,0,0.34)';
          ctx.fillRect(c * cw, 0, 1.5, H);
          if (bctx) {
            bctx.fillStyle = 'rgb(205,205,205)';
            bctx.fillRect(c * cw + 1, 0, 3, H);
            bctx.fillStyle = 'rgb(92,92,92)';
            bctx.fillRect(c * cw + 4, 0, cw - 4, H);
          }
        }
      } else {
        // Subtle panel grid + micro-perforation shimmer (NGI)
        ctx.fillStyle = 'rgba(255,255,255,0.08)';
        for (let r = 0; r < rows; r++) ctx.fillRect(0, r * rh, W, 1.2);
        for (let c = 0; c < cols; c++) ctx.fillRect(c * cw, 0, 1.2, H);
        ctx.fillStyle = 'rgba(185,205,222,0.10)';
        for (let y = 10; y < H; y += 16) {
          for (let x = 10; x < W; x += 16) {
            if (((x + y) >> 4) % 3 !== 0) {
              ctx.fillRect(x, y, 2, 2);
            }
          }
        }
      }

    } else if (substrate === 'halftimber') {
      // Edwardian Magpie half-timbering (Firs Pavilion)
      ctx.fillStyle = '#EFE9DC';
      ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = '#3B2C22';
      const rows = 3;
      const rowH = H / rows;
      for (let r = 0; r < rows; r++) {
        ctx.fillRect(0, r * rowH, W, 10);
        for (let c = 0; c < 12; c++) {
          ctx.fillRect(c * (W / 12), r * rowH, 7, rowH);
        }
      }
      if (bctx) {
        bctx.fillStyle = 'rgb(175,175,175)';
        for (let r = 0; r < rows; r++) bctx.fillRect(0, r * rowH, W, 10);
      }
    }

    // Ultra-subtle mineral micro-grain so materials never look synthetic-plastic
    const grainDots = substrate === 'brick' || substrate === 'ashlar_stone' || substrate === 'concrete' ? 900 : 320;
    for (let i = 0; i < grainDots; i++) {
      const gx = rng() * W;
      const gy = rng() * H;
      const light = rng() > 0.5;
      ctx.fillStyle = light ? 'rgba(255,255,255,0.035)' : 'rgba(0,0,0,0.04)';
      ctx.fillRect(gx, gy, 2, 2);
    }
  }

  // Draw one soft, sunlit architectural glass pane (ZERO cartoon black holes!)
  function drawGlassPane(ctx, bctx, rctx, ectx, x, y, w, h, opts, rng) {
    const {
      glassHex, mullionHex, sillHex, arched, lancet,
      sashCols, sashRows, isModern, litProb, warmNight
    } = opts;

    const gBase = liftGlassHex(glassHex || '#4E687E');
    const gTop = mixHex(gBase, '#C8DDF0', isModern ? 0.52 : 0.42);
    const gMid = mixHex(gBase, '#94B1C8', isModern ? 0.24 : 0.16);
    const gBot = mixHex(gBase, '#334657', 0.28);

    const drawPath = (c) => {
      c.beginPath();
      if (lancet) {
        const springY = y + Math.min(w * 0.65, h * 0.28);
        c.moveTo(x, y + h);
        c.lineTo(x, springY);
        c.quadraticCurveTo(x, y + 2, x + w * 0.5, y);
        c.quadraticCurveTo(x + w, y + 2, x + w, springY);
        c.lineTo(x + w, y + h);
        c.closePath();
      } else if (arched) {
        const rad = Math.min(w * 0.5, h * 0.30);
        c.moveTo(x, y + h);
        c.lineTo(x, y + rad);
        c.quadraticCurveTo(x + w * 0.5, y - rad * 0.35, x + w, y + rad);
        c.lineTo(x + w, y + h);
        c.closePath();
      } else {
        c.rect(x, y, w, h);
      }
    };

    // Subtle stone/brick reveal recess around opening
    ctx.save();
    if (!isModern) {
      ctx.fillStyle = 'rgba(22,18,16,0.22)';
      ctx.fillRect(x - 2, y - 2, w + 4, h + 3);
    }

    // Clip to pane shape & fill soft vertical sky-reflection gradient
    drawPath(ctx);
    ctx.clip();

    const grad = ctx.createLinearGradient(x, y, x, y + h);
    grad.addColorStop(0.0, gTop);
    grad.addColorStop(0.45, gMid);
    grad.addColorStop(1.0, gBot);
    ctx.fillStyle = grad;
    ctx.fillRect(x, y, w, h);

    // Subtle interior depth / blind variation so facade feels alive yet calm
    const blindRoll = rng();
    if (blindRoll < 0.36) {
      const blindH = h * (0.18 + rng() * 0.28);
      ctx.fillStyle = isModern ? 'rgba(225,232,238,0.20)' : 'rgba(238,232,220,0.18)';
      ctx.fillRect(x, y, w, blindH);
    }

    // Soft diagonal sky sheen glint
    ctx.fillStyle = 'rgba(235,246,255,0.16)';
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + w * 0.65, y);
    ctx.lineTo(x + w * 0.22, y + h * 0.62);
    ctx.lineTo(x, y + h * 0.62);
    ctx.closePath();
    ctx.fill();

    // Recessed top lintel shadow inside top of glass
    ctx.fillStyle = 'rgba(12,18,26,0.26)';
    ctx.fillRect(x, y, w, Math.max(3, h * 0.08));

    // Fine mullions & transoms
    const mCol = mullionHex || '#444E58';
    ctx.fillStyle = mCol;
    const sc = sashCols || 1;
    const sr = sashRows || 1;
    const barW = isModern ? 2.2 : 2.6;
    for (let i = 1; i < sc; i++) {
      ctx.fillRect(x + (w * i) / sc - barW * 0.5, y, barW, h);
    }
    for (let j = 1; j < sr; j++) {
      ctx.fillRect(x, y + (h * j) / sr - barW * 0.5, w, barW);
    }

    // Perimeter sash frame
    ctx.strokeStyle = mCol;
    ctx.lineWidth = isModern ? 2.5 : 3.2;
    drawPath(ctx);
    ctx.stroke();
    ctx.restore();

    // Crisp sunlit stone/metal sill & lintel outside clip
    if (!isModern) {
      const sill = sillHex || '#DDD5C5';
      // Projecting sill
      ctx.fillStyle = sill;
      ctx.fillRect(x - 4, y + h, w + 8, 6);
      ctx.fillStyle = 'rgba(0,0,0,0.22)';
      ctx.fillRect(x - 3, y + h + 6, w + 6, 3);
      // Stone lintel / hood moulding
      if (!lancet && !arched) {
        ctx.fillStyle = mixHex(sill, '#FFFFFF', 0.10);
        ctx.fillRect(x - 3, y - 6, w + 6, 5);
      }
      if (bctx) {
        bctx.fillStyle = 'rgb(218,218,218)';
        bctx.fillRect(x - 4, y + h, w + 8, 6);
        if (!lancet && !arched) bctx.fillRect(x - 3, y - 6, w + 6, 5);
      }
    }

    // PBR Bump (recessed glass) + Roughness (glossy sky-reflecting glass!)
    if (bctx) {
      bctx.save();
      drawPath(bctx);
      bctx.fillStyle = 'rgb(74,74,74)';
      bctx.fill();
      bctx.restore();
    }
    if (rctx) {
      rctx.save();
      drawPath(rctx);
      rctx.fillStyle = isModern ? 'rgb(34,34,34)' : 'rgb(44,44,44)';
      rctx.fill();
      rctx.restore();
    }

    // Night warm/cool interior emissive illumination
    if (ectx && rng() < (litProb !== undefined ? litProb : 0.36)) {
      ectx.save();
      drawPath(ectx);
      ectx.clip();
      const litCol = warmNight
        ? (rng() < 0.5 ? '#FFDF9E' : '#FFD182')
        : (rng() < 0.45 ? '#FFE8B8' : '#D4E8FF');
      const eGrad = ectx.createLinearGradient(x, y, x, y + h);
      eGrad.addColorStop(0, shadeHex(litCol, -18));
      eGrad.addColorStop(0.55, litCol);
      eGrad.addColorStop(1, shadeHex(litCol, -24));
      ectx.fillStyle = eGrad;
      ectx.fillRect(x + 2, y + 2, w - 4, h - 4);
      // Mullions block interior light cleanly
      ectx.fillStyle = '#000000';
      for (let i = 1; i < (sashCols || 1); i++) {
        ectx.fillRect(x + (w * i) / (sashCols || 1) - 1.5, y, 3, h);
      }
      for (let j = 1; j < (sashRows || 1); j++) {
        ectx.fillRect(x, y + (h * j) / (sashRows || 1) - 1.5, w, 3);
      }
      ectx.restore();
    }
  }

  // Build 512x512 Restrained Rice-Caliber Facade PBR Maps (3 bays x 3 storeys!)
  function getFacadeTextureSet(fSpec, seedKey) {
    const substrate = classifySubstrate(fSpec.primary_material);
    const wStyle = String(fSpec.window_style || 'sparse_punched_rect');
    const wwr = clamp(Number(fSpec.wwr) || 0.28, 0.10, 0.85);
    const wallHex = fSpec.wall_hex || '#9E5846';
    const wallHex2 = fSpec.wall_hex2 || shadeHex(wallHex, -14);
    const trimHex = fSpec.trim_hex || '#DDD5C5';
    const glassHex = fSpec.glass_hex || '#4B6478';
    const mullionHex = fSpec.mullion_hex || '#3E4650';

    const diffKey = [substrate, wStyle, Math.round(wwr * 40), wallHex, wallHex2, trimHex, glassHex, mullionHex].join('|');
    if (_texCache[diffKey]) return _texCache[diffKey];

    const structKey = [substrate, wStyle, Math.round(wwr * 25)].join('|');
    const needStruct = !_structTexCache[structKey];

    const W = 512, H = 512;
    const cv = makeCanvas(W, H);
    const ctx = cv.getContext('2d');
    const emCv = makeCanvas(W, H);
    const ectx = emCv.getContext('2d');
    ectx.fillStyle = '#000000';
    ectx.fillRect(0, 0, W, H);

    let bCv = null, bctx = null, rCv = null, rctx = null;
    if (needStruct) {
      bCv = makeCanvas(W, H);
      bctx = bCv.getContext('2d');
      rCv = makeCanvas(W, H);
      rctx = rCv.getContext('2d');
    }

    drawSubstrate(ctx, bctx, rctx, W, H, substrate, wallHex, wallHex2, trimHex, seedKey || diffKey);

    const rng = makeRng('win_' + diffKey);
    // EXACT 3-storey x 3-bay tile (NEVER 6-8 cramped windows!)
    const rows = 3;
    const cols = 3;
    const rowH = H / rows;
    const colW = W / cols;
    const isWarmHeritage = substrate === 'brick' || substrate === 'ashlar_stone' || substrate === 'stucco' || substrate === 'halftimber' || substrate === 'glazed_terracotta';

    const isCurtain = wStyle.includes('curtain') || wStyle === 'double_height_glazed_front' || wStyle === 'botanical_glasshouse_grid' || wStyle === 'parabolic_arched_glass_gable';
    const isRibbon = wStyle.includes('ribbon') || wStyle === 'horizontal_banded_residential' || wStyle === 'vertical_fin_screened_ribbons';
    const isBarcode = wStyle === 'barcode_vertical_stripes';
    const isBlackVeil = wStyle === 'black_veil_cutouts';
    const isTallSlits = wStyle === 'tall_vertical_slits' || wStyle === 'artdeco_vertical_bays';
    const isSolidSlits = wStyle === 'solid_cladding_slits' || wStyle === 'acoustic_solid_box_foyer' || wStyle === 'solid_drum_and_punched_rear';
    const isGothic = wStyle.includes('gothic') || wStyle.includes('waterhouse') || wStyle === 'church_sparse_lancets';
    const isArched = wStyle.includes('arched');
    const isDNA = wStyle === 'electrophoretic_band_slits';
    const isZigzag = wStyle === 'zigzag_concrete_bays' || wStyle === 'modular_concrete_grid';

    if (isBarcode) {
      // Henry Royce Hub: Crisp vertical black-and-white barcode stripes
      const stripes = 6;
      const sw = W / stripes;
      for (let i = 0; i < stripes; i++) {
        const sx = i * sw;
        const isGlass = i % 2 === 1;
        if (isGlass) {
          const gw = sw * clamp(wwr * 1.15, 0.45, 0.72);
          const gx = sx + (sw - gw) * 0.5;
          for (let r = 0; r < rows; r++) {
            drawGlassPane(ctx, bctx, rctx, ectx, gx, r * rowH + 8, gw, rowH - 16, {
              glassHex, mullionHex: '#252B33', sillHex: trimHex,
              sashCols: 1, sashRows: 2, isModern: true, litProb: 0.42, warmNight: false
            }, rng);
          }
        } else {
          // Crisp pale silver-white vertical composite pier
          ctx.fillStyle = wallHex;
          ctx.fillRect(sx + 2, 0, sw - 4, H);
          ctx.fillStyle = 'rgba(0,0,0,0.08)';
          ctx.fillRect(sx, 0, 2, H);
          if (bctx) {
            bctx.fillStyle = 'rgb(198,198,198)';
            bctx.fillRect(sx + 2, 0, sw - 4, H);
          }
        }
      }

    } else if (isBlackVeil) {
      // NGI: Mostly solid glossy jet-black veil with clean horizontal cutout slots
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        const bandH = clamp(rowH * wwr * 1.15, 32, 72);
        const wy = y0 + (rowH - bandH) * 0.52;
        drawGlassPane(ctx, bctx, rctx, ectx, 18, wy, W - 36, bandH, {
          glassHex, mullionHex: '#181C22', sillHex: '#2A3038',
          sashCols: 4, sashRows: 1, isModern: true, litProb: 0.55, warmNight: false
        }, rng);
        // Subtle horizontal veil shadow reveal
        ctx.fillStyle = 'rgba(255,255,255,0.06)';
        ctx.fillRect(0, y0, W, 2);
      }

    } else if (isCurtain) {
      // Unitised architectural curtain wall (restrained spandrels + clear sky-reflecting glazing)
      const spandrelH = clamp(rowH * (1 - wwr * 0.92), 20, 66);
      const winH = rowH - spandrelH;
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        // Crisp spandrel beam
        ctx.fillStyle = mixHex(wallHex, trimHex, 0.35);
        ctx.fillRect(0, y0, W, spandrelH);
        ctx.fillStyle = 'rgba(255,255,255,0.12)';
        ctx.fillRect(0, y0, W, 2.5);
        ctx.fillStyle = 'rgba(0,0,0,0.18)';
        ctx.fillRect(0, y0 + spandrelH - 2, W, 2);
        if (bctx) {
          bctx.fillStyle = 'rgb(180,180,180)';
          bctx.fillRect(0, y0, W, spandrelH);
        }
        // 3 clean wide structural curtain bays (NOT 8 noisy mullions!)
        const pierW = clamp(colW * (1 - Math.min(0.92, wwr + 0.25)) * 0.5, 6, 28);
        for (let c = 0; c < cols; c++) {
          const x0 = c * colW;
          drawGlassPane(ctx, bctx, rctx, ectx, x0 + pierW, y0 + spandrelH + 2, colW - pierW * 2, winH - 4, {
            glassHex, mullionHex, sillHex: trimHex,
            sashCols: 2, sashRows: 1, isModern: true, litProb: 0.40, warmNight: false
          }, rng);
        }
      }

    } else if (isRibbon) {
      // Clean horizontal ribbon windows between crisp brick/concrete spandrel bands
      const bandH = clamp(rowH * clamp(wwr * 1.08, 0.24, 0.56), 38, 96);
      const spandrelH = rowH - bandH;
      const topPad = spandrelH * 0.52;
      const isMECD = wStyle === 'vertical_fin_screened_ribbons';

      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        // Clean horizontal trim/concrete floor band
        ctx.fillStyle = trimHex;
        ctx.fillRect(0, y0, W, 8);
        ctx.fillStyle = 'rgba(0,0,0,0.16)';
        ctx.fillRect(0, y0 + 8, W, 2);
        if (bctx) {
          bctx.fillStyle = 'rgb(192,192,192)';
          bctx.fillRect(0, y0, W, 8);
        }

        const wy = y0 + topPad;
        // Leave calm solid corner piers on each 3-bay module if low WWR
        const margin = wwr < 0.34 ? 22 : 8;
        drawGlassPane(ctx, bctx, rctx, ectx, margin, wy, W - margin * 2, bandH, {
          glassHex, mullionHex, sillHex: trimHex,
          sashCols: 6, sashRows: 1, isModern: true, litProb: 0.38, warmNight: isWarmHeritage
        }, rng);

        // Sill & lintel trim
        ctx.fillStyle = trimHex;
        ctx.fillRect(margin - 2, wy + bandH, W - margin * 2 + 4, 5);
        ctx.fillStyle = 'rgba(0,0,0,0.15)';
        ctx.fillRect(margin - 2, wy + bandH + 5, W - margin * 2 + 4, 2);

        // If MECD vertical fin screen, draw crisp dark vertical fins OVER the glass ribbon!
        if (isMECD) {
          const finCount = 24;
          const finStep = W / finCount;
          for (let f = 0; f < finCount; f++) {
            ctx.fillStyle = wallHex;
            ctx.fillRect(f * finStep, y0, 5, rowH);
            ctx.fillStyle = 'rgba(255,255,255,0.08)';
            ctx.fillRect(f * finStep + 5, y0, 1.5, rowH);
          }
        }
      }

    } else if (isTallSlits) {
      // Stopford / Kilburn / Chadwick / McDougall: Wide authoritative masonry piers + narrow tall vertical slits!
      const slitW = clamp(colW * clamp(wwr * 1.12, 0.18, 0.38), 28, 66);
      const slitH = rowH * 0.72;
      const padTop = (rowH - slitH) * 0.48;
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        // Subtle recessed shadow floor line
        ctx.fillStyle = 'rgba(0,0,0,0.12)';
        ctx.fillRect(0, y0, W, 3);
        for (let c = 0; c < cols; c++) {
          const cx = c * colW + (colW - slitW) * 0.5;
          // Deep recessed dark reveal framing the vertical slit
          ctx.fillStyle = 'rgba(0,0,0,0.28)';
          ctx.fillRect(cx - 4, y0, slitW + 8, rowH);
          drawGlassPane(ctx, bctx, rctx, ectx, cx, y0 + padTop, slitW, slitH, {
            glassHex, mullionHex, sillHex: trimHex,
            sashCols: 1, sashRows: 2, isModern: false, litProb: 0.34, warmNight: true
          }, rng);
        }
      }

    } else if (isSolidSlits) {
      // 85% Solid blank masonry/cladding (Sports halls, M14, M58) with ultra-restrained high clerestory slits!
      const slitW = colW * 0.42;
      const slitH = clamp(rowH * wwr * 1.45, 20, 44);
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        // Horizontal architectural shadow seam
        ctx.fillStyle = 'rgba(0,0,0,0.14)';
        ctx.fillRect(0, y0, W, 2.5);
        // Only place small clerestory slit on 2 of 3 bays (calm, monolithic!)
        for (let c = 0; c < cols; c++) {
          if ((r + c) % 3 === 1 && wwr < 0.18) continue;
          const wx = c * colW + (colW - slitW) * 0.5;
          const wy = y0 + rowH * 0.24;
          drawGlassPane(ctx, bctx, rctx, ectx, wx, wy, slitW, slitH, {
            glassHex, mullionHex, sillHex: trimHex,
            sashCols: 2, sashRows: 1, isModern: true, litProb: 0.28, warmNight: false
          }, rng);
        }
      }

    } else if (isDNA) {
      // John Garside MIB: Staggered electrophoretic DNA-band horizontal slit windows
      const slitH = 26;
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        const bands = 2;
        for (let b = 0; b < bands; b++) {
          const wy = y0 + 28 + b * 66;
          for (let c = 0; c < cols; c++) {
            const frac = 0.38 + rng() * 0.44;
            const bw = colW * frac;
            const bx = c * colW + rng() * (colW - bw - 8) + 4;
            drawGlassPane(ctx, bctx, rctx, ectx, bx, wy, bw, slitH, {
              glassHex, mullionHex, sillHex: trimHex,
              sashCols: 2, sashRows: 1, isModern: true, litProb: 0.40, warmNight: false
            }, rng);
          }
        }
      }

    } else if (isZigzag) {
      // Renold / Ellen Wilkinson: Crisp off-white precast structural grid with faceted shadows
      const pierW = clamp(colW * (1 - Math.sqrt(wwr)) * 0.55, 18, 42);
      const beamH = clamp(rowH * (1 - Math.sqrt(wwr)) * 0.55, 22, 46);
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        // Projecting floor slab band
        ctx.fillStyle = trimHex;
        ctx.fillRect(0, y0, W, beamH);
        ctx.fillStyle = 'rgba(0,0,0,0.16)';
        ctx.fillRect(0, y0 + beamH, W, 3);
        if (bctx) {
          bctx.fillStyle = 'rgb(215,215,215)';
          bctx.fillRect(0, y0, W, beamH);
        }
        for (let c = 0; c < cols; c++) {
          const x0 = c * colW;
          // Faceted diagonal shadow hint on precast mullion piers
          ctx.fillStyle = shadeHex(wallHex, -12);
          ctx.fillRect(x0, y0 + beamH, pierW * 0.5, rowH - beamH);
          ctx.fillStyle = shadeHex(wallHex, 8);
          ctx.fillRect(x0 + pierW * 0.5, y0 + beamH, pierW * 0.5, rowH - beamH);
          drawGlassPane(ctx, bctx, rctx, ectx, x0 + pierW, y0 + beamH + 4, colW - pierW * 2, rowH - beamH - 12, {
            glassHex, mullionHex, sillHex: trimHex,
            sashCols: 2, sashRows: 1, isModern: true, litProb: 0.36, warmNight: false
          }, rng);
        }
      }

    } else {
      // Classical / Victorian / Edwardian / Gothic / Contemporary Punched Windows
      // Exact WWR math: 3 calm generously-spaced bays with wide sunlit masonry piers!
      const isChurch = wStyle === 'church_sparse_lancets';
      const aspect = isGothic ? 0.46 : (isArched ? 0.56 : 0.64);
      const bayArea = colW * rowH;
      const targetArea = bayArea * clamp(wwr, 0.12, 0.52);
      const winH = clamp(Math.sqrt(targetArea / aspect), 48, rowH * 0.68);
      const winW = clamp(targetArea / winH, 32, colW * 0.64);

      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        // Crisp horizontal stone stringcourse / cornice band every storey on heritage facades
        if (isGothic || isArched || wStyle.includes('neoclassical') || wStyle.includes('edwardian')) {
          ctx.fillStyle = trimHex;
          ctx.fillRect(0, y0, W, 7);
          ctx.fillStyle = 'rgba(0,0,0,0.14)';
          ctx.fillRect(0, y0 + 7, W, 2.5);
          if (bctx) {
            bctx.fillStyle = 'rgb(206,206,206)';
            bctx.fillRect(0, y0, W, 7);
          }
        }

        for (let c = 0; c < cols; c++) {
          // For sparse church lancets, skip middle bay on alternate rows for massive solid stone
          if (isChurch && c === 1 && r !== 1) continue;
          const cx = c * colW + (colW - winW) * 0.5;
          const cy = y0 + (rowH - winH) * 0.50;

          if (isGothic && wStyle.includes('paired')) {
            // Paired Gothic twin lancets separated by stone mullion pier
            const subW = (winW - 8) * 0.5;
            drawGlassPane(ctx, bctx, rctx, ectx, cx, cy, subW, winH, {
              glassHex, mullionHex, sillHex: trimHex, lancet: true,
              sashCols: 1, sashRows: 3, isModern: false, litProb: 0.34, warmNight: true
            }, rng);
            drawGlassPane(ctx, bctx, rctx, ectx, cx + subW + 8, cy, subW, winH, {
              glassHex, mullionHex, sillHex: trimHex, lancet: true,
              sashCols: 1, sashRows: 3, isModern: false, litProb: 0.34, warmNight: true
            }, rng);
          } else {
            const sashCols = isGothic ? 2 : (winW > 68 ? 2 : 1);
            const sashRows = isGothic ? 3 : 2;
            drawGlassPane(ctx, bctx, rctx, ectx, cx, cy, winW, winH, {
              glassHex, mullionHex, sillHex: trimHex,
              lancet: isGothic, arched: isArched,
              sashCols, sashRows, isModern: wStyle === 'modern_recessed_punch' || wStyle === 'contemporary_anthracite_punched',
              litProb: isChurch ? 0.28 : 0.36, warmNight: isWarmHeritage
            }, rng);
          }
        }
      }
    }

    const map = configureTex(new THREE.CanvasTexture(cv), true);
    const emissiveMap = configureTex(new THREE.CanvasTexture(emCv), true);

    let struct = _structTexCache[structKey];
    if (!struct) {
      struct = {
        bumpMap: configureTex(new THREE.CanvasTexture(bCv), false),
        roughnessMap: configureTex(new THREE.CanvasTexture(rCv), false),
      };
      _structTexCache[structKey] = struct;
    }

    const res = { map, emissiveMap, bumpMap: struct.bumpMap, roughnessMap: struct.roughnessMap, substrate };
    _texCache[diffKey] = res;
    return res;
  }

  // Solid Blank Wall / Trim Texture (ZERO WINDOWS — seamless match to primary wall!)
  function getSolidTextureSet(substrate, hex1, hex2, trimHex) {
    const key = [substrate, hex1, hex2 || '', trimHex || ''].join('|');
    if (_solidTexCache[key]) return _solidTexCache[key];

    const W = 512, H = 512;
    const cv = makeCanvas(W, H);
    const ctx = cv.getContext('2d');
    const bCv = makeCanvas(W, H);
    const bctx = bCv.getContext('2d');

    drawSubstrate(ctx, bctx, null, W, H, substrate, hex1, hex2 || shadeHex(hex1, -12), trimHex || '#DDD5C5', 'solid_' + key);

    // Subtle horizontal architectural stringcourse/seam every 1/3 tile so blank walls feel crafted, not flat
    ctx.fillStyle = 'rgba(0,0,0,0.08)';
    for (let r = 1; r < 3; r++) {
      ctx.fillRect(0, (H * r) / 3, W, 2);
    }

    const res = {
      map: configureTex(new THREE.CanvasTexture(cv), true),
      bumpMap: configureTex(new THREE.CanvasTexture(bCv), false),
    };
    _solidTexCache[key] = res;
    return res;
  }

  // Satellite-Accurate 512x512 PBR Roof Textures (Terracotta Tiles, Welsh Slate, Standing-Seam Metal, Green Sedum, Weathered Membrane)
  function getRoofTextureSet(roofShape, roofHex) {
    const rs = String(roofShape || 'flat_gravel_plant');
    const hex = roofHex || '#6E7277';
    let kind = 'gravel';
    if (rs.includes('terracotta')) kind = 'terracotta_tile';
    else if (rs.includes('slate') || rs.includes('copper_domes') || rs.includes('aframe')) kind = 'slate';
    else if (rs.includes('wave') || rs.includes('drum') || rs.includes('barrel') || rs.includes('raked')) kind = 'standing_seam';
    else if (rs.includes('green_sedum')) kind = 'sedum';
    else if (rs.includes('glass')) kind = 'glass_roof';

    const key = kind + '|' + hex;
    if (_roofTexCache[key]) return _roofTexCache[key];

    const W = 512, H = 512;
    const cv = makeCanvas(W, H);
    const ctx = cv.getContext('2d');
    const bCv = makeCanvas(W, H);
    const bctx = bCv.getContext('2d');
    const rng = makeRng('roof_' + key);

    ctx.fillStyle = hex;
    ctx.fillRect(0, 0, W, H);
    bctx.fillStyle = 'rgb(142,142,142)';
    bctx.fillRect(0, 0, W, H);

    if (kind === 'terracotta_tile' || kind === 'slate') {
      const isTile = kind === 'terracotta_tile';
      const rows = isTile ? 28 : 24;
      const cols = isTile ? 22 : 16;
      const rh = H / rows;
      const cw = W / cols;

      for (let r = 0; r < rows; r++) {
        const y = r * rh;
        const off = (r % 2) * (cw * 0.5);
        for (let c = -1; c <= cols; c++) {
          const x = c * cw + off;
          const v = -9 + rng() * 19;
          ctx.fillStyle = shadeHex(hex, v);
          ctx.fillRect(x + 1, y + 1, cw - 1.5, rh - 1.5);
          // Subtle sky highlight on upper edge of slate/tile
          ctx.fillStyle = isTile ? 'rgba(255,230,200,0.08)' : 'rgba(205,222,240,0.09)';
          ctx.fillRect(x + 1, y + 1, cw - 2, 2);
        }
        // Overlapping tile lip shadow
        ctx.fillStyle = 'rgba(0,0,0,0.24)';
        ctx.fillRect(0, y + rh - 2, W, 2);
        bctx.fillStyle = 'rgb(96,96,96)';
        bctx.fillRect(0, y + rh - 2.2, W, 2.2);
        bctx.fillStyle = 'rgb(188,188,188)';
        bctx.fillRect(0, y + 1, W, 2.2);
      }
      // Subtle vertical tile joints
      ctx.fillStyle = 'rgba(0,0,0,0.16)';
      for (let r = 0; r < rows; r++) {
        const off = (r % 2) * (cw * 0.5);
        for (let c = 0; c <= cols; c++) {
          ctx.fillRect(c * cw + off, r * rh, 1.2, rh);
        }
      }

    } else if (kind === 'standing_seam') {
      const seams = 24;
      const sw = W / seams;
      for (let i = 0; i < seams; i++) {
        ctx.fillStyle = shadeHex(hex, -5 + rng() * 10);
        ctx.fillRect(i * sw, 0, sw, H);
        ctx.fillStyle = 'rgba(255,255,255,0.18)';
        ctx.fillRect(i * sw + 1, 0, 2.5, H);
        ctx.fillStyle = 'rgba(0,0,0,0.22)';
        ctx.fillRect(i * sw, 0, 1.5, H);
        bctx.fillStyle = 'rgb(212,212,212)';
        bctx.fillRect(i * sw + 1, 0, 3, H);
        bctx.fillStyle = 'rgb(112,112,112)';
        bctx.fillRect(i * sw + 4, 0, sw - 4, H);
      }

    } else if (kind === 'sedum') {
      // Muted organic sedum green roof mat
      for (let i = 0; i < 2400; i++) {
        const x = rng() * W, y = rng() * H;
        const r = 2 + rng() * 6;
        ctx.fillStyle = shadeHex(hex, -14 + rng() * 28);
        ctx.globalAlpha = 0.45;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1.0;

    } else if (kind === 'glass_roof') {
      ctx.fillStyle = mixHex(hex, '#D8EEF6', 0.35);
      ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = '#E6ECEB';
      for (let c = 0; c < 12; c++) ctx.fillRect(c * (W / 12), 0, 4, H);
      for (let r = 0; r < 6; r++) ctx.fillRect(0, r * (H / 6), W, 4);

    } else {
      // Clean weathered architectural flat roof membrane & ballast
      const strips = 8;
      const sh = H / strips;
      for (let s = 0; s < strips; s++) {
        ctx.fillStyle = shadeHex(hex, -3 + rng() * 7);
        ctx.fillRect(0, s * sh, W, sh);
        ctx.fillStyle = 'rgba(0,0,0,0.09)';
        ctx.fillRect(0, s * sh, W, 1.5);
        bctx.fillStyle = 'rgb(122,122,122)';
        bctx.fillRect(0, s * sh, W, 2);
      }
      for (let i = 0; i < 1200; i++) {
        const gx = rng() * W, gy = rng() * H;
        ctx.fillStyle = rng() > 0.5 ? 'rgba(255,255,255,0.04)' : 'rgba(0,0,0,0.045)';
        ctx.fillRect(gx, gy, 2.5, 2.5);
      }
    }

    const res = {
      map: configureTex(new THREE.CanvasTexture(cv), true),
      bumpMap: configureTex(new THREE.CanvasTexture(bCv), false),
      kind,
    };
    _roofTexCache[key] = res;
    return res;
  }

  // Dedicated reflective mullioned glass texture (for Slot 3 glass & custom glass slots)
  function getGlassCurtainTexture(glassHex, mullionHex) {
    const key = 'glasscurt|' + glassHex + '|' + mullionHex;
    if (_texCache[key]) return _texCache[key];

    const W = 256, H = 256;
    const cv = makeCanvas(W, H);
    const ctx = cv.getContext('2d');
    const emCv = makeCanvas(W, H);
    const ectx = emCv.getContext('2d');
    ectx.fillStyle = '#000000';
    ectx.fillRect(0, 0, W, H);
    const rng = makeRng(key);

    const gBase = liftGlassHex(glassHex || '#5C7C96');
    const gTop = mixHex(gBase, '#CFE4F5', 0.48);
    const gBot = mixHex(gBase, '#33485A', 0.25);

    const grad = ctx.createLinearGradient(0, 0, 0, H);
    grad.addColorStop(0, gTop);
    grad.addColorStop(0.5, gBase);
    grad.addColorStop(1, gBot);
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, W, H);

    // Subtle interior ceiling/slab bands visible through clear glass
    const rows = 2, cols = 4;
    const rh = H / rows, cw = W / cols;
    for (let r = 0; r < rows; r++) {
      ctx.fillStyle = 'rgba(20,30,42,0.18)';
      ctx.fillRect(0, r * rh, W, 14);
      for (let c = 0; c < cols; c++) {
        // Gentle sky glint
        ctx.fillStyle = 'rgba(240,248,255,0.14)';
        ctx.fillRect(c * cw + 4, r * rh + 16, cw * 0.45, rh * 0.45);
        if (rng() < 0.62) {
          ectx.fillStyle = rng() < 0.5 ? '#FFE7B5' : '#DDF0FF';
          ectx.fillRect(c * cw + 3, r * rh + 12, cw - 6, rh - 16);
        }
      }
    }
    // Crisp dark slim mullions & transoms
    ctx.fillStyle = mullionHex || '#272E36';
    for (let c = 0; c < cols; c++) ctx.fillRect(c * cw, 0, 3, H);
    for (let r = 0; r < rows; r++) ctx.fillRect(0, r * rh, W, 3.5);

    const res = {
      map: configureTex(new THREE.CanvasTexture(cv), true),
      emissiveMap: configureTex(new THREE.CanvasTexture(emCv), true),
    };
    _texCache[key] = res;
    return res;
  }

  // Clock Face PBR Texture (for John Owens / Firs Pavilion clocks)
  function getClockFaceTexture() {
    if (_texCache.__clock_face__) return _texCache.__clock_face__;
    const W = 256, H = 256;
    const cv = makeCanvas(W, H);
    const ctx = cv.getContext('2d');
    ctx.fillStyle = '#EAE2CF';
    ctx.fillRect(0, 0, W, H);
    ctx.beginPath();
    ctx.arc(128, 128, 114, 0, Math.PI * 2);
    ctx.fillStyle = '#F7F1E1';
    ctx.fill();
    ctx.lineWidth = 10;
    ctx.strokeStyle = '#3B342B';
    ctx.stroke();
    // Roman hour ticks
    ctx.strokeStyle = '#2B241D';
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2;
      ctx.lineWidth = i % 3 === 0 ? 6 : 3;
      ctx.beginPath();
      ctx.moveTo(128 + Math.cos(a) * 86, 128 + Math.sin(a) * 86);
      ctx.lineTo(128 + Math.cos(a) * 104, 128 + Math.sin(a) * 104);
      ctx.stroke();
    }
    // Clock hands (10:10)
    ctx.lineWidth = 7;
    ctx.beginPath();
    ctx.moveTo(128, 128);
    ctx.lineTo(84, 96);
    ctx.stroke();
    ctx.lineWidth = 5;
    ctx.beginPath();
    ctx.moveTo(128, 128);
    ctx.lineTo(176, 84);
    ctx.stroke();
    const map = configureTex(new THREE.CanvasTexture(cv), true);
    map.wrapS = map.wrapT = THREE.ClampToEdgeWrapping;
    _texCache.__clock_face__ = map;
    return map;
  }

  // Build ANY custom material from matDef (supports slots 5+ AND Slot 3 Accent!)
  function buildCustomMaterial(def) {
    const kind = String((def && def.kind) || 'solid');
    const color = (def && def.color) || '#8A96A2';
    const color2 = (def && def.color2) || shadeHex(color, -14);
    const key = JSON.stringify({
      kind, color, color2,
      r: def && def.roughness, m: def && def.metalness,
      wwr: def && def.wwr, ws: def && def.window_style,
      gh: def && def.glass_hex, mh: def && def.mullion_hex, th: def && def.trim_hex,
      tr: def && def.transparent, op: def && def.opacity, ng: def && def.nightGlow
    });
    if (_customMatCache[key]) return _customMatCache[key];

    let mat;
    if (kind === 'windowed') {
      const fset = getFacadeTextureSet({
        primary_material: (def && def.primary_material) || 'red_brick',
        wall_hex: color,
        wall_hex2: color2,
        trim_hex: (def && def.trim_hex) || '#DDD5C5',
        glass_hex: (def && def.glass_hex) || '#4A6478',
        mullion_hex: (def && def.mullion_hex) || '#3B444E',
        wwr: (def && def.wwr) || 0.30,
        window_style: (def && def.window_style) || 'sparse_punched_rect',
      }, 'cust_' + key);
      mat = new THREE.MeshStandardMaterial({
        map: fset.map,
        bumpMap: fset.bumpMap,
        bumpScale: 0.14,
        roughnessMap: fset.roughnessMap,
        roughness: 1.0,
        metalness: def.metalness !== undefined ? def.metalness : 0.06,
        emissive: new THREE.Color('#FFDD9E'),
        emissiveMap: fset.emissiveMap,
        emissiveIntensity: _isNight ? 0.78 : 0.0,
        envMapIntensity: _isNight ? 0.45 : 0.72,
      });
      _nightMats.push({ mat, dayInt: 0.0, nightInt: 0.78, dayEnv: 0.72, nightEnv: 0.45 });

    } else if (kind === 'glass') {
      const gt = getGlassCurtainTexture(color, (def && def.mullion_hex) || '#252C34');
      const useTrans = Boolean(def && def.transparent);
      mat = new THREE.MeshStandardMaterial({
        map: gt.map,
        roughness: def.roughness !== undefined ? def.roughness : 0.14,
        metalness: def.metalness !== undefined ? def.metalness : 0.28,
        emissive: new THREE.Color('#FFE4B0'),
        emissiveMap: gt.emissiveMap,
        emissiveIntensity: _isNight && def.nightGlow !== false ? 0.46 : 0.0,
        envMapIntensity: _isNight ? 0.75 : 1.35,
        transparent: useTrans,
        opacity: useTrans ? (def.opacity !== undefined ? def.opacity : 0.84) : 1.0,
        depthWrite: true,
      });
      if (def.nightGlow !== false) {
        _nightMats.push({ mat, dayInt: 0.0, nightInt: 0.46, dayEnv: 1.35, nightEnv: 0.75 });
      }

    } else if (kind === 'colored_fin') {
      // Vibrant translucent-look architectural glass fin (AGLC rainbow fins, AMBS purple/amber fins!)
      mat = new THREE.MeshStandardMaterial({
        color: new THREE.Color(color),
        roughness: def.roughness !== undefined ? def.roughness : 0.18,
        metalness: def.metalness !== undefined ? def.metalness : 0.22,
        emissive: new THREE.Color(color),
        emissiveIntensity: _isNight ? 0.28 : 0.04,
        envMapIntensity: _isNight ? 0.85 : 1.35,
        transparent: Boolean(def.transparent),
        opacity: def.transparent ? (def.opacity !== undefined ? def.opacity : 0.88) : 1.0,
        depthWrite: true,
      });
      _nightMats.push({ mat, dayInt: 0.04, nightInt: 0.28, dayEnv: 1.35, nightEnv: 0.85 });

    } else if (kind === 'clock_face') {
      mat = new THREE.MeshStandardMaterial({
        map: getClockFaceTexture(),
        roughness: 0.45,
        metalness: 0.08,
        emissive: new THREE.Color('#FFF0C2'),
        emissiveIntensity: _isNight ? 0.65 : 0.0,
      });
      _nightMats.push({ mat, dayInt: 0.0, nightInt: 0.65, dayEnv: 0.6, nightEnv: 0.4 });

    } else if (kind === 'slate' || kind === 'terracotta_tile' || kind === 'green_roof') {
      const rShape = kind === 'terracotta_tile' ? 'pitched_terracotta' : (kind === 'green_roof' ? 'flat_green_sedum' : 'pitched_slate');
      const rset = getRoofTextureSet(rShape, color);
      mat = new THREE.MeshStandardMaterial({
        map: rset.map,
        bumpMap: rset.bumpMap,
        bumpScale: 0.18,
        roughness: def.roughness !== undefined ? def.roughness : (kind === 'green_roof' ? 0.92 : 0.78),
        metalness: def.metalness !== undefined ? def.metalness : 0.05,
        envMapIntensity: 0.55,
        polygonOffset: true,
        polygonOffsetFactor: -0.5,
        polygonOffsetUnits: -0.5,
      });

    } else {
      // Solid textured masonry / stone / concrete / stucco / metal / ribbed_metal / copper / dark_steel
      const subMap = {
        brick: 'brick',
        stone: 'ashlar_stone',
        concrete: 'concrete',
        stucco: 'stucco',
        metal: 'metal_panel',
        ribbed_metal: 'ribbed_metal',
        copper: 'ribbed_metal',
        dark_steel: 'black_steel',
        solid: 'concrete',
      };
      const sub = subMap[kind] || 'concrete';
      const sset = getSolidTextureSet(sub, color, color2);
      const isMet = kind === 'metal' || kind === 'ribbed_metal' || kind === 'dark_steel' || kind === 'copper';
      mat = new THREE.MeshStandardMaterial({
        map: sset.map,
        bumpMap: sset.bumpMap,
        bumpScale: isMet ? 0.10 : 0.14,
        roughness: def.roughness !== undefined ? def.roughness : (kind === 'copper' ? 0.52 : (isMet ? 0.36 : 0.86)),
        metalness: def.metalness !== undefined ? def.metalness : (kind === 'copper' ? 0.38 : (isMet ? 0.58 : 0.03)),
        envMapIntensity: isMet ? 1.05 : 0.52,
      });
    }

    _customMatCache[key] = mat;
    return mat;
  }

  // Choose clean default Slot 3 Accent per building from verified spec
  function buildDefaultAccentMaterial(b, spec) {
    const id = b.id;
    const f = spec.facade;
    if (id === 'M25') {
      return buildCustomMaterial({ kind: 'stone', color: '#3E7058', color2: '#315C47', roughness: 0.38, metalness: 0.08 });
    }
    if (id === 'M35' || id === 'M80' || id === 'M39' || id === 'M41') {
      return buildCustomMaterial({ kind: 'copper', color: '#78A698', color2: '#639082', roughness: 0.50, metalness: 0.38 });
    }
    if (id === 'M03') {
      return buildCustomMaterial({ kind: 'copper', color: '#7A6352', color2: '#644F40', roughness: 0.44, metalness: 0.48 });
    }
    if (id === 'M65') {
      return buildCustomMaterial({ kind: 'glass', color: '#429B76', mullion_hex: '#28453B' });
    }
    if (id === 'M58' || id === 'M61') {
      return buildCustomMaterial({ kind: 'glass', color: '#428F9C', mullion_hex: '#283F48' });
    }
    if (id === 'M69') {
      return buildCustomMaterial({ kind: 'glass', color: '#86B6D8', mullion_hex: '#1A2028' });
    }
    // Crisp dark-framed clear/sky-tinted architectural glass curtain wall
    return buildCustomMaterial({
      kind: 'glass',
      color: liftGlassHex(f.glass_hex || '#5B7C96'),
      mullion_hex: f.mullion_hex || '#2A323B',
    });
  }

  function getArchMaterials(b) {
    const id = (b && b.id) || 'default';
    const extraDefs = _extraMatDefsById[id] || [];
    const cacheKey = id + ':' + extraDefs.length;
    if (_archMatCache[cacheKey]) return _archMatCache[cacheKey];

    const spec = getSpec(b);
    const f = spec.facade;
    const r = spec.roof;

    // Slot 0: Main Photo-Matched PBR Windowed Facade
    const fset = getFacadeTextureSet(f, id);
    const isMetalFacade = fset.substrate === 'metal_panel' || fset.substrate === 'ribbed_metal' || fset.substrate === 'black_steel' || fset.substrate === 'dark_fins';
    const wallMetalness = isMetalFacade ? 0.46 : (f.wwr >= 0.48 ? 0.16 : 0.04);
    const wallEnv = isMetalFacade ? 0.95 : (f.wwr >= 0.45 ? 0.85 : 0.62);

    const wallMat = new THREE.MeshStandardMaterial({
      map: fset.map,
      bumpMap: fset.bumpMap,
      bumpScale: isMetalFacade ? 0.12 : 0.16,
      roughnessMap: fset.roughnessMap,
      roughness: 1.0, // Driven per-pixel by roughnessMap (matte wall ~0.85, glossy glass ~0.15!)
      metalness: wallMetalness,
      emissive: new THREE.Color(fset.substrate === 'black_steel' ? '#C2E4FF' : '#FFDF9F'),
      emissiveMap: fset.emissiveMap,
      emissiveIntensity: _isNight ? 0.80 : 0.0,
      envMapIntensity: _isNight ? 0.45 : wallEnv,
    });
    _nightMats.push({ mat: wallMat, dayInt: 0.0, nightInt: 0.80, dayEnv: wallEnv, nightEnv: 0.45 });

    // Slot 1: Satellite-Accurate PBR Roof
    const rset = getRoofTextureSet(r.shape, r.roof_hex);
    const isMetalRoof = rset.kind === 'standing_seam';
    const roofMat = new THREE.MeshStandardMaterial({
      map: rset.map,
      bumpMap: rset.bumpMap,
      bumpScale: rset.kind === 'gravel' ? 0.08 : 0.20,
      roughness: isMetalRoof ? 0.36 : (rset.kind === 'glass_roof' ? 0.16 : (rset.kind === 'sedum' ? 0.94 : 0.80)),
      metalness: isMetalRoof ? 0.58 : (rset.kind === 'glass_roof' ? 0.24 : 0.04),
      envMapIntensity: isMetalRoof ? 1.05 : 0.56,
      polygonOffset: true,
      polygonOffsetFactor: -0.5,
      polygonOffsetUnits: -0.5,
    });

    // Slot 2: Clean Trim / Stone Plinth / Cornice / Concrete Bands / Buttresses (ZERO windows!)
    const trimSub = (fset.substrate === 'brick' || fset.substrate === 'ashlar_stone' || fset.substrate === 'glazed_terracotta')
      ? 'ashlar_stone'
      : (isMetalFacade ? 'metal_panel' : 'concrete');
    const trimHex = f.trim_hex || '#DDD5C5';
    const trimTex = getSolidTextureSet(trimSub, trimHex, shadeHex(trimHex, -12));
    const trimMat = new THREE.MeshStandardMaterial({
      map: trimTex.map,
      bumpMap: trimTex.bumpMap,
      bumpScale: 0.10,
      roughness: isMetalFacade ? 0.40 : 0.84,
      metalness: isMetalFacade ? 0.44 : 0.03,
      envMapIntensity: isMetalFacade ? 0.92 : 0.52,
    });

    // Slot 3: Building Accent (Glazed Atrium / Verdigris Copper / Emerald Terracotta / Showcase Glass)
    const accentMat = buildDefaultAccentMaterial(b, spec);

    // Slot 4: Solid Blank Wall (Exact Primary Wall Substrate with ZERO WINDOWS!)
    const solidTex = getSolidTextureSet(fset.substrate, f.wall_hex, f.wall_hex2, f.trim_hex);
    const solidMat = new THREE.MeshStandardMaterial({
      map: solidTex.map,
      bumpMap: solidTex.bumpMap,
      bumpScale: isMetalFacade ? 0.10 : 0.16,
      roughness: isMetalFacade ? 0.36 : (fset.substrate === 'glazed_terracotta' ? 0.44 : 0.87),
      metalness: isMetalFacade ? 0.56 : 0.03,
      envMapIntensity: isMetalFacade ? 1.0 : 0.52,
    });

    const mats = [wallMat, roofMat, trimMat, accentMat, solidMat];
    for (let i = 0; i < extraDefs.length; i++) {
      mats.push(buildCustomMaterial(extraDefs[i]));
    }
    _archMatCache[cacheKey] = mats;
    return mats;
  }

  function getZoningMaterials(cat, hex, count) {
    const n = Math.max(2, count || 5);
    const key = cat + '|' + hex + '|' + n;
    if (_zoningMatCache[key]) return _zoningMatCache[key];

    const baseKey = cat + '|' + hex + '|base';
    let pair = _zoningMatCache[baseKey];
    if (!pair) {
      const base = new THREE.Color(hex || '#6b7280');
      const roofCol = base.clone().lerp(new THREE.Color('#ffffff'), 0.24);
      const trimCol = base.clone().lerp(new THREE.Color('#ffffff'), 0.12);
      const darkCol = base.clone().lerp(new THREE.Color('#1a202c'), 0.14);
      pair = [
        new THREE.MeshStandardMaterial({ color: base, roughness: 0.62, metalness: 0.05 }),
        new THREE.MeshStandardMaterial({ color: roofCol, roughness: 0.72, metalness: 0.04 }),
        new THREE.MeshStandardMaterial({ color: trimCol, roughness: 0.68, metalness: 0.04 }),
        new THREE.MeshStandardMaterial({ color: darkCol, roughness: 0.45, metalness: 0.12 }),
      ];
      _zoningMatCache[baseKey] = pair;
    }
    const arr = [];
    for (let i = 0; i < n; i++) {
      if (i === SLOT_ROOF) arr.push(pair[1]);
      else if (i === SLOT_TRIM) arr.push(pair[2]);
      else if (i === SLOT_ACCENT) arr.push(pair[3]);
      else arr.push(pair[0]);
    }
    _zoningMatCache[key] = arr;
    return arr;
  }

  function setArchTheme(isNight) {
    _isNight = Boolean(isNight);
    for (let i = 0; i < _nightMats.length; i++) {
      const item = _nightMats[i];
      item.mat.emissiveIntensity = _isNight ? item.nightInt : item.dayInt;
      if (item.dayEnv !== undefined) {
        item.mat.envMapIntensity = _isNight ? item.nightEnv : item.dayEnv;
      }
    }
  }

  // ==========================================================================
  // 3. Shared Outward-Normal-Verified 3D Geometry Toolkit (window.UOM_GEO)
  // ==========================================================================
  function newSlotBuf() {
    return { pos: [], norm: [], uv: [] };
  }

  function createBuckets() {
    return {
      slots: [newSlotBuf(), newSlotBuf(), newSlotBuf(), newSlotBuf(), newSlotBuf()],
      extraMatDefs: [],
    };
  }

  function getBucket(bk, slot) {
    const idx = Math.max(0, slot | 0);
    while (bk.slots.length <= idx) bk.slots.push(newSlotBuf());
    return bk.slots[idx];
  }

  function addCustomMaterial(bk, matDef) {
    const idx = 5 + bk.extraMatDefs.length;
    bk.extraMatDefs.push(matDef || { kind: 'solid', color: '#889098' });
    getBucket(bk, idx);
    return idx;
  }

  function finalizeBuckets(bk) {
    const pos = [];
    const norm = [];
    const uv = [];
    const groups = [];
    let vertOffset = 0;

    for (let s = 0; s < bk.slots.length; s++) {
      const b = bk.slots[s];
      const vCount = (b.pos.length / 3) | 0;
      if (vCount === 0) continue;
      for (let i = 0; i < b.pos.length; i++) pos.push(b.pos[i]);
      for (let i = 0; i < b.norm.length; i++) norm.push(b.norm[i]);
      for (let i = 0; i < b.uv.length; i++) uv.push(b.uv[i]);
      groups.push({ start: vertOffset, count: vCount, materialIndex: s });
      vertOffset += vCount;
    }

    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    geo.setAttribute('normal', new THREE.Float32BufferAttribute(norm, 3));
    geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    for (let i = 0; i < groups.length; i++) {
      geo.addGroup(groups[i].start, groups[i].count, groups[i].materialIndex);
    }
    geo.computeBoundingBox();
    geo.computeBoundingSphere();
    geo.userData = geo.userData || {};
    geo.userData.extraMaterials = bk.extraMatDefs.slice();
    return geo;
  }

  function localToWorld(cx, cz, angDeg, lx, ly, lz) {
    const rad = (angDeg || 0) * DEG;
    const ca = Math.cos(rad);
    const sa = Math.sin(rad);
    return [cx + lx * ca - lz * sa, ly, cz + lx * sa + lz * ca];
  }

  function pushQuad(bk, slot, a, b, c, d, uvA, uvB, uvC, uvD) {
    const arr = getBucket(bk, slot);
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2];
    const vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
    let nx = uy * vz - uz * vy;
    let ny = uz * vx - ux * vz;
    let nz = ux * vy - uy * vx;
    const nl = Math.hypot(nx, ny, nz);
    if (nl < 1e-8) return;
    nx /= nl; ny /= nl; nz /= nl;

    let ua = uvA, ub = uvB, uc = uvC, ud = uvD;
    if (!ua || !ub || !uc || !ud) {
      const wLen = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) / 12;
      const hLen = Math.hypot(d[0] - a[0], d[1] - a[1], d[2] - a[2]) / 12;
      ua = [0, 0]; ub = [wLen, 0]; uc = [wLen, hLen]; ud = [0, hLen];
    }

    arr.pos.push(
      a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2],
      a[0], a[1], a[2], c[0], c[1], c[2], d[0], d[1], d[2]
    );
    for (let i = 0; i < 6; i++) arr.norm.push(nx, ny, nz);
    arr.uv.push(
      ua[0], ua[1], ub[0], ub[1], uc[0], uc[1],
      ua[0], ua[1], uc[0], uc[1], ud[0], ud[1]
    );
  }

  function pushTri(bk, slot, a, b, c, uvA, uvB, uvC) {
    const arr = getBucket(bk, slot);
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2];
    const vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
    let nx = uy * vz - uz * vy;
    let ny = uz * vx - ux * vz;
    let nz = ux * vy - uy * vx;
    const nl = Math.hypot(nx, ny, nz);
    if (nl < 1e-8) return;
    nx /= nl; ny /= nl; nz /= nl;

    let ua = uvA, ub = uvB, uc = uvC;
    if (!ua || !ub || !uc) {
      const l1 = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) / 10;
      const l2 = Math.hypot(c[0] - a[0], c[1] - a[1], c[2] - a[2]) / 10;
      ua = [0, 0]; ub = [l1, 0]; uc = [l1 * 0.5, l2];
    }

    arr.pos.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]);
    for (let i = 0; i < 3; i++) arr.norm.push(nx, ny, nz);
    arr.uv.push(ua[0], ua[1], ub[0], ub[1], uc[0], uc[1]);
  }

  // ---- 2D Polygon Math ----
  function cleanRing(raw) {
    if (!raw || raw.length < 3) return [];
    const out = [];
    for (let i = 0; i < raw.length; i++) {
      const p = raw[i];
      if (!out.length || Math.hypot(p[0] - out[out.length - 1][0], p[1] - out[out.length - 1][1]) > 1e-3) {
        out.push([p[0], p[1]]);
      }
    }
    if (out.length > 2 && Math.hypot(out[0][0] - out[out.length - 1][0], out[0][1] - out[out.length - 1][1]) < 1e-3) {
      out.pop();
    }
    return out;
  }

  function signedArea(ring) {
    let a = 0;
    for (let i = 0; i < ring.length; i++) {
      const p1 = ring[i];
      const p2 = ring[(i + 1) % ring.length];
      a += p1[0] * p2[1] - p2[0] * p1[1];
    }
    return a * 0.5;
  }

  function ensureCCW(raw) {
    const r = cleanRing(raw);
    if (r.length < 3) return r;
    return signedArea(r) < 0 ? r.reverse() : r;
  }

  function polygonArea(ring) {
    return Math.abs(signedArea(cleanRing(ring)));
  }

  function polygonCentroid(ring) {
    const r = cleanRing(ring);
    if (!r.length) return [0, 0];
    let a = 0, cx = 0, cz = 0;
    for (let i = 0; i < r.length; i++) {
      const p1 = r[i], p2 = r[(i + 1) % r.length];
      const cr = p1[0] * p2[1] - p2[0] * p1[1];
      a += cr;
      cx += (p1[0] + p2[0]) * cr;
      cz += (p1[1] + p2[1]) * cr;
    }
    if (Math.abs(a) < 1e-5) {
      let sx = 0, sz = 0;
      for (const p of r) { sx += p[0]; sz += p[1]; }
      return [sx / r.length, sz / r.length];
    }
    return [cx / (3 * a), cz / (3 * a)];
  }

  function pointInRing(px, pz, ring) {
    let inside = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const xi = ring[i][0], zi = ring[i][1];
      const xj = ring[j][0], zj = ring[j][1];
      if (((zi > pz) !== (zj > pz)) && (px < ((xj - xi) * (pz - zi)) / (zj - zi + 1e-12) + xi)) {
        inside = !inside;
      }
    }
    return inside;
  }

  // 4-theta dominant-facade-edge OBB (guarantees w >= d and clean street alignment!)
  function orientedFootprintBox(rawRing) {
    const ring = ensureCCW(rawRing);
    if (ring.length < 3) return { cx: 0, cz: 0, w: 10, d: 10, angDeg: 0, minU: -5, maxU: 5, minV: -5, maxV: 5, corners: [] };

    let sx = 0, sy = 0;
    for (let i = 0; i < ring.length; i++) {
      const p1 = ring[i], p2 = ring[(i + 1) % ring.length];
      const dx = p2[0] - p1[0], dz = p2[1] - p1[1];
      const len = Math.hypot(dx, dz);
      if (len < 0.4) continue;
      const a = Math.atan2(dz, dx);
      sx += len * Math.cos(4 * a);
      sy += len * Math.sin(4 * a);
    }
    let ang = (Math.hypot(sx, sy) > 1e-5) ? 0.25 * Math.atan2(sy, sx) : 0;

    const project = (theta) => {
      const ca = Math.cos(-theta), sa = Math.sin(-theta);
      let minU = 1e9, maxU = -1e9, minV = 1e9, maxV = -1e9;
      for (let i = 0; i < ring.length; i++) {
        const u = ring[i][0] * ca - ring[i][1] * sa;
        const v = ring[i][0] * sa + ring[i][1] * ca;
        if (u < minU) minU = u; if (u > maxU) maxU = u;
        if (v < minV) minV = v; if (v > maxV) maxV = v;
      }
      return { minU, maxU, minV, maxV, w: maxU - minU, d: maxV - minV };
    };

    let pr = project(ang);
    // Guarantee w >= d so local X is ALWAYS the long ridge/facade axis!
    if (pr.d > pr.w) {
      ang += Math.PI * 0.5;
      pr = project(ang);
    }
    // Normalize ang to [-90, 90) degrees for consistency
    let angDeg = ((ang * RAD) % 180 + 180) % 180;
    if (angDeg >= 90) angDeg -= 180;
    ang = angDeg * DEG;
    pr = project(ang);

    const cu = (pr.minU + pr.maxU) * 0.5;
    const cv = (pr.minV + pr.maxV) * 0.5;
    const ca2 = Math.cos(ang), sa2 = Math.sin(ang);
    const cx = cu * ca2 - cv * sa2;
    const cz = cu * sa2 + cv * ca2;
    const hw = pr.w * 0.5, hd = pr.d * 0.5;
    const corners = [
      localToWorld(cx, cz, angDeg, -hw, 0, -hd),
      localToWorld(cx, cz, angDeg, hw, 0, -hd),
      localToWorld(cx, cz, angDeg, hw, 0, hd),
      localToWorld(cx, cz, angDeg, -hw, 0, hd),
    ].map(c => [c[0], c[2]]);

    return { cx, cz, w: pr.w, d: pr.d, angDeg, minU: pr.minU, maxU: pr.maxU, minV: pr.minV, maxV: pr.maxV, corners };
  }

  // Clean miter-clamped polygon inset (dist > 0 shrinks inward, dist < 0 expands outward)
  function insetPolygon(rawRing, dist) {
    const ring = ensureCCW(rawRing);
    if (ring.length < 3 || Math.abs(dist) < 1e-4) return ring;

    const n = ring.length;
    const origArea = Math.abs(signedArea(ring));
    const res = [];
    for (let i = 0; i < n; i++) {
      const prev = ring[(i - 1 + n) % n];
      const curr = ring[i];
      const next = ring[(i + 1) % n];

      let e1x = curr[0] - prev[0], e1z = curr[1] - prev[1];
      let e2x = next[0] - curr[0], e2z = next[1] - curr[1];
      const l1 = Math.hypot(e1x, e1z) || 1;
      const l2 = Math.hypot(e2x, e2z) || 1;
      e1x /= l1; e1z /= l1;
      e2x /= l2; e2z /= l2;

      // In ensureCCW (positive area in (x,z)), inward normal of edge (dx, dz) is (-dz, dx)!
      // Test: square (0,0)->(1,0)->(1,1)->(0,1): edge (1,0) has inward normal (0, +1) = (-dz, dx)! Verified!
      const n1x = -e1z, n1z = e1x;
      const n2x = -e2z, n2z = e2x;

      let bx = n1x + n2x, bz = n1z + n2z;
      const bl = Math.hypot(bx, bz);
      if (bl < 1e-4) {
        res.push([curr[0] + n1x * dist, curr[1] + n1z * dist]);
      } else {
        bx /= bl; bz /= bl;
        const cosHalf = clamp(bx * n1x + bz * n1z, 0.42, 1.0);
        const miter = clamp(dist / cosHalf, -Math.abs(dist) * 2.2, Math.abs(dist) * 2.2);
        res.push([curr[0] + bx * miter, curr[1] + bz * miter]);
      }
    }

    const newArea = signedArea(res);
    // If inset collapsed or inverted a narrow sliver, fall back gracefully to centroid scaling
    if (newArea <= origArea * 0.08 || (dist > 0 && newArea > origArea * 1.05)) {
      const [cx, cz] = polygonCentroid(ring);
      const ob = orientedFootprintBox(ring);
      const minDim = Math.max(2.0, Math.min(ob.w, ob.d));
      const scale = clamp(1 - (2 * dist) / minDim, 0.25, 1.35);
      return ring.map(p => [cx + (p[0] - cx) * scale, cz + (p[1] - cz) * scale]);
    }
    return res;
  }

  // Triangulate a 2D polygon (outer CCW + optional holes CW) into horizontal cap at y
  function pushFlatCap(bk, slot, outerCCW, holesCW, y, faceUp, uvScale) {
    if (!outerCCW || outerCCW.length < 3) return;
    const scale = uvScale || 10;
    const contour = outerCCW.map(p => new THREE.Vector2(p[0], p[1]));
    const holeVecs = (holesCW || []).filter(h => h.length >= 3).map(h => h.map(p => new THREE.Vector2(p[0], p[1])));
    const allPts = outerCCW.slice();
    for (const h of (holesCW || [])) {
      if (h.length >= 3) for (const p of h) allPts.push(p);
    }
    let tris;
    try {
      tris = THREE.ShapeUtils.triangulateShape(contour, holeVecs);
    } catch (e) {
      return;
    }
    const arr = getBucket(bk, slot);
    const ny = faceUp ? 1 : -1;
    for (let i = 0; i < tris.length; i++) {
      const [ia, ib, ic] = tris[i];
      const pa = allPts[ia], pb = allPts[ib], pc = allPts[ic];
      if (faceUp) {
        // (pa, pc, pb) faces +Y!
        arr.pos.push(pa[0], y, pa[1], pc[0], y, pc[1], pb[0], y, pb[1]);
        arr.uv.push(pa[0] / scale, pa[1] / scale, pc[0] / scale, pc[1] / scale, pb[0] / scale, pb[1] / scale);
      } else {
        // (pa, pb, pc) faces -Y!
        arr.pos.push(pa[0], y, pa[1], pb[0], y, pb[1], pc[0], y, pc[1]);
        arr.uv.push(pa[0] / scale, pa[1] / scale, pb[0] / scale, pb[1] / scale, pc[0] / scale, pc[1] / scale);
      }
      arr.norm.push(0, ny, 0, 0, ny, 0, 0, ny, 0);
    }
  }

  // Extrude vertical walls around a ring (CCW -> outward, CW -> inward courtyard wall)
  function extrudeRingWalls(bk, ring, y0, y1, wallSlot, solidSlot, opts) {
    if (!ring || ring.length < 3 || y1 <= y0 + 0.01) return;
    const uvTileW = (opts && opts.uvTileW) || 13.8;
    const uvTileH = (opts && opts.uvTileH) || 11.1;
    const solidShort = Boolean(opts && opts.solidShortEdges);
    const shortThresh = (opts && opts.solidEndThreshold) || 14;
    const v0 = 0;
    const v1 = (y1 - y0) / uvTileH;

    let domAngle = 0;
    if (solidShort) {
      const ob = orientedFootprintBox(ring);
      domAngle = ob.angDeg * DEG;
    }

    let accU = 0;
    for (let i = 0; i < ring.length; i++) {
      const p1 = ring[i];
      const p2 = ring[(i + 1) % ring.length];
      const dx = p2[0] - p1[0], dz = p2[1] - p1[1];
      const segLen = Math.hypot(dx, dz);
      if (segLen < 0.05) continue;

      let useSlot = wallSlot;
      if (solidShort && solidSlot !== undefined && solidSlot !== wallSlot) {
        const edgeAng = Math.atan2(dz, dx);
        const cosAlign = Math.abs(Math.cos(edgeAng - domAngle));
        // Short edges OR edges perpendicular to long main facade route cleanly to Solid Blank Wall (Slot 4)!
        if (segLen < shortThresh || cosAlign < 0.42) {
          useSlot = solidSlot;
        }
      }

      const u0 = accU / uvTileW;
      const u1 = (accU + segLen) / uvTileW;
      accU += segLen;

      pushQuad(
        bk, useSlot,
        [p2[0], y0, p2[1]], [p1[0], y0, p1[1]],
        [p1[0], y1, p1[1]], [p2[0], y1, p2[1]],
        [u0, v0], [u1, v0], [u1, v1], [u0, v1]
      );
    }
  }

  // ---- High-Level Extrusion Volume ----
  function extrudeVolume(bk, outers, inners, y0, y1, opts) {
    const o = opts || {};
    const wallSlot = o.wallSlot !== undefined ? o.wallSlot : SLOT_WALL;
    const roofSlot = o.roofSlot !== undefined ? o.roofSlot : SLOT_ROOF;
    const trimSlot = o.trimSlot !== undefined ? o.trimSlot : SLOT_TRIM;
    const solidSlot = o.solidSlot !== undefined ? o.solidSlot : SLOT_SOLID;
    const glassSlot = o.glassSlot !== undefined ? o.glassSlot : SLOT_ACCENT;
    const uvTileW = o.uvTileW || 13.8;
    const uvTileH = o.uvTileH || 11.1;
    const roofUvScale = o.roofUvScale || 10;

    const cleanInners = (inners || []).map(r => ensureCCW(r).reverse()).filter(r => r.length >= 3);
    const usedHoles = new Set();

    const outerList = Array.isArray(outers[0]) && typeof outers[0][0] === 'number' ? [outers] : outers;

    for (let oi = 0; oi < outerList.length; oi++) {
      const outer = ensureCCW(outerList[oi]);
      if (outer.length < 3) continue;

      // Match inner courtyard holes belonging to this outer ring
      let ox0 = 1e9, oz0 = 1e9, ox1 = -1e9, oz1 = -1e9;
      for (const p of outer) {
        if (p[0] < ox0) ox0 = p[0]; if (p[0] > ox1) ox1 = p[0];
        if (p[1] < oz0) oz0 = p[1]; if (p[1] > oz1) oz1 = p[1];
      }
      const myHoles = [];
      for (let hi = 0; hi < cleanInners.length; hi++) {
        if (usedHoles.has(hi)) continue;
        const hr = cleanInners[hi];
        const [hx, hz] = hr[0];
        if (hx >= ox0 && hx <= ox1 && hz >= oz0 && hz <= oz1 && pointInRing(hx, hz, outer)) {
          myHoles.push(hr);
          usedHoles.add(hi);
        }
      }

      let wallY0 = y0;
      let wallY1 = y1;

      // 1. Optional Recessed Ground Floor (cantilevered upper storeys over inset showcase glass!)
      if (o.recessedGroundH && o.recessedGroundH > 0.5 && y1 - y0 > o.recessedGroundH + 1.5) {
        const gH = o.recessedGroundH;
        const depth = o.recessDepth !== undefined ? o.recessDepth : 1.0;
        const insetGnd = insetPolygon(outer, depth);
        extrudeRingWalls(bk, insetGnd, y0, y0 + gH, glassSlot, glassSlot, { uvTileW: 10, uvTileH: gH * 1.4 });
        // Crisp underside soffit cap (facing -Y!) at y0 + gH
        pushFlatCap(bk, trimSlot, outer, [insetGnd.slice().reverse()], y0 + gH, false, 8);
        wallY0 = y0 + gH;
      } else if (o.plinthH && o.plinthH > 0.2 && y1 - y0 > o.plinthH + 1.5) {
        // 2. Optional Slightly Outset Stone/Brick Plinth (zero coplanar overlap!)
        const pH = o.plinthH;
        const outRing = insetPolygon(outer, -0.12);
        extrudeRingWalls(bk, outRing, y0, y0 + pH, trimSlot, trimSlot, { uvTileW, uvTileH });
        // Crisp top ledge connecting outset plinth to main wall
        pushFlatCap(bk, trimSlot, outRing, [outer.slice().reverse()], y0 + pH, true, 8);
        wallY0 = y0 + pH;
      }

      // 3. Optional Projecting Top Cornice Band
      if (o.corniceH && o.corniceH > 0.15 && wallY1 - wallY0 > o.corniceH + 1.2) {
        const cH = o.corniceH;
        const cRing = insetPolygon(outer, -0.18);
        extrudeRingWalls(bk, cRing, wallY1 - cH, wallY1, trimSlot, trimSlot, { uvTileW, uvTileH });
        pushFlatCap(bk, trimSlot, cRing, [outer.slice().reverse()], wallY1 - cH, false, 8);
        if (o.skipRoof) {
          pushFlatCap(bk, trimSlot, cRing, [outer.slice().reverse()], wallY1, true, 8);
        }
        wallY1 = wallY1 - cH;
      }

      // 4. Main Facade Walls
      extrudeRingWalls(bk, outer, wallY0, wallY1, wallSlot, solidSlot, {
        uvTileW, uvTileH,
        solidShortEdges: o.solidShortEdges,
        solidEndThreshold: o.solidEndThreshold,
      });
      for (const hr of myHoles) {
        extrudeRingWalls(bk, hr, y0, y1, wallSlot, solidSlot, { uvTileW, uvTileH });
      }

      // 5. Optional Bottom Cap (for cantilevered blocks / skybridges / piloti undersides!)
      if (o.capBottom) {
        pushFlatCap(bk, trimSlot, outer, myHoles, y0, false, 8);
      }

      // 6. Roof Cap OR Zero-Z-Fighting Inset Parapet + Coping Rim
      if (!o.skipRoof) {
        const pH = o.parapetH || 0;
        if (pH > 0.08 && polygonArea(outer) > 35) {
          const copingOuter = o.corniceH ? insetPolygon(outer, -0.18) : outer;
          const innerRoof = insetPolygon(outer, 0.38);
          // Outer parapet rise
          extrudeRingWalls(bk, copingOuter, y1, y1 + pH, trimSlot, trimSlot, { uvTileW, uvTileH });
          // Inner parapet drop (reversed winding -> inward facing)
          extrudeRingWalls(bk, innerRoof.slice().reverse(), y1, y1 + pH, trimSlot, trimSlot, { uvTileW, uvTileH });
          // Top coping cap ring (copingOuter minus innerRoof)
          pushFlatCap(bk, trimSlot, copingOuter, [innerRoof.slice().reverse()], y1 + pH, true, 6);
          // Recessed roof surface at y1 (inset by 0.38m -> ZERO coplanar faces!)
          pushFlatCap(bk, roofSlot, innerRoof, myHoles, y1, true, roofUvScale);
        } else {
          const capOuter = o.corniceH ? insetPolygon(outer, -0.18) : outer;
          pushFlatCap(bk, roofSlot, capOuter, myHoles, y1, true, roofUvScale);
        }
      }
    }
  }

  // ---- Oriented Box ----
  function addBox(bk, cx, cz, w, d, y0, y1, angDeg, opts) {
    if (w <= 0.02 || d <= 0.02 || y1 <= y0 + 0.01) return;
    const o = opts || {};
    const wallSlot = o.wallSlot !== undefined ? o.wallSlot : SLOT_WALL;
    const roofSlot = o.roofSlot !== undefined ? o.roofSlot : SLOT_ROOF;
    const endSlot = o.endSlot !== undefined ? o.endSlot : SLOT_SOLID;
    const solidEnds = Boolean(o.solidEnds);
    const uvTileW = o.uvTileW || 13.8;
    const uvTileH = o.uvTileH || 11.1;
    const hw = w * 0.5, hd = d * 0.5;

    const c = [
      localToWorld(cx, cz, angDeg || 0, -hw, 0, -hd),
      localToWorld(cx, cz, angDeg || 0, hw, 0, -hd),
      localToWorld(cx, cz, angDeg || 0, hw, 0, hd),
      localToWorld(cx, cz, angDeg || 0, -hw, 0, hd),
    ];
    const v1 = (y1 - y0) / uvTileH;
    // Edges: 0 (NW->NE, length w), 1 (NE->SE, length d = end), 2 (SE->SW, length w), 3 (SW->NW, length d = end)
    for (let i = 0; i < 4; i++) {
      const p1 = c[i];
      const p2 = c[(i + 1) % 4];
      const len = (i % 2 === 0) ? w : d;
      const u1 = len / uvTileW;
      const slot = (solidEnds && i % 2 === 1) ? endSlot : wallSlot;
      pushQuad(
        bk, slot,
        [p2[0], y0, p2[2]], [p1[0], y0, p1[2]],
        [p1[0], y1, p1[2]], [p2[0], y1, p2[2]],
        [0, 0], [u1, 0], [u1, v1], [0, v1]
      );
    }
    if (!o.skipRoof) {
      const rw = w / 10, rd = d / 10;
      pushQuad(
        bk, roofSlot,
        [c[0][0], y1, c[0][2]], [c[3][0], y1, c[3][2]],
        [c[2][0], y1, c[2][2]], [c[1][0], y1, c[1][2]],
        [0, 0], [0, rd], [rw, rd], [rw, 0]
      );
    }
    if (o.capBottom) {
      pushQuad(
        bk, o.bottomSlot !== undefined ? o.bottomSlot : SLOT_TRIM,
        [c[0][0], y0, c[0][2]], [c[1][0], y0, c[1][2]],
        [c[2][0], y0, c[2][2]], [c[3][0], y0, c[3][2]],
        [0, 0], [1, 0], [1, 1], [0, 1]
      );
    }
  }

  // ---- Sloped / Raked Top Box (cornerH4 = [hNW, hNE, hSE, hSW] absolute Y heights!) ----
  function addSlopedBox(bk, cx, cz, w, d, y0, cornerH4, angDeg, opts) {
    const o = opts || {};
    const wallSlot = o.wallSlot !== undefined ? o.wallSlot : SLOT_WALL;
    const roofSlot = o.roofSlot !== undefined ? o.roofSlot : SLOT_ROOF;
    const endSlot = o.endSlot !== undefined ? o.endSlot : SLOT_SOLID;
    const solidEnds = Boolean(o.solidEnds);
    const uvTileW = o.uvTileW || 13.8;
    const uvTileH = o.uvTileH || 11.1;
    const hw = w * 0.5, hd = d * 0.5;
    const hs = cornerH4 || [y0 + 10, y0 + 10, y0 + 10, y0 + 10];

    const c = [
      localToWorld(cx, cz, angDeg || 0, -hw, 0, -hd),
      localToWorld(cx, cz, angDeg || 0, hw, 0, -hd),
      localToWorld(cx, cz, angDeg || 0, hw, 0, hd),
      localToWorld(cx, cz, angDeg || 0, -hw, 0, hd),
    ];

    for (let i = 0; i < 4; i++) {
      const ni = (i + 1) % 4;
      const p1 = c[i], p2 = c[ni];
      const h1 = hs[i], h2 = hs[ni];
      const len = (i % 2 === 0) ? w : d;
      const u1 = len / uvTileW;
      const slot = (solidEnds && i % 2 === 1) ? endSlot : wallSlot;
      pushQuad(
        bk, slot,
        [p2[0], y0, p2[2]], [p1[0], y0, p1[2]],
        [p1[0], h1, p1[2]], [p2[0], h2, p2[2]],
        [0, 0], [u1, 0], [u1, (h1 - y0) / uvTileH], [0, (h2 - y0) / uvTileH]
      );
    }
    if (!o.skipRoof) {
      const rw = w / 10, rd = d / 10;
      const t0 = [c[0][0], hs[0], c[0][2]];
      const t1 = [c[1][0], hs[1], c[1][2]];
      const t2 = [c[2][0], hs[2], c[2][2]];
      const t3 = [c[3][0], hs[3], c[3][2]];
      // Two outward (+Y) triangles so even non-planar raked roofs render cleanly!
      pushTri(bk, roofSlot, t0, t3, t2, [0, 0], [0, rd], [rw, rd]);
      pushTri(bk, roofSlot, t0, t2, t1, [0, 0], [rw, rd], [rw, 0]);
    }
    if (o.capBottom) {
      pushQuad(
        bk, o.bottomSlot !== undefined ? o.bottomSlot : SLOT_TRIM,
        [c[0][0], y0, c[0][2]], [c[1][0], y0, c[1][2]],
        [c[2][0], y0, c[2][2]], [c[3][0], y0, c[3][2]],
        [0, 0], [1, 0], [1, 1], [0, 1]
      );
    }
  }

  // ---- Cylinder / Tapered Drum / Column ----
  function addCylinder(bk, cx, cz, r, y0, y1, segs, opts) {
    const o = opts || {};
    const n = Math.max(5, segs || 24);
    const rTop = o.rTop !== undefined ? o.rTop : r;
    const wallSlot = o.wallSlot !== undefined ? o.wallSlot : SLOT_WALL;
    const roofSlot = o.roofSlot !== undefined ? o.roofSlot : SLOT_ROOF;
    const angOff = (o.angOffsetDeg || 0) * DEG;
    const uvTileW = o.uvTileW || 13.8;
    const uvTileH = o.uvTileH || 11.1;
    const circ = 2 * Math.PI * Math.max(r, rTop);
    const v1 = (y1 - y0) / uvTileH;
    const topCenter = [cx, y1, cz];
    const botCenter = [cx, y0, cz];

    for (let i = 0; i < n; i++) {
      const a1 = angOff + (i / n) * Math.PI * 2;
      const a2 = angOff + ((i + 1) / n) * Math.PI * 2;
      const ca1 = Math.cos(a1), sa1 = Math.sin(a1);
      const ca2 = Math.cos(a2), sa2 = Math.sin(a2);

      const b1 = [cx + ca1 * r, y0, cz + sa1 * r];
      const b2 = [cx + ca2 * r, y0, cz + sa2 * r];
      const t1 = [cx + ca1 * rTop, y1, cz + sa1 * rTop];
      const t2 = [cx + ca2 * rTop, y1, cz + sa2 * rTop];

      const u0 = (i / n) * (circ / uvTileW);
      const u1 = ((i + 1) / n) * (circ / uvTileW);
      pushQuad(bk, wallSlot, b2, b1, t1, t2, [u0, 0], [u1, 0], [u1, v1], [u0, v1]);

      if (!o.skipRoof && rTop > 0.02) {
        pushTri(bk, roofSlot, t2, t1, topCenter, [0.5 + ca2 * 0.5, 0.5 + sa2 * 0.5], [0.5 + ca1 * 0.5, 0.5 + sa1 * 0.5], [0.5, 0.5]);
      }
      if (o.capBottom && r > 0.02) {
        pushTri(bk, o.bottomSlot !== undefined ? o.bottomSlot : SLOT_TRIM, b1, b2, botCenter, [0, 0], [1, 0], [0.5, 0.5]);
      }
    }
  }

  // ---- Cone Spire / Frustum Skirt ----
  function addConeSpire(bk, cx, cz, r, y0, y1, sides, roofSlot, opts) {
    const o = opts || {};
    const n = Math.max(4, sides || 8);
    const slot = roofSlot !== undefined ? roofSlot : SLOT_ROOF;
    const rTop = o.rTop || 0;
    const angOff = (o.angOffsetDeg || 0) * DEG;
    const tip = [cx, y1, cz];
    const slopeH = Math.hypot(y1 - y0, r - rTop) / 8;

    for (let i = 0; i < n; i++) {
      const a1 = angOff + (i / n) * Math.PI * 2;
      const a2 = angOff + ((i + 1) / n) * Math.PI * 2;
      const p1 = [cx + Math.cos(a1) * r, y0, cz + Math.sin(a1) * r];
      const p2 = [cx + Math.cos(a2) * r, y0, cz + Math.sin(a2) * r];
      const edgeW = Math.hypot(p2[0] - p1[0], p2[2] - p1[2]) / 8;

      if (rTop > 0.03) {
        const q1 = [cx + Math.cos(a1) * rTop, y1, cz + Math.sin(a1) * rTop];
        const q2 = [cx + Math.cos(a2) * rTop, y1, cz + Math.sin(a2) * rTop];
        pushQuad(bk, slot, p2, p1, q1, q2, [0, 0], [edgeW, 0], [edgeW * (rTop / r), slopeH], [0, slopeH]);
        if (o.capTop) {
          pushTri(bk, slot, q2, q1, tip, [0, 0], [1, 0], [0.5, 0.5]);
        }
      } else {
        pushTri(bk, slot, p2, p1, tip, [0, 0], [edgeW, 0], [edgeW * 0.5, slopeH]);
      }
    }
  }

  // ---- Smooth Ellipsoidal / Hemispherical Dome ----
  function addDome(bk, cx, cz, rx, rz, yBase, height, segs, rings, slot, angDeg) {
    const nSeg = Math.max(8, segs || 16);
    const nRing = Math.max(4, rings || 8);
    const useSlot = slot !== undefined ? slot : SLOT_ACCENT;
    const rad = (angDeg || 0) * DEG;
    const ca = Math.cos(rad), sa = Math.sin(rad);
    const pt = (phi, theta) => {
      const cP = Math.cos(phi), sP = Math.sin(phi);
      const lx = Math.cos(theta) * rx * cP;
      const lz = Math.sin(theta) * rz * cP;
      return [cx + lx * ca - lz * sa, yBase + height * sP, cz + lx * sa + lz * ca];
    };

    for (let r = 0; r < nRing; r++) {
      const p0 = (r / nRing) * Math.PI * 0.5;
      const p1 = ((r + 1) / nRing) * Math.PI * 0.5;
      for (let s = 0; s < nSeg; s++) {
        const t0 = (s / nSeg) * Math.PI * 2;
        const t1 = ((s + 1) / nSeg) * Math.PI * 2;
        const a = pt(p0, t1), b = pt(p0, t0);
        if (r === nRing - 1) {
          pushTri(bk, useSlot, a, b, [cx, yBase + height, cz], [s / nSeg, 0.9], [(s + 1) / nSeg, 0.9], [0.5, 1]);
        } else {
          const c = pt(p1, t0), d = pt(p1, t1);
          pushQuad(bk, useSlot, a, b, c, d, [s / nSeg, r / nRing], [(s + 1) / nSeg, r / nRing], [(s + 1) / nSeg, (r + 1) / nRing], [s / nSeg, (r + 1) / nRing]);
        }
      }
    }
  }

  // ---- Octagonal / Polygonal Tower (with optional flat crenellated parapet + 8 corner pinnacles!) ----
  function addOctagonalTower(bk, cx, cz, radius, y0, y1, wallSlot, roofSlot, opts) {
    const o = opts || {};
    const sides = o.sides || 8;
    const angOff = o.angOffsetDeg !== undefined ? o.angOffsetDeg : (180 / sides);
    const wSlot = wallSlot !== undefined ? wallSlot : SLOT_SOLID;
    const rSlot = roofSlot !== undefined ? roofSlot : SLOT_ROOF;
    const trimSlot = o.trimSlot !== undefined ? o.trimSlot : SLOT_TRIM;
    const pinSlot = o.pinnacleSlot !== undefined ? o.pinnacleSlot : trimSlot;

    // Main shaft
    addCylinder(bk, cx, cz, radius, y0, y1, sides, {
      wallSlot: wSlot, roofSlot: rSlot, angOffsetDeg: angOff,
      skipRoof: Boolean(o.spireH > 0), uvTileW: o.uvTileW || 12, uvTileH: o.uvTileH || 11
    });

    // Optional projecting stone cornice band
    if (o.cornice !== false) {
      addCylinder(bk, cx, cz, radius + 0.28, y1 - 0.55, y1 + 0.08, sides, {
        wallSlot: trimSlot, roofSlot: trimSlot, angOffsetDeg: angOff, skipRoof: true
      });
    }

    // Optional flat crenellated battlement parapet (Holy Name 1928 tower, Rylands turrets!)
    if (o.crenellated) {
      const mH = o.merlonH || 1.15;
      const offRad = angOff * DEG;
      for (let i = 0; i < sides; i++) {
        const a1 = offRad + (i / sides) * Math.PI * 2;
        const a2 = offRad + ((i + 1) / sides) * Math.PI * 2;
        const aMid = (a1 + a2) * 0.5;
        const edgeAngDeg = (aMid * RAD) + 90;
        const sideLen = 2 * radius * Math.sin(Math.PI / sides);
        const mx = cx + Math.cos(aMid) * (radius * Math.cos(Math.PI / sides) - 0.12);
        const mz = cz + Math.sin(aMid) * (radius * Math.cos(Math.PI / sides) - 0.12);
        // Low parapet wall + 2 raised merlons per face
        addBox(bk, mx, mz, sideLen * 0.92, 0.42, y1, y1 + mH * 0.48, edgeAngDeg, { wallSlot: trimSlot, roofSlot: trimSlot });
        for (const frac of [-0.26, 0.26]) {
          const [px, , pz] = localToWorld(mx, mz, edgeAngDeg, sideLen * frac, 0, 0);
          addBox(bk, px, pz, sideLen * 0.28, 0.44, y1 + mH * 0.48, y1 + mH, edgeAngDeg, { wallSlot: trimSlot, roofSlot: trimSlot });
        }
      }
    }

    // Optional corner pinnacles (e.g. 8 slender crocketed Gothic corner pinnacles on Holy Name!)
    if (o.pinnacles) {
      const pH = o.pinnacleH || 3.4;
      const offRad = angOff * DEG;
      const pRad = Math.max(0.28, radius * 0.095);
      for (let i = 0; i < sides; i++) {
        const a = offRad + (i / sides) * Math.PI * 2;
        const px = cx + Math.cos(a) * (radius + 0.04);
        const pz = cz + Math.sin(a) * (radius + 0.04);
        addCylinder(bk, px, pz, pRad, y1 - 0.2, y1 + pH * 0.55, 6, { wallSlot: pinSlot, roofSlot: pinSlot, skipRoof: true });
        addConeSpire(bk, px, pz, pRad * 1.08, y1 + pH * 0.55, y1 + pH, 6, pinSlot);
      }
    }

    // Optional conical/octagonal spire cap
    if (o.spireH && o.spireH > 0.2) {
      addConeSpire(bk, cx, cz, radius + 0.22, y1, y1 + o.spireH, sides, rSlot, { angOffsetDeg: angOff });
    }
  }

  // ---- True Full-Coverage Gabled Roof (with eave overhang + soffits + solid gable triangles!) ----
  function addGabledRoof(bk, cx, cz, w, d, yBase, yPeak, angDeg, roofSlot, gableSlot, opts) {
    const o = opts || {};
    const rSlot = roofSlot !== undefined ? roofSlot : SLOT_ROOF;
    const gSlot = gableSlot !== undefined ? gableSlot : SLOT_SOLID;
    const ov = o.overhang !== undefined ? o.overhang : 0.28;

    let effW = w, effD = d, effAng = angDeg || 0;
    if (o.ridgeAxis === 'd') {
      effW = d; effD = w; effAng += 90;
    }
    const hw = effW * 0.5, hd = effD * 0.5;
    const ohw = hw + ov, ohd = hd + ov;
    const slopeDrop = (yPeak - yBase) * (ov / Math.max(0.5, hd));
    const yEave = yBase - Math.min(0.45, slopeDrop);

    const pos = (lx, ly, lz) => localToWorld(cx, cz, effAng, lx, ly, lz);

    // Overhanging roof corners & ridge
    const c0 = pos(-ohw, yEave, -ohd);
    const c1 = pos(ohw, yEave, -ohd);
    const c2 = pos(ohw, yEave, ohd);
    const c3 = pos(-ohw, yEave, ohd);
    const r0 = pos(-ohw, yPeak, 0);
    const r1 = pos(ohw, yPeak, 0);

    const slopeLen = Math.hypot(ohd, yPeak - yEave) / 8;
    const ridgeU = (ohw * 2) / 8;

    // 2 Sloped Roof Planes (tiles run horizontally along ridge!)
    pushQuad(bk, rSlot, c0, r0, r1, c1, [0, 0], [0, slopeLen], [ridgeU, slopeLen], [ridgeU, 0]);
    pushQuad(bk, rSlot, c2, r1, r0, c3, [0, 0], [0, slopeLen], [ridgeU, slopeLen], [ridgeU, 0]);

    // Clean flat underside eave soffit at yEave (invisible from above, closes overhang cleanly from street!)
    const soffitSlot = o.soffitSlot !== undefined ? o.soffitSlot : SLOT_TRIM;
    pushQuad(bk, soffitSlot, c0, c1, c2, c3, [0, 0], [1, 0], [1, 1], [0, 1]);

    // 2 Solid Triangular Gable End Walls flush with building footprint (±hw)
    const g0 = pos(-hw, yBase, -hd);
    const g1 = pos(hw, yBase, -hd);
    const g2 = pos(hw, yBase, hd);
    const g3 = pos(-hw, yBase, hd);
    const gr0 = pos(-hw, yPeak, 0);
    const gr1 = pos(hw, yPeak, 0);
    const gu = effD / 12, gv = (yPeak - yBase) / 11;

    pushTri(bk, gSlot, g1, gr1, g2, [0, 0], [gu * 0.5, gv], [gu, 0]);
    pushTri(bk, gSlot, g3, gr0, g0, [0, 0], [gu * 0.5, gv], [gu, 0]);
  }

  // ---- True Full-Coverage Hipped / Half-Hipped Roof ----
  function addHippedRoof(bk, cx, cz, w, d, yBase, yPeak, angDeg, hipRatio, roofSlot, opts) {
    const o = opts || {};
    const rSlot = roofSlot !== undefined ? roofSlot : SLOT_ROOF;
    const ov = o.overhang !== undefined ? o.overhang : 0.28;
    const hip = hipRatio !== undefined ? hipRatio : 0.22;

    const hw = w * 0.5 + ov, hd = d * 0.5 + ov;
    const hInset = Math.min(hw * 0.85, Math.max(0.4, (w + ov * 2) * hip));
    const pos = (lx, ly, lz) => localToWorld(cx, cz, angDeg || 0, lx, ly, lz);

    const c0 = pos(-hw, yBase, -hd);
    const c1 = pos(hw, yBase, -hd);
    const c2 = pos(hw, yBase, hd);
    const c3 = pos(-hw, yBase, hd);

    if (o.halfHipped) {
      // Jerkinhead / Half-Hipped roof (e.g. Holy Name chancel!)
      const gSlot = o.gableSlot !== undefined ? o.gableSlot : SLOT_SOLID;
      const yHip = yBase + (yPeak - yBase) * 0.58;
      const hIn = Math.min(hw * 0.45, Math.max(1.2, d * 0.22));
      const dMid = hd * 0.42;
      const r0 = pos(-hw + hIn, yPeak, 0);
      const r1 = pos(hw - hIn, yPeak, 0);
      const e0 = pos(-hw, yHip, -dMid), e3 = pos(-hw, yHip, dMid);
      const e1 = pos(hw, yHip, -dMid), e2 = pos(hw, yHip, dMid);
      // Main slopes
      pushQuad(bk, rSlot, c0, e0, r0, pos(-hw + hIn, yBase, -hd));
      pushQuad(bk, rSlot, pos(-hw + hIn, yBase, -hd), r0, r1, pos(hw - hIn, yBase, -hd));
      pushQuad(bk, rSlot, pos(hw - hIn, yBase, -hd), r1, e1, c1);
      pushQuad(bk, rSlot, c2, e2, r1, pos(hw - hIn, yBase, hd));
      pushQuad(bk, rSlot, pos(hw - hIn, yBase, hd), r1, r0, pos(-hw + hIn, yBase, hd));
      pushQuad(bk, rSlot, pos(-hw + hIn, yBase, hd), r0, e3, c3);
      // Upper half-hipped triangles
      pushTri(bk, rSlot, e1, r1, e2);
      pushTri(bk, rSlot, e3, r0, e0);
      // Lower trapezoidal gable end walls
      pushQuad(bk, gSlot, c1, e1, e2, c2);
      pushQuad(bk, gSlot, c3, e3, e0, c0);
      return;
    }

    const r0 = pos(-hw + hInset, yPeak, 0);
    const r1 = pos(hw - hInset, yPeak, 0);
    const sLen = Math.hypot(hd, yPeak - yBase) / 8;
    const uFull = (hw * 2) / 8;
    const uIn = hInset / 8;

    pushQuad(bk, rSlot, c0, r0, r1, c1, [0, 0], [uIn, sLen], [uFull - uIn, sLen], [uFull, 0]);
    pushQuad(bk, rSlot, c2, r1, r0, c3, [0, 0], [uIn, sLen], [uFull - uIn, sLen], [uFull, 0]);
    pushTri(bk, rSlot, c1, r1, c2, [0, 0], [hd / 8, sLen], [(hd * 2) / 8, 0]);
    pushTri(bk, rSlot, c3, r0, c0, [0, 0], [hd / 8, sLen], [(hd * 2) / 8, 0]);

    // Underside soffit
    pushQuad(bk, SLOT_TRIM, c0, c1, c2, c3, [0, 0], [1, 0], [1, 1], [0, 1]);
  }

  // ---- Pyramidal Roof (4-sided rectangle OR N-sided polygon e.g. 5-sided baptistery / 8-sided Schuster drum!) ----
  function addPyramidalRoof(bk, cx, cz, w, d, yBase, yPeak, angDeg, roofSlot, opts) {
    const o = opts || {};
    const rSlot = roofSlot !== undefined ? roofSlot : SLOT_ROOF;
    const ov = o.overhang !== undefined ? o.overhang : 0.28;
    const sides = o.sides || 4;
    const tip = [cx, yPeak, cz];

    if (sides === 4) {
      const hw = w * 0.5 + ov, hd = d * 0.5 + ov;
      const pos = (lx, ly, lz) => localToWorld(cx, cz, angDeg || 0, lx, ly, lz);
      const c0 = pos(-hw, yBase, -hd);
      const c1 = pos(hw, yBase, -hd);
      const c2 = pos(hw, yBase, hd);
      const c3 = pos(-hw, yBase, hd);
      const sU = (hw * 2) / 8, sD = (hd * 2) / 8, sH = Math.hypot(hd, yPeak - yBase) / 8;
      pushTri(bk, rSlot, c0, tip, c1, [0, 0], [sU * 0.5, sH], [sU, 0]);
      pushTri(bk, rSlot, c1, tip, c2, [0, 0], [sD * 0.5, sH], [sD, 0]);
      pushTri(bk, rSlot, c2, tip, c3, [0, 0], [sU * 0.5, sH], [sU, 0]);
      pushTri(bk, rSlot, c3, tip, c0, [0, 0], [sD * 0.5, sH], [sD, 0]);
      pushQuad(bk, SLOT_TRIM, c0, c1, c2, c3, [0, 0], [1, 0], [1, 1], [0, 1]);
    } else {
      const rx = w * 0.5 + ov, rz = d * 0.5 + ov;
      const off = ((angDeg || 0) + (o.angOffsetDeg || 0)) * DEG;
      for (let i = 0; i < sides; i++) {
        const a1 = off + (i / sides) * Math.PI * 2;
        const a2 = off + ((i + 1) / sides) * Math.PI * 2;
        const p1 = [cx + Math.cos(a1) * rx, yBase, cz + Math.sin(a1) * rz];
        const p2 = [cx + Math.cos(a2) * rx, yBase, cz + Math.sin(a2) * rz];
        const ew = Math.hypot(p2[0] - p1[0], p2[2] - p1[2]) / 8;
        const sh = Math.hypot(Math.max(rx, rz), yPeak - yBase) / 8;
        pushTri(bk, rSlot, p2, p1, tip, [0, 0], [ew, 0], [ew * 0.5, sh]);
      }
    }
  }

  // ---- True Single-Slope Skillion / Raked Shed Roof ----
  function addSkillionRoof(bk, cx, cz, w, d, yLow, yHigh, angDeg, roofSlot, wallSlot, opts) {
    const o = opts || {};
    const rSlot = roofSlot !== undefined ? roofSlot : SLOT_ROOF;
    const wSlot = wallSlot !== undefined ? wallSlot : SLOT_SOLID;
    const dir = o.slopeDir || '+z';
    const ov = o.overhang !== undefined ? o.overhang : 0.24;

    // Rotate so high side is always local +Z
    let effW = w, effD = d, effAng = angDeg || 0;
    if (dir === '-z') { effAng += 180; }
    else if (dir === '+x') { effW = d; effD = w; effAng -= 90; }
    else if (dir === '-x') { effW = d; effD = w; effAng += 90; }

    const hw = effW * 0.5, hd = effD * 0.5;
    const pos = (lx, ly, lz) => localToWorld(cx, cz, effAng, lx, ly, lz);

    // Overhanging roof plane
    const r0 = pos(-hw - ov, yLow, -hd - ov);
    const r1 = pos(hw + ov, yLow, -hd - ov);
    const r2 = pos(hw + ov, yHigh, hd + ov);
    const r3 = pos(-hw - ov, yHigh, hd + ov);
    const uLen = (effW + ov * 2) / 8;
    const vLen = Math.hypot(effD + ov * 2, yHigh - yLow) / 8;
    pushQuad(bk, rSlot, r0, r3, r2, r1, [0, 0], [0, vLen], [uLen, vLen], [uLen, 0]);
    // Thin roof soffit underside
    pushQuad(bk, SLOT_TRIM, r0, r1, r2, r3, [0, 0], [1, 0], [1, 1], [0, 1]);

    // High back wall (+hd) + 2 triangular side walls (±hw)
    const b0 = pos(-hw, yLow, -hd), b1 = pos(hw, yLow, -hd);
    const b2 = pos(hw, yLow, hd), b3 = pos(-hw, yLow, hd);
    const t2 = pos(hw, yHigh, hd), t3 = pos(-hw, yHigh, hd);
    pushQuad(bk, wSlot, b3, b2, t2, t3);
    pushTri(bk, wSlot, b1, t2, b2);
    pushTri(bk, wSlot, b3, t3, b0);
  }

  // ---- Concave Curved Butterfly Concrete Shell Roof (M81 Renold Building!) ----
  function addButterflyRoof(bk, cx, cz, w, d, yCenter, yEdges, angDeg, roofSlot, wallSlot, opts) {
    const o = opts || {};
    const rSlot = roofSlot !== undefined ? roofSlot : SLOT_ROOF;
    const wSlot = wallSlot !== undefined ? wallSlot : SLOT_TRIM;
    const segs = Math.max(6, o.segs || 12);
    const ov = o.overhang !== undefined ? o.overhang : 0.45;
    const hw = w * 0.5, hd = d * 0.5;
    const pos = (lx, ly, lz) => localToWorld(cx, cz, angDeg || 0, lx, ly, lz);

    const yAt = (t) => {
      // t in [-1, 1]: smooth parabolic concave shell rising toward edges!
      return yCenter + (yEdges - yCenter) * (t * t);
    };

    const yBase = Math.min(yCenter, yEdges) - 0.15;
    for (let i = 0; i < segs; i++) {
      const t0 = -1 + (2 * i) / segs;
      const t1 = -1 + (2 * (i + 1)) / segs;
      const z0 = t0 * (hd + ov), z1 = t1 * (hd + ov);
      const y0 = yAt(t0), y1 = yAt(t1);
      const a = pos(-hw - ov, y0, z0), b = pos(hw + ov, y0, z0);
      const c = pos(hw + ov, y1, z1), dd = pos(-hw - ov, y1, z1);
      // Top surface facing +Y
      pushQuad(bk, rSlot, a, dd, c, b, [0, i / segs], [0, (i + 1) / segs], [w / 10, (i + 1) / segs], [w / 10, i / segs]);
      // Underside shell thickness
      const thick = 0.42;
      pushQuad(bk, wSlot, pos(-hw - ov, y0 - thick, z0), pos(hw + ov, y0 - thick, z0), pos(hw + ov, y1 - thick, z1), pos(-hw - ov, y1 - thick, z1));

      // Side spandrel fill at ±hw
      const z0i = t0 * hd, z1i = t1 * hd;
      pushQuad(bk, wSlot, pos(hw, yBase, z0i), pos(hw, y0, z0i), pos(hw, y1, z1i), pos(hw, yBase, z1i));
      pushQuad(bk, wSlot, pos(-hw, yBase, z1i), pos(-hw, y1, z1i), pos(-hw, y0, z0i), pos(-hw, yBase, z0i));
    }
    // Front & back fascia edge caps
    const thick = 0.42;
    pushQuad(bk, wSlot, pos(-hw - ov, yEdges - thick, hd + ov), pos(hw + ov, yEdges - thick, hd + ov), pos(hw + ov, yEdges, hd + ov), pos(-hw - ov, yEdges, hd + ov));
    pushQuad(bk, wSlot, pos(hw + ov, yEdges - thick, -hd - ov), pos(-hw - ov, yEdges - thick, -hd - ov), pos(-hw - ov, yEdges, -hd - ov), pos(hw + ov, yEdges, -hd - ov));
  }

  // ---- Smooth Swept Curved Wave Roof (M82 Manchester Aquatics Centre!) ----
  function addCurvedWaveRoof(bk, cx, cz, w, d, yBase, amp, angDeg, roofSlot, gableSlot, opts) {
    const o = opts || {};
    const rSlot = roofSlot !== undefined ? roofSlot : SLOT_ROOF;
    const gSlot = gableSlot !== undefined ? gableSlot : SLOT_ACCENT;
    const segs = Math.max(10, o.segs || 20);
    const ov = o.overhang !== undefined ? o.overhang : 0.35;
    const hw = w * 0.5, hd = d * 0.5;
    const pos = (lx, ly, lz) => localToWorld(cx, cz, angDeg || 0, lx, ly, lz);

    const profileFn = typeof o.profileFn === 'function'
      ? o.profileFn
      : (u) => yBase + amp * Math.sin(u * Math.PI); // u in [0, 1] across local Z (-hd..+hd)

    const thick = o.thickness || 0.45;
    for (let i = 0; i < segs; i++) {
      const u0 = i / segs, u1 = (i + 1) / segs;
      const z0 = -hd - ov + u0 * (d + ov * 2);
      const z1 = -hd - ov + u1 * (d + ov * 2);
      const y0 = profileFn(u0), y1 = profileFn(u1);

      // Swept top wave roof surface
      const a = pos(-hw - ov, y0, z0), b = pos(hw + ov, y0, z0);
      const c = pos(hw + ov, y1, z1), dd = pos(-hw - ov, y1, z1);
      pushQuad(bk, rSlot, a, dd, c, b, [0, u0 * (d / 8)], [0, u1 * (d / 8)], [w / 8, u1 * (d / 8)], [w / 8, u0 * (d / 8)]);
      // Underside soffit
      pushQuad(bk, SLOT_TRIM, pos(-hw - ov, y0 - thick, z0), pos(hw + ov, y0 - thick, z0), pos(hw + ov, y1 - thick, z1), pos(-hw - ov, y1 - thick, z1));

      // Arched glazed end gables at ±hw
      if (!o.skipGables) {
        const zi0 = -hd + u0 * d, zi1 = -hd + u1 * d;
        const gBase = o.gableBaseY !== undefined ? o.gableBaseY : yBase;
        if (y0 > gBase + 0.05 || y1 > gBase + 0.05) {
          pushQuad(bk, gSlot, pos(hw, gBase, zi0), pos(hw, Math.max(gBase, y0), zi0), pos(hw, Math.max(gBase, y1), zi1), pos(hw, gBase, zi1));
          pushQuad(bk, gSlot, pos(-hw, gBase, zi1), pos(-hw, Math.max(gBase, y1), zi1), pos(-hw, Math.max(gBase, y0), zi0), pos(-hw, gBase, zi0));
        }
      }
    }
  }

  // ---- Full-Coverage Pitched Roof for ANY Polygon (Rectangular, L, U, Courtyard, Serrated!) ----
  function addPolygonPitchedRoof(bk, rawRing, yBase, yPeak, roofSlot, gableSlot, opts) {
    const o = opts || {};
    const ring = ensureCCW(rawRing);
    if (ring.length < 3) return;
    const rSlot = roofSlot !== undefined ? roofSlot : SLOT_ROOF;
    const gSlot = gableSlot !== undefined ? gableSlot : SLOT_SOLID;
    const holes = (o.holes || []).map(h => ensureCCW(h).reverse()).filter(h => h.length >= 3);

    const ob = orientedFootprintBox(ring);
    const polyA = polygonArea(ring);
    const fillRatio = polyA / Math.max(1, ob.w * ob.d);

    // Case 1: Compact rectangular/polygonal footprint (no courtyard holes)
    if (fillRatio >= 0.72 && holes.length === 0) {
      if (o.hipped) {
        addHippedRoof(bk, ob.cx, ob.cz, ob.w, ob.d, yBase, yPeak, ob.angDeg, o.hipRatio || 0.22, rSlot, o);
      } else {
        addGabledRoof(bk, ob.cx, ob.cz, ob.w, ob.d, yBase, yPeak, ob.angDeg, rSlot, gSlot, o);
      }
      return;
    }

    // Case 2: L-shaped, U-shaped, Courtyard, or Serrated Polygon!
    // Slice cleanly in OBB (u, v) space so courtyards stay 100% OPEN and every wing gets a full pitched roof!
    const ang = ob.angDeg * DEG;
    const ca = Math.cos(-ang), sa = Math.sin(-ang);
    const toUV = (p) => [p[0] * ca - p[1] * sa, p[0] * sa + p[1] * ca];
    const outerUV = ring.map(toUV);
    const holeUVs = holes.map(h => h.map(toUV));
    const allPolysUV = [outerUV, ...holeUVs];

    // Sample vertical scanlines along u to extract [v0, v1] inside intervals
    const sliceW = clamp(ob.w / 24, 1.8, 3.8);
    const nSlices = Math.max(4, Math.min(36, Math.round(ob.w / sliceW)));
    const du = ob.w / nSlices;
    const slices = [];

    for (let s = 0; s < nSlices; s++) {
      const uMid = ob.minU + (s + 0.5) * du;
      const vs = [];
      for (let pi = 0; pi < allPolysUV.length; pi++) {
        const poly = allPolysUV[pi];
        for (let i = 0; i < poly.length; i++) {
          const p1 = poly[i], p2 = poly[(i + 1) % poly.length];
          if ((p1[0] <= uMid && p2[0] > uMid) || (p2[0] <= uMid && p1[0] > uMid)) {
            const t = (uMid - p1[0]) / (p2[0] - p1[0]);
            vs.push(p1[1] + t * (p2[1] - p1[1]));
          }
        }
      }
      vs.sort((a, b) => a - b);
      const segs = [];
      for (let k = 0; k + 1 < vs.length; k += 2) {
        if (vs[k + 1] - vs[k] > 1.5) segs.push([vs[k], vs[k + 1]]);
      }
      slices.push({ u0: ob.minU + s * du, u1: ob.minU + (s + 1) * du, segs });
    }

    // Merge consecutive slice segments with matching [v0, v1] into clean rectangular wings
    const wings = [];
    let active = [];
    const tol = 2.6;

    for (let s = 0; s < slices.length; s++) {
      const sl = slices[s];
      const nextActive = [];
      const usedSeg = new Set();

      for (let ai = 0; ai < active.length; ai++) {
        const w = active[ai];
        let matched = -1;
        for (let si = 0; si < sl.segs.length; si++) {
          if (usedSeg.has(si)) continue;
          const seg = sl.segs[si];
          if (Math.abs(seg[0] - w.v0) <= tol && Math.abs(seg[1] - w.v1) <= tol) {
            matched = si;
            break;
          }
        }
        if (matched >= 0) {
          usedSeg.add(matched);
          w.u1 = sl.u1;
          w.v0Sum += sl.segs[matched][0];
          w.v1Sum += sl.segs[matched][1];
          w.count++;
          w.v0 = w.v0Sum / w.count;
          w.v1 = w.v1Sum / w.count;
          nextActive.push(w);
        } else {
          wings.push(w);
        }
      }
      for (let si = 0; si < sl.segs.length; si++) {
        if (!usedSeg.has(si)) {
          const seg = sl.segs[si];
          nextActive.push({ u0: sl.u0, u1: sl.u1, v0: seg[0], v1: seg[1], v0Sum: seg[0], v1Sum: seg[1], count: 1 });
        }
      }
      active = nextActive;
    }
    for (const w of active) wings.push(w);

    // Subtle roof-colored base cap strictly inside polygon (invisible beneath pitched slopes, catches tiny beveled slivers!)
    pushFlatCap(bk, rSlot, ring, holes, yBase - 0.04, true, 10);

    const ca2 = Math.cos(ang), sa2 = Math.sin(ang);
    const maxRise = Math.max(1.5, yPeak - yBase);

    for (let wi = 0; wi < wings.length; wi++) {
      const wg = wings[wi];
      const ww = wg.u1 - wg.u0;
      const wd = wg.v1 - wg.v0;
      if (ww < 1.2 || wd < 1.2) continue;

      const cu = (wg.u0 + wg.u1) * 0.5;
      const cv = (wg.v0 + wg.v1) * 0.5;
      const wcx = cu * ca2 - cv * sa2;
      const wcz = cu * sa2 + cv * ca2;

      const longAlongU = ww >= wd;
      const rw = longAlongU ? ww : wd;
      const rd = longAlongU ? wd : ww;
      const rAng = longAlongU ? ob.angDeg : (ob.angDeg + 90);
      const wingRise = Math.min(maxRise, Math.max(1.6, rd * 0.34));
      // Micro-step yBase by 0.02m across wings so touching wings never Z-fight!
      const yB = yBase + (wi % 3) * 0.025;

      if (o.hipped || wings.length > 2) {
        addHippedRoof(bk, wcx, wcz, rw, rd, yB, yB + wingRise, rAng, 0.20, rSlot, { overhang: 0.24 });
      } else {
        addGabledRoof(bk, wcx, wcz, rw, rd, yB, yB + wingRise, rAng, rSlot, gSlot, { overhang: 0.24 });
      }
    }
  }

  // ==========================================================================
  // 4. Architectural Articulation Details (Buttresses, Colonnades, Fins, Pergolas, Dormers, Chimneys, Roofs)
  // ==========================================================================
  function addButtresses(bk, cx, cz, w, d, y0, y1, angDeg, count, slot, opts) {
    const o = opts || {};
    const useSlot = slot !== undefined ? slot : SLOT_TRIM;
    const n = Math.max(2, count || 5);
    const side = o.side || 'both';
    const depth = o.depth || 0.78;
    const width = o.width || 0.56;
    const stepped = o.stepped !== false;
    const pinH = o.pinnacleH || 0;
    const hw = w * 0.5, hd = d * 0.5;
    const h = y1 - y0;

    const placeOne = (lx, lz, localAng) => {
      const [wx, , wz] = localToWorld(cx, cz, angDeg || 0, lx, 0, lz);
      if (stepped && h > 5) {
        addBox(bk, wx, wz, width, depth, y0, y0 + h * 0.48, localAng, { wallSlot: useSlot, roofSlot: useSlot });
        const shift = -depth * 0.16 * (lz >= 0 ? 1 : -1);
        const [wx2, , wz2] = localToWorld(cx, cz, angDeg || 0, lx, 0, lz + shift);
        addBox(bk, wx2, wz2, width * 0.88, depth * 0.68, y0 + h * 0.48, y1, localAng, { wallSlot: useSlot, roofSlot: useSlot });
        if (pinH > 0.2) {
          addConeSpire(bk, wx2, wz2, width * 0.48, y1, y1 + pinH, 4, useSlot, { angOffsetDeg: localAng + 45 });
        }
      } else {
        addBox(bk, wx, wz, width, depth, y0, y1, localAng, { wallSlot: useSlot, roofSlot: useSlot });
        if (pinH > 0.2) {
          addConeSpire(bk, wx, wz, width * 0.48, y1, y1 + pinH, 4, useSlot, { angOffsetDeg: localAng + 45 });
        }
      }
    };

    const margin = Math.min(w * 0.12, 2.2);
    const span = Math.max(0.5, w - margin * 2);
    for (let i = 0; i < n; i++) {
      const lx = -span * 0.5 + (n > 1 ? (i / (n - 1)) * span : 0);
      if (side === 'both' || side === '+z') placeOne(lx, hd + depth * 0.45, angDeg || 0);
      if (side === 'both' || side === '-z') placeOne(lx, -hd - depth * 0.45, angDeg || 0);
    }
    if (side === '+x' || side === '-x') {
      const spanD = Math.max(0.5, d - Math.min(d * 0.16, 2.0) * 2);
      for (let i = 0; i < n; i++) {
        const lz = -spanD * 0.5 + (n > 1 ? (i / (n - 1)) * spanD : 0);
        const lx = side === '+x' ? (hw + depth * 0.45) : (-hw - depth * 0.45);
        const [wx, , wz] = localToWorld(cx, cz, angDeg || 0, lx, 0, lz);
        addBox(bk, wx, wz, depth, width, y0, y1, angDeg || 0, { wallSlot: useSlot, roofSlot: useSlot });
      }
    }
  }

  function addColonnade(bk, x0, z0, x1, z1, y0, y1, count, radius, slot, opts) {
    const o = opts || {};
    const n = Math.max(2, count || 4);
    const r = radius || 0.34;
    const useSlot = slot !== undefined ? slot : SLOT_TRIM;
    const dx = x1 - x0, dz = z1 - z0;
    const len = Math.hypot(dx, dz) || 1;
    const inset = Math.min(len * 0.15, o.insetEnd !== undefined ? o.insetEnd : 0.8);
    const angDeg = Math.atan2(dz, dx) * RAD;

    for (let i = 0; i < n; i++) {
      const t = (inset + (i / (n - 1)) * (len - inset * 2)) / len;
      const px = x0 + dx * t;
      const pz = z0 + dz * t;
      if (o.square) {
        addBox(bk, px, pz, r * 2, r * 2, y0, y1, angDeg, { wallSlot: useSlot, roofSlot: useSlot });
      } else {
        addCylinder(bk, px, pz, r, y0, y1, o.segs || 10, { wallSlot: useSlot, roofSlot: useSlot });
      }
    }
  }

  function addFins(bk, x0, z0, x1, z1, y0, y1, count, depth, thickness, slotOrSlots, opts) {
    const o = opts || {};
    const n = Math.max(2, count || 8);
    const dep = depth || 0.55;
    const thk = thickness || 0.14;
    const dx = x1 - x0, dz = z1 - z0;
    const len = Math.hypot(dx, dz) || 1;
    const ux = dx / len, uz = dz / len;
    // Outward normal to the right/left of segment (controlled by o.flipNormal)
    const sign = o.flipNormal ? -1 : 1;
    const nx = uz * sign, nz = -ux * sign;
    const angDeg = Math.atan2(dz, dx) * RAD;
    const inset = o.insetEnd !== undefined ? o.insetEnd : Math.min(len * 0.06, 0.8);
    const slots = Array.isArray(slotOrSlots) ? slotOrSlots : [slotOrSlots !== undefined ? slotOrSlots : SLOT_ACCENT];

    for (let i = 0; i < n; i++) {
      const dist = inset + (i / (n - 1)) * Math.max(0.1, len - inset * 2);
      const px = x0 + ux * dist + nx * (dep * 0.5 + 0.04);
      const pz = z0 + uz * dist + nz * (dep * 0.5 + 0.04);
      const s = slots[i % slots.length];
      addBox(bk, px, pz, thk, dep, y0, y1, angDeg, { wallSlot: s, roofSlot: s, capBottom: true });
    }
  }

  function addPergolaFrame(bk, cx, cz, w, d, yBase, h, angDeg, colsX, colsZ, beamSize, slot) {
    const useSlot = slot !== undefined ? slot : SLOT_TRIM;
    const nx = Math.max(2, colsX || 6);
    const nz = Math.max(2, colsZ || 3);
    const bs = beamSize || 0.36;
    const hw = w * 0.5, hd = d * 0.5;
    const yTop = yBase + h;

    // Vertical corner & intermediate posts
    for (let ix = 0; ix < nx; ix++) {
      const lx = -hw + (ix / (nx - 1)) * w;
      for (let iz = 0; iz < nz; iz++) {
        // Perimeter columns only (open central truss!)
        if (ix > 0 && ix < nx - 1 && iz > 0 && iz < nz - 1) continue;
        const lz = -hd + (iz / (nz - 1)) * d;
        const [wx, , wz] = localToWorld(cx, cz, angDeg || 0, lx, 0, lz);
        addBox(bk, wx, wz, bs, bs, yBase, yTop - bs, angDeg || 0, { wallSlot: useSlot, roofSlot: useSlot });
      }
    }
    // Longitudinal roof beams along X
    for (let iz = 0; iz < nz; iz++) {
      const lz = -hd + (iz / (nz - 1)) * d;
      const [wx, , wz] = localToWorld(cx, cz, angDeg || 0, 0, 0, lz);
      addBox(bk, wx, wz, w + bs, bs, yTop - bs, yTop, angDeg || 0, { wallSlot: useSlot, roofSlot: useSlot, capBottom: true });
    }
    // Transverse louver/truss purlins along Z
    for (let ix = 0; ix < nx; ix++) {
      const lx = -hw + (ix / (nx - 1)) * w;
      const [wx, , wz] = localToWorld(cx, cz, angDeg || 0, lx, 0, 0);
      addBox(bk, wx, wz, bs * 0.85, d + bs * 0.5, yTop - bs * 0.9, yTop + 0.02, angDeg || 0, { wallSlot: useSlot, roofSlot: useSlot, capBottom: true });
    }
  }

  function addDormers(bk, cx, cz, w, d, yBase, yPeak, angDeg, count, roofSlot, wallSlot, opts) {
    const o = opts || {};
    const n = Math.max(1, count || 4);
    const rSlot = roofSlot !== undefined ? roofSlot : SLOT_ROOF;
    const wSlot = wallSlot !== undefined ? wallSlot : SLOT_TRIM;
    const gSlot = o.glassSlot !== undefined ? o.glassSlot : SLOT_ACCENT;
    const dw = o.width || 1.85;
    const dh = o.height || 1.75;
    const style = o.style || 'gabled';
    const side = o.side || 'both';
    const hd = d * 0.5;
    const yD = yBase + (yPeak - yBase) * 0.24;
    const zOff = hd * 0.56;
    const margin = Math.min(w * 0.16, 3.2);
    const span = Math.max(0.5, w - margin * 2);

    const place = (lx, lz, faceSign) => {
      const [wx, , wz] = localToWorld(cx, cz, angDeg || 0, lx, 0, lz);
      const dd = Math.max(1.8, hd * 0.42);
      addBox(bk, wx, wz, dw, dd, yD, yD + dh, angDeg || 0, { wallSlot: wSlot, roofSlot: rSlot, skipRoof: style === 'gabled' });
      // Crisp small dormer window pane slightly outset on outward face
      const [gx, , gz] = localToWorld(cx, cz, angDeg || 0, lx, 0, lz + faceSign * (dd * 0.5 + 0.06));
      addBox(bk, gx, gz, dw * 0.68, 0.12, yD + dh * 0.16, yD + dh * 0.84, angDeg || 0, { wallSlot: gSlot, roofSlot: wSlot });
      if (style === 'gabled') {
        addGabledRoof(bk, wx, wz, dd + 0.2, dw + 0.2, yD + dh, yD + dh + 0.95, (angDeg || 0) + 90, rSlot, wSlot, { overhang: 0.14 });
      }
    };

    for (let i = 0; i < n; i++) {
      const lx = n === 1 ? 0 : (-span * 0.5 + (i / (n - 1)) * span);
      if (side === 'both' || side === '+z') place(lx, zOff, 1);
      if (side === 'both' || side === '-z') place(lx, -zOff, -1);
    }
  }

  function addChimneys(bk, cx, cz, w, d, yRoof, count, angDeg, slot, capSlot, opts) {
    const o = opts || {};
    const n = Math.max(1, count || 2);
    const s = slot !== undefined ? slot : SLOT_SOLID;
    const cs = capSlot !== undefined ? capSlot : SLOT_TRIM;
    const ch = o.height || 3.2;
    const cw = o.width || 1.15;
    const cd = o.depth || 0.85;
    const margin = Math.min(w * 0.22, 4.5);
    const span = Math.max(0.5, w - margin * 2);
    const zOff = o.zOffset || 0;

    for (let i = 0; i < n; i++) {
      const lx = n === 1 ? 0 : (-span * 0.5 + (i / (n - 1)) * span);
      const [wx, , wz] = localToWorld(cx, cz, angDeg || 0, lx, 0, zOff);
      addBox(bk, wx, wz, cw, cd, yRoof - 0.8, yRoof + ch, angDeg || 0, { wallSlot: s, roofSlot: cs });
      addBox(bk, wx, wz, cw + 0.22, cd + 0.22, yRoof + ch, yRoof + ch + 0.24, angDeg || 0, { wallSlot: cs, roofSlot: cs });
    }
  }

  // Satellite-Accurate Restrained Flat Roof Details (NEVER oversized beige lids!)
  function addSatelliteRoofDetails(bk, ob, roofY, roofSpec, trimSlot, accentSlot, roofSlot) {
    if (!ob || ob.w < 10 || ob.d < 8) return;
    const r = roofSpec || {};
    const tSlot = trimSlot !== undefined ? trimSlot : SLOT_TRIM;
    const aSlot = accentSlot !== undefined ? accentSlot : SLOT_ACCENT;

    // 1. Slim architectural skylight strip if verified on satellite
    if (r.has_skylights && ob.w > 14 && ob.d > 10) {
      const sw = Math.min(ob.w * 0.42, 22);
      const sd = Math.min(ob.d * 0.20, 4.8);
      addGabledRoof(bk, ob.cx, ob.cz, sw, sd, roofY + 0.05, roofY + 1.35, ob.angDeg, aSlot, tSlot, { overhang: 0.06 });
    }

    // 2. Compact louvered HVAC plant enclosure (strictly <= 26% of roof span, never an oversized lid!)
    if (r.has_penthouses && ob.w > 15 && ob.d > 11) {
      const pw = clamp(ob.w * 0.24, 4.5, 16);
      const pd = clamp(ob.d * 0.22, 3.8, 10);
      const ph = clamp(Math.min(pw, pd) * 0.24, 1.5, 2.7);
      const offX = r.has_skylights ? ob.w * 0.24 : -ob.w * 0.14;
      const offZ = r.has_skylights ? -ob.d * 0.16 : 0;
      const [px, , pz] = localToWorld(ob.cx, ob.cz, ob.angDeg, offX, 0, offZ);
      addBox(bk, px, pz, pw, pd, roofY + 0.04, roofY + ph, ob.angDeg, { wallSlot: tSlot, roofSlot: tSlot });
      // Subtle rooftop chiller unit next to penthouse
      const [cx2, , cz2] = localToWorld(ob.cx, ob.cz, ob.angDeg, offX + pw * 0.5 + 2.0, 0, offZ);
      addBox(bk, cx2, cz2, 2.4, Math.min(pd * 0.7, 3.2), roofY + 0.04, roofY + 1.15, ob.angDeg, { wallSlot: tSlot, roofSlot: tSlot });
    }

    // 3. Green sedum roof pad if verified
    if (r.has_green_roof && ob.w > 12 && ob.d > 10) {
      const gSlot = addCustomMaterial(bk, { kind: 'green_roof', color: '#5F7556' });
      const gw = ob.w * 0.42;
      const gd = ob.d * 0.44;
      const [gx, , gz] = localToWorld(ob.cx, ob.cz, ob.angDeg, ob.w * 0.16, 0, 0);
      addBox(bk, gx, gz, gw, gd, roofY + 0.04, roofY + 0.24, ob.angDeg, { wallSlot: tSlot, roofSlot: gSlot });
    }
  }

  // ==========================================================================
  // 5. Real OSM building:part Multi-Volume Builder + Verified-Spec Default Builder
  // ==========================================================================
  function getTileDims(b, spec) {
    const f = spec.facade;
    const bayW = clamp(Number(f.bay_width_m) || 4.6, 3.2, 7.2);
    const floors = Math.max(1, Number(f.floors_visible) || Number(b.floors) || Math.round((b.h || 14) / 3.7));
    const floorH = clamp((b.h || 14) / floors, 3.0, 4.8);
    // EXACT 3 bays wide x 3 storeys tall per 512px tile!
    return { uvTileW: bayW * 3, uvTileH: floorH * 3, floorH, bayW };
  }

  function resolvePartMaterialSlot(bk, part, spec) {
    const pMat = String(part.material || '').toLowerCase();
    const pCol = String(part.colour || '').toLowerCase();
    if (pMat === 'glass' || pCol === 'turquoise' || pCol === 'green') {
      const hex = pCol === 'turquoise' ? '#3E9BA0' : (pCol === 'green' ? '#469A6E' : (spec.facade.glass_hex || '#5B7C96'));
      return addCustomMaterial(bk, { kind: 'glass', color: hex, mullion_hex: '#28333D' });
    }
    if (pCol === '#bbbbbb' || pCol === 'white' || pCol === 'silver') {
      return addCustomMaterial(bk, { kind: 'concrete', color: '#D4D8DC' });
    }
    if (pCol === 'grey' && spec.facade.primary_material.includes('zinc')) {
      return SLOT_SOLID;
    }
    return SLOT_WALL;
  }

  function buildOsmPartsDefault(bk, b, spec, opts) {
    const o = opts || {};
    const parts = (b.osm_parts || []).filter(p => p && p.r && p.r.length >= 3);
    if (!parts.length) {
      buildDefaultVerifiedGeometry(bk, b, spec);
      return;
    }

    const f = spec.facade;
    const r = spec.roof;
    const { uvTileW, uvTileH } = getTileDims(b, spec);
    const bH = b.h || 15;

    // 1. Partial-Coverage Guard: check if OSM parts cover the building's main outers!
    const totalOuterArea = (b.outers || []).reduce((acc, ring) => acc + polygonArea(ring), 0);
    const totalPartsArea = parts.reduce((acc, p) => acc + (p.area || polygonArea(p.r)), 0);
    const coverage = totalPartsArea / Math.max(1, totalOuterArea);

    if (coverage < 0.72 && !o.skipBaseFallback) {
      // Some OSM parts are just an entrance pavilion (M61 1F turquoise lobby) or one wing (M13 Crawford 7F)!
      const maxPartH = Math.max(...parts.map(p => Number(p.h) || 0));
      const baseH = (maxPartH < bH * 0.45) ? bH : Math.max(7.2, Math.min(bH * 0.62, 14.5));
      const isBasePitched = r.shape.includes('pitched') || r.shape.includes('hipped');
      const eaveH = isBasePitched ? Math.max(3.6, baseH * 0.80) : baseH;
      const gnd = f.ground_floor;

      extrudeVolume(bk, b.outers, b.inners, 0, eaveH, {
        wallSlot: SLOT_WALL,
        roofSlot: SLOT_ROOF,
        trimSlot: SLOT_TRIM,
        solidSlot: SLOT_SOLID,
        glassSlot: SLOT_ACCENT,
        solidShortEdges: Boolean(f.solid_end_walls),
        uvTileW, uvTileH,
        skipRoof: isBasePitched,
        parapetH: isBasePitched ? 0 : 0.48,
        plinthH: gnd === 'solid_brick_plinth' || gnd === 'stone_arcade' ? 1.2 : 0,
        recessedGroundH: gnd === 'recessed_glass' ? 3.8 : 0,
      });
      if (isBasePitched) {
        for (const ring of b.outers) {
          addPolygonPitchedRoof(bk, ring, eaveH, baseH, SLOT_ROOF, SLOT_SOLID, { hipped: r.shape.includes('hipped') });
        }
      }
    }

    // 2. Render each deduplicated OSM building:part with clamped heights & roof shapes
    for (let i = 0; i < parts.length; i++) {
      const p = parts[i];
      let ring = ensureCCW(p.r);
      if (ring.length < 3) continue;

      // Prevent coplanar Z-fighting against partial-coverage base fallback OR sibling parts
      if (coverage < 0.72 && !o.skipBaseFallback) {
        ring = insetPolygon(ring, -0.14); // Slightly outset hero sub-part cleanly!
      }

      const ob = orientedFootprintBox(ring);
      const minH = clamp(Number(p.min_h) || 0, 0, bH * 0.85);
      // Clamp OSM typos (e.g. M54 h=56 or M39 roof_h=22.4!)
      let topH = Number(p.h) || bH;
      topH = clamp(topH, minH + 2.8, Math.max(bH * 1.18, 12));
      // Subtle deterministic vertical micro-offset (0.03m) among equal-height overlapping parts -> ZERO Z-fighting!
      topH += (i % 5) * 0.03;

      const rShape = String(p.roof_shape || '').toLowerCase();
      const isPitchedPart = rShape === 'gabled' || rShape === 'hipped' || rShape === 'half-hipped' || rShape === 'pyramidal' || rShape === 'skillion';

      let wallSlot = resolvePartMaterialSlot(bk, p, spec);
      // Low rooftop plant rooms (min_h > 0 and small footprint) render in solid/trim, NEVER noisy windows!
      if (minH > 3 && (p.area || polygonArea(ring)) < 160 && wallSlot === SLOT_WALL) {
        wallSlot = SLOT_TRIM;
      }

      let eaveH = topH;
      let peakH = topH;
      if (isPitchedPart) {
        const rawRH = Number(p.roof_h) || 0;
        const safeRH = clamp(rawRH > 0.4 ? rawRH : ob.d * 0.25, 1.3, Math.min(ob.d * 0.48, 7.2));
        if (rawRH > 0.4 && topH - minH > safeRH + 3.2) {
          eaveH = topH - safeRH * 0.35;
          peakH = eaveH + safeRH;
        } else {
          eaveH = topH;
          peakH = topH + safeRH;
        }
      }

      const isGndPart = minH < 0.5;
      extrudeVolume(bk, [ring], [], minH, eaveH, {
        wallSlot,
        roofSlot: SLOT_ROOF,
        trimSlot: SLOT_TRIM,
        solidSlot: SLOT_SOLID,
        glassSlot: SLOT_ACCENT,
        solidShortEdges: Boolean(f.solid_end_walls) && wallSlot === SLOT_WALL,
        uvTileW, uvTileH,
        skipRoof: isPitchedPart,
        capBottom: minH > 0.5,
        parapetH: isPitchedPart ? 0 : (topH - minH > 4.5 ? 0.42 : 0.22),
        plinthH: isGndPart && (f.ground_floor === 'solid_brick_plinth' || f.ground_floor === 'stone_arcade') && wallSlot === SLOT_WALL ? 1.0 : 0,
      });

      if (isPitchedPart) {
        const pRoofSlot = (wallSlot >= 5 && p.material === 'glass') ? wallSlot : SLOT_ROOF;
        if (rShape === 'pyramidal') {
          addPyramidalRoof(bk, ob.cx, ob.cz, ob.w, ob.d, eaveH, peakH, ob.angDeg, pRoofSlot, { overhang: 0.24 });
        } else if (rShape === 'skillion') {
          addSkillionRoof(bk, ob.cx, ob.cz, ob.w, ob.d, eaveH, peakH, ob.angDeg, pRoofSlot, wallSlot === SLOT_WALL ? SLOT_SOLID : wallSlot, { overhang: 0.22 });
        } else if (rShape === 'half-hipped') {
          addHippedRoof(bk, ob.cx, ob.cz, ob.w, ob.d, eaveH, peakH, ob.angDeg, 0.16, pRoofSlot, { halfHipped: true, gableSlot: SLOT_SOLID });
        } else if (rShape === 'hipped') {
          addPolygonPitchedRoof(bk, ring, eaveH, peakH, pRoofSlot, SLOT_SOLID, { hipped: true });
        } else {
          addPolygonPitchedRoof(bk, ring, eaveH, peakH, pRoofSlot, SLOT_SOLID, { hipped: false });
        }
      } else if (i === 0 && (r.has_penthouses || r.has_skylights) && ob.w > 18 && ob.d > 14 && topH > 10) {
        addSatelliteRoofDetails(bk, ob, topH, r, SLOT_TRIM, SLOT_ACCENT, SLOT_ROOF);
      }
    }
  }

  // ---- Default Verified-Spec Architectural Builder (for all ~55 non-override buildings!) ----
  function buildDefaultVerifiedGeometry(bk, b, spec) {
    const f = spec.facade;
    const r = spec.roof;
    const { uvTileW, uvTileH, floorH } = getTileDims(b, spec);
    const totalH = Math.max(4.0, b.h || 14);
    const rShape = String(r.shape || 'flat_gravel_plant');
    const isPitched = rShape.includes('pitched') || rShape.includes('hipped') || rShape === 'copper_domes_pitched';
    const isBarrel = rShape === 'barrel_truss_parapet';
    const isStepped = rShape === 'stepped_terrace';

    const gnd = String(f.ground_floor || 'standard');
    const recGndH = (gnd === 'recessed_glass' || gnd === 'double_height_showcase') && totalH > 8.5
      ? (gnd === 'double_height_showcase' ? Math.min(5.2, floorH * 1.25) : Math.min(4.0, floorH))
      : 0;
    const plinthH = !recGndH && (gnd === 'solid_brick_plinth' || gnd === 'stone_arcade' || gnd === 'rusticated_stone_plinth') && totalH > 6.5
      ? (gnd === 'stone_arcade' || gnd === 'rusticated_stone_plinth' ? 2.4 : 1.1)
      : 0;

    // Match inners per outer cleanly inside extrudeVolume
    const outers = b.outers || [];
    const inners = b.inners || [];

    for (let oi = 0; oi < outers.length; oi++) {
      const ring = ensureCCW(outers[oi]);
      if (ring.length < 3) continue;
      const ob = orientedFootprintBox(ring);

      // Find inner holes inside this outer ring
      const myHoles = [];
      for (const hr of inners) {
        const ch = ensureCCW(hr);
        if (ch.length >= 3 && pointInRing(ch[0][0], ch[0][1], ring)) myHoles.push(ch);
      }

      if (isPitched) {
        const roofRise = clamp(ob.d * 0.28, 2.0, Math.min(5.8, totalH * 0.36));
        const eaveH = Math.max(3.4, totalH - roofRise * 0.65);
        const peakH = eaveH + roofRise;

        extrudeVolume(bk, [ring], myHoles, 0, eaveH, {
          wallSlot: SLOT_WALL,
          roofSlot: SLOT_ROOF,
          trimSlot: SLOT_TRIM,
          solidSlot: SLOT_SOLID,
          glassSlot: SLOT_ACCENT,
          solidShortEdges: Boolean(f.solid_end_walls),
          uvTileW, uvTileH,
          skipRoof: true,
          plinthH,
          recessedGroundH: recGndH,
          corniceH: totalH > 9 ? 0.36 : 0,
        });

        addPolygonPitchedRoof(bk, ring, eaveH, peakH, SLOT_ROOF, SLOT_SOLID, {
          hipped: rShape.includes('hipped'),
          holes: myHoles,
          overhang: 0.30,
        });

        // Subtle heritage brick chimneys on larger Victorian/Edwardian halls
        if (ob.w > 18 && ob.d > 9 && myHoles.length === 0 && (f.window_style.includes('sash') || f.window_style.includes('edwardian'))) {
          addChimneys(bk, ob.cx, ob.cz, ob.w, ob.d, peakH - 0.6, ob.w > 34 ? 3 : 2, ob.angDeg, SLOT_SOLID, SLOT_TRIM, { height: 2.2 });
        }

      } else if (isBarrel) {
        // Barrel-vaulted / curved truss roof behind crisp brick parapet (M66 Denmark Rd, M70 McDougall!)
        const eaveH = Math.max(4.0, totalH - 1.8);
        extrudeVolume(bk, [ring], myHoles, 0, eaveH, {
          wallSlot: SLOT_WALL, roofSlot: SLOT_ROOF, trimSlot: SLOT_TRIM, solidSlot: SLOT_SOLID, glassSlot: SLOT_ACCENT,
          solidShortEdges: Boolean(f.solid_end_walls), uvTileW, uvTileH,
          parapetH: 0.65, plinthH, recessedGroundH: recGndH,
        });
        addCurvedWaveRoof(bk, ob.cx, ob.cz, ob.w * 0.86, ob.d * 0.78, eaveH + 0.1, 2.3, ob.angDeg, SLOT_ROOF, SLOT_TRIM, { segs: 12, overhang: 0.1 });

      } else {
        // Crisp Flat Parapet Building with Recessed Ground / Piloti / Plinth & Satellite Roof Details
        const isPiloti = gnd === 'piloti_stilts' && totalH > 9;
        const mainY0 = isPiloti ? 3.8 : 0;

        if (isPiloti) {
          // Recessed dark ground lobby core + perimeter columns!
          const coreRing = insetPolygon(ring, Math.min(2.6, ob.d * 0.18));
          extrudeVolume(bk, [coreRing], [], 0, mainY0, {
            wallSlot: SLOT_ACCENT, roofSlot: SLOT_TRIM, trimSlot: SLOT_TRIM, skipRoof: true, uvTileW: 10, uvTileH: 4.5
          });
          // Perimeter structural columns along both long flanks
          const cN = Math.max(3, Math.min(9, Math.round(ob.w / 6.5)));
          const [ax0, , az0] = localToWorld(ob.cx, ob.cz, ob.angDeg, -ob.w * 0.45, 0, ob.d * 0.46);
          const [ax1, , az1] = localToWorld(ob.cx, ob.cz, ob.angDeg, ob.w * 0.45, 0, ob.d * 0.46);
          const [bx0, , bz0] = localToWorld(ob.cx, ob.cz, ob.angDeg, -ob.w * 0.45, 0, -ob.d * 0.46);
          const [bx1, , bz1] = localToWorld(ob.cx, ob.cz, ob.angDeg, ob.w * 0.45, 0, -ob.d * 0.46);
          addColonnade(bk, ax0, az0, ax1, az1, 0, mainY0, cN, 0.36, SLOT_TRIM, { square: true });
          addColonnade(bk, bx0, bz0, bx1, bz1, 0, mainY0, cN, 0.36, SLOT_TRIM, { square: true });
        }

        const topBodyH = isStepped && totalH > 14 ? totalH * 0.82 : totalH;
        extrudeVolume(bk, [ring], myHoles, mainY0, topBodyH, {
          wallSlot: SLOT_WALL,
          roofSlot: SLOT_ROOF,
          trimSlot: SLOT_TRIM,
          solidSlot: SLOT_SOLID,
          glassSlot: SLOT_ACCENT,
          solidShortEdges: Boolean(f.solid_end_walls),
          uvTileW, uvTileH,
          capBottom: isPiloti,
          parapetH: totalH > 8 ? 0.55 : 0.35,
          plinthH: isPiloti ? 0 : plinthH,
          recessedGroundH: isPiloti ? 0 : recGndH,
          corniceH: totalH > 12 ? 0.42 : 0,
        });

        // Stepped setback top terrace storey if verified
        if (isStepped && totalH > 14 && ob.w > 14 && ob.d > 11) {
          const insetTop = insetPolygon(ring, Math.min(3.0, ob.d * 0.16));
          extrudeVolume(bk, [insetTop], [], topBodyH, totalH, {
            wallSlot: SLOT_WALL, roofSlot: SLOT_ROOF, trimSlot: SLOT_TRIM, solidSlot: SLOT_SOLID,
            solidShortEdges: true, uvTileW, uvTileH, parapetH: 0.42
          });
          addSatelliteRoofDetails(bk, orientedFootprintBox(insetTop), totalH, r, SLOT_TRIM, SLOT_ACCENT, SLOT_ROOF);
        } else if (myHoles.length === 0) {
          addSatelliteRoofDetails(bk, ob, topBodyH, r, SLOT_TRIM, SLOT_ACCENT, SLOT_ROOF);
        }
      }
    }
  }

  // ==========================================================================
  // 6. Main Entrypoint: buildArchitecturalBuildingGeometry(b)
  // ==========================================================================
  function buildArchitecturalBuildingGeometry(b) {
    const spec = getSpec(b);
    const heritage = global.UOM_HERITAGE_MODELS || {};
    const modern = global.UOM_MODERN_MODELS || {};
    const customFn = heritage[b.id] || modern[b.id];

    let geo = null;
    let explicitTopY = null;

    if (typeof customFn === 'function') {
      try {
        const res = customFn(b, spec, UOM_GEO);
        if (res && res.isBufferGeometry) {
          geo = res;
        } else if (res && res.geo && res.geo.isBufferGeometry) {
          geo = res.geo;
          if (typeof res.topY === 'number') explicitTopY = res.topY;
        }
      } catch (err) {
        if (typeof console !== 'undefined' && console.warn) {
          console.warn('[UOM_ARCH] Custom model failed for ' + b.id + ', falling back to default:', err);
        }
      }
    }

    if (!geo) {
      const bk = createBuckets();
      if (spec.use_osm_parts && b.osm_parts && b.osm_parts.length > 0) {
        buildOsmPartsDefault(bk, b, spec);
      } else {
        buildDefaultVerifiedGeometry(bk, b, spec);
      }
      geo = finalizeBuckets(bk);
    }

    if (!geo.boundingBox) geo.computeBoundingBox();
    _extraMatDefsById[b.id] = (geo.userData && geo.userData.extraMaterials) ? geo.userData.extraMaterials : [];
    const maxY = geo.boundingBox && Number.isFinite(geo.boundingBox.max.y) ? geo.boundingBox.max.y : (b.h || 14);
    _buildingTopY[b.id] = explicitTopY !== null ? explicitTopY : Math.max(b.h || 10, maxY);
    return geo;
  }

  function getBuildingTopY(b) {
    const id = typeof b === 'string' ? b : (b && b.id);
    if (id && _buildingTopY[id] !== undefined) return _buildingTopY[id];
    return (b && b.h) || 14;
  }

  // ==========================================================================
  // 7. Photo-Accurate Architectural Elevation Banner SVGs (makeBannerSVG)
  // ==========================================================================
  function makeBannerSVG(b, isNight, catColor) {
    const spec = getSpec(b);
    const f = spec.facade;
    const r = spec.roof;
    const id = b.id;

    const skyTop = isNight ? '#111a2e' : '#cfe3f5';
    const skyBot = isNight ? '#212e4a' : '#f3eee2';
    const gndCol = isNight ? '#263322' : '#9bb375';
    const roadCol = isNight ? '#2c3240' : '#dbd5c8';
    const tree1 = isNight ? '#2c3f28' : '#7ea256';
    const tree2 = isNight ? '#233420' : '#8fb265';

    const wall = isNight ? mixHex(f.wall_hex, '#182236', 0.42) : f.wall_hex;
    const wall2 = isNight ? mixHex(f.wall_hex2 || f.wall_hex, '#161e30', 0.42) : (f.wall_hex2 || shadeHex(f.wall_hex, -14));
    const trim = isNight ? mixHex(f.trim_hex, '#28344a', 0.40) : f.trim_hex;
    const roof = isNight ? mixHex(r.roof_hex, '#121826', 0.45) : r.roof_hex;
    const winCol = isNight ? '#ffd98a' : liftGlassHex(f.glass_hex || '#536f85');
    const winDim = isNight ? '#2a384c' : mixHex(winCol, '#d4e6f5', 0.35);

    let hero = '';

    if (id === 'M54') {
      // Holy Name Church: Octagonal crenellated 1928 tower + 8 pinnacles (NO spire!) + baptistery + steep slate nave
      const twrCol = isNight ? '#585146' : '#8A7E6E';
      hero = `
        <!-- Steep slate nave roof & clerestory -->
        <polygon points="105,74 172,48 255,48 255,74" fill="${roof}"/>
        <rect x="108" y="74" width="146" height="44" fill="${wall}" stroke="${trim}" stroke-width="1"/>
        <!-- 1928 Octagonal Crenellated Crossing Tower (NO pointy spire!) -->
        <rect x="192" y="24" width="38" height="58" fill="${twrCol}" stroke="${trim}" stroke-width="1"/>
        <rect x="190" y="21" width="42" height="5" fill="${trim}"/>
        <!-- 8 slender corner pinnacles -->
        <polygon points="191,21 193,11 195,21" fill="${trim}"/>
        <polygon points="203,21 205,12 207,21" fill="${trim}"/>
        <polygon points="215,21 217,12 219,21" fill="${trim}"/>
        <polygon points="227,21 229,11 231,21" fill="${trim}"/>
        <!-- Oxford Rd steep entrance gable + recessed portal + ONLY 2+2 lancets -->
        <polygon points="102,74 134,42 166,74" fill="${wall}" stroke="${roof}" stroke-width="2.5"/>
        <path d="M124,118 L124,96 Q134,84 144,96 L144,118 Z" fill="#3a332b"/>
        <path d="M120,74 L120,60 Q124,55 128,60 L128,74 Z" fill="${winCol}"/>
        <path d="M138,74 L138,60 Q142,55 146,60 L146,74 Z" fill="${winCol}"/>
        <!-- 5-sided Polygonal Baptistery Chapel + golden finial -->
        <rect x="78" y="92" width="26" height="26" fill="${wall}" stroke="${trim}" stroke-width="1"/>
        <polygon points="75,92 91,78 107,92" fill="${roof}"/>
        <line x1="91" y1="78" x2="91" y2="71" stroke="#e4c158" stroke-width="2"/>
        <!-- Sparse nave clerestory lancets -->
        <rect x="176" y="80" width="6" height="16" rx="3" fill="${winCol}"/>
        <rect x="196" y="80" width="6" height="16" rx="3" fill="${winDim}"/>
        <rect x="216" y="80" width="6" height="16" rx="3" fill="${winCol}"/>
        <rect x="236" y="80" width="6" height="16" rx="3" fill="${winDim}"/>
      `;
    } else if (id === 'M32' || id === 'M31' || id === 'M29' || id === 'M30' || id === 'M38' || id === 'M25') {
      // Old Quadrangle / Whitworth Tower & Queen's Arch / Manchester Museum
      const slateSkirt = isNight ? '#3a4452' : '#586472';
      const emerald = isNight ? '#284a3a' : '#3E7058';
      hero = `
        <!-- Terracotta pitched wing roofs -->
        <polygon points="62,74 166,54 274,74" fill="${roof}"/>
        <rect x="66" y="74" width="204" height="44" fill="${wall}" stroke="${trim}" stroke-width="1"/>
        <!-- Gothic buttresses -->
        <rect x="78" y="72" width="5" height="46" fill="${trim}"/>
        <rect x="112" y="72" width="5" height="46" fill="${trim}"/>
        <rect x="212" y="72" width="5" height="46" fill="${trim}"/>
        <rect x="246" y="72" width="5" height="46" fill="${trim}"/>
        ${id === 'M32' ? `
          <!-- Whitworth Tower (two-tone grey skirt + terracotta spire!) -->
          <rect x="150" y="42" width="38" height="76" fill="${wall}" stroke="${trim}" stroke-width="1"/>
          <polygon points="148,42 154,30 184,30 190,42" fill="${slateSkirt}"/>
          <polygon points="154,30 169,8 184,30" fill="${roof}"/>
          <!-- Queen's Arch carriageway + twin turrets -->
          <path d="M126,118 L126,96 Q137,86 148,96 L148,118 Z" fill="#2c2926"/>
          <polygon points="120,66 124,52 128,66" fill="${slateSkirt}"/>
        ` : id === 'M25' ? `
          <!-- Manchester Museum central tower + 2023 Purcell emerald terracotta wing -->
          <rect x="148" y="48" width="34" height="70" fill="${wall}" stroke="${trim}" stroke-width="1"/>
          <polygon points="146,48 165,24 184,48" fill="${slateSkirt}"/>
          <rect x="218" y="84" width="56" height="34" fill="${emerald}" stroke="#2f5744" stroke-width="1"/>
        ` : `
          <!-- Twin octagonal turrets / Gothic gable -->
          <polygon points="146,74 170,46 194,74" fill="${wall}" stroke="${roof}" stroke-width="2.5"/>
          <polygon points="62,74 68,52 74,74" fill="${slateSkirt}"/>
          <polygon points="262,74 268,52 274,74" fill="${slateSkirt}"/>
        `}
        <!-- Calm spaced Gothic lancets -->
        <rect x="88" y="82" width="8" height="18" rx="4" fill="${winCol}"/>
        <rect x="100" y="82" width="8" height="18" rx="4" fill="${winDim}"/>
        <rect x="222" y="82" width="8" height="18" rx="4" fill="${winCol}"/>
        <rect x="234" y="82" width="8" height="18" rx="4" fill="${winDim}"/>
      `;
    } else if (id === 'M43') {
      // Alan Gilbert Learning Commons: Raked silver cantilevered box + recessed clear glass ground + rainbow vertical fins!
      const fins = ['#c026d3', '#dc2626', '#ea580c', '#eab308', '#0d9488', '#7e22ce'];
      const finSvg = fins.map((fc, i) => `<rect x="${92 + i * 26}" y="${58 - i * 2.2}" width="3.5" height="${34 + i * 2.2}" fill="${fc}" opacity="0.95"/>`).join('');
      hero = `
        <!-- Slightly taller dark-grey rear core -->
        <rect x="68" y="38" width="54" height="80" fill="${isNight ? '#28303d' : '#4a525c'}"/>
        <!-- Recessed clear glass ground floor + grey cylindrical columns -->
        <rect x="82" y="96" width="176" height="22" fill="${winCol}" stroke="#2b3440" stroke-width="1"/>
        <rect x="96" y="96" width="4" height="22" fill="#9aa3ad"/>
        <rect x="138" y="96" width="4" height="22" fill="#9aa3ad"/>
        <rect x="180" y="96" width="4" height="22" fill="#9aa3ad"/>
        <rect x="224" y="96" width="4" height="22" fill="#9aa3ad"/>
        <!-- Cantilevered silver aluminium raked upper box rising toward corner prow -->
        <polygon points="74,56 266,42 266,96 74,96" fill="${wall}" stroke="${trim}" stroke-width="1.5"/>
        <!-- Clear wraparound corner & flank glazing -->
        <polygon points="84,64 256,52 256,90 84,90" fill="${winDim}"/>
        ${finSvg}
        <!-- Horizontal brise-soleil shelves -->
        <line x1="84" y1="76" x2="256" y2="66" stroke="#d8dde2" stroke-width="2"/>
      `;
    } else if (id === 'M18') {
      // University Place ("The Tin Can"): Windowless ribbed silver zinc drum over clear circular glass plinth + brick rear wings
      hero = `
        <!-- Terracotta brick rear wings -->
        <rect x="64" y="54" width="70" height="64" fill="${wall2}"/>
        <rect x="210" y="64" width="62" height="54" fill="${wall2}"/>
        <!-- Clear circular glass 1F plinth -->
        <rect x="114" y="96" width="112" height="22" fill="${winCol}" stroke="#2b333c" stroke-width="1"/>
        <!-- Iconic WINDOWLESS ribbed pewter-silver drum -->
        <rect x="108" y="42" width="124" height="54" rx="4" fill="${wall}" stroke="${trim}" stroke-width="1.4"/>
        <line x1="108" y1="60" x2="232" y2="60" stroke="rgba(0,0,0,0.18)" stroke-width="1.2"/>
        <line x1="108" y1="78" x2="232" y2="78" stroke="rgba(0,0,0,0.18)" stroke-width="1.2"/>
        <rect x="118" y="42" width="18" height="54" fill="rgba(255,255,255,0.14)"/>
      `;
    } else if (id === 'M08') {
      // Nancy Rothwell Building (MECD): Matte charcoal vertical fin slab + open black steel pergola + double-height glass base
      let finLines = '';
      for (let x = 66; x <= 274; x += 6) finLines += `<line x1="${x}" y1="54" x2="${x}" y2="96" stroke="#181b20" stroke-width="1.6"/>`;
      hero = `
        <!-- Open black steel space-frame pergola on roof -->
        <line x1="82" y1="36" x2="258" y2="36" stroke="#1f2329" stroke-width="3"/>
        <line x1="82" y1="42" x2="258" y2="42" stroke="#1f2329" stroke-width="1.5"/>
        <line x1="94" y1="36" x2="94" y2="54" stroke="#1f2329" stroke-width="2.5"/>
        <line x1="146" y1="36" x2="146" y2="54" stroke="#1f2329" stroke-width="2.5"/>
        <line x1="198" y1="36" x2="198" y2="54" stroke="#1f2329" stroke-width="2.5"/>
        <line x1="248" y1="36" x2="248" y2="54" stroke="#1f2329" stroke-width="2.5"/>
        <!-- Main charcoal-black ribbed slab -->
        <rect x="62" y="54" width="216" height="44" fill="${wall}"/>
        <rect x="66" y="64" width="208" height="10" fill="${winCol}" opacity="0.72"/>
        <rect x="66" y="80" width="208" height="10" fill="${winDim}" opacity="0.72"/>
        ${finLines}
        <!-- Tall recessed clear glazed double-height colonnade -->
        <rect x="70" y="98" width="200" height="20" fill="${winCol}"/>
        <!-- Subtle UoM purple roof sign accent -->
        <rect x="234" y="48" width="26" height="5" rx="1" fill="#7c3aed"/>
      `;
    } else if (id === 'M69') {
      // NGI: Jet-black faceted prism + crisp horizontal glass cutouts + diagonally sloping pale silver roof veil!
      hero = `
        <!-- Diagonally sloping pale silver-grey roof plant veil + exhaust stacks -->
        <polygon points="88,52 246,30 246,52" fill="${wall2}"/>
        <rect x="208" y="22" width="7" height="16" fill="#9ea6b0"/>
        <rect x="222" y="20" width="7" height="18" fill="#9ea6b0"/>
        <!-- Jet-black perforated steel main box -->
        <rect x="82" y="52" width="176" height="66" fill="${wall}" stroke="#343b46" stroke-width="1"/>
        <!-- Crisp horizontal glass ribbon cutouts -->
        <rect x="88" y="64" width="136" height="11" fill="${winCol}"/>
        <rect x="110" y="84" width="142" height="10" fill="${winDim}"/>
        <rect x="82" y="100" width="110" height="18" fill="${winCol}"/>
      `;
    } else if (id === 'M12') {
      // AMBS: Front cantilevered glass box with purple/magenta/amber/orange vertical fins + red-brick rear tower & drum!
      const fins = ['#7e22ce', '#c026d3', '#ea580c', '#d97706', '#9333ea', '#e11d48'];
      const finSvg = fins.map((fc, i) => `<rect x="${76 + i * 20}" y="66" width="3.5" height="36" fill="${fc}"/>`).join('');
      hero = `
        <!-- 8-10F red-brick rear tower + cylindrical rooftop drum -->
        <rect x="192" y="34" width="66" height="84" fill="${wall}"/>
        <rect x="210" y="22" width="30" height="14" rx="3" fill="${wall}"/>
        <rect x="200" y="44" width="50" height="7" fill="${winDim}"/>
        <rect x="200" y="60" width="50" height="7" fill="${winCol}"/>
        <!-- Front cantilevered dark-framed glass Oxford Rd wing w/ colorful fins -->
        <rect x="68" y="64" width="134" height="40" fill="${winCol}" stroke="#252a32" stroke-width="2"/>
        ${finSvg}
        <rect x="76" y="104" width="120" height="14" fill="#2e3540"/>
      `;
    } else if (id === 'M78') {
      // Royce Hub: 9-storey crisp black-and-white vertical barcode tower on white undercut columns!
      let bars = '';
      for (let i = 0; i < 12; i++) {
        bars += `<rect x="${112 + i * 10}" y="26" width="5.5" height="76" fill="${i % 2 === 0 ? '#e3e6ea' : '#252c36'}"/>`;
      }
      hero = `
        <rect x="108" y="20" width="124" height="8" fill="#525a64"/>
        <rect x="108" y="26" width="124" height="76" fill="#252c36"/>
        ${bars}
        <!-- Undercut double-height glass corner on white columns -->
        <rect x="116" y="102" width="108" height="16" fill="${winCol}"/>
        <rect x="112" y="102" width="5" height="16" fill="#eef1f4"/>
        <rect x="148" y="102" width="5" height="16" fill="#eef1f4"/>
        <rect x="186" y="102" width="5" height="16" fill="#eef1f4"/>
        <rect x="222" y="102" width="5" height="16" fill="#eef1f4"/>
      `;
    } else if (id === 'M27') {
      // Alan Turing: 3 gunmetal-grey metallic cantilevered fingers + silver skeletal roof pergola!
      hero = `
        <!-- Silver skeletal roof pergola -->
        <line x1="72" y1="42" x2="268" y2="42" stroke="#c0c7cf" stroke-width="2.5"/>
        <line x1="88" y1="42" x2="88" y2="56" stroke="#c0c7cf" stroke-width="2"/>
        <line x1="146" y1="42" x2="146" y2="56" stroke="#c0c7cf" stroke-width="2"/>
        <line x1="204" y1="42" x2="204" y2="56" stroke="#c0c7cf" stroke-width="2"/>
        <line x1="254" y1="42" x2="254" y2="56" stroke="#c0c7cf" stroke-width="2"/>
        <!-- 3 gunmetal fingers -->
        <rect x="66" y="56" width="58" height="62" fill="${wall}" stroke="${trim}" stroke-width="1"/>
        <rect x="140" y="52" width="60" height="66" fill="${wall}" stroke="${trim}" stroke-width="1"/>
        <rect x="214" y="56" width="58" height="62" fill="${wall}" stroke="${trim}" stroke-width="1"/>
        <!-- Glazed atrium connectors -->
        <rect x="124" y="64" width="16" height="54" fill="${winCol}"/>
        <rect x="200" y="64" width="14" height="54" fill="${winCol}"/>
        <!-- Horizontal ribbon slits -->
        <rect x="72" y="68" width="46" height="6" fill="${winDim}"/>
        <rect x="72" y="84" width="46" height="6" fill="${winCol}"/>
        <rect x="146" y="66" width="48" height="6" fill="${winCol}"/>
        <rect x="146" y="82" width="48" height="6" fill="${winDim}"/>
        <rect x="220" y="68" width="46" height="6" fill="${winDim}"/>
        <rect x="220" y="84" width="46" height="6" fill="${winCol}"/>
      `;
    } else if (id === 'M80') {
      // Sackville Street Building: Red-orange brick + buff terracotta + Welsh slate + pale-green copper Godlee dome + flat stepped square tower!
      const cop = isNight ? '#446b60' : '#72A696';
      hero = `
        <!-- Steep dark Welsh slate roofs -->
        <polygon points="62,64 170,46 278,64" fill="${roof}"/>
        <!-- Pale-green copper Godlee Observatory cupola -->
        <path d="M158,48 Q170,22 182,48 Z" fill="${cop}"/>
        <!-- Stepped flat-capped corner pavilion tower -->
        <rect x="234" y="36" width="38" height="82" fill="${wall}" stroke="${trim}" stroke-width="1.2"/>
        <rect x="232" y="33" width="42" height="5" fill="${trim}"/>
        <!-- Main Edwardian Baroque facade -->
        <rect x="64" y="64" width="174" height="54" fill="${wall}" stroke="${trim}" stroke-width="1"/>
        <!-- Buff terracotta base & arch -->
        <rect x="64" y="102" width="208" height="16" fill="${trim}"/>
        <path d="M138,118 L138,94 Q150,84 162,94 L162,118 Z" fill="#3a2f2a"/>
        <!-- Calm Edwardian arched windows -->
        <rect x="80" y="74" width="12" height="18" rx="4" fill="${winCol}"/>
        <rect x="104" y="74" width="12" height="18" rx="4" fill="${winDim}"/>
        <rect x="180" y="74" width="12" height="18" rx="4" fill="${winCol}"/>
        <rect x="204" y="74" width="12" height="18" rx="4" fill="${winDim}"/>
      `;
    } else if (id === 'M81') {
      // Renold Building: Off-white precast concrete + solid end walls + piloti podium + concave butterfly shell roof!
      hero = `
        <!-- Concave butterfly concrete shell roof -->
        <path d="M98,28 Q170,40 242,28 L242,35 Q170,45 98,35 Z" fill="${trim}"/>
        <!-- 8F off-white precast concrete slab + solid white end piers -->
        <rect x="104" y="36" width="132" height="62" fill="${wall}" stroke="${trim}" stroke-width="1"/>
        <rect x="122" y="44" width="96" height="8" fill="${winCol}"/>
        <rect x="122" y="60" width="96" height="8" fill="${winDim}"/>
        <rect x="122" y="76" width="96" height="8" fill="${winCol}"/>
        <!-- Wide blank horizontal piloti podium -->
        <rect x="64" y="92" width="212" height="14" fill="${trim}"/>
        <rect x="78" y="106" width="6" height="12" fill="${wall2}"/>
        <rect x="122" y="106" width="6" height="12" fill="${wall2}"/>
        <rect x="168" y="106" width="6" height="12" fill="${wall2}"/>
        <rect x="214" y="106" width="6" height="12" fill="${wall2}"/>
        <rect x="256" y="106" width="6" height="12" fill="${wall2}"/>
      `;
    } else if (id === 'M82') {
      // Manchester Aquatics Centre: Sweeping silver wave roof + parabolic arched glass gable + twin salmon-terracotta pylons!
      hero = `
        <!-- Sweeping silver wave roof -->
        <path d="M62,76 Q135,30 214,48 Q254,58 280,72 L280,82 Q240,66 170,62 Q105,60 62,84 Z" fill="${roof}" stroke="#8a949e" stroke-width="1"/>
        <!-- Parabolic gridded glass gable -->
        <path d="M74,118 L74,80 Q158,42 266,76 L266,118 Z" fill="${winCol}" opacity="0.88"/>
        <!-- Twin salmon-terracotta brick entrance pylons -->
        <rect x="128" y="68" width="14" height="50" fill="${wall2}"/>
        <rect x="196" y="68" width="14" height="50" fill="${wall2}"/>
      `;
    } else if (id === 'M62') {
      // Whitworth Park ("Toblerones"): Ultra-steep 60-degree dark A-frame roofs descending to ground + warm red-brick gables!
      hero = `
        <!-- 3 iconic steep Toblerone A-frame blocks -->
        <polygon points="56,116 96,42 136,116" fill="${roof}"/>
        <polygon points="68,116 96,60 124,116" fill="${wall}"/>
        <polygon points="128,116 170,36 212,116" fill="${roof}"/>
        <polygon points="142,116 170,56 198,116" fill="${wall}"/>
        <polygon points="204,116 244,44 284,116" fill="${roof}"/>
        <polygon points="216,116 244,62 272,116" fill="${wall}"/>
        <rect x="166" y="84" width="8" height="12" fill="${winCol}"/>
        <rect x="92" y="88" width="8" height="12" fill="${winDim}"/>
        <rect x="240" y="88" width="8" height="12" fill="${winCol}"/>
      `;
    } else if (id === 'M59') {
      // Stopford Building: Reddish-brown brick + narrow recessed vertical slits + pale concrete ground colonnade + white ribbed roof fascia!
      let slits = '';
      for (let x = 78; x <= 252; x += 22) {
        slits += `<rect x="${x}" y="58" width="6" height="38" fill="${winCol}"/>`;
      }
      hero = `
        <!-- Continuous pale grey/white ribbed roof plant fascia -->
        <rect x="64" y="42" width="212" height="14" fill="${trim}"/>
        <!-- Monumental dark red-brown brick slab with wide piers & narrow vertical slits -->
        <rect x="64" y="56" width="212" height="44" fill="${wall}"/>
        ${slits}
        <!-- Pale concrete ground colonnade -->
        <rect x="64" y="100" width="212" height="18" fill="${trim}"/>
        <rect x="74" y="104" width="192" height="14" fill="#2d343e"/>
        <rect x="92" y="100" width="6" height="18" fill="${trim}"/>
        <rect x="132" y="100" width="6" height="18" fill="${trim}"/>
        <rect x="172" y="100" width="6" height="18" fill="${trim}"/>
        <rect x="212" y="100" width="6" height="18" fill="${trim}"/>
        <rect x="248" y="100" width="6" height="18" fill="${trim}"/>
      `;
    } else if (id === 'M35') {
      // Schuster Building: Red-brown brick + verdigris green copper fascia + WINDOWLESS octagonal brick drum w/ pyramidal green copper roof!
      const cop = isNight ? '#4b6e64' : '#7BA899';
      hero = `
        <!-- Main brick & verdigris copper lab slab -->
        <rect x="62" y="50" width="144" height="68" fill="${wall}"/>
        <rect x="62" y="46" width="144" height="8" fill="${cop}"/>
        <rect x="76" y="64" width="116" height="10" fill="${winCol}"/>
        <rect x="76" y="84" width="116" height="10" fill="${winDim}"/>
        <!-- Projecting front WINDOWLESS octagonal blind brick drum + green copper pyramid roof -->
        <polygon points="184,66 230,52 276,66" fill="${cop}"/>
        <rect x="188" y="66" width="84" height="52" fill="${wall}" stroke="${wall2}" stroke-width="1"/>
        <rect x="186" y="64" width="88" height="5" fill="${cop}"/>
      `;
    } else if (id === 'M83') {
      // John Rylands Library: Plum-red Penrith sandstone Gothic cathedral + steep slate roof + square lantern tower + corner turrets!
      hero = `
        <polygon points="78,70 170,46 262,70" fill="${roof}"/>
        <rect x="82" y="70" width="176" height="48" fill="${wall}" stroke="${trim}" stroke-width="1"/>
        <!-- Tall square Gothic lantern tower + corner pinnacles -->
        <rect x="184" y="28" width="44" height="90" fill="${wall}" stroke="${trim}" stroke-width="1"/>
        <polygon points="182,28 186,14 190,28" fill="${trim}"/>
        <polygon points="222,28 226,14 230,28" fill="${trim}"/>
        <rect x="96" y="80" width="10" height="24" rx="5" fill="${winCol}"/>
        <rect x="122" y="80" width="10" height="24" rx="5" fill="${winDim}"/>
        <rect x="148" y="80" width="10" height="24" rx="5" fill="${winCol}"/>
      `;
    } else if (id === 'M47') {
      // Samuel Alexander: Red-brick neoclassical wings + pale Portland-stone base + pedimented 6-column temple portico!
      hero = `
        <rect x="64" y="58" width="212" height="60" fill="${wall}"/>
        <rect x="64" y="54" width="212" height="6" fill="${trim}"/>
        <rect x="64" y="96" width="212" height="22" fill="${trim}"/>
        <!-- Pedimented pale-stone temple portico -->
        <polygon points="124,62 170,40 216,62" fill="${trim}" stroke="#b8b0a0" stroke-width="1"/>
        <rect x="128" y="62" width="84" height="56" fill="${isNight ? '#343c4a' : '#d2cab8'}"/>
        <rect x="132" y="64" width="6" height="54" fill="${trim}"/>
        <rect x="148" y="64" width="6" height="54" fill="${trim}"/>
        <rect x="167" y="64" width="6" height="54" fill="${trim}"/>
        <rect x="186" y="64" width="6" height="54" fill="${trim}"/>
        <rect x="202" y="64" width="6" height="54" fill="${trim}"/>
        <rect x="78" y="68" width="10" height="18" fill="${winCol}"/>
        <rect x="100" y="68" width="10" height="18" fill="${winDim}"/>
        <rect x="230" y="68" width="10" height="18" fill="${winCol}"/>
        <rect x="252" y="68" width="10" height="18" fill="${winDim}"/>
      `;
    } else if (id === 'M64') {
      // The Whitworth: 1889 Victorian red brick + slate + white central cupola + MUMA 2015 glass & blind dark brick park wing!
      hero = `
        <polygon points="62,72 128,48 194,72" fill="${roof}"/>
        <!-- White central cupola -->
        <rect x="120" y="34" width="16" height="16" fill="#f0ece2"/>
        <path d="M118,34 Q128,22 138,34 Z" fill="${roof}"/>
        <rect x="66" y="72" width="124" height="46" fill="${wall}"/>
        <rect x="80" y="82" width="10" height="18" rx="3" fill="${winCol}"/>
        <rect x="104" y="82" width="10" height="18" rx="3" fill="${winDim}"/>
        <rect x="150" y="82" width="10" height="18" rx="3" fill="${winCol}"/>
        <!-- MUMA 2015 blind dark brick box + black-steel glass park pavilion -->
        <rect x="190" y="74" width="44" height="44" fill="${wall2}"/>
        <rect x="234" y="80" width="42" height="38" fill="${winCol}" stroke="#22262c" stroke-width="2"/>
      `;
    } else if (id === 'M76') {
      // Hyatt Regency: 19F two-tone stepped tower (charcoal lower 2/3 + warm copper/bronze slatted upper 1/3!)
      hero = `
        <rect x="124" y="18" width="92" height="34" fill="${wall2}"/>
        <rect x="124" y="52" width="92" height="66" fill="${wall}"/>
        <rect x="134" y="26" width="72" height="18" fill="${winDim}" opacity="0.5"/>
        <rect x="134" y="60" width="18" height="48" fill="${winCol}" opacity="0.72"/>
        <rect x="161" y="60" width="18" height="48" fill="${winDim}" opacity="0.72"/>
        <rect x="188" y="60" width="18" height="48" fill="${winCol}" opacity="0.72"/>
      `;
    } else {
      // Restrained Photo-Matched Elevation Driven Directly by verified_98_specs.json!
      const hRatio = clamp((b.h || 14) / 36, 0.34, 0.94);
      const bh = Math.round(44 + hRatio * 48);
      const by = 118 - bh;
      const bw = b.h > 28 ? 148 : 194;
      const bx = Math.round((340 - bw) * 0.5);

      const isPitched = r.shape.includes('pitched') || r.shape.includes('hipped');
      let roofSvg = `<rect x="${bx - 2}" y="${by - 5}" width="${bw + 4}" height="6" fill="${trim}"/>`;
      if (isPitched) {
        roofSvg = `<polygon points="${bx - 5},${by} ${bx + bw * 0.5},${Math.max(14, by - 24)} ${bx + bw + 5},${by}" fill="${roof}"/>`;
      }

      // Calm, restrained window count matching real bay_width_m & wwr (NEVER noisy!)
      const nCols = clamp(Math.round(bw / Math.max(24, (f.bay_width_m || 4.6) * 5.8)), 3, 6);
      const nRows = clamp(Math.round(bh / 22), 2, 4);
      const padX = 14, padY = 12;
      const cellW = (bw - padX * 2) / nCols;
      const cellH = (bh - padY * 2) / nRows;
      const isRib = f.window_style.includes('ribbon') || f.window_style.includes('curtain');
      let winSvg = '';

      if (isRib) {
        const rh = clamp(cellH * clamp(f.wwr * 1.1, 0.28, 0.56), 5, 11);
        for (let rr = 0; rr < nRows; rr++) {
          const wy = by + padY + rr * cellH + (cellH - rh) * 0.5;
          winSvg += `<rect x="${bx + padX}" y="${wy.toFixed(1)}" width="${bw - padX * 2}" height="${rh.toFixed(1)}" rx="1" fill="${rr % 2 === 0 ? winCol : winDim}"/>`;
        }
      } else {
        const ww = clamp(cellW * clamp(Math.sqrt(f.wwr) * 0.78, 0.28, 0.58), 6, 15);
        const wh = clamp(cellH * 0.62, 8, 15);
        for (let rr = 0; rr < nRows; rr++) {
          for (let cc = 0; cc < nCols; cc++) {
            const wx = bx + padX + cc * cellW + (cellW - ww) * 0.5;
            const wy = by + padY + rr * cellH + (cellH - wh) * 0.5;
            const col = ((rr + cc) % 3 === 0) ? winCol : winDim;
            winSvg += `<rect x="${wx.toFixed(1)}" y="${wy.toFixed(1)}" width="${ww.toFixed(1)}" height="${wh.toFixed(1)}" rx="1.2" fill="${col}"/>`;
          }
        }
      }

      hero = `
        ${roofSvg}
        <rect x="${bx}" y="${by}" width="${bw}" height="${bh}" rx="2" fill="${wall}" stroke="${trim}" stroke-width="1.2"/>
        ${winSvg}
        <rect x="${bx + bw * 0.5 - 12}" y="100" width="24" height="18" rx="1.5" fill="${catColor || '#5b1f82'}" opacity="0.82"/>
      `;
    }

    return `<svg viewBox="0 0 340 136" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid slice">
      <defs>
        <linearGradient id="sky_${id}" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="${skyTop}"/>
          <stop offset="100%" stop-color="${skyBot}"/>
        </linearGradient>
      </defs>
      <rect width="340" height="136" fill="url(#sky_${id})"/>
      ${isNight ? '<circle cx="294" cy="24" r="9" fill="#f7e8b2" opacity="0.88"/><circle cx="48" cy="22" r="1.4" fill="#ffffff" opacity="0.7"/><circle cx="88" cy="16" r="1.1" fill="#ffffff" opacity="0.6"/><circle cx="252" cy="18" r="1.2" fill="#ffffff" opacity="0.65"/>' : '<circle cx="294" cy="26" r="13" fill="#fff7d6" opacity="0.85"/>'}
      <!-- Soft distant skyline context -->
      <rect x="8" y="82" width="44" height="36" rx="1" fill="${isNight ? '#212b3f' : '#dad4c8'}" opacity="0.75"/>
      <rect x="288" y="76" width="46" height="42" rx="1" fill="${isNight ? '#212b3f' : '#dad4c8'}" opacity="0.75"/>
      <!-- Campus lawn & Oxford Rd foreground -->
      <rect x="0" y="114" width="340" height="22" fill="${gndCol}"/>
      <rect x="0" y="122" width="340" height="14" fill="${roadCol}"/>
      <!-- Framing campus trees -->
      <circle cx="42" cy="102" r="15" fill="${tree1}"/>
      <circle cx="54" cy="106" r="11" fill="${tree2}"/>
      <circle cx="298" cy="102" r="15" fill="${tree1}"/>
      <circle cx="286" cy="106" r="11" fill="${tree2}"/>
      ${hero}
    </svg>`;
  }

  // ==========================================================================
  // 8. Export window.UOM_GEO and window.UOM_ARCH
  // ==========================================================================
  const UOM_GEO = {
    WALL: SLOT_WALL,
    ROOF: SLOT_ROOF,
    TRIM: SLOT_TRIM,
    ACCENT: SLOT_ACCENT,
    SOLID: SLOT_SOLID,
    DEG,
    RAD,
    createBuckets,
    getBucket,
    addCustomMaterial,
    finalizeBuckets,
    localToWorld,
    pushQuad,
    pushTri,
    ensureCCW,
    polygonArea,
    polygonCentroid,
    insetPolygon,
    orientedFootprintBox,
    pointInRing,
    extrudeVolume,
    addBox,
    addSlopedBox,
    addCylinder,
    addConeSpire,
    addDome,
    addOctagonalTower,
    addGabledRoof,
    addHippedRoof,
    addPyramidalRoof,
    addSkillionRoof,
    addButterflyRoof,
    addCurvedWaveRoof,
    addPolygonPitchedRoof,
    addButtresses,
    addColonnade,
    addFins,
    addPergolaFrame,
    addDormers,
    addChimneys,
    addSatelliteRoofDetails,
    buildOsmPartsDefault,
    buildDefaultVerifiedGeometry,
    getTileDims,
  };

  const UOM_ARCH = {
    init(renderer, opts) {
      const o = opts || {};
      if (o.maxAnisotropy) {
        _maxAnisotropy = o.maxAnisotropy;
      } else if (renderer && renderer.capabilities && typeof renderer.capabilities.getMaxAnisotropy === 'function') {
        _maxAnisotropy = Math.min(16, renderer.capabilities.getMaxAnisotropy() || 8);
      }
      if (o.isNight !== undefined) _isNight = Boolean(o.isNight);
    },
    getSpec,
    buildArchitecturalBuildingGeometry,
    getArchMaterials,
    getZoningMaterials,
    setArchTheme,
    getBuildingTopY,
    makeBannerSVG,
  };

  global.UOM_GEO = UOM_GEO;
  global.UOM_ARCH = UOM_ARCH;
  global.UOM_HERITAGE_MODELS = global.UOM_HERITAGE_MODELS || {};
  global.UOM_MODERN_MODELS = global.UOM_MODERN_MODELS || {};
})(typeof window !== 'undefined' ? window : globalThis);
