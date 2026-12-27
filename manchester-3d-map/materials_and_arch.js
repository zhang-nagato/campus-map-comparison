/* ==========================================================================
   The University of Manchester · Architectural Facade & PBR Material Engine
   512×512 Multi-Map PBR (Diffuse + Bump + Roughness + Night Emissive)
   25 Verified Manchester Archetypes · 16 Window Patterns · 10 Roof Types
   + Zero-Z-Fighting 3D Architectural Massing for All 98 Campus Buildings
   ========================================================================== */
(function (global) {
  'use strict';

  const DEG = Math.PI / 180;
  const RAD = 180 / Math.PI;

  let _maxAnisotropy = 8;
  let _isNight = false;

  // Texture & Material Caches (Zero per-frame allocation, optimal VRAM sharing)
  const _diffuseTexCache = Object.create(null);
  const _structTexCache = Object.create(null); // shared bump + roughness + emissive by (family, pattern)
  const _auxTexCache = Object.create(null);
  const _archMatCache = Object.create(null);
  const _zoningMatCache = Object.create(null);
  const _buildingTopY = Object.create(null);
  const _allWallMats = [];
  const _allAccentMats = [];
  const _patterns = {};

  // Synced verbatim from verified arch_dossier.json (98/98 Manchester buildings + 25 archetypes)
  const EMBEDDED_DOSSIER = {"archetypes":{"waterhouse_sandstone":{"material_family":"ashlar_sandstone","masonry_bond":"coursed_ashlar","weathering":"soot_streaks_high","default_roughness":0.89,"default_metalness":0.02,"glass_roughness":0.2,"glass_metalness":0.12,"night_emissive_hex":"#FFCB7A","night_emissive_strength":0.72},"holy_name_sandstone_gothic":{"material_family":"ashlar_sandstone","masonry_bond":"coursed_ashlar","weathering":"soot_streaks_high","default_roughness":0.9,"default_metalness":0.02,"glass_roughness":0.22,"glass_metalness":0.1,"night_emissive_hex":"#FFB95E","night_emissive_strength":0.65},"rylands_red_sandstone":{"material_family":"red_sandstone","masonry_bond":"coursed_ashlar","weathering":"soot_streaks_high","default_roughness":0.88,"default_metalness":0.02,"glass_roughness":0.18,"glass_metalness":0.14,"night_emissive_hex":"#FFD082","night_emissive_strength":0.78},"accrington_terracotta":{"material_family":"red_brick_terracotta","masonry_bond":"flemish_brick","weathering":"moderate_soot","default_roughness":0.86,"default_metalness":0.03,"glass_roughness":0.18,"glass_metalness":0.12,"night_emissive_hex":"#FFD28A","night_emissive_strength":0.74},"edwardian_white_terracotta":{"material_family":"glazed_terracotta","masonry_bond":"ashlar_terracotta","weathering":"light_urban","default_roughness":0.48,"default_metalness":0.05,"glass_roughness":0.18,"glass_metalness":0.12,"night_emissive_hex":"#FFE0A3","night_emissive_strength":0.68},"neoclassical_brick_portland":{"material_family":"red_brick_stone","masonry_bond":"english_garden_wall","weathering":"light_urban","default_roughness":0.84,"default_metalness":0.02,"glass_roughness":0.18,"glass_metalness":0.12,"night_emissive_hex":"#FFD58E","night_emissive_strength":0.75},"redbrick_georgian_halls":{"material_family":"domestic_red_brick","masonry_bond":"flemish_brick","weathering":"light_urban","default_roughness":0.87,"default_metalness":0.02,"glass_roughness":0.19,"glass_metalness":0.1,"night_emissive_hex":"#FFD38C","night_emissive_strength":0.7},"victorian_buff_stucco":{"material_family":"buff_stucco_brick","masonry_bond":"scored_ashlar","weathering":"light_urban","default_roughness":0.84,"default_metalness":0.02,"glass_roughness":0.19,"glass_metalness":0.1,"night_emissive_hex":"#FFD896","night_emissive_strength":0.68},"mecd_industrial_brick":{"material_family":"industrial_brick_metal","masonry_bond":"stretcher_dark_multi","weathering":"crisp_new","default_roughness":0.74,"default_metalness":0.24,"glass_roughness":0.14,"glass_metalness":0.18,"night_emissive_hex":"#FFF0D0","night_emissive_strength":0.86},"ngi_black_veil":{"material_family":"perforated_black_steel","masonry_bond":"panel_grid","weathering":"crisp_new","default_roughness":0.3,"default_metalness":0.76,"glass_roughness":0.12,"glass_metalness":0.22,"night_emissive_hex":"#9FD5FF","night_emissive_strength":0.95},"masdar_charcoal_cantilever":{"material_family":"dark_metal_glass","masonry_bond":"panel_grid","weathering":"crisp_new","default_roughness":0.38,"default_metalness":0.58,"glass_roughness":0.12,"glass_metalness":0.2,"night_emissive_hex":"#D4EEFF","night_emissive_strength":0.88},"aglc_gold_diagrid":{"material_family":"anodised_diagrid_glass","masonry_bond":"diagrid_lattice","weathering":"crisp_new","default_roughness":0.34,"default_metalness":0.54,"glass_roughness":0.14,"glass_metalness":0.2,"night_emissive_hex":"#FFD680","night_emissive_strength":0.96},"uniplace_zinc_drum":{"material_family":"ribbed_zinc_drum","masonry_bond":"horizontal_standing_seam","weathering":"subtle_metallic","default_roughness":0.36,"default_metalness":0.72,"glass_roughness":0.14,"glass_metalness":0.18,"night_emissive_hex":"#FFE2A8","night_emissive_strength":0.82},"ambs_limestone_glass":{"material_family":"limestone_curtain_wall","masonry_bond":"precast_stone_grid","weathering":"crisp_new","default_roughness":0.62,"default_metalness":0.16,"glass_roughness":0.14,"glass_metalness":0.22,"night_emissive_hex":"#FFE0A6","night_emissive_strength":0.85},"modern_curtain_fins":{"material_family":"curtain_wall_fins","masonry_bond":"unitised_curtain","weathering":"crisp_new","default_roughness":0.26,"default_metalness":0.38,"glass_roughness":0.12,"glass_metalness":0.24,"night_emissive_hex":"#DCEEFF","night_emissive_strength":0.86},"turing_sandstone_louver":{"material_family":"terracotta_sandstone_modern","masonry_bond":"rainscreen_ashlar","weathering":"crisp_new","default_roughness":0.72,"default_metalness":0.08,"glass_roughness":0.15,"glass_metalness":0.18,"night_emissive_hex":"#FFE2AC","night_emissive_strength":0.8},"metallic_mosaic_cladding":{"material_family":"aluminium_mosaic","masonry_bond":"staggered_metal_tiles","weathering":"crisp_new","default_roughness":0.32,"default_metalness":0.66,"glass_roughness":0.14,"glass_metalness":0.2,"night_emissive_hex":"#E2F2FF","night_emissive_strength":0.82},"stopford_brick_concrete":{"material_family":"brutalist_brick_concrete","masonry_bond":"stretcher_brick","weathering":"moderate_soot","default_roughness":0.86,"default_metalness":0.03,"glass_roughness":0.18,"glass_metalness":0.12,"night_emissive_hex":"#FFD694","night_emissive_strength":0.76},"renold_sawtooth":{"material_family":"precast_white_concrete","masonry_bond":"faceted_precast","weathering":"moderate_soot","default_roughness":0.78,"default_metalness":0.04,"glass_roughness":0.16,"glass_metalness":0.16,"night_emissive_hex":"#FFE2AA","night_emissive_strength":0.78},"brutalist_ribbed_concrete":{"material_family":"brutalist_concrete","masonry_bond":"precast_ribbed_grid","weathering":"moderate_soot","default_roughness":0.84,"default_metalness":0.04,"glass_roughness":0.18,"glass_metalness":0.14,"night_emissive_hex":"#FFD99B","night_emissive_strength":0.74},"whitworth_toblerone":{"material_family":"toblerone_brick_slate","masonry_bond":"stretcher_brick","weathering":"moderate_soot","default_roughness":0.86,"default_metalness":0.03,"glass_roughness":0.2,"glass_metalness":0.1,"night_emissive_hex":"#FFD082","night_emissive_strength":0.74},"aquatics_wave_glass":{"material_family":"wave_metal_glass","masonry_bond":"standing_seam_aluminium","weathering":"crisp_new","default_roughness":0.3,"default_metalness":0.68,"glass_roughness":0.12,"glass_metalness":0.22,"night_emissive_hex":"#A8E2FF","night_emissive_strength":0.88},"contemporary_campus_brick":{"material_family":"modern_brick","masonry_bond":"stretcher_crisp","weathering":"crisp_new","default_roughness":0.8,"default_metalness":0.06,"glass_roughness":0.16,"glass_metalness":0.16,"night_emissive_hex":"#FFD894","night_emissive_strength":0.76},"sports_civic_hall":{"material_family":"civic_metal_brick","masonry_bond":"composite_panel_brick","weathering":"light_urban","default_roughness":0.64,"default_metalness":0.26,"glass_roughness":0.16,"glass_metalness":0.16,"night_emissive_hex":"#FFE4B0","night_emissive_strength":0.78},"botanical_glasshouse":{"material_family":"greenhouse_glass","masonry_bond":"glazing_bar_grid","weathering":"crisp_new","default_roughness":0.14,"default_metalness":0.22,"glass_roughness":0.1,"glass_metalness":0.25,"night_emissive_hex":"#FFF2B8","night_emissive_strength":0.75}},"buildings":{"M01":{"facade_type":"contemporary_campus_brick","wall_hex":"#9B5C47","wall_hex2":"#864D3B","trim_hex":"#D2CCC2","window_hex":"#3F5364","mullion_hex":"#3B4047","roof_hex":"#666A70","plinth_hex":"#6E6860","accent_hex":"#B4ABA0","roof_type":"flat_parapet_plant","window_pattern":"brick_punched","roughness":0.84,"metalness":0.04,"special_massing":""},"M02":{"facade_type":"contemporary_campus_brick","wall_hex":"#A85E49","wall_hex2":"#8F4E3B","trim_hex":"#DDD3C2","window_hex":"#455B6E","mullion_hex":"#394049","roof_hex":"#5E646C","plinth_hex":"#857A6D","accent_hex":"#C5BAA8","roof_type":"flat_parapet_plant","window_pattern":"brick_punched","roughness":0.8,"metalness":0.06,"special_massing":""},"M03":{"facade_type":"modern_curtain_fins","wall_hex":"#B8C2CA","wall_hex2":"#8F9AA4","trim_hex":"#D5DCE2","window_hex":"#52718A","mullion_hex":"#3B4652","roof_hex":"#69727B","plinth_hex":"#535B63","accent_hex":"#7D95A8","roof_type":"flat_parapet_plant","window_pattern":"curtain_wall_fins","roughness":0.34,"metalness":0.36,"special_massing":""},"M04":{"facade_type":"brutalist_ribbed_concrete","wall_hex":"#ABA49A","wall_hex2":"#928B80","trim_hex":"#CBC4B8","window_hex":"#3E5060","mullion_hex":"#3A3E44","roof_hex":"#6E6C68","plinth_hex":"#767068","accent_hex":"#857D72","roof_type":"flat_parapet_plant","window_pattern":"horizontal_ribbon_concrete","roughness":0.86,"metalness":0.04,"special_massing":""},"M05":{"facade_type":"masdar_charcoal_cantilever","wall_hex":"#2F343D","wall_hex2":"#242830","trim_hex":"#4A525E","window_hex":"#78A0BC","mullion_hex":"#20242B","roof_hex":"#3A4049","plinth_hex":"#6E94B0","accent_hex":"#92BAD6","roof_type":"flat_parapet_plant","window_pattern":"curtain_wall_fins","roughness":0.36,"metalness":0.56,"special_massing":"masdar_cantilever"},"M06":{"facade_type":"sports_civic_hall","wall_hex":"#A55D4A","wall_hex2":"#7E8790","trim_hex":"#C8CFD6","window_hex":"#4B697E","mullion_hex":"#3B434D","roof_hex":"#6E7882","plinth_hex":"#6A5349","accent_hex":"#9AA5B0","roof_type":"flat_parapet_plant","window_pattern":"curtain_wall_fins","roughness":0.72,"metalness":0.2,"special_massing":""},"M07":{"facade_type":"edwardian_white_terracotta","wall_hex":"#EAE3D4","wall_hex2":"#DDD4C1","trim_hex":"#F5F0E6","window_hex":"#3E4E5E","mullion_hex":"#E2DAC9","roof_hex":"#4B515A","plinth_hex":"#CFC5B2","accent_hex":"#F2ECE0","roof_type":"pitched_slate","window_pattern":"edwardian_baroque_arcade","roughness":0.46,"metalness":0.05,"special_massing":""},"M08":{"facade_type":"mecd_industrial_brick","wall_hex":"#5E3E38","wall_hex2":"#463433","trim_hex":"#2D3138","window_hex":"#5C7991","mullion_hex":"#23272E","roof_hex":"#545C66","plinth_hex":"#66859C","accent_hex":"#8AB0C8","roof_type":"sawtooth_glass","window_pattern":"industrial_tall_bay","roughness":0.7,"metalness":0.28,"special_massing":"mecd_sawtooth"},"M09":{"facade_type":"mecd_industrial_brick","wall_hex":"#64423A","wall_hex2":"#4D3532","trim_hex":"#30343B","window_hex":"#58758C","mullion_hex":"#262A31","roof_hex":"#515963","plinth_hex":"#5B788E","accent_hex":"#84A8C0","roof_type":"sawtooth_glass","window_pattern":"industrial_tall_bay","roughness":0.74,"metalness":0.24,"special_massing":"mecd_workshop_b"},"M10":{"facade_type":"brutalist_ribbed_concrete","wall_hex":"#B7B1A6","wall_hex2":"#9C968C","trim_hex":"#D2CCC2","window_hex":"#475D70","mullion_hex":"#383E46","roof_hex":"#646B73","plinth_hex":"#4D535C","accent_hex":"#707882","roof_type":"flat_parapet_plant","window_pattern":"horizontal_ribbon_concrete","roughness":0.78,"metalness":0.14,"special_massing":""},"M11":{"facade_type":"mecd_industrial_brick","wall_hex":"#5C3D38","wall_hex2":"#4A3230","trim_hex":"#2E3239","window_hex":"#547086","mullion_hex":"#252930","roof_hex":"#535A63","plinth_hex":"#484C52","accent_hex":"#7D9AB0","roof_type":"flat_parapet_plant","window_pattern":"industrial_tall_bay","roughness":0.76,"metalness":0.22,"special_massing":""},"M12":{"facade_type":"ambs_limestone_glass","wall_hex":"#D8CCB6","wall_hex2":"#C5B79E","trim_hex":"#E6DEC9","window_hex":"#526D82","mullion_hex":"#3C352F","roof_hex":"#7C7A75","plinth_hex":"#4C463F","accent_hex":"#8BA4B8","roof_type":"flat_parapet_plant","window_pattern":"limestone_bronze_grid","roughness":0.62,"metalness":0.16,"special_massing":"ambs_limestone_podium"},"M13":{"facade_type":"stopford_brick_concrete","wall_hex":"#925240","wall_hex2":"#7C4535","trim_hex":"#CFC8BC","window_hex":"#405262","mullion_hex":"#393E45","roof_hex":"#6E6A65","plinth_hex":"#7A746C","accent_hex":"#BEB7AA","roof_type":"flat_parapet_plant","window_pattern":"horizontal_ribbon_concrete","roughness":0.86,"metalness":0.03,"special_massing":""},"M14":{"facade_type":"brutalist_ribbed_concrete","wall_hex":"#B5AEA3","wall_hex2":"#9E978C","trim_hex":"#CFC9BE","window_hex":"#3F5060","mullion_hex":"#3B4047","roof_hex":"#6E6D69","plinth_hex":"#7E786F","accent_hex":"#A39B90","roof_type":"flat_parapet_plant","window_pattern":"horizontal_ribbon_concrete","roughness":0.86,"metalness":0.04,"special_massing":""},"M15":{"facade_type":"modern_curtain_fins","wall_hex":"#AEB6BE","wall_hex2":"#939CA6","trim_hex":"#CFD6DC","window_hex":"#516C82","mullion_hex":"#454D56","roof_hex":"#6A7178","plinth_hex":"#5A626A","accent_hex":"#8AA2B6","roof_type":"flat_parapet_plant","window_pattern":"curtain_wall_fins","roughness":0.36,"metalness":0.34,"special_massing":""},"M16":{"facade_type":"brutalist_ribbed_concrete","wall_hex":"#A5A29B","wall_hex2":"#8F8C85","trim_hex":"#C2BEB6","window_hex":"#3B4B5A","mullion_hex":"#333840","roof_hex":"#6A6965","plinth_hex":"#7D7A74","accent_hex":"#928E87","roof_type":"flat_parapet_plant","window_pattern":"horizontal_ribbon_concrete","roughness":0.88,"metalness":0.03,"special_massing":""},"M17":{"facade_type":"modern_curtain_fins","wall_hex":"#C9BFB0","wall_hex2":"#B2A796","trim_hex":"#DED7CB","window_hex":"#56738A","mullion_hex":"#4A525C","roof_hex":"#70757C","plinth_hex":"#66625C","accent_hex":"#8BA4B8","roof_type":"flat_parapet_plant","window_pattern":"curtain_wall_fins","roughness":0.56,"metalness":0.18,"special_massing":""},"M18":{"facade_type":"uniplace_zinc_drum","wall_hex":"#B4BDC4","wall_hex2":"#9AA5AE","trim_hex":"#DFC7AC","window_hex":"#3B5266","mullion_hex":"#5E6973","roof_hex":"#8C969F","plinth_hex":"#DFC7AC","accent_hex":"#C8D0D6","roof_type":"drum_zinc","window_pattern":"zinc_ribbed_band","roughness":0.36,"metalness":0.72,"special_massing":"uni_place_drum"},"M19":{"facade_type":"redbrick_georgian_halls","wall_hex":"#9F4E3E","wall_hex2":"#8A4133","trim_hex":"#E3DAC8","window_hex":"#344452","mullion_hex":"#EFE9DC","roof_hex":"#4A5058","plinth_hex":"#B8AE9E","accent_hex":"#D8CEBC","roof_type":"pitched_slate","window_pattern":"sash_grid","roughness":0.87,"metalness":0.02,"special_massing":""},"M20":{"facade_type":"stopford_brick_concrete","wall_hex":"#8D4E3D","wall_hex2":"#784132","trim_hex":"#C8C0B4","window_hex":"#334352","mullion_hex":"#2B3038","roof_hex":"#64676C","plinth_hex":"#6E4A3E","accent_hex":"#B8B0A4","roof_type":"flat_parapet_plant","window_pattern":"brick_slit_piers","roughness":0.87,"metalness":0.03,"special_massing":"kilburn_brick_piers"},"M21":{"facade_type":"stopford_brick_concrete","wall_hex":"#925241","wall_hex2":"#7D4435","trim_hex":"#CCC4B8","window_hex":"#3A4B5C","mullion_hex":"#323840","roof_hex":"#7D5248","plinth_hex":"#704B40","accent_hex":"#B8AFA2","roof_type":"flat_parapet_plant","window_pattern":"brick_slit_piers","roughness":0.86,"metalness":0.03,"special_massing":""},"M22":{"facade_type":"neoclassical_brick_portland","wall_hex":"#A45342","wall_hex2":"#8E4637","trim_hex":"#E6DFD0","window_hex":"#3E5263","mullion_hex":"#E8E2D4","roof_hex":"#5E636B","plinth_hex":"#D8D0C0","accent_hex":"#EBE5D8","roof_type":"flat_parapet_plant","window_pattern":"sash_grid","roughness":0.84,"metalness":0.02,"special_massing":""},"M23":{"facade_type":"contemporary_campus_brick","wall_hex":"#A25241","wall_hex2":"#8C4536","trim_hex":"#DDD0BC","window_hex":"#4D6A80","mullion_hex":"#66717C","roof_hex":"#525A62","plinth_hex":"#B5BCC4","accent_hex":"#9CA7B2","roof_type":"pitched_slate","window_pattern":"sash_grid","roughness":0.78,"metalness":0.16,"special_massing":""},"M24":{"facade_type":"accrington_terracotta","wall_hex":"#A14C3C","wall_hex2":"#8C4032","trim_hex":"#DFC9A6","window_hex":"#3B4B5A","mullion_hex":"#E2D7C5","roof_hex":"#4A5058","plinth_hex":"#C9B99F","accent_hex":"#D7C09C","roof_type":"pitched_slate","window_pattern":"sash_grid","roughness":0.86,"metalness":0.03,"special_massing":""},"M25":{"facade_type":"waterhouse_sandstone","wall_hex":"#C7B596","wall_hex2":"#B29E7D","trim_hex":"#DDD0B6","window_hex":"#394856","mullion_hex":"#BFA986","roof_hex":"#444A52","plinth_hex":"#9C8B72","accent_hex":"#3E7058","roof_type":"pitched_slate","window_pattern":"gothic_lancet","roughness":0.88,"metalness":0.02,"special_massing":"museum_gothic_purcell"},"M26":{"facade_type":"accrington_terracotta","wall_hex":"#9E4939","wall_hex2":"#883C2E","trim_hex":"#E0C9A4","window_hex":"#394A5A","mullion_hex":"#E4DAC8","roof_hex":"#474D55","plinth_hex":"#C7B69B","accent_hex":"#D9BD94","roof_type":"pitched_slate","window_pattern":"sash_grid","roughness":0.86,"metalness":0.03,"special_massing":""},"M27":{"facade_type":"turing_sandstone_louver","wall_hex":"#C9926A","wall_hex2":"#B47B54","trim_hex":"#DBD1C3","window_hex":"#58768C","mullion_hex":"#4A525C","roof_hex":"#626C75","plinth_hex":"#7D6F62","accent_hex":"#8AA8BD","roof_type":"flat_parapet_plant","window_pattern":"curtain_wall_fins","roughness":0.72,"metalness":0.1,"special_massing":"turing_louvered_atrium"},"M28":{"facade_type":"waterhouse_sandstone","wall_hex":"#C4B192","wall_hex2":"#AE9B7C","trim_hex":"#D8CAB0","window_hex":"#3B4A58","mullion_hex":"#BAA584","roof_hex":"#464C54","plinth_hex":"#9B8A72","accent_hex":"#8B5343","roof_type":"pitched_slate","window_pattern":"gothic_lancet","roughness":0.89,"metalness":0.02,"special_massing":""},"M29":{"facade_type":"waterhouse_sandstone","wall_hex":"#C9B798","wall_hex2":"#B4A180","trim_hex":"#DFD2B8","window_hex":"#374654","mullion_hex":"#C0AB87","roof_hex":"#434951","plinth_hex":"#9A8970","accent_hex":"#5D4B40","roof_type":"pitched_slate","window_pattern":"gothic_lancet","roughness":0.89,"metalness":0.02,"special_massing":"john_owens_gables"},"M30":{"facade_type":"waterhouse_sandstone","wall_hex":"#C6B495","wall_hex2":"#B09D7D","trim_hex":"#DCD0B6","window_hex":"#384755","mullion_hex":"#BDA885","roof_hex":"#444A52","plinth_hex":"#99886F","accent_hex":"#60666E","roof_type":"pitched_slate","window_pattern":"gothic_lancet","roughness":0.89,"metalness":0.02,"special_massing":"beyer_gothic"},"M31":{"facade_type":"waterhouse_sandstone","wall_hex":"#CBB99B","wall_hex2":"#B5A282","trim_hex":"#E2D5BC","window_hex":"#384756","mullion_hex":"#C5B08C","roof_hex":"#424850","plinth_hex":"#9C8B72","accent_hex":"#D4C29E","roof_type":"gothic_spire","window_pattern":"gothic_lancet","roughness":0.88,"metalness":0.02,"special_massing":"whitworth_hall"},"M32":{"facade_type":"waterhouse_sandstone","wall_hex":"#C9B798","wall_hex2":"#B3A080","trim_hex":"#E2D5BC","window_hex":"#384654","mullion_hex":"#C3AE8A","roof_hex":"#41474F","plinth_hex":"#98876E","accent_hex":"#F4E5B8","roof_type":"gothic_spire","window_pattern":"gothic_lancet","roughness":0.88,"metalness":0.03,"special_massing":"whitworth_tower"},"M33":{"facade_type":"brutalist_ribbed_concrete","wall_hex":"#B8ADA0","wall_hex2":"#9E9285","trim_hex":"#D4CCC0","window_hex":"#43586A","mullion_hex":"#474D54","roof_hex":"#696D73","plinth_hex":"#7D746B","accent_hex":"#A4998D","roof_type":"flat_parapet_plant","window_pattern":"horizontal_ribbon_concrete","roughness":0.84,"metalness":0.05,"special_massing":""},"M34":{"facade_type":"brutalist_ribbed_concrete","wall_hex":"#BEB7AB","wall_hex2":"#A69F93","trim_hex":"#D8D2C6","window_hex":"#425769","mullion_hex":"#5E4F41","roof_hex":"#6B6D71","plinth_hex":"#857D72","accent_hex":"#9E8D7B","roof_type":"flat_parapet_plant","window_pattern":"brutalist_ribbed","roughness":0.83,"metalness":0.04,"special_massing":""},"M35":{"facade_type":"brutalist_ribbed_concrete","wall_hex":"#C2BCB0","wall_hex2":"#AAA397","trim_hex":"#DBD5C9","window_hex":"#42586B","mullion_hex":"#3B424A","roof_hex":"#6D7075","plinth_hex":"#888176","accent_hex":"#9FB2C2","roof_type":"flat_parapet_plant","window_pattern":"brutalist_ribbed","roughness":0.83,"metalness":0.05,"special_massing":"schuster_drum"},"M36":{"facade_type":"stopford_brick_concrete","wall_hex":"#9A5B47","wall_hex2":"#844C3A","trim_hex":"#CBBFA9","window_hex":"#3D4F5E","mullion_hex":"#3D352E","roof_hex":"#6E5A4F","plinth_hex":"#764B3E","accent_hex":"#7FA2BC","roof_type":"flat_parapet_plant","window_pattern":"horizontal_ribbon_concrete","roughness":0.84,"metalness":0.05,"special_massing":"main_library_atrium"},"M37":{"facade_type":"victorian_buff_stucco","wall_hex":"#DFD2B4","wall_hex2":"#CEC0A0","trim_hex":"#EDE4CE","window_hex":"#3D4D5C","mullion_hex":"#E5DCCA","roof_hex":"#4E545C","plinth_hex":"#B6A88D","accent_hex":"#D5C6A5","roof_type":"pitched_slate","window_pattern":"sash_grid","roughness":0.85,"metalness":0.02,"special_massing":""},"M38":{"facade_type":"waterhouse_sandstone","wall_hex":"#C8B697","wall_hex2":"#B29F7F","trim_hex":"#DED1B7","window_hex":"#384654","mullion_hex":"#C1AC88","roof_hex":"#434951","plinth_hex":"#9B8A71","accent_hex":"#CFC0A3","roof_type":"pitched_slate","window_pattern":"gothic_lancet","roughness":0.89,"metalness":0.02,"special_massing":"christie_gothic"},"M39":{"facade_type":"brutalist_ribbed_concrete","wall_hex":"#C0BAB0","wall_hex2":"#A8A298","trim_hex":"#D8D3CA","window_hex":"#41576B","mullion_hex":"#39424B","roof_hex":"#72828B","plinth_hex":"#827D75","accent_hex":"#98B8C8","roof_type":"flat_parapet_plant","window_pattern":"brutalist_ribbed","roughness":0.83,"metalness":0.05,"special_massing":""},"M40":{"facade_type":"stopford_brick_concrete","wall_hex":"#9F5D48","wall_hex2":"#8A4E3B","trim_hex":"#D6CEC0","window_hex":"#43596B","mullion_hex":"#464C54","roof_hex":"#666B72","plinth_hex":"#8B8175","accent_hex":"#C4BBA9","roof_type":"flat_parapet_plant","window_pattern":"brick_punched","roughness":0.84,"metalness":0.04,"special_massing":""},"M41":{"facade_type":"brutalist_ribbed_concrete","wall_hex":"#C5BEB2","wall_hex2":"#AEA79B","trim_hex":"#DDD8CE","window_hex":"#43596C","mullion_hex":"#3B434C","roof_hex":"#6C7178","plinth_hex":"#847D74","accent_hex":"#9BAAB8","roof_type":"flat_parapet_plant","window_pattern":"brutalist_ribbed","roughness":0.82,"metalness":0.06,"special_massing":""},"M42":{"facade_type":"stopford_brick_concrete","wall_hex":"#A65A46","wall_hex2":"#8F4C3A","trim_hex":"#DDD4C6","window_hex":"#455A6C","mullion_hex":"#E2DDD4","roof_hex":"#585E66","plinth_hex":"#7D594B","accent_hex":"#C4B9A8","roof_type":"pitched_slate","window_pattern":"brick_punched","roughness":0.85,"metalness":0.02,"special_massing":""},"M43":{"facade_type":"aglc_gold_diagrid","wall_hex":"#C7A65E","wall_hex2":"#AA8844","trim_hex":"#DEC17C","window_hex":"#5D7A91","mullion_hex":"#C9A75E","roof_hex":"#666C74","plinth_hex":"#536E84","accent_hex":"#E3C984","roof_type":"flat_parapet_plant","window_pattern":"diagrid_gold","roughness":0.34,"metalness":0.56,"special_massing":"aglc_gold_diagrid"},"M44":{"facade_type":"stopford_brick_concrete","wall_hex":"#9A5B49","wall_hex2":"#824C3C","trim_hex":"#C6BEB2","window_hex":"#3D4E5E","mullion_hex":"#3C4249","roof_hex":"#666A70","plinth_hex":"#726C64","accent_hex":"#A8A095","roof_type":"flat_parapet_plant","window_pattern":"brick_punched","roughness":0.86,"metalness":0.04,"special_massing":""},"M45":{"facade_type":"brutalist_ribbed_concrete","wall_hex":"#BEB4A6","wall_hex2":"#A79D8E","trim_hex":"#D5CCC0","window_hex":"#415466","mullion_hex":"#3E434B","roof_hex":"#6A6C70","plinth_hex":"#857C70","accent_hex":"#B0A596","roof_type":"flat_parapet_plant","window_pattern":"horizontal_ribbon_concrete","roughness":0.85,"metalness":0.04,"special_massing":""},"M46":{"facade_type":"accrington_terracotta","wall_hex":"#9B483A","wall_hex2":"#853C30","trim_hex":"#D8C7AB","window_hex":"#364554","mullion_hex":"#C9B79A","roof_hex":"#454B53","plinth_hex":"#A9987E","accent_hex":"#C4B193","roof_type":"pitched_slate","window_pattern":"gothic_lancet","roughness":0.87,"metalness":0.02,"special_massing":""},"M47":{"facade_type":"neoclassical_brick_portland","wall_hex":"#A85240","wall_hex2":"#924535","trim_hex":"#E8E1D2","window_hex":"#3E5263","mullion_hex":"#ECE6D8","roof_hex":"#4B525A","plinth_hex":"#DDD5C4","accent_hex":"#7EA3BE","roof_type":"pitched_slate","window_pattern":"neoclassical_colonnade","roughness":0.83,"metalness":0.03,"special_massing":"sam_alex_portico"},"M48":{"facade_type":"brutalist_ribbed_concrete","wall_hex":"#C4BDB2","wall_hex2":"#AAA398","trim_hex":"#DDD7CC","window_hex":"#4A677E","mullion_hex":"#3B434D","roof_hex":"#6E5D52","plinth_hex":"#5E7B91","accent_hex":"#8BAAC2","roof_type":"flat_parapet_plant","window_pattern":"horizontal_ribbon_concrete","roughness":0.78,"metalness":0.1,"special_massing":""},"M49":{"facade_type":"victorian_buff_stucco","wall_hex":"#E6E0D3","wall_hex2":"#D7CFC0","trim_hex":"#F3EFE6","window_hex":"#3B4C5B","mullion_hex":"#ECE7DC","roof_hex":"#4E545C","plinth_hex":"#C2B9A8","accent_hex":"#E0D8C8","roof_type":"pitched_slate","window_pattern":"sash_grid","roughness":0.8,"metalness":0.02,"special_massing":""},"M50":{"facade_type":"accrington_terracotta","wall_hex":"#9E4B3B","wall_hex2":"#873E30","trim_hex":"#D9C6A4","window_hex":"#374654","mullion_hex":"#D5C5A9","roof_hex":"#454B53","plinth_hex":"#B4A38A","accent_hex":"#C9B492","roof_type":"pitched_slate","window_pattern":"gothic_lancet","roughness":0.87,"metalness":0.02,"special_massing":"dover_gothic_gable"},"M51":{"facade_type":"metallic_mosaic_cladding","wall_hex":"#BEC7CE","wall_hex2":"#9FAAB3","trim_hex":"#D8DFE5","window_hex":"#4E6A80","mullion_hex":"#3D4650","roof_hex":"#6D767F","plinth_hex":"#8B5848","accent_hex":"#DCE3E8","roof_type":"flat_parapet_plant","window_pattern":"metallic_mosaic","roughness":0.3,"metalness":0.66,"special_massing":""},"M52":{"facade_type":"accrington_terracotta","wall_hex":"#9C4A3B","wall_hex2":"#863D30","trim_hex":"#DBC8A7","window_hex":"#3B4D5C","mullion_hex":"#DFD4C0","roof_hex":"#464C54","plinth_hex":"#B5A58C","accent_hex":"#7FA0B8","roof_type":"pitched_slate","window_pattern":"gothic_lancet","roughness":0.86,"metalness":0.03,"special_massing":""},"M53":{"facade_type":"brutalist_ribbed_concrete","wall_hex":"#C8BFA8","wall_hex2":"#B2A890","trim_hex":"#DFD8C6","window_hex":"#455B6E","mullion_hex":"#3B4048","roof_hex":"#586068","plinth_hex":"#8B5E4D","accent_hex":"#7D9AB0","roof_type":"sawtooth_glass","window_pattern":"horizontal_ribbon_concrete","roughness":0.8,"metalness":0.08,"special_massing":"avila_sawtooth"},"M54":{"facade_type":"holy_name_sandstone_gothic","wall_hex":"#B4A37C","wall_hex2":"#9E8D68","trim_hex":"#CFC19E","window_hex":"#354454","mullion_hex":"#B8A884","roof_hex":"#41474F","plinth_hex":"#8D7F61","accent_hex":"#C7B58E","roof_type":"gothic_spire","window_pattern":"gothic_lancet","roughness":0.9,"metalness":0.02,"special_massing":"holy_name_spire"},"M55":{"facade_type":"modern_curtain_fins","wall_hex":"#B6C0C9","wall_hex2":"#96A2AE","trim_hex":"#D4DCE3","window_hex":"#54738C","mullion_hex":"#3F4954","roof_hex":"#666F78","plinth_hex":"#68707A","accent_hex":"#86A6BE","roof_type":"flat_parapet_plant","window_pattern":"curtain_wall_fins","roughness":0.34,"metalness":0.38,"special_massing":""},"M56":{"facade_type":"brutalist_ribbed_concrete","wall_hex":"#BDB6A9","wall_hex2":"#A49D90","trim_hex":"#D5CFC3","window_hex":"#43586A","mullion_hex":"#3D434B","roof_hex":"#6C735D","plinth_hex":"#827C72","accent_hex":"#757D66","roof_type":"pyramidal_modern","window_pattern":"horizontal_ribbon_concrete","roughness":0.82,"metalness":0.06,"special_massing":"aqa_octagonal_pyramid"},"M57":{"facade_type":"brutalist_ribbed_concrete","wall_hex":"#BAAEA7","wall_hex2":"#A3968F","trim_hex":"#D1C7C1","window_hex":"#3F5160","mullion_hex":"#363B42","roof_hex":"#686A6E","plinth_hex":"#877C75","accent_hex":"#C4B7B0","roof_type":"flat_parapet_plant","window_pattern":"brutalist_ribbed","roughness":0.87,"metalness":0.03,"special_massing":""},"M58":{"facade_type":"sports_civic_hall","wall_hex":"#9E5142","wall_hex2":"#B4B9BF","trim_hex":"#C8CED4","window_hex":"#467080","mullion_hex":"#39444D","roof_hex":"#D2D6DA","plinth_hex":"#7D4438","accent_hex":"#3D9A9E","roof_type":"flat_parapet_plant","window_pattern":"curtain_wall_fins","roughness":0.7,"metalness":0.22,"special_massing":""},"M59":{"facade_type":"stopford_brick_concrete","wall_hex":"#874F3E","wall_hex2":"#714031","trim_hex":"#D5CFC3","window_hex":"#374857","mullion_hex":"#31363D","roof_hex":"#66676B","plinth_hex":"#6C4438","accent_hex":"#DFD9CE","roof_type":"flat_parapet_plant","window_pattern":"horizontal_ribbon_concrete","roughness":0.87,"metalness":0.03,"special_massing":"stopford_stepped_slabs"},"M60":{"facade_type":"stopford_brick_concrete","wall_hex":"#9B5542","wall_hex2":"#844636","trim_hex":"#CFC7BA","window_hex":"#3F5162","mullion_hex":"#353B42","roof_hex":"#5E636A","plinth_hex":"#6D463B","accent_hex":"#363A40","roof_type":"flat_parapet_plant","window_pattern":"brick_punched","roughness":0.85,"metalness":0.03,"special_massing":""},"M61":{"facade_type":"modern_curtain_fins","wall_hex":"#9CB4BC","wall_hex2":"#7E98A2","trim_hex":"#CFD9DE","window_hex":"#427885","mullion_hex":"#3A545E","roof_hex":"#6B767C","plinth_hex":"#5C6D75","accent_hex":"#45969E","roof_type":"flat_parapet_plant","window_pattern":"curtain_wall_fins","roughness":0.34,"metalness":0.34,"special_massing":""},"M62":{"facade_type":"whitworth_toblerone","wall_hex":"#8F5140","wall_hex2":"#794233","trim_hex":"#C8BFA8","window_hex":"#3A4B5A","mullion_hex":"#D8D2C6","roof_hex":"#3D4148","plinth_hex":"#724336","accent_hex":"#4A4F57","roof_type":"toblerone_aframe","window_pattern":"brick_punched","roughness":0.86,"metalness":0.03,"special_massing":"whitworth_toblerone"},"M63":{"facade_type":"victorian_buff_stucco","wall_hex":"#E3D9C3","wall_hex2":"#D3C7AE","trim_hex":"#F1EAD9","window_hex":"#394A59","mullion_hex":"#EFE9DC","roof_hex":"#4E545C","plinth_hex":"#C2B69E","accent_hex":"#DCD1BA","roof_type":"pitched_slate","window_pattern":"sash_grid","roughness":0.82,"metalness":0.02,"special_massing":""},"M64":{"facade_type":"accrington_terracotta","wall_hex":"#A64B3A","wall_hex2":"#8F3F30","trim_hex":"#E2C8A0","window_hex":"#4C6A7E","mullion_hex":"#C8D3DC","roof_hex":"#464C54","plinth_hex":"#C5B59B","accent_hex":"#BBD0DC","roof_type":"pitched_slate","window_pattern":"edwardian_baroque_arcade","roughness":0.82,"metalness":0.08,"special_massing":"whitworth_muma_wings"},"M65":{"facade_type":"modern_curtain_fins","wall_hex":"#DCE0E3","wall_hex2":"#A35645","trim_hex":"#ECEFF2","window_hex":"#4E7882","mullion_hex":"#3B4A52","roof_hex":"#6A727A","plinth_hex":"#8C4C3E","accent_hex":"#3E9B6E","roof_type":"flat_parapet_plant","window_pattern":"curtain_wall_fins","roughness":0.42,"metalness":0.28,"special_massing":""},"M66":{"facade_type":"stopford_brick_concrete","wall_hex":"#9E5241","wall_hex2":"#884536","trim_hex":"#DDD2C0","window_hex":"#3E5060","mullion_hex":"#424850","roof_hex":"#5E636B","plinth_hex":"#7D483B","accent_hex":"#C9BEA9","roof_type":"flat_parapet_plant","window_pattern":"brick_punched","roughness":0.85,"metalness":0.03,"special_massing":""},"M67":{"facade_type":"brutalist_ribbed_concrete","wall_hex":"#B6AFA4","wall_hex2":"#9C604E","trim_hex":"#D2CBC0","window_hex":"#476074","mullion_hex":"#3E4650","roof_hex":"#696E75","plinth_hex":"#7D766D","accent_hex":"#8AA2B4","roof_type":"flat_parapet_plant","window_pattern":"horizontal_ribbon_concrete","roughness":0.78,"metalness":0.08,"special_massing":""},"M68":{"facade_type":"mecd_industrial_brick","wall_hex":"#764B3E","wall_hex2":"#5D3B31","trim_hex":"#4B525B","window_hex":"#547288","mullion_hex":"#353C44","roof_hex":"#5B626B","plinth_hex":"#5C443C","accent_hex":"#859FB2","roof_type":"flat_parapet_plant","window_pattern":"industrial_tall_bay","roughness":0.76,"metalness":0.2,"special_massing":""},"M69":{"facade_type":"ngi_black_veil","wall_hex":"#1B1E24","wall_hex2":"#13161B","trim_hex":"#2E343E","window_hex":"#A8CCE6","mullion_hex":"#181C22","roof_hex":"#2A3038","plinth_hex":"#252B33","accent_hex":"#BFE0FA","roof_type":"flat_parapet_plant","window_pattern":"perforated_black_veil","roughness":0.28,"metalness":0.78,"special_massing":"ngi_black_veil"},"M70":{"facade_type":"accrington_terracotta","wall_hex":"#994C3C","wall_hex2":"#833F31","trim_hex":"#D4C3A5","window_hex":"#3B4B59","mullion_hex":"#D8CEBC","roof_hex":"#4B5159","plinth_hex":"#9E8D78","accent_hex":"#C2B194","roof_type":"pitched_slate","window_pattern":"sash_grid","roughness":0.87,"metalness":0.02,"special_massing":""},"M71":{"facade_type":"contemporary_campus_brick","wall_hex":"#A25842","wall_hex2":"#8D4A36","trim_hex":"#D6CCC0","window_hex":"#4C667C","mullion_hex":"#3E454E","roof_hex":"#626870","plinth_hex":"#6B5D53","accent_hex":"#8CA2B4","roof_type":"flat_parapet_plant","window_pattern":"horizontal_ribbon_concrete","roughness":0.8,"metalness":0.06,"special_massing":""},"M72":{"facade_type":"contemporary_campus_brick","wall_hex":"#A65A44","wall_hex2":"#8E4B38","trim_hex":"#D4CBC0","window_hex":"#4C687E","mullion_hex":"#3B424B","roof_hex":"#5E656E","plinth_hex":"#625B54","accent_hex":"#92A8BA","roof_type":"flat_parapet_plant","window_pattern":"brick_punched","roughness":0.79,"metalness":0.08,"special_massing":""},"M73":{"facade_type":"contemporary_campus_brick","wall_hex":"#B46A4F","wall_hex2":"#9A573F","trim_hex":"#DCD3C6","window_hex":"#486074","mullion_hex":"#3D434C","roof_hex":"#5E646C","plinth_hex":"#70665E","accent_hex":"#7D8790","roof_type":"flat_parapet_plant","window_pattern":"brick_punched","roughness":0.8,"metalness":0.06,"special_massing":""},"M74":{"facade_type":"contemporary_campus_brick","wall_hex":"#AE654D","wall_hex2":"#95543E","trim_hex":"#DAD2C7","window_hex":"#496175","mullion_hex":"#3C424B","roof_hex":"#5C626A","plinth_hex":"#6C645C","accent_hex":"#8B959F","roof_type":"flat_parapet_plant","window_pattern":"brick_punched","roughness":0.8,"metalness":0.07,"special_massing":""},"M75":{"facade_type":"modern_curtain_fins","wall_hex":"#C5CCD2","wall_hex2":"#A7B0B8","trim_hex":"#DCE2E7","window_hex":"#517087","mullion_hex":"#434C56","roof_hex":"#6E757C","plinth_hex":"#8E5A4C","accent_hex":"#8CA9BE","roof_type":"flat_parapet_plant","window_pattern":"curtain_wall_fins","roughness":0.44,"metalness":0.24,"special_massing":""},"M76":{"facade_type":"ambs_limestone_glass","wall_hex":"#D9CEB8","wall_hex2":"#C4B79E","trim_hex":"#E7DFCD","window_hex":"#526E84","mullion_hex":"#3D3731","roof_hex":"#72767C","plinth_hex":"#4D4740","accent_hex":"#8CA6BA","roof_type":"flat_parapet_plant","window_pattern":"limestone_bronze_grid","roughness":0.56,"metalness":0.18,"special_massing":"hyatt_stepped_tower"},"M77":{"facade_type":"ambs_limestone_glass","wall_hex":"#DACFB9","wall_hex2":"#C6B9A0","trim_hex":"#E8E0CE","window_hex":"#536E84","mullion_hex":"#3C3630","roof_hex":"#76797E","plinth_hex":"#4B453E","accent_hex":"#8BA4B8","roof_type":"flat_parapet_plant","window_pattern":"limestone_bronze_grid","roughness":0.6,"metalness":0.16,"special_massing":"ambs_limestone_podium"},"M78":{"facade_type":"modern_curtain_fins","wall_hex":"#C2CBD2","wall_hex2":"#A4B0BA","trim_hex":"#DCE2E7","window_hex":"#5E7E97","mullion_hex":"#CFD6DC","roof_hex":"#6D767F","plinth_hex":"#58768C","accent_hex":"#D9CEB8","roof_type":"flat_parapet_plant","window_pattern":"curtain_wall_fins","roughness":0.24,"metalness":0.44,"special_massing":"royce_fin_tower"},"M79":{"facade_type":"contemporary_campus_brick","wall_hex":"#A65341","wall_hex2":"#904434","trim_hex":"#DDD3C2","window_hex":"#537188","mullion_hex":"#3B434C","roof_hex":"#5B626A","plinth_hex":"#C9BEAC","accent_hex":"#85A3BA","roof_type":"flat_parapet_plant","window_pattern":"curtain_wall_fins","roughness":0.72,"metalness":0.14,"special_massing":""},"M80":{"facade_type":"accrington_terracotta","wall_hex":"#A34535","wall_hex2":"#8C392B","trim_hex":"#E3C99F","window_hex":"#374756","mullion_hex":"#E8DEC9","roof_hex":"#454C54","plinth_hex":"#D5BC94","accent_hex":"#4C8C77","roof_type":"copper_dome_palace","window_pattern":"edwardian_baroque_arcade","roughness":0.84,"metalness":0.04,"special_massing":"sackville_palace"},"M81":{"facade_type":"renold_sawtooth","wall_hex":"#DDD9CE","wall_hex2":"#C8C3B7","trim_hex":"#ECE8DE","window_hex":"#4C667C","mullion_hex":"#444C54","roof_hex":"#6E7278","plinth_hex":"#8F8A80","accent_hex":"#92B0C6","roof_type":"flat_parapet_plant","window_pattern":"sawtooth_concrete","roughness":0.78,"metalness":0.05,"special_massing":"renold_sawtooth_concrete"},"M82":{"facade_type":"aquatics_wave_glass","wall_hex":"#BFC8D1","wall_hex2":"#A3B0BC","trim_hex":"#D8E0E8","window_hex":"#5C85A2","mullion_hex":"#4B5966","roof_hex":"#CFD8E0","plinth_hex":"#6B747E","accent_hex":"#DCE5EC","roof_type":"curved_wave","window_pattern":"curtain_wall_fins","roughness":0.28,"metalness":0.68,"special_massing":"aquatics_wave"},"M83":{"facade_type":"rylands_red_sandstone","wall_hex":"#8F4F40","wall_hex2":"#773E31","trim_hex":"#A96654","window_hex":"#354352","mullion_hex":"#9C5B4B","roof_hex":"#4B5056","plinth_hex":"#6B382D","accent_hex":"#C2806C","roof_type":"gothic_spire","window_pattern":"gothic_lancet","roughness":0.88,"metalness":0.02,"special_massing":"rylands_gothic"},"M84":{"facade_type":"sports_civic_hall","wall_hex":"#A55A47","wall_hex2":"#8C959E","trim_hex":"#CFD5DC","window_hex":"#4C6A80","mullion_hex":"#3D4650","roof_hex":"#6E7780","plinth_hex":"#7D483A","accent_hex":"#9EA9B4","roof_type":"flat_parapet_plant","window_pattern":"curtain_wall_fins","roughness":0.7,"metalness":0.22,"special_massing":""},"VP01":{"facade_type":"redbrick_georgian_halls","wall_hex":"#A24D3C","wall_hex2":"#8D4132","trim_hex":"#E3D6BE","window_hex":"#3A4B5A","mullion_hex":"#ECE5D6","roof_hex":"#52635D","plinth_hex":"#B5A58E","accent_hex":"#D8B994","roof_type":"pitched_slate","window_pattern":"sash_grid","roughness":0.87,"metalness":0.02,"special_massing":""},"VP02":{"facade_type":"redbrick_georgian_halls","wall_hex":"#9E4A3A","wall_hex2":"#893E30","trim_hex":"#DECBB0","window_hex":"#394A59","mullion_hex":"#E8DFCE","roof_hex":"#4B525A","plinth_hex":"#B2A18A","accent_hex":"#CEB898","roof_type":"pitched_slate","window_pattern":"sash_grid","roughness":0.87,"metalness":0.02,"special_massing":""},"VP03":{"facade_type":"redbrick_georgian_halls","wall_hex":"#9D4C3C","wall_hex2":"#873F31","trim_hex":"#DFD1B8","window_hex":"#3A4A59","mullion_hex":"#EAE3D4","roof_hex":"#4A5058","plinth_hex":"#B4A48E","accent_hex":"#D2BEA0","roof_type":"pitched_slate","window_pattern":"sash_grid","roughness":0.87,"metalness":0.02,"special_massing":""},"VP04":{"facade_type":"contemporary_campus_brick","wall_hex":"#B56D52","wall_hex2":"#9C5B42","trim_hex":"#DED5C8","window_hex":"#455B6E","mullion_hex":"#EAE5DC","roof_hex":"#545A62","plinth_hex":"#7D584B","accent_hex":"#C8BEB0","roof_type":"pitched_slate","window_pattern":"brick_punched","roughness":0.82,"metalness":0.04,"special_massing":""},"VP05":{"facade_type":"contemporary_campus_brick","wall_hex":"#AC5E48","wall_hex2":"#944E3B","trim_hex":"#DDD3C4","window_hex":"#445A6C","mullion_hex":"#E5DFD4","roof_hex":"#525860","plinth_hex":"#7A5447","accent_hex":"#C6BCAE","roof_type":"pitched_slate","window_pattern":"brick_punched","roughness":0.83,"metalness":0.04,"special_massing":""},"FF01":{"facade_type":"redbrick_georgian_halls","wall_hex":"#A64E3D","wall_hex2":"#8F4132","trim_hex":"#E6DBC6","window_hex":"#3A4B5A","mullion_hex":"#F0EAE0","roof_hex":"#4A5258","plinth_hex":"#C7B8A0","accent_hex":"#DDD0B8","roof_type":"pitched_slate","window_pattern":"sash_grid","roughness":0.86,"metalness":0.02,"special_massing":""},"FF02":{"facade_type":"contemporary_campus_brick","wall_hex":"#B66F54","wall_hex2":"#9D5C43","trim_hex":"#DFD6C8","window_hex":"#465D70","mullion_hex":"#3E454E","roof_hex":"#565D66","plinth_hex":"#7E5D4E","accent_hex":"#C5BCAE","roof_type":"pitched_slate","window_pattern":"brick_punched","roughness":0.82,"metalness":0.05,"special_massing":""},"FF03":{"facade_type":"contemporary_campus_brick","wall_hex":"#DDD0B6","wall_hex2":"#C9BA9D","trim_hex":"#ECE3D0","window_hex":"#496378","mullion_hex":"#343940","roof_hex":"#4A5058","plinth_hex":"#474C54","accent_hex":"#373D45","roof_type":"flat_parapet_plant","window_pattern":"brick_punched","roughness":0.78,"metalness":0.08,"special_massing":""},"FF04":{"facade_type":"contemporary_campus_brick","wall_hex":"#BD7A5A","wall_hex2":"#A36649","trim_hex":"#E2D9CA","window_hex":"#475E72","mullion_hex":"#424952","roof_hex":"#585F68","plinth_hex":"#856251","accent_hex":"#C8C0B2","roof_type":"pitched_slate","window_pattern":"brick_punched","roughness":0.82,"metalness":0.04,"special_massing":""},"FF05":{"facade_type":"stopford_brick_concrete","wall_hex":"#A35845","wall_hex2":"#8C4A39","trim_hex":"#DDD3C2","window_hex":"#3E5162","mullion_hex":"#E8E2D6","roof_hex":"#4E555E","plinth_hex":"#9A8E7E","accent_hex":"#CFC5B4","roof_type":"pitched_slate","window_pattern":"sash_grid","roughness":0.86,"metalness":0.02,"special_massing":""},"FF06":{"facade_type":"stopford_brick_concrete","wall_hex":"#965442","wall_hex2":"#804636","trim_hex":"#CEC6B9","window_hex":"#3E5060","mullion_hex":"#3E434A","roof_hex":"#62666C","plinth_hex":"#755245","accent_hex":"#B8B0A3","roof_type":"flat_parapet_plant","window_pattern":"brick_punched","roughness":0.87,"metalness":0.03,"special_massing":""},"FF07":{"facade_type":"stopford_brick_concrete","wall_hex":"#9B5846","wall_hex2":"#84493A","trim_hex":"#D2C9BC","window_hex":"#455B6E","mullion_hex":"#393F46","roof_hex":"#5E636A","plinth_hex":"#724F43","accent_hex":"#C2B8A9","roof_type":"flat_parapet_plant","window_pattern":"horizontal_ribbon_concrete","roughness":0.85,"metalness":0.04,"special_massing":""},"FF08":{"facade_type":"sports_civic_hall","wall_hex":"#A65C47","wall_hex2":"#8F4E3B","trim_hex":"#DDD3C2","window_hex":"#4A667A","mullion_hex":"#424952","roof_hex":"#525A62","plinth_hex":"#7D5446","accent_hex":"#B48B62","roof_type":"pitched_slate","window_pattern":"brick_punched","roughness":0.8,"metalness":0.08,"special_massing":""},"FF09":{"facade_type":"botanical_glasshouse","wall_hex":"#B6D6E2","wall_hex2":"#9CC3D2","trim_hex":"#E6ECEB","window_hex":"#A4CCD9","mullion_hex":"#E2EAE8","roof_hex":"#C4E0EA","plinth_hex":"#9F5A48","accent_hex":"#6BA37C","roof_type":"glass_greenhouse","window_pattern":"curtain_wall_fins","roughness":0.16,"metalness":0.22,"special_massing":"firs_greenhouses"}}};

  // --------------------------------------------------------------------------
  // Color, PRNG & Fast Procedural Grain Patterns
  // --------------------------------------------------------------------------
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

  function hexToRgb(hex) {
    const clean = String(hex || '#888888').replace('#', '');
    const full = clean.length === 3
      ? clean[0] + clean[0] + clean[1] + clean[1] + clean[2] + clean[2]
      : clean.padEnd(6, '8');
    const n = parseInt(full.slice(0, 6), 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }

  function rgbToHex(r, g, b) {
    const c = (v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0');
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

  function quantizeHexKey(hex, step) {
    const [r, g, b] = hexToRgb(hex);
    const q = (v) => Math.round(v / step) * step;
    return q(r) + ',' + q(g) + ',' + q(b);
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

  function getGrainPattern(ctx, kind) {
    if (_patterns[kind]) return _patterns[kind];
    const sz = 64;
    const cv = document.createElement('canvas');
    cv.width = cv.height = sz;
    const g = cv.getContext('2d');
    const rng = makeRng('grain_' + kind);
    if (kind === 'metal') {
      for (let y = 0; y < sz; y++) {
        const v = rng() > 0.5 ? 255 : 0;
        g.fillStyle = `rgba(${v},${v},${v},${(0.02 + rng() * 0.045).toFixed(3)})`;
        g.fillRect(0, y, sz, 1);
      }
    } else {
      const strength = kind === 'concrete' ? 0.09 : (kind === 'stone' ? 0.07 : 0.055);
      for (let i = 0; i < 420; i++) {
        const x = rng() * sz, y = rng() * sz;
        const w = 1 + rng() * (kind === 'stone' ? 3 : 2);
        const h = 1 + rng() * 2;
        const v = rng() > 0.48 ? 255 : 0;
        g.fillStyle = `rgba(${v},${v},${v},${(rng() * strength).toFixed(3)})`;
        g.fillRect(x, y, w, h);
      }
    }
    _patterns[kind] = ctx.createPattern(cv, 'repeat');
    return _patterns[kind];
  }

  // --------------------------------------------------------------------------
  // Verified Architectural Profile Resolver (98/98 Buildings)
  // --------------------------------------------------------------------------
  function getDossier() {
    if (global.__UOM_ARCH_DOSSIER__ && global.__UOM_ARCH_DOSSIER__.buildings) {
      return global.__UOM_ARCH_DOSSIER__;
    }
    return EMBEDDED_DOSSIER;
  }

  function resolveProfile(b) {
    const dos = getDossier();
    const rec = (dos.buildings && b && dos.buildings[b.id]) || null;
    const ft = (rec && rec.facade_type) || 'contemporary_campus_brick';
    const archDef = (dos.archetypes && dos.archetypes[ft]) || {
      material_family: 'modern_brick',
      masonry_bond: 'stretcher_crisp',
      weathering: 'light_urban',
      default_roughness: 0.84,
      default_metalness: 0.05,
      glass_roughness: 0.16,
      glass_metalness: 0.14,
      night_emissive_hex: '#FFD894',
      night_emissive_strength: 0.78,
    };

    const p = Object.assign({
      facade_type: ft,
      wall_hex: '#A56248',
      wall_hex2: '#8B4F39',
      trim_hex: '#D6CBB8',
      window_hex: '#2F4354',
      mullion_hex: '#4A4E54',
      roof_hex: '#7A7874',
      plinth_hex: '#8C7A68',
      accent_hex: '#84A8C0',
      roof_type: 'flat_parapet_plant',
      window_pattern: 'brick_punched',
      roughness: archDef.default_roughness,
      metalness: archDef.default_metalness,
      special_massing: null,
    }, rec || {});

    p.material_family = archDef.material_family;
    p.masonry_bond = archDef.masonry_bond;
    p.weathering = archDef.weathering;
    p.glass_roughness = archDef.glass_roughness || 0.16;
    p.night_emissive_hex = archDef.night_emissive_hex || '#FFD894';
    p.night_emissive_strength = archDef.night_emissive_strength || 0.80;
    if (!p.wall_hex2) p.wall_hex2 = shadeHex(p.wall_hex, -18);
    if (!p.plinth_hex) p.plinth_hex = shadeHex(p.trim_hex || p.wall_hex, -16);
    return p;
  }

  // --------------------------------------------------------------------------
  // 512×512 PBR Multi-Map Facade Generator (Diffuse + Bump + Roughness + Emissive)
  // --------------------------------------------------------------------------
  function drawMasonrySubstrate(ctx, bctx, rctx, W, H, p, rng) {
    const fam = p.material_family || '';
    const isBrick = fam.includes('brick') && fam !== 'buff_stucco_brick';
    const isSandstone = fam === 'ashlar_sandstone' || fam === 'red_sandstone' || fam === 'limestone_curtain_wall';
    const isGlazedTerra = fam === 'glazed_terracotta';
    const isStucco = fam === 'buff_stucco_brick';
    const isConcrete = fam.includes('concrete');
    const isRainscreen = fam === 'terracotta_sandstone_modern';

    ctx.fillStyle = p.wall_hex;
    ctx.fillRect(0, 0, W, H);
    if (bctx) { bctx.fillStyle = '#b4b4b4'; bctx.fillRect(0, 0, W, H); }
    const baseRByte = Math.round(Math.max(0.22, Math.min(0.95, p.roughness || 0.86)) * 255);
    if (rctx) { rctx.fillStyle = `rgb(${baseRByte},${baseRByte},${baseRByte})`; rctx.fillRect(0, 0, W, H); }

    if (isBrick) {
      // Authentic Manchester brickwork: 32 courses × 16 stretchers with realistic tonal variation & mortar relief
      const rows = 32, cols = 16;
      const bh = H / rows, bw = W / cols;
      const isDarkIndustrial = p.facade_type === 'mecd_industrial_brick';
      const isCreamBrick = hexToRgb(p.wall_hex)[0] > 195 && hexToRgb(p.wall_hex)[1] > 180;
      const mortarCol = isDarkIndustrial ? '#352e2b' : (isCreamBrick ? '#bfb49f' : '#cfc5b5');

      ctx.fillStyle = mortarCol;
      ctx.fillRect(0, 0, W, H);
      if (bctx) { bctx.fillStyle = '#525252'; bctx.fillRect(0, 0, W, H); }
      if (rctx) { rctx.fillStyle = 'rgb(242,242,242)'; rctx.fillRect(0, 0, W, H); }

      for (let r = 0; r < rows; r++) {
        const offset = (r % 2) * (bw * 0.5);
        for (let c = -1; c <= cols; c++) {
          const x = c * bw + offset, y = r * bh;
          const t = rng();
          let col = mixHex(p.wall_hex, p.wall_hex2, t);
          if (rng() < 0.10) col = shadeHex(col, isDarkIndustrial ? -18 : -22); // dark clinker / water-struck accent brick
          else if (rng() < 0.10) col = shadeHex(col, 15);
          ctx.fillStyle = col;
          ctx.fillRect(x + 1, y + 1, bw - 2, bh - 2);

          if (bctx) {
            const bv = Math.round(166 + rng() * 36);
            bctx.fillStyle = `rgb(${bv},${bv},${bv})`;
            bctx.fillRect(x + 1, y + 1, bw - 2, bh - 2);
          }
          if (rctx) {
            const rv = Math.round(224 + rng() * 20);
            rctx.fillStyle = `rgb(${rv},${rv},${rv})`;
            rctx.fillRect(x + 1, y + 1, bw - 2, bh - 2);
          }
        }
      }
      ctx.fillStyle = getGrainPattern(ctx, 'brick');
      ctx.fillRect(0, 0, W, H);
    } else if (isSandstone || isGlazedTerra || isStucco) {
      // Coursed Darley Dale / Warwick / Penrith ashlar sandstone OR glazed white terracotta OR scored stucco
      const courses = isGlazedTerra ? 12 : 16;
      const ch = H / courses;
      const mortarCol = isGlazedTerra ? '#c9c1b2' : shadeHex(p.wall_hex2, -30);
      ctx.fillStyle = mortarCol;
      ctx.fillRect(0, 0, W, H);
      if (bctx) { bctx.fillStyle = '#5c5c5c'; bctx.fillRect(0, 0, W, H); }

      for (let r = 0; r < courses; r++) {
        const y = r * ch;
        let x = (r % 2) * -28;
        while (x < W) {
          const bw = (isGlazedTerra ? 56 : 44) + Math.floor(rng() * 32);
          const col = shadeHex(mixHex(p.wall_hex, p.wall_hex2, rng()), (rng() - 0.5) * (isGlazedTerra ? 8 : 16));
          ctx.fillStyle = col;
          ctx.fillRect(x + 1, y + 1, bw - 2, ch - 2);
          ctx.fillStyle = isGlazedTerra ? 'rgba(255,255,255,0.22)' : 'rgba(255,255,255,0.08)';
          ctx.fillRect(x + 1, y + 1, bw - 2, 2);

          if (bctx) {
            const bv = Math.round(172 + rng() * 30);
            bctx.fillStyle = `rgb(${bv},${bv},${bv})`;
            bctx.fillRect(x + 1, y + 1, bw - 2, ch - 2);
          }
          if (rctx) {
            const rv = isGlazedTerra ? Math.round(115 + rng() * 24) : Math.round(218 + rng() * 22);
            rctx.fillStyle = `rgb(${rv},${rv},${rv})`;
            rctx.fillRect(x + 1, y + 1, bw - 2, ch - 2);
          }
          x += bw;
        }
      }
      if (!isGlazedTerra) {
        ctx.fillStyle = getGrainPattern(ctx, 'stone');
        ctx.fillRect(0, 0, W, H);
      }
      // Authentic Manchester soot/rain weathering darkening near top stringcourses on Victorian Gothic stone
      if (p.weathering === 'soot_streaks_high') {
        for (let r = 0; r < 4; r++) {
          const y0 = r * 128;
          const sg = ctx.createLinearGradient(0, y0, 0, y0 + 28);
          sg.addColorStop(0, 'rgba(22,19,16,0.22)');
          sg.addColorStop(1, 'rgba(22,19,16,0)');
          ctx.fillStyle = sg;
          ctx.fillRect(0, y0, W, 28);
        }
      }
    } else if (isConcrete) {
      // 1960s/70s British Brutalist ribbed / bush-hammered precast concrete
      ctx.fillStyle = p.wall_hex;
      ctx.fillRect(0, 0, W, H);
      for (let x = 0; x < W; x += 6) {
        ctx.fillStyle = 'rgba(0,0,0,0.08)';
        ctx.fillRect(x, 0, 2, H);
        ctx.fillStyle = 'rgba(255,255,255,0.06)';
        ctx.fillRect(x + 2, 0, 1.5, H);
        if (bctx) {
          bctx.fillStyle = '#787878'; bctx.fillRect(x, 0, 2, H);
          bctx.fillStyle = '#d4d4d4'; bctx.fillRect(x + 2, 0, 4, H);
        }
      }
      for (let x = 0; x < W; x += 64) {
        ctx.fillStyle = 'rgba(0,0,0,0.20)';
        ctx.fillRect(x, 0, 2, H);
        if (bctx) { bctx.fillStyle = '#3c3c3c'; bctx.fillRect(x, 0, 2, H); }
      }
      ctx.fillStyle = getGrainPattern(ctx, 'concrete');
      ctx.fillRect(0, 0, W, H);
      if (rctx) { rctx.fillStyle = 'rgb(228,228,228)'; rctx.fillRect(0, 0, W, H); }
    } else if (isRainscreen) {
      // Modern ochre-sandstone / terracotta rainscreen panels with crisp shadow-gap joints (Alan Turing)
      const rows = 20, cols = 10;
      const th = H / rows, tw = W / cols;
      ctx.fillStyle = shadeHex(p.wall_hex2, -40);
      ctx.fillRect(0, 0, W, H);
      if (bctx) { bctx.fillStyle = '#484848'; bctx.fillRect(0, 0, W, H); }
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const x = c * tw, y = r * th;
          ctx.fillStyle = mixHex(p.wall_hex, p.wall_hex2, rng() * 0.75);
          ctx.fillRect(x + 1.5, y + 1.5, tw - 3, th - 3);
          ctx.fillStyle = 'rgba(255,255,255,0.09)';
          ctx.fillRect(x + 1.5, y + 1.5, tw - 3, 2);
          if (bctx) { bctx.fillStyle = '#cccccc'; bctx.fillRect(x + 1.5, y + 1.5, tw - 3, th - 3); }
          if (rctx) { rctx.fillStyle = 'rgb(186,186,186)'; rctx.fillRect(x + 1.5, y + 1.5, tw - 3, th - 3); }
        }
      }
    } else {
      // Modern metal / curtain wall substrate
      ctx.fillStyle = p.wall_hex;
      ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = getGrainPattern(ctx, 'metal');
      ctx.fillRect(0, 0, W, H);
    }
  }

  function drawDeepWindow(ctx, bctx, rctx, ectx, x, y, w, h, p, rng, opts) {
    const arched = opts && opts.arched;
    const pointed = opts && opts.pointed;
    const mullionCols = (opts && opts.mullionCols) || 2;
    const mullionRows = (opts && opts.mullionRows) || 2;
    const litProb = (opts && opts.litProb) !== undefined ? opts.litProb : 0.44;
    const glassRoughByte = Math.round(Math.max(0.11, Math.min(0.24, p.glass_roughness || 0.16)) * 255);

    const clipPath = (targetCtx, inset) => {
      const ix = x + inset, iy = y + inset, iw = Math.max(2, w - inset * 2), ih = Math.max(2, h - inset * 2);
      targetCtx.beginPath();
      if (pointed) {
        const springY = iy + Math.min(ih * 0.36, iw * 0.62);
        targetCtx.moveTo(ix, iy + ih);
        targetCtx.lineTo(ix, springY);
        targetCtx.quadraticCurveTo(ix + iw * 0.12, iy + (springY - iy) * 0.25, ix + iw * 0.5, iy);
        targetCtx.quadraticCurveTo(ix + iw * 0.88, iy + (springY - iy) * 0.25, ix + iw, springY);
        targetCtx.lineTo(ix + iw, iy + ih);
      } else if (arched) {
        const rad = Math.min(iw * 0.5, ih * 0.38);
        targetCtx.moveTo(ix, iy + ih);
        targetCtx.lineTo(ix, iy + rad);
        targetCtx.quadraticCurveTo(ix, iy, ix + iw * 0.5, iy);
        targetCtx.quadraticCurveTo(ix + iw, iy, ix + iw, iy + rad);
        targetCtx.lineTo(ix + iw, iy + ih);
      } else {
        targetCtx.rect(ix, iy, iw, ih);
      }
      targetCtx.closePath();
    };

    // Optional stone / terracotta reveal surround
    if (opts && opts.surroundCol) {
      ctx.save();
      ctx.strokeStyle = opts.surroundCol;
      ctx.lineWidth = 4.5;
      clipPath(ctx, -2);
      ctx.stroke();
      ctx.restore();
      if (bctx) {
        bctx.save();
        bctx.strokeStyle = '#ececec';
        bctx.lineWidth = 5;
        clipPath(bctx, -2);
        bctx.stroke();
        bctx.restore();
      }
    }

    // Layered interior depth + sky reflection gradient behind glass
    ctx.save();
    clipPath(ctx, 0);
    ctx.clip();

    const glassGrad = ctx.createLinearGradient(x, y, x, y + h);
    glassGrad.addColorStop(0, shadeHex(p.window_hex, 14));
    glassGrad.addColorStop(0.55, p.window_hex);
    glassGrad.addColorStop(1, shadeHex(p.window_hex, -26));
    ctx.fillStyle = glassGrad;
    ctx.fillRect(x, y, w, h);

    // Interior room ceiling/blinds/furniture silhouette
    const blindLevel = rng() < 0.44 ? 0.20 + rng() * 0.36 : 0.0;
    ctx.fillStyle = 'rgba(228,218,200,0.11)';
    ctx.fillRect(x + 2, y + h * 0.16, w - 4, h * 0.32);
    if (blindLevel > 0) {
      ctx.fillStyle = 'rgba(220,214,202,0.22)';
      ctx.fillRect(x + 2, y + 2, w - 4, h * blindLevel);
      ctx.fillStyle = 'rgba(0,0,0,0.14)';
      for (let by = y + 4; by < y + h * blindLevel; by += 4) ctx.fillRect(x + 2, by, w - 4, 1);
    }
    ctx.fillStyle = 'rgba(10,16,24,0.28)';
    ctx.fillRect(x + 2, y + h * 0.72, w - 4, h * 0.28);

    // Diagonal sky reflection glint
    const refl = ctx.createLinearGradient(x, y, x + w * 0.9, y + h * 0.85);
    refl.addColorStop(0, 'rgba(216,236,254,0.30)');
    refl.addColorStop(0.45, 'rgba(195,220,245,0.10)');
    refl.addColorStop(1, 'rgba(255,255,255,0.0)');
    ctx.fillStyle = refl;
    ctx.beginPath();
    ctx.moveTo(x, y); ctx.lineTo(x + w * 0.78, y);
    ctx.lineTo(x + w * 0.24, y + h); ctx.lineTo(x, y + h);
    ctx.closePath();
    ctx.fill();

    // Recessed lintel & jamb AO shadow
    ctx.fillStyle = 'rgba(6,10,16,0.50)';
    ctx.fillRect(x, y, w, Math.min(7, h * 0.13));
    ctx.fillStyle = 'rgba(6,10,16,0.28)';
    ctx.fillRect(x, y, 3.5, h);
    ctx.fillRect(x + w - 2.5, y, 2.5, h);

    // Gothic trefoil tracery circle inside pointed arch spandrel
    if (pointed && w > 18) {
      ctx.strokeStyle = p.mullion_hex;
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.arc(x + w * 0.5, y + w * 0.30, w * 0.16, 0, Math.PI * 2);
      ctx.stroke();
    }

    // Crisp mullions & transoms
    ctx.fillStyle = p.mullion_hex;
    const mW = w > 28 ? 2.2 : 1.6;
    for (let mc = 1; mc < mullionCols; mc++) {
      ctx.fillRect(x + (w * mc) / mullionCols - mW * 0.5, y + (pointed ? w * 0.38 : 0), mW, h);
    }
    for (let mr = 1; mr < mullionRows; mr++) {
      ctx.fillRect(x, y + (h * mr) / mullionRows - mW * 0.5, w, mW);
    }
    ctx.restore();

    if (bctx) {
      bctx.save();
      clipPath(bctx, 0);
      bctx.fillStyle = '#1e1e1e';
      bctx.fill();
      bctx.clip();
      bctx.fillStyle = '#9c9c9c';
      for (let mc = 1; mc < mullionCols; mc++) bctx.fillRect(x + (w * mc) / mullionCols - 1, y, 2, h);
      for (let mr = 1; mr < mullionRows; mr++) bctx.fillRect(x, y + (h * mr) / mullionRows - 1, w, 2);
      bctx.restore();
    }

    if (rctx) {
      rctx.save();
      clipPath(rctx, 1);
      rctx.fillStyle = `rgb(${glassRoughByte},${glassRoughByte},${glassRoughByte})`;
      rctx.fill();
      rctx.clip();
      rctx.fillStyle = 'rgb(165,165,165)';
      for (let mc = 1; mc < mullionCols; mc++) rctx.fillRect(x + (w * mc) / mullionCols - 1, y, 2, h);
      for (let mr = 1; mr < mullionRows; mr++) rctx.fillRect(x, y + (h * mr) / mullionRows - 1, w, 2);
      rctx.restore();
    }

    if (ectx && rng() < litProb) {
      ectx.save();
      clipPath(ectx, 2);
      ectx.clip();
      const baseEm = p.night_emissive_hex || '#FFDC96';
      const litCol = rng() < 0.5 ? baseEm : shadeHex(baseEm, 16);
      const eGrad = ectx.createLinearGradient(x, y, x, y + h);
      eGrad.addColorStop(0, shadeHex(litCol, -24));
      eGrad.addColorStop(0.5, litCol);
      eGrad.addColorStop(1, shadeHex(litCol, -36));
      ectx.fillStyle = eGrad;
      ectx.fillRect(x, y, w, h);

      if (blindLevel > 0.16) {
        ectx.fillStyle = 'rgba(0,0,0,0.52)';
        ectx.fillRect(x, y, w, h * blindLevel);
      }
      ectx.fillStyle = '#000000';
      for (let mc = 1; mc < mullionCols; mc++) ectx.fillRect(x + (w * mc) / mullionCols - 1.2, y, 2.4, h);
      for (let mr = 1; mr < mullionRows; mr++) ectx.fillRect(x, y + (h * mr) / mullionRows - 1.2, w, 2.4);
      ectx.restore();
    }

    if (!(opts && opts.noSill)) {
      const sillCol = p.trim_hex || '#d8cebe';
      ctx.fillStyle = shadeHex(sillCol, 14);
      ctx.fillRect(x - 3, y + h, w + 6, 4);
      ctx.fillStyle = 'rgba(0,0,0,0.34)';
      ctx.fillRect(x - 3, y + h + 4, w + 6, 3.5);
      const streakG = ctx.createLinearGradient(x, y + h + 6, x, y + h + 22);
      streakG.addColorStop(0, 'rgba(20,18,16,0.16)');
      streakG.addColorStop(1, 'rgba(20,18,16,0)');
      ctx.fillStyle = streakG;
      ctx.fillRect(x - 2, y + h + 6, 6, 16);
      ctx.fillRect(x + w - 4, y + h + 6, 6, 16);
      if (bctx) { bctx.fillStyle = '#ffffff'; bctx.fillRect(x - 3, y + h, w + 6, 4.5); }
      if (rctx) { rctx.fillStyle = 'rgb(200,200,200)'; rctx.fillRect(x - 3, y + h, w + 6, 4.5); }
    }
  }

  function paintFacadeCanvases(ctx, bctx, rctx, ectx, p, seedKey) {
    const W = 512, H = 512;
    if (ectx) { ectx.fillStyle = '#000000'; ectx.fillRect(0, 0, W, H); }
    const rng = makeRng(seedKey);
    const pat = p.window_pattern || 'brick_punched';
    const ft = p.facade_type || '';
    const rows = 4, rowH = H / rows;

    // 1. NGI Jet-Black Perforated Stainless-Steel Veil (M69)
    if (pat === 'perforated_black_veil' || ft === 'ngi_black_veil') {
      ctx.fillStyle = p.wall_hex || '#1B1E24';
      ctx.fillRect(0, 0, W, H);
      if (bctx) { bctx.fillStyle = '#bababa'; bctx.fillRect(0, 0, W, H); }
      if (rctx) { rctx.fillStyle = 'rgb(112,112,112)'; rctx.fillRect(0, 0, W, H); }

      for (let r = 0; r < 4; r++) {
        const y0 = r * rowH;
        ctx.fillStyle = 'rgba(150,196,228,0.18)';
        ctx.fillRect(0, y0 + 20, W, rowH - 34);
        if (rctx) { rctx.fillStyle = 'rgb(64,64,64)'; rctx.fillRect(0, y0 + 20, W, rowH - 34); }
      }
      for (let y = 0; y < H; y += 64) {
        ctx.fillStyle = '#0d1014'; ctx.fillRect(0, y, W, 3);
        ctx.fillStyle = 'rgba(255,255,255,0.09)'; ctx.fillRect(0, y + 3, W, 1);
        if (bctx) { bctx.fillStyle = '#3c3c3c'; bctx.fillRect(0, y, W, 3); }
      }
      for (let x = 0; x < W; x += 64) {
        ctx.fillStyle = '#0d1014'; ctx.fillRect(x, 0, 2.5, H);
        if (bctx) { bctx.fillStyle = '#404040'; bctx.fillRect(x, 0, 2.5, H); }
      }
      // Laser-perforated hexagonal graphene formula density waves revealing luminous icy-blue inner glass!
      for (let gy = 6; gy < H; gy += 8) {
        const inBand = (gy % rowH) > 18 && (gy % rowH) < (rowH - 16);
        for (let gx = 6; gx < W; gx += 8) {
          const wave = Math.sin(gx * 0.045 + gy * 0.028) * 0.5 + 0.5;
          const rad = inBand ? (1.25 + wave * 1.45) : (0.7 + wave * 0.65);
          ctx.fillStyle = inBand
            ? `rgba(186,224,250,${(0.28 + wave * 0.36).toFixed(2)})`
            : 'rgba(65,78,94,0.34)';
          ctx.beginPath(); ctx.arc(gx, gy, rad, 0, Math.PI * 2); ctx.fill();
          if (bctx) { bctx.fillStyle = '#363636'; bctx.fillRect(gx - 1, gy - 1, 2, 2); }
          if (ectx && inBand && wave > 0.22) {
            ectx.fillStyle = `rgba(186,228,255,${(0.38 + wave * 0.48).toFixed(2)})`;
            ectx.beginPath(); ectx.arc(gx, gy, rad + 0.4, 0, Math.PI * 2); ectx.fill();
          }
        }
      }
      return;
    }

    // 2. Alan Gilbert Learning Commons: Champagne-Gold Anodised Diagrid Lattice (M43)
    if (pat === 'diagrid_gold' || ft === 'aglc_gold_diagrid') {
      ctx.fillStyle = p.window_hex || '#2E4354';
      ctx.fillRect(0, 0, W, H);
      if (bctx) { bctx.fillStyle = '#242424'; bctx.fillRect(0, 0, W, H); }
      if (rctx) { rctx.fillStyle = 'rgb(38,38,38)'; rctx.fillRect(0, 0, W, H); }

      const cols = 8, colW = W / cols;
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        ctx.fillStyle = '#243442'; ctx.fillRect(0, y0, W, 16);
        if (rctx) { rctx.fillStyle = 'rgb(88,88,88)'; rctx.fillRect(0, y0, W, 16); }
        for (let c = 0; c < cols; c++) {
          drawDeepWindow(ctx, bctx, rctx, ectx, c * colW + 2, y0 + 16, colW - 4, rowH - 18, p, rng, {
            mullionCols: 2, mullionRows: 2, litProb: 0.62, noSill: true
          });
        }
      }
      const gold = p.wall_hex || '#C7A65E';
      const step = 128;
      const drawDiag = (tCtx, col, width, ox, oy) => {
        if (!tCtx) return;
        tCtx.strokeStyle = col; tCtx.lineWidth = width; tCtx.lineCap = 'square';
        for (let k = -H; k <= W + H; k += step) {
          tCtx.beginPath(); tCtx.moveTo(k + ox, oy); tCtx.lineTo(k + H + ox, H + oy); tCtx.stroke();
          tCtx.beginPath(); tCtx.moveTo(k + ox, oy); tCtx.lineTo(k - H + ox, H + oy); tCtx.stroke();
        }
      };
      drawDiag(ctx, 'rgba(10,16,24,0.48)', 17, 4, 5);
      drawDiag(ctx, gold, 13.5, 0, 0);
      drawDiag(ctx, shadeHex(gold, 38), 3.5, -3, -3);
      drawDiag(ctx, shadeHex(gold, -38), 2.5, 4.5, 4.5);

      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        ctx.fillStyle = shadeHex(gold, -8); ctx.fillRect(0, y0, W, 9);
        ctx.fillStyle = shadeHex(gold, 32); ctx.fillRect(0, y0, W, 2.5);
        if (bctx) { bctx.fillStyle = '#f0f0f0'; bctx.fillRect(0, y0, W, 9); }
        if (rctx) { rctx.fillStyle = 'rgb(86,86,86)'; rctx.fillRect(0, y0, W, 9); }
        if (ectx) { ectx.fillStyle = '#000000'; ectx.fillRect(0, y0, W, 9); }
      }
      drawDiag(bctx, '#ffffff', 14, 0, 0);
      drawDiag(rctx, 'rgb(82,82,82)', 14, 0, 0);
      drawDiag(ectx, '#000000', 14, 0, 0);
      return;
    }

    // 3. University Place ("The Tin Can"): Brushed Pewter-Silver Horizontally-Ribbed Zinc Drum (M18)
    if (pat === 'zinc_ribbed_band' || ft === 'uniplace_zinc_drum') {
      const zinc = p.wall_hex || '#B4BDC4';
      ctx.fillStyle = zinc;
      ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = getGrainPattern(ctx, 'metal');
      ctx.fillRect(0, 0, W, H);
      if (bctx) { bctx.fillStyle = '#c4c4c4'; bctx.fillRect(0, 0, W, H); }
      if (rctx) { rctx.fillStyle = 'rgb(92,92,92)'; rctx.fillRect(0, 0, W, H); }

      for (let y = 0; y < H; y += 16) {
        ctx.fillStyle = rng() > 0.5 ? shadeHex(zinc, 8) : shadeHex(zinc, -8);
        ctx.fillRect(0, y + 2, W, 13);
        ctx.fillStyle = 'rgba(255,255,255,0.26)';
        ctx.fillRect(0, y + 2, W, 2);
        ctx.fillStyle = 'rgba(24,32,40,0.36)';
        ctx.fillRect(0, y, W, 2.2);
        if (bctx) {
          bctx.fillStyle = '#484848'; bctx.fillRect(0, y, W, 2.5);
          bctx.fillStyle = '#ebebeb'; bctx.fillRect(0, y + 2.5, W, 4);
        }
      }
      for (let x = 0; x < W; x += 64) {
        ctx.fillStyle = 'rgba(20,28,36,0.22)'; ctx.fillRect(x, 0, 1.5, H);
        if (bctx) { bctx.fillStyle = '#606060'; bctx.fillRect(x, 0, 1.5, H); }
      }
      for (let r = 0; r < rows; r++) {
        const wy = r * rowH + 34, wh = 44;
        for (let c = 0; c < 8; c++) {
          drawDeepWindow(ctx, bctx, rctx, ectx, c * 64 + 1, wy, 62, wh, p, rng, {
            mullionCols: 2, mullionRows: 1, litProb: 0.44, noSill: true
          });
        }
        ctx.fillStyle = '#5e6872';
        ctx.fillRect(0, wy - 3, W, 3);
        ctx.fillRect(0, wy + wh, W, 3.5);
        if (bctx) {
          bctx.fillStyle = '#ffffff';
          bctx.fillRect(0, wy - 3, W, 3);
          bctx.fillRect(0, wy + wh, W, 3.5);
        }
      }
      return;
    }

    // 4. Michael Smith Building: ~7,500 Shimmering Staggered Silver/Champagne Anodised Aluminium Patchwork Tiles (M51)
    if (pat === 'metallic_mosaic' || ft === 'metallic_mosaic_cladding') {
      const tileColors = [
        p.wall_hex || '#BEC7CE',
        p.wall_hex2 || '#9CA7B0',
        p.trim_hex || '#DCE2E7',
        '#CFD6DC',
        '#B2BDC7',
      ];
      ctx.fillStyle = '#4e565e';
      ctx.fillRect(0, 0, W, H);
      if (bctx) { bctx.fillStyle = '#4a4a4a'; bctx.fillRect(0, 0, W, H); }
      if (rctx) { rctx.fillStyle = 'rgb(88,88,88)'; rctx.fillRect(0, 0, W, H); }

      const tRows = 24, tCols = 16;
      const th = H / tRows, tw = W / tCols;
      for (let r = 0; r < tRows; r++) {
        const off = (r % 2) * (tw * 0.5);
        for (let c = -1; c <= tCols; c++) {
          const x = c * tw + off, y = r * th;
          const idx = Math.floor(rng() * tileColors.length);
          ctx.fillStyle = tileColors[idx];
          ctx.fillRect(x + 1, y + 1, tw - 2, th - 2);
          ctx.fillStyle = 'rgba(255,255,255,0.22)';
          ctx.fillRect(x + 1, y + 1, tw - 2, 2);
          if (bctx) {
            const bv = Math.round(165 + rng() * 65);
            bctx.fillStyle = `rgb(${bv},${bv},${bv})`;
            bctx.fillRect(x + 1, y + 1, tw - 2, th - 2);
          }
          if (rctx) {
            // Mix of mirror-polished (0.18) and etched satin (0.44) anodised tiles!
            const rv = Math.round(48 + rng() * 68);
            rctx.fillStyle = `rgb(${rv},${rv},${rv})`;
            rctx.fillRect(x + 1, y + 1, tw - 2, th - 2);
          }
        }
      }
      ctx.fillStyle = getGrainPattern(ctx, 'metal');
      ctx.fillRect(0, 0, W, H);
      // Crisp recessed horizontal lab glazing ribbons cutting through the shimmering patchwork
      for (let r = 0; r < rows; r++) {
        const wy = r * rowH + 38, wh = 48;
        for (let c = 0; c < 8; c++) {
          drawDeepWindow(ctx, bctx, rctx, ectx, c * 64 + 1, wy, 62, wh, p, rng, {
            mullionCols: 2, mullionRows: 1, litProb: 0.48, noSill: true
          });
        }
      }
      return;
    }

    // 5. All Masonry, Brutalist, Industrial Brick & Curtain-Wall Substrates + 12 Remaining Window Patterns
    drawMasonrySubstrate(ctx, bctx, rctx, W, H, p, rng);

    if (pat === 'gothic_lancet') {
      const cols = 6, colW = W / cols;
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        ctx.fillStyle = shadeHex(p.trim_hex, 12); ctx.fillRect(0, y0, W, 9);
        ctx.fillStyle = 'rgba(0,0,0,0.26)'; ctx.fillRect(0, y0 + 9, W, 4);
        if (bctx) { bctx.fillStyle = '#ffffff'; bctx.fillRect(0, y0, W, 9); }
        if (rctx) { rctx.fillStyle = 'rgb(218,218,218)'; rctx.fillRect(0, y0, W, 9); }
        for (let c = 0; c < cols; c++) {
          const x0 = c * colW;
          drawDeepWindow(ctx, bctx, rctx, ectx, x0 + 14, y0 + 22, colW - 28, rowH - 36, p, rng, {
            pointed: true, mullionCols: 2, mullionRows: 3, litProb: 0.36, surroundCol: p.trim_hex
          });
        }
      }
    } else if (pat === 'edwardian_baroque_arcade') {
      // M80 Sackville St, M64 Whitworth Gallery, M07 Oddfellows Hall
      const cols = 6, colW = W / cols;
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        ctx.fillStyle = p.trim_hex; ctx.fillRect(0, y0, W, 14);
        ctx.fillStyle = shadeHex(p.trim_hex, 18); ctx.fillRect(0, y0, W, 3);
        ctx.fillStyle = 'rgba(0,0,0,0.24)'; ctx.fillRect(0, y0 + 14, W, 4);
        if (bctx) { bctx.fillStyle = '#f8f8f8'; bctx.fillRect(0, y0, W, 14); }
        if (rctx) { rctx.fillStyle = 'rgb(186,186,186)'; rctx.fillRect(0, y0, W, 14); }
        for (let c = 0; c < cols; c++) {
          const x0 = c * colW;
          if (c % 2 === 0) {
            ctx.fillStyle = p.trim_hex; ctx.fillRect(x0 - 4, y0 + 14, 8, rowH - 14);
            if (bctx) { bctx.fillStyle = '#e5e5e5'; bctx.fillRect(x0 - 4, y0 + 14, 8, rowH - 14); }
          }
          drawDeepWindow(ctx, bctx, rctx, ectx, x0 + 14, y0 + 24, colW - 28, rowH - 38, p, rng, {
            arched: (r === 0 || r === 3), mullionCols: 2, mullionRows: 3, litProb: 0.38, surroundCol: p.trim_hex
          });
          // Carved terracotta keystone!
          ctx.fillStyle = shadeHex(p.trim_hex, 16);
          ctx.fillRect(x0 + colW * 0.5 - 5, y0 + 17, 10, 9);
          if (bctx) { bctx.fillStyle = '#ffffff'; bctx.fillRect(x0 + colW * 0.5 - 5, y0 + 17, 10, 9); }
        }
      }
    } else if (pat === 'neoclassical_colonnade') {
      // M47 Samuel Alexander & M22 Dental Hospital: Red brick + rhythmic Portland limestone classical pilasters + crisp sash bays!
      const cols = 6, colW = W / cols;
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        ctx.fillStyle = p.trim_hex; ctx.fillRect(0, y0, W, 11);
        ctx.fillStyle = 'rgba(0,0,0,0.22)'; ctx.fillRect(0, y0 + 11, W, 3.5);
        if (bctx) { bctx.fillStyle = '#f5f5f5'; bctx.fillRect(0, y0, W, 11); }
        for (let c = 0; c < cols; c++) {
          const x0 = c * colW;
          // Portland limestone pilaster strips framing bays
          ctx.fillStyle = p.trim_hex;
          ctx.fillRect(x0 - 5, y0 + 11, 10, rowH - 11);
          ctx.fillStyle = 'rgba(0,0,0,0.12)';
          ctx.fillRect(x0 + 5, y0 + 11, 2.5, rowH - 11);
          if (bctx) { bctx.fillStyle = '#ededed'; bctx.fillRect(x0 - 5, y0 + 11, 10, rowH - 11); }

          drawDeepWindow(ctx, bctx, rctx, ectx, x0 + 14, y0 + 24, colW - 28, rowH - 38, p, rng, {
            mullionCols: 2, mullionRows: 3, litProb: 0.42
          });
        }
      }
    } else if (pat === 'sash_grid') {
      const cols = 6, colW = W / cols;
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        ctx.fillStyle = p.trim_hex; ctx.fillRect(0, y0, W, 8);
        ctx.fillStyle = 'rgba(0,0,0,0.18)'; ctx.fillRect(0, y0 + 8, W, 3);
        if (bctx) { bctx.fillStyle = '#efefef'; bctx.fillRect(0, y0, W, 8); }
        for (let c = 0; c < cols; c++) {
          const x0 = c * colW;
          ctx.fillStyle = p.trim_hex;
          ctx.fillRect(x0 + 11, y0 + 18, colW - 22, 8);
          ctx.fillStyle = shadeHex(p.trim_hex, 14);
          ctx.fillRect(x0 + colW * 0.5 - 5, y0 + 16, 10, 11);
          if (bctx) { bctx.fillStyle = '#ffffff'; bctx.fillRect(x0 + 11, y0 + 18, colW - 22, 8); }
          drawDeepWindow(ctx, bctx, rctx, ectx, x0 + 15, y0 + 26, colW - 30, rowH - 42, p, rng, {
            mullionCols: 2, mullionRows: 3, litProb: 0.40
          });
        }
      }
    } else if (pat === 'industrial_tall_bay') {
      // M08 Nancy Rothwell (MECD), M09 Eng B, M11 York St:
      // Vandersanden dark brown-red-purple brick piers + RAL 9005 dark-bronze/black vertical metal slat screens over tall recessed warehouse glazing!
      const cols = 4, colW = W / cols;
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        ctx.fillStyle = p.trim_hex || '#2D3138'; ctx.fillRect(0, y0, W, 16);
        ctx.fillStyle = 'rgba(0,0,0,0.34)'; ctx.fillRect(0, y0 + 16, W, 4);
        if (bctx) { bctx.fillStyle = '#6c6c6c'; bctx.fillRect(0, y0, W, 16); }
        if (rctx) { rctx.fillStyle = 'rgb(108,108,108)'; rctx.fillRect(0, y0, W, 16); }
        for (let c = 0; c < cols; c++) {
          const x0 = c * colW, pierW = 28;
          drawDeepWindow(ctx, bctx, rctx, ectx, x0 + pierW * 0.5, y0 + 16, colW - pierW, rowH - 20, p, rng, {
            mullionCols: 4, mullionRows: 2, litProb: 0.54, noSill: false
          });
          // Fine vertical RAL 9005 dark metal brise-soleil slat grid overlaying upper third of bay
          ctx.fillStyle = p.trim_hex || '#2D3138';
          for (let sx = x0 + pierW * 0.5 + 4; sx < x0 + colW - pierW * 0.5; sx += 9) {
            ctx.fillRect(sx, y0 + 16, 2.2, 26);
          }
          // Proud industrial brick pier edge shadow
          ctx.fillStyle = 'rgba(0,0,0,0.28)';
          ctx.fillRect(x0 + pierW * 0.5 - 3, y0, 3, rowH);
          ctx.fillRect(x0 + colW - pierW * 0.5, y0, 3, rowH);
          if (bctx) {
            bctx.fillStyle = '#ececec';
            bctx.fillRect(x0, y0, pierW * 0.5, rowH);
            bctx.fillRect(x0 + colW - pierW * 0.5, y0, pierW * 0.5, rowH);
          }
        }
      }
    } else if (pat === 'brick_slit_piers') {
      // M20 Kilburn Building: Pevsner's "giant brick CPU heatsink" — dense rhythmic projecting red-brown brick vertical piers + narrow recessed vertical slit windows + concrete slabs!
      const cols = 12, colW = W / cols;
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        // Crisp concrete floor fascia band
        ctx.fillStyle = p.trim_hex; ctx.fillRect(0, y0, W, 18);
        ctx.fillStyle = 'rgba(0,0,0,0.36)'; ctx.fillRect(0, y0 + 18, W, 5);
        if (bctx) { bctx.fillStyle = '#f8f8f8'; bctx.fillRect(0, y0, W, 18); }
        if (rctx) { rctx.fillStyle = 'rgb(225,225,225)'; rctx.fillRect(0, y0, W, 18); }
        for (let c = 0; c < cols; c++) {
          const x0 = c * colW;
          // Deep recessed narrow vertical slit window (15px wide between 27px projecting brick piers!)
          drawDeepWindow(ctx, bctx, rctx, ectx, x0 + 13, y0 + 20, colW - 26, rowH - 22, p, rng, {
            mullionCols: 1, mullionRows: 2, litProb: 0.44, noSill: true
          });
          // Bold projecting brick pier shadow edges
          ctx.fillStyle = 'rgba(0,0,0,0.32)';
          ctx.fillRect(x0 + 10, y0 + 18, 3, rowH - 18);
          if (bctx) {
            bctx.fillStyle = '#ffffff';
            bctx.fillRect(x0, y0 + 18, 12, rowH - 18);
            bctx.fillRect(x0 + colW - 12, y0 + 18, 12, rowH - 18);
          }
        }
      }
    } else if (pat === 'limestone_bronze_grid') {
      // M12 Alliance MBS, M77 Exec Ed, M76 Hyatt Regency: Pale buff limestone bands & deep piers framing dark-bronze anodised glazed bays!
      const cols = 6, colW = W / cols;
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        ctx.fillStyle = p.trim_hex; ctx.fillRect(0, y0, W, 6);
        ctx.fillStyle = 'rgba(0,0,0,0.24)'; ctx.fillRect(0, y0 + 30, W, 5);
        if (bctx) { bctx.fillStyle = '#f0f0f0'; bctx.fillRect(0, y0, W, 30); }
        for (let c = 0; c < cols; c++) {
          const x0 = c * colW, pierW = 16;
          drawDeepWindow(ctx, bctx, rctx, ectx, x0 + pierW, y0 + 32, colW - pierW - 2, rowH - 36, p, rng, {
            mullionCols: 2, mullionRows: 2, litProb: 0.50, noSill: true
          });
          // Dark bronze perimeter framing inside the limestone bay
          ctx.strokeStyle = p.mullion_hex || '#3C352F';
          ctx.lineWidth = 3;
          ctx.strokeRect(x0 + pierW + 1, y0 + 32, colW - pierW - 4, rowH - 36);
          // Warm limestone vertical pier highlight & shadow
          ctx.fillStyle = 'rgba(0,0,0,0.26)'; ctx.fillRect(x0 + pierW, y0 + 30, 4, rowH - 30);
          if (bctx) { bctx.fillStyle = '#ffffff'; bctx.fillRect(x0, y0, pierW, rowH); }
        }
      }
    } else if (pat === 'horizontal_ribbon_concrete' || pat === 'brutalist_ribbed') {
      // M59 Stopford, M36 Main Library, M35 Schuster, M39 Simon, M41 Chemistry, M57 Ellen Wilkinson
      const cols = 8, colW = W / cols;
      const isHeavyRib = pat === 'brutalist_ribbed';
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        const slabH = isHeavyRib ? 24 : 28;
        ctx.fillStyle = p.trim_hex; ctx.fillRect(0, y0, W, slabH);
        ctx.fillStyle = getGrainPattern(ctx, 'concrete'); ctx.fillRect(0, y0, W, slabH);
        ctx.fillStyle = shadeHex(p.trim_hex, 18); ctx.fillRect(0, y0, W, 3.5);
        ctx.fillStyle = 'rgba(8,12,16,0.50)'; ctx.fillRect(0, y0 + slabH, W, 7);
        if (bctx) { bctx.fillStyle = '#ffffff'; bctx.fillRect(0, y0, W, slabH); }
        if (rctx) { rctx.fillStyle = 'rgb(230,230,230)'; rctx.fillRect(0, y0, W, slabH); }

        for (let c = 0; c < cols; c++) {
          const x0 = c * colW;
          const pad = isHeavyRib ? 5 : 2;
          drawDeepWindow(ctx, bctx, rctx, ectx, x0 + pad, y0 + slabH + 4, colW - pad * 2, 56, p, rng, {
            mullionCols: 2, mullionRows: 1, litProb: 0.44, noSill: true
          });
          if (isHeavyRib) {
            ctx.fillStyle = p.trim_hex; ctx.fillRect(x0, y0 + slabH, 6, rowH - slabH);
            if (bctx) { bctx.fillStyle = '#f2f2f2'; bctx.fillRect(x0, y0 + slabH, 6, rowH - slabH); }
          }
        }
        ctx.fillStyle = shadeHex(p.trim_hex, -14); ctx.fillRect(0, y0 + slabH + 60, W, 4);
        ctx.fillStyle = 'rgba(0,0,0,0.22)'; ctx.fillRect(0, y0 + slabH + 64, W, 4);
      }
    } else if (pat === 'sawtooth_concrete') {
      // M81 Renold Building: Iconic 1962 Grade II listed white zigzag faceted precast concrete!
      const cols = 8, colW = W / cols;
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        ctx.fillStyle = p.trim_hex; ctx.fillRect(0, y0, W, 16);
        ctx.fillStyle = 'rgba(0,0,0,0.28)'; ctx.fillRect(0, y0 + 16, W, 5);
        if (bctx) { bctx.fillStyle = '#f8f8f8'; bctx.fillRect(0, y0, W, 16); }
        for (let c = 0; c < cols; c++) {
          const x0 = c * colW;
          ctx.fillStyle = shadeHex(p.trim_hex, 12); ctx.fillRect(x0, y0 + 16, 17, rowH - 16);
          ctx.fillStyle = shadeHex(p.wall_hex, -26); ctx.fillRect(x0 + 17, y0 + 16, 11, rowH - 16);
          if (bctx) {
            bctx.fillStyle = '#ffffff'; bctx.fillRect(x0, y0 + 16, 17, rowH - 16);
            bctx.fillStyle = '#969696'; bctx.fillRect(x0 + 17, y0 + 16, 11, rowH - 16);
          }
          drawDeepWindow(ctx, bctx, rctx, ectx, x0 + 28, y0 + 18, colW - 30, rowH - 22, p, rng, {
            mullionCols: 2, mullionRows: 2, litProb: 0.42, noSill: true
          });
        }
      }
    } else if (pat === 'curtain_wall_fins') {
      // Royce Hub, Alan Turing, Masdar GEIC, Aquatics Centre, Science/Medical Labs, Botanical Greenhouses
      const isTerra = p.material_family === 'terracotta_sandstone_modern';
      const cols = isTerra ? 6 : 8, colW = W / cols;
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        const spH = isTerra ? 30 : 22;
        if (!isTerra) {
          ctx.fillStyle = shadeHex(p.wall_hex2, -16); ctx.fillRect(0, y0, W, spH);
          ctx.fillStyle = p.trim_hex; ctx.fillRect(0, y0, W, 4);
          if (bctx) { bctx.fillStyle = '#8e8e8e'; bctx.fillRect(0, y0, W, spH); }
          if (rctx) { rctx.fillStyle = 'rgb(76,76,76)'; rctx.fillRect(0, y0, W, spH); }
        } else {
          ctx.fillStyle = p.trim_hex; ctx.fillRect(0, y0, W, 6);
          ctx.fillStyle = 'rgba(0,0,0,0.22)'; ctx.fillRect(0, y0 + spH, W, 5);
          if (bctx) { bctx.fillStyle = '#ececec'; bctx.fillRect(0, y0, W, spH); }
        }
        for (let c = 0; c < cols; c++) {
          const x0 = c * colW;
          const finW = isTerra ? 12 : 7;
          drawDeepWindow(ctx, bctx, rctx, ectx, x0 + finW, y0 + spH + 2, colW - finW - 2, rowH - spH - 4, p, rng, {
            mullionCols: 2, mullionRows: 2, litProb: 0.48, noSill: true
          });
          ctx.fillStyle = 'rgba(0,0,0,0.26)'; ctx.fillRect(x0 + finW, y0 + spH, 4, rowH - spH);
          ctx.fillStyle = p.mullion_hex || p.trim_hex; ctx.fillRect(x0, y0, finW, rowH);
          ctx.fillStyle = 'rgba(255,255,255,0.22)'; ctx.fillRect(x0, y0, 2, rowH);
          if (bctx) { bctx.fillStyle = '#ffffff'; bctx.fillRect(x0, y0, finW, rowH); }
          if (rctx) { rctx.fillStyle = isTerra ? 'rgb(198,198,198)' : 'rgb(98,98,98)'; rctx.fillRect(x0, y0, finW, rowH); }
        }
      }
    } else {
      // brick_punched: Contemporary & Midcentury Campus Brick (Unsworth Park, Whitworth Park, Denmark Rd, Brook, etc.)
      const cols = 6, colW = W / cols;
      for (let r = 0; r < rows; r++) {
        const y0 = r * rowH;
        ctx.fillStyle = 'rgba(0,0,0,0.14)'; ctx.fillRect(0, y0, W, 3);
        for (let c = 0; c < cols; c++) {
          const x0 = c * colW;
          drawDeepWindow(ctx, bctx, rctx, ectx, x0 + 13, y0 + 22, colW - 26, rowH - 42, p, rng, {
            mullionCols: 2, mullionRows: 2, litProb: 0.42
          });
        }
      }
    }
  }

  function getSubstrateKind(fam) {
    if (!fam) return 'brick';
    if (fam.includes('brick') && fam !== 'buff_stucco_brick') return 'brick';
    if (fam === 'ashlar_sandstone' || fam === 'red_sandstone' || fam === 'limestone_curtain_wall' || fam === 'buff_stucco_brick') return 'ashlar';
    if (fam === 'glazed_terracotta') return 'glazed';
    if (fam.includes('concrete')) return 'concrete';
    if (fam === 'terracotta_sandstone_modern') return 'rainscreen';
    return 'metal';
  }

  function createFacadePBR(p) {
    // 1. Shared structural PBR maps (bump + roughness + emissive) keyed by (substrateKind, window_pattern) (~20 sets!)
    const subKind = getSubstrateKind(p.material_family);
    const structKey = [subKind, p.window_pattern, p.facade_type === 'ngi_black_veil' ? 'ngi' : (p.facade_type === 'aglc_gold_diagrid' ? 'aglc' : 'std')].join('|');
    // 2. Color-accurate 512×512 diffuse map keyed by quantized wall + trim hex (~48 crisp sets!)
    const diffKey = [p.facade_type, p.window_pattern, quantizeHexKey(p.wall_hex, 34), quantizeHexKey(p.trim_hex, 52)].join('|');

    let structMaps = _structTexCache[structKey];
    let diffTex = _diffuseTexCache[diffKey];

    if (!structMaps || !diffTex) {
      const mk = () => { const cv = document.createElement('canvas'); cv.width = cv.height = 512; return [cv, cv.getContext('2d')]; };
      const [dCv, ctx] = mk();
      const [bCv, bctx] = structMaps ? [null, null] : mk();
      const [rCv, rctx] = structMaps ? [null, null] : mk();
      const [eCv, ectx] = structMaps ? [null, null] : mk();

      // Use structKey as RNG seed so windows in diffuse ALWAYS align 100% pixel-for-pixel with shared bump/roughness/emissive!
      paintFacadeCanvases(ctx, bctx, rctx, ectx, p, structKey);

      if (!diffTex) {
        diffTex = configureTex(new THREE.CanvasTexture(dCv), true);
        _diffuseTexCache[diffKey] = diffTex;
      }
      if (!structMaps) {
        structMaps = {
          bumpMap: configureTex(new THREE.CanvasTexture(bCv), false),
          roughnessMap: configureTex(new THREE.CanvasTexture(rCv), false),
          emissiveMap: configureTex(new THREE.CanvasTexture(eCv), true),
        };
        _structTexCache[structKey] = structMaps;
      }
    }

    return {
      map: diffTex,
      bumpMap: structMaps.bumpMap,
      roughnessMap: structMaps.roughnessMap,
      emissiveMap: structMaps.emissiveMap,
    };
  }

  // --------------------------------------------------------------------------
  // 512×512 Tactile Roof & Signature Accent PBR Textures
  // --------------------------------------------------------------------------
  function getRoofPBR(roofType, roofHex) {
    const isSlate = roofType === 'pitched_slate' || roofType === 'gothic_spire' || roofType === 'copper_dome_palace' || roofType === 'toblerone_aframe';
    const isMetal = roofType === 'curved_wave' || roofType === 'drum_zinc' || roofType === 'sawtooth_glass' || roofType === 'pyramidal_modern';
    const rKind = isSlate ? 'slate' : (isMetal ? 'metal' : 'gravel');
    const structKey = 'roof_struct|' + rKind;
    const diffKey = 'roof_diff|' + rKind + '|' + quantizeHexKey(roofHex || '#666666', 36);

    let structMaps = _auxTexCache[structKey];
    let diffTex = _auxTexCache[diffKey];

    if (!structMaps || !diffTex) {
      const W = 512, H = 512;
      const mk = () => { const cv = document.createElement('canvas'); cv.width = cv.height = W; return [cv, cv.getContext('2d')]; };
      const [dCv, ctx] = mk();
      const [bCv, bctx] = structMaps ? [null, null] : mk();
      const [rCv, rctx] = structMaps ? [null, null] : mk();
      const rng = makeRng(structKey);
      const base = roofHex || '#484f58';

      if (isSlate) {
        ctx.fillStyle = shadeHex(base, -18); ctx.fillRect(0, 0, W, H);
        if (bctx) { bctx.fillStyle = '#555555'; bctx.fillRect(0, 0, W, H); }
        if (rctx) { rctx.fillStyle = 'rgb(196,196,196)'; rctx.fillRect(0, 0, W, H); }
        const rows = 24, cols = 16, sh = H / rows, sw = W / cols;
        for (let r = 0; r < rows; r++) {
          const off = (r % 2) * (sw * 0.5);
          for (let c = -1; c <= cols; c++) {
            const x = c * sw + off, y = r * sh;
            ctx.fillStyle = shadeHex(base, (rng() - 0.5) * 20);
            ctx.fillRect(x + 1, y + 1, sw - 2, sh - 2.5);
            ctx.fillStyle = 'rgba(255,255,255,0.06)'; ctx.fillRect(x + 1, y + 1, sw - 2, 2);
            ctx.fillStyle = 'rgba(0,0,0,0.28)'; ctx.fillRect(x, y + sh - 2.5, sw, 2.5);
            if (bctx) {
              const bv = Math.round(160 + rng() * 44);
              bctx.fillStyle = `rgb(${bv},${bv},${bv})`; bctx.fillRect(x + 1, y + 1, sw - 2, sh - 2.5);
            }
            if (rctx) {
              const rv = Math.round(174 + rng() * 36);
              rctx.fillStyle = `rgb(${rv},${rv},${rv})`; rctx.fillRect(x + 1, y + 1, sw - 2, sh - 2.5);
            }
          }
        }
      } else if (isMetal) {
        ctx.fillStyle = base; ctx.fillRect(0, 0, W, H);
        ctx.fillStyle = getGrainPattern(ctx, 'metal'); ctx.fillRect(0, 0, W, H);
        if (bctx) { bctx.fillStyle = '#9c9c9c'; bctx.fillRect(0, 0, W, H); }
        if (rctx) { rctx.fillStyle = 'rgb(112,112,112)'; rctx.fillRect(0, 0, W, H); }
        for (let x = 0; x < W; x += 24) {
          ctx.fillStyle = 'rgba(255,255,255,0.22)'; ctx.fillRect(x, 0, 2, H);
          ctx.fillStyle = 'rgba(20,28,36,0.26)'; ctx.fillRect(x + 2, 0, 2.5, H);
          if (bctx) { bctx.fillStyle = '#ffffff'; bctx.fillRect(x, 0, 3, H); }
        }
      } else {
        ctx.fillStyle = base; ctx.fillRect(0, 0, W, H);
        ctx.fillStyle = getGrainPattern(ctx, 'concrete'); ctx.fillRect(0, 0, W, H);
        if (bctx) { bctx.fillStyle = '#a8a8a8'; bctx.fillRect(0, 0, W, H); }
        if (rctx) { rctx.fillStyle = 'rgb(230,230,230)'; rctx.fillRect(0, 0, W, H); }
        ctx.strokeStyle = 'rgba(0,0,0,0.11)'; ctx.lineWidth = 2;
        for (let i = 0; i < W; i += 128) {
          ctx.beginPath(); ctx.moveTo(i, 0); ctx.lineTo(i, H); ctx.stroke();
          ctx.beginPath(); ctx.moveTo(0, i); ctx.lineTo(W, i); ctx.stroke();
          if (bctx) { bctx.fillStyle = '#686868'; bctx.fillRect(i, 0, 2, H); bctx.fillRect(0, i, W, 2); }
        }
        for (let i = 0; i < 800; i++) {
          ctx.fillStyle = rng() > 0.5 ? 'rgba(255,255,255,0.06)' : 'rgba(0,0,0,0.06)';
          ctx.fillRect(rng() * W, rng() * H, 2, 2);
        }
      }

      if (!diffTex) {
        diffTex = configureTex(new THREE.CanvasTexture(dCv), true);
        _auxTexCache[diffKey] = diffTex;
      }
      if (!structMaps) {
        structMaps = {
          bumpMap: configureTex(new THREE.CanvasTexture(bCv), false),
          roughnessMap: configureTex(new THREE.CanvasTexture(rCv), false),
        };
        _auxTexCache[structKey] = structMaps;
      }
    }

    return {
      map: diffTex,
      bumpMap: structMaps.bumpMap,
      roughnessMap: structMaps.roughnessMap,
    };
  }

  function getClockFaceTex() {
    if (_auxTexCache.clock_face) return _auxTexCache.clock_face;
    const S = 256;
    const cv = document.createElement('canvas'); cv.width = cv.height = S;
    const ctx = cv.getContext('2d');
    const em = document.createElement('canvas'); em.width = em.height = S;
    const ectx = em.getContext('2d');

    ctx.fillStyle = '#3b3328'; ctx.fillRect(0, 0, S, S);
    ectx.fillStyle = '#000000'; ectx.fillRect(0, 0, S, S);
    ctx.beginPath(); ctx.arc(S / 2, S / 2, 118, 0, Math.PI * 2); ctx.fillStyle = '#bfa05a'; ctx.fill();

    const radG = ctx.createRadialGradient(S / 2, S / 2, 12, S / 2, S / 2, 106);
    radG.addColorStop(0, '#fffdf4'); radG.addColorStop(1, '#ede2c4');
    ctx.beginPath(); ctx.arc(S / 2, S / 2, 106, 0, Math.PI * 2); ctx.fillStyle = radG; ctx.fill();
    ectx.beginPath(); ectx.arc(S / 2, S / 2, 104, 0, Math.PI * 2); ectx.fillStyle = '#ffe7ad'; ectx.fill();

    ctx.strokeStyle = '#24201b'; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.arc(S / 2, S / 2, 92, 0, Math.PI * 2); ctx.stroke();

    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2 - Math.PI / 2;
      const major = i % 3 === 0;
      const r0 = major ? 66 : 74, r1 = 92;
      ctx.strokeStyle = '#1e1b18'; ctx.lineWidth = major ? 7 : 4.5;
      ctx.beginPath(); ctx.moveTo(S / 2 + Math.cos(a) * r0, S / 2 + Math.sin(a) * r0); ctx.lineTo(S / 2 + Math.cos(a) * r1, S / 2 + Math.sin(a) * r1); ctx.stroke();
      ectx.strokeStyle = '#332818'; ectx.lineWidth = major ? 6 : 4;
      ectx.beginPath(); ectx.moveTo(S / 2 + Math.cos(a) * r0, S / 2 + Math.sin(a) * r0); ectx.lineTo(S / 2 + Math.cos(a) * r1, S / 2 + Math.sin(a) * r1); ectx.stroke();
    }
    const drawHand = (t, ang, len, wid, col) => {
      t.strokeStyle = col; t.lineWidth = wid; t.lineCap = 'round';
      t.beginPath(); t.moveTo(S / 2, S / 2); t.lineTo(S / 2 + Math.cos(ang) * len, S / 2 + Math.sin(ang) * len); t.stroke();
    };
    drawHand(ctx, -Math.PI * 0.82, 54, 8, '#1b1917');
    drawHand(ctx, -Math.PI * 0.18, 76, 5.5, '#1b1917');
    drawHand(ectx, -Math.PI * 0.82, 54, 7, '#1b1917');
    drawHand(ectx, -Math.PI * 0.18, 76, 5, '#1b1917');
    ctx.beginPath(); ctx.arc(S / 2, S / 2, 8, 0, Math.PI * 2); ctx.fillStyle = '#c4a152'; ctx.fill();

    const res = {
      map: configureTex(new THREE.CanvasTexture(cv), true),
      emissiveMap: configureTex(new THREE.CanvasTexture(em), true),
    };
    _auxTexCache.clock_face = res;
    return res;
  }

  function getCopperPatinaTex(baseHex) {
    const key = 'copper|' + (baseHex || '#4C8C77');
    if (_auxTexCache[key]) return _auxTexCache[key];
    const S = 256;
    const cv = document.createElement('canvas'); cv.width = cv.height = S;
    const ctx = cv.getContext('2d');
    const rng = makeRng(key);
    const col = baseHex || '#4C8C77';
    ctx.fillStyle = col; ctx.fillRect(0, 0, S, S);
    for (let x = 0; x < S; x += 24) {
      ctx.fillStyle = shadeHex(col, (rng() - 0.5) * 18); ctx.fillRect(x + 2, 0, 21, S);
      ctx.fillStyle = 'rgba(18,38,32,0.32)'; ctx.fillRect(x, 0, 2, S);
      ctx.fillStyle = 'rgba(176,236,216,0.22)'; ctx.fillRect(x + 2, 0, 2, S);
    }
    for (let i = 0; i < 300; i++) {
      ctx.fillStyle = rng() > 0.5 ? 'rgba(145,214,190,0.12)' : 'rgba(30,60,50,0.12)';
      ctx.fillRect(rng() * S, rng() * S, 2 + rng() * 6, 8 + rng() * 20);
    }
    const tex = configureTex(new THREE.CanvasTexture(cv), true);
    _auxTexCache[key] = tex;
    return tex;
  }

  function getEmeraldTerracottaTex(baseHex) {
    // Purcell's 2023 Manchester Museum emerald green-glazed terracotta tiles (#3E7058)!
    const key = 'emerald_terra|' + (baseHex || '#3E7058');
    if (_auxTexCache[key]) return _auxTexCache[key];
    const S = 256;
    const cv = document.createElement('canvas'); cv.width = cv.height = S;
    const ctx = cv.getContext('2d');
    const rng = makeRng(key);
    const base = baseHex || '#3E7058';
    ctx.fillStyle = shadeHex(base, -26); ctx.fillRect(0, 0, S, S);
    const rows = 16, cols = 8, th = S / rows, tw = S / cols;
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        ctx.fillStyle = shadeHex(base, (rng() - 0.5) * 18);
        ctx.fillRect(c * tw + 1.5, r * th + 1.5, tw - 3, th - 3);
        ctx.fillStyle = 'rgba(210,255,232,0.16)';
        ctx.fillRect(c * tw + 1.5, r * th + 1.5, tw - 3, 2);
      }
    }
    const tex = configureTex(new THREE.CanvasTexture(cv), true);
    _auxTexCache[key] = tex;
    return tex;
  }

  function getSkylightGlassTex(tintHex, mullionHex) {
    const key = 'skyglass|' + quantizeHexKey(tintHex || '#648AA4', 40) + '|' + quantizeHexKey(mullionHex || '#cfd6dd', 48);
    if (_auxTexCache[key]) return _auxTexCache[key];
    const S = 256;
    const cv = document.createElement('canvas'); cv.width = cv.height = S;
    const ctx = cv.getContext('2d');
    const g = ctx.createLinearGradient(0, 0, S, S);
    g.addColorStop(0, shadeHex(tintHex || '#648AA4', 24));
    g.addColorStop(0.5, tintHex || '#648AA4');
    g.addColorStop(1, shadeHex(tintHex || '#648AA4', -22));
    ctx.fillStyle = g; ctx.fillRect(0, 0, S, S);
    ctx.fillStyle = mullionHex || '#cfd6dd';
    for (let x = 0; x < S; x += 32) ctx.fillRect(x, 0, 2.5, S);
    for (let y = 0; y < S; y += 64) ctx.fillRect(0, y, S, 2.5);
    const tex = configureTex(new THREE.CanvasTexture(cv), true);
    _auxTexCache[key] = tex;
    return tex;
  }

  function buildAccentMaterial(p, b) {
    const sp = p.special_massing || '';
    if (sp === 'sackville_palace' || p.roof_type === 'copper_dome_palace') {
      return new THREE.MeshStandardMaterial({
        map: getCopperPatinaTex(p.accent_hex || '#4C8C77'),
        roughness: 0.42,
        metalness: 0.48,
        envMapIntensity: 1.08,
      });
    }
    if (sp === 'whitworth_tower' || (b && b.id === 'M32')) {
      const cf = getClockFaceTex();
      const mat = new THREE.MeshStandardMaterial({
        map: cf.map,
        emissive: new THREE.Color('#ffdf9e'),
        emissiveMap: cf.emissiveMap,
        emissiveIntensity: _isNight ? 1.30 : 0.16,
        roughness: 0.34,
        metalness: 0.14,
      });
      mat.userData.nightEmissive = 1.30;
      mat.userData.dayEmissive = 0.16;
      _allAccentMats.push(mat);
      return mat;
    }
    if (sp === 'museum_gothic_purcell' || (b && b.id === 'M25')) {
      // Purcell's 2023 emerald green-glazed terracotta wing (#3E7058)!
      return new THREE.MeshStandardMaterial({
        map: getEmeraldTerracottaTex(p.accent_hex || '#3E7058'),
        roughness: 0.34,
        metalness: 0.08,
        envMapIntensity: 1.05,
      });
    }
    if (sp === 'ngi_black_veil' || p.facade_type === 'ngi_black_veil') {
      const mat = new THREE.MeshStandardMaterial({
        map: getSkylightGlassTex(p.accent_hex || '#9CC8E6', '#2c343e'),
        emissive: new THREE.Color('#b8e4ff'),
        emissiveIntensity: _isNight ? 0.80 : 0.08,
        roughness: 0.20,
        metalness: 0.24,
        envMapIntensity: 1.2,
      });
      mat.userData.nightEmissive = 0.80;
      mat.userData.dayEmissive = 0.08;
      _allAccentMats.push(mat);
      return mat;
    }
    if (sp === 'aquatics_wave' || p.facade_type === 'aquatics_wave_glass') {
      const mat = new THREE.MeshStandardMaterial({
        map: getSkylightGlassTex('#5495B0', '#DCE5EC'),
        emissive: new THREE.Color('#a8e4ff'),
        emissiveIntensity: _isNight ? 0.62 : 0.0,
        roughness: 0.16,
        metalness: 0.24,
        envMapIntensity: 1.3,
      });
      mat.userData.nightEmissive = 0.62;
      mat.userData.dayEmissive = 0.0;
      _allAccentMats.push(mat);
      return mat;
    }
    if (sp === 'mecd_sawtooth' || sp === 'mecd_workshop_b' || sp === 'avila_sawtooth') {
      // Crisp sky-reflective north-light sawtooth skylight glazing with dark RAL 9005 structural mullions!
      const mat = new THREE.MeshStandardMaterial({
        map: getSkylightGlassTex('#92C6E4', '#2D3138'),
        emissive: new THREE.Color('#c8e8ff'),
        emissiveIntensity: _isNight ? 0.62 : 0.14,
        roughness: 0.14,
        metalness: 0.28,
        envMapIntensity: 1.38,
      });
      mat.userData.nightEmissive = 0.62;
      mat.userData.dayEmissive = 0.14;
      _allAccentMats.push(mat);
      return mat;
    }
    if (sp === 'whitworth_muma_wings' || (b && b.id === 'M64')) {
      // MUMA 2015 gleaming stainless-steel mullions & full-height transparent glass park pavilion!
      const mat = new THREE.MeshStandardMaterial({
        map: getSkylightGlassTex('#88B2CA', '#E4EAEF'),
        emissive: new THREE.Color('#ffe6b8'),
        emissiveIntensity: _isNight ? 0.64 : 0.08,
        roughness: 0.15,
        metalness: 0.36,
        envMapIntensity: 1.35,
      });
      mat.userData.nightEmissive = 0.64;
      mat.userData.dayEmissive = 0.08;
      _allAccentMats.push(mat);
      return mat;
    }
    const tint = (p.accent_hex && hexToRgb(p.accent_hex)[2] > 140) ? p.accent_hex : '#668BA4';
    const mat = new THREE.MeshStandardMaterial({
      map: getSkylightGlassTex(tint, p.mullion_hex || '#d2d9e0'),
      emissive: new THREE.Color(p.night_emissive_hex || '#ffe4ad'),
      emissiveIntensity: _isNight ? 0.52 : 0.0,
      roughness: 0.18,
      metalness: 0.26,
      envMapIntensity: 1.22,
    });
    mat.userData.nightEmissive = 0.52;
    mat.userData.dayEmissive = 0.0;
    _allAccentMats.push(mat);
    return mat;
  }

  function getArchMaterials(b) {
    const p = resolveProfile(b);
    const cacheKey = [
      p.facade_type, p.window_pattern, p.roof_type,
      quantizeHexKey(p.wall_hex, 34), quantizeHexKey(p.trim_hex, 52),
      quantizeHexKey(p.roof_hex, 36), p.special_massing || ''
    ].join('|');
    if (_archMatCache[cacheKey]) return _archMatCache[cacheKey];

    const fTex = createFacadePBR(p);
    const rTex = getRoofPBR(p.roof_type, p.roof_hex);

    const isMetallic = (p.metalness || 0) >= 0.35;
    const wallMat = new THREE.MeshStandardMaterial({
      map: fTex.map,
      bumpMap: fTex.bumpMap,
      bumpScale: isMetallic ? 0.17 : 0.24,
      roughnessMap: fTex.roughnessMap,
      roughness: 1.0, // Controlled pixel-by-pixel by roughnessMap!
      metalness: Math.min(0.68, p.metalness !== undefined ? p.metalness : 0.05),
      emissive: new THREE.Color(p.night_emissive_hex || '#FFD894'),
      emissiveMap: fTex.emissiveMap,
      emissiveIntensity: _isNight ? (p.night_emissive_strength || 0.84) : 0.0,
      envMapIntensity: isMetallic ? 1.22 : 0.90,
    });
    wallMat.userData.nightEmissive = p.night_emissive_strength || 0.84;
    _allWallMats.push(wallMat);

    const roofIsMetal = p.roof_type === 'curved_wave' || p.roof_type === 'drum_zinc' || p.roof_type === 'sawtooth_glass' || p.roof_type === 'pyramidal_modern';
    const roofMat = new THREE.MeshStandardMaterial({
      map: rTex.map,
      bumpMap: rTex.bumpMap,
      bumpScale: 0.18,
      roughnessMap: rTex.roughnessMap,
      roughness: 1.0,
      metalness: roofIsMetal ? 0.42 : 0.05,
      envMapIntensity: roofIsMetal ? 1.08 : 0.82,
    });

    const trimIsMetal = p.facade_type === 'aglc_gold_diagrid' || p.facade_type === 'ngi_black_veil' || p.facade_type === 'mecd_industrial_brick' || p.facade_type === 'masdar_charcoal_cantilever' || p.facade_type === 'metallic_mosaic_cladding';
    const trimMat = new THREE.MeshStandardMaterial({
      color: new THREE.Color(p.trim_hex || '#d8cfc0'),
      roughness: trimIsMetal ? 0.36 : (p.facade_type === 'edwardian_white_terracotta' ? 0.46 : 0.84),
      metalness: trimIsMetal ? 0.44 : 0.05,
      envMapIntensity: trimIsMetal ? 1.12 : 0.72,
    });

    const accentMat = buildAccentMaterial(p, b);
    const arr = [wallMat, roofMat, trimMat, accentMat];
    _archMatCache[cacheKey] = arr;
    return arr;
  }

  function getZoningMaterials(cat, hex, count) {
    const n = Math.max(2, count || 4);
    const key = cat + '|' + hex + '|' + n;
    if (_zoningMatCache[key]) return _zoningMatCache[key];
    const base = new THREE.Color(hex || '#6b7280');
    const wall = new THREE.MeshStandardMaterial({ color: base, roughness: 0.64, metalness: 0.06 });
    const roof = new THREE.MeshStandardMaterial({ color: base.clone().lerp(new THREE.Color('#ffffff'), 0.22), roughness: 0.74, metalness: 0.04 });
    const trim = new THREE.MeshStandardMaterial({ color: base.clone().lerp(new THREE.Color('#ffffff'), 0.34), roughness: 0.72, metalness: 0.04 });
    const accent = new THREE.MeshStandardMaterial({ color: base.clone().lerp(new THREE.Color('#d8eaff'), 0.30), roughness: 0.42, metalness: 0.14 });
    const full = [wall, roof, trim, accent];
    const out = [];
    for (let i = 0; i < n; i++) out.push(full[i % full.length]);
    _zoningMatCache[key] = out;
    return out;
  }

  function setArchTheme(isNight) {
    _isNight = !!isNight;
    for (const m of _allWallMats) {
      m.emissiveIntensity = _isNight ? (m.userData.nightEmissive || 0.85) : 0.0;
    }
    for (const m of _allAccentMats) {
      m.emissiveIntensity = _isNight ? (m.userData.nightEmissive || 0.52) : (m.userData.dayEmissive || 0.0);
    }
  }

  // --------------------------------------------------------------------------
  // Zero-Z-Fighting 3D Architectural Geometry Primitives
  // --------------------------------------------------------------------------
  function ensureCCW(ring) {
    let area = 0;
    for (let i = 0; i < ring.length; i++) {
      const [x1, z1] = ring[i];
      const [x2, z2] = ring[(i + 1) % ring.length];
      area += x1 * z2 - x2 * z1;
    }
    return area < 0 ? ring.slice().reverse() : ring.slice();
  }

  function cleanRing(ring) {
    const out = [];
    for (let i = 0; i < ring.length; i++) {
      const p = ring[i];
      const prev = out.length ? out[out.length - 1] : null;
      if (!prev || Math.hypot(p[0] - prev[0], p[1] - prev[1]) > 0.18) out.push(p);
    }
    if (out.length > 2 && Math.hypot(out[0][0] - out[out.length - 1][0], out[0][1] - out[out.length - 1][1]) < 0.18) {
      out.pop();
    }
    return out;
  }

  function offsetRing(ring, dist) {
    const n = ring.length;
    if (n < 3) return ring.slice();
    const out = new Array(n);
    for (let i = 0; i < n; i++) {
      const pPrev = ring[(i - 1 + n) % n], p = ring[i], pNext = ring[(i + 1) % n];
      const dx1 = p[0] - pPrev[0], dz1 = p[1] - pPrev[1];
      const dx2 = pNext[0] - p[0], dz2 = pNext[1] - p[1];
      const l1 = Math.hypot(dx1, dz1) || 1, l2 = Math.hypot(dx2, dz2) || 1;
      const nx1 = dz1 / l1, nz1 = -dx1 / l1;
      const nx2 = dz2 / l2, nz2 = -dx2 / l2;
      const dot = nx1 * nx2 + nz1 * nz2;
      let mx, mz;
      if (1 + dot > 0.30) {
        const inv = 1 / (1 + dot);
        mx = (nx1 + nx2) * inv; mz = (nz1 + nz2) * inv;
        const mLen = Math.hypot(mx, mz);
        if (mLen > 1.85) { mx = (mx / mLen) * 1.85; mz = (mz / mLen) * 1.85; }
      } else {
        mx = nx1 + nx2; mz = nz1 + nz2;
        const mLen = Math.hypot(mx, mz);
        if (mLen > 0.01) { mx /= mLen; mz /= mLen; } else { mx = nx1; mz = nz1; }
      }
      let d = dist;
      if (d < 0) d = -Math.min(Math.abs(d), Math.min(l1, l2) * 0.28);
      out[i] = [p[0] + mx * d, p[1] + mz * d];
    }
    return out;
  }

  function pushQuad(arr, a, b, c, d, uvA, uvB, uvC, uvD) {
    // Diagonal cross product stays exact even on triangular/pinched quads!
    const dx1 = c[0] - a[0], dy1 = c[1] - a[1], dz1 = c[2] - a[2];
    const dx2 = d[0] - b[0], dy2 = d[1] - b[1], dz2 = d[2] - b[2];
    // For CCW (a,b,c,d): (b-a)x(c-a) has same direction as (b-d)x(c-a) = (c-a)x(d-b)
    // Wait: check unit quad a=(0,0,0), b=(1,0,0), c=(1,1,0), d=(0,1,0):
    // (b-a)x(c-a) = (1,0,0)x(1,1,0) = (0,0,+1)
    // (c-a)x(d-b) = (1,1,0)x(-1,1,0) = (0,0,1 - (-1)) = (0,0,+2) -> exact same direction!
    let nx = dy1 * dz2 - dz1 * dy2;
    let ny = dz1 * dx2 - dx1 * dz2;
    let nz = dx1 * dy2 - dy1 * dx2;
    const nl = Math.hypot(nx, ny, nz);
    if (nl < 1e-6) return;
    nx /= nl; ny /= nl; nz /= nl;

    const area1 = Math.hypot(
      (b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]),
      (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]),
      (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    );
    const area2 = Math.hypot(
      (c[1] - a[1]) * (d[2] - a[2]) - (c[2] - a[2]) * (d[1] - a[1]),
      (c[2] - a[2]) * (d[0] - a[0]) - (c[0] - a[0]) * (d[2] - a[2]),
      (c[0] - a[0]) * (d[1] - a[1]) - (c[1] - a[1]) * (d[0] - a[0])
    );
    if (area1 > 1e-5) {
      arr.pos.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]);
      for (let i = 0; i < 3; i++) arr.norm.push(nx, ny, nz);
      arr.uv.push(uvA[0], uvA[1], uvB[0], uvB[1], uvC[0], uvC[1]);
    }
    if (area2 > 1e-5) {
      arr.pos.push(a[0], a[1], a[2], c[0], c[1], c[2], d[0], d[1], d[2]);
      for (let i = 0; i < 3; i++) arr.norm.push(nx, ny, nz);
      arr.uv.push(uvA[0], uvA[1], uvC[0], uvC[1], uvD[0], uvD[1]);
    }
  }

  function pushTri(arr, a, b, c, uvA, uvB, uvC) {
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2];
    const vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
    let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    const nl = Math.hypot(nx, ny, nz) || 1;
    nx /= nl; ny /= nl; nz /= nl;
    arr.pos.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]);
    for (let i = 0; i < 3; i++) arr.norm.push(nx, ny, nz);
    const ua = uvA || [0, 0], ub = uvB || [1, 0], uc = uvC || [0.5, 1];
    arr.uv.push(ua[0], ua[1], ub[0], ub[1], uc[0], uc[1]);
  }

  function addRingLedge(arr, ring, y0, y1, outOff, inOff) {
    const oRing = offsetRing(ring, outOff);
    const iRing = offsetRing(ring, inOff);
    const n = ring.length;
    for (let i = 0; i < n; i++) {
      const ni = (i + 1) % n;
      const o1 = oRing[i], o2 = oRing[ni], i1 = iRing[i], i2 = iRing[ni];
      const seg = Math.hypot(o2[0] - o1[0], o2[1] - o1[1]);
      if (seg < 0.12) continue;
      const u1 = seg / 8;
      pushQuad(arr, [o2[0], y0, o2[1]], [o1[0], y0, o1[1]], [o1[0], y1, o1[1]], [o2[0], y1, o2[1]], [0, 0], [u1, 0], [u1, 0.25], [0, 0.25]);
      pushQuad(arr, [o1[0], y1, o1[1]], [i1[0], y1, i1[1]], [i2[0], y1, i2[1]], [o2[0], y1, o2[1]], [0, 0], [0, 0.15], [u1, 0.15], [u1, 0]);
      if (y0 > 0.05) {
        pushQuad(arr, [o1[0], y0, o1[1]], [o2[0], y0, o2[1]], [i2[0], y0, i2[1]], [i1[0], y0, i1[1]], [0, 0], [u1, 0], [u1, 0.15], [0, 0.15]);
      }
      if (inOff < -0.02) {
        pushQuad(arr, [i1[0], y0, i1[1]], [i2[0], y0, i2[1]], [i2[0], y1, i2[1]], [i1[0], y1, i1[1]], [0, 0], [u1, 0], [u1, 0.25], [0, 0.25]);
      }
    }
  }

  function addBox(wallArr, roofArr, cx, cz, w, d, y0, y1, angDeg, floorH) {
    const rad = (angDeg || 0) * DEG, ca = Math.cos(rad), sa = Math.sin(rad);
    const hw = w * 0.5, hd = d * 0.5;
    const corners = [[-hw, -hd], [hw, -hd], [hw, hd], [-hw, hd]].map(([lx, lz]) => [
      cx + lx * ca - lz * sa, cz + lx * sa + lz * ca
    ]);
    const vScale = (y1 - y0) / ((floorH || 3.8) * 4);
    for (let i = 0; i < 4; i++) {
      const p1 = corners[i], p2 = corners[(i + 1) % 4];
      const u1 = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / 16;
      pushQuad(wallArr, [p2[0], y0, p2[1]], [p1[0], y0, p1[1]], [p1[0], y1, p1[1]], [p2[0], y1, p2[1]], [0, 0], [u1, 0], [u1, vScale], [0, vScale]);
    }
    pushQuad(roofArr, [corners[0][0], y1, corners[0][1]], [corners[3][0], y1, corners[3][1]], [corners[2][0], y1, corners[2][1]], [corners[1][0], y1, corners[1][1]], [0, 0], [0, d / 16], [w / 16, d / 16], [w / 16, 0]);
  }

  function addPitchedRoof(roofArr, gableArr, cx, cz, w, d, yBase, yPeak, angDeg, hip) {
    const rad = (angDeg || 0) * DEG, ca = Math.cos(rad), sa = Math.sin(rad);
    const pos = (lx, ly, lz) => [cx + lx * ca - lz * sa, ly, cz + lx * sa + lz * ca];
    const hw = w * 0.5, hd = d * 0.5;
    const hVal = hip !== undefined ? hip : 0.16;
    const hInset = hVal <= 0.001 ? 0 : Math.min(hw * 0.72, Math.max(0.5, w * hVal));
    const c0 = pos(-hw, yBase, -hd), c1 = pos(hw, yBase, -hd), c2 = pos(hw, yBase, hd), c3 = pos(-hw, yBase, hd);
    const r0 = pos(-hw + hInset, yPeak, 0), r1 = pos(hw - hInset, yPeak, 0);
    const uW = w / 10, slopeLen = Math.hypot(hd, yPeak - yBase) / 8;
    const gArr = (hInset === 0 && gableArr) ? gableArr : roofArr;

    pushQuad(roofArr, c0, r0, r1, c1, [0, 0], [hInset / 10, slopeLen], [(w - hInset) / 10, slopeLen], [uW, 0]);
    pushQuad(roofArr, c2, r1, r0, c3, [0, 0], [hInset / 10, slopeLen], [(w - hInset) / 10, slopeLen], [uW, 0]);
    pushTri(gArr, c1, r1, c2, [0, 0], [0.5, (yPeak - yBase) / 10], [d / 12, 0]);
    pushTri(gArr, c3, r0, c0, [0, 0], [0.5, (yPeak - yBase) / 10], [d / 12, 0]);
  }

  function addSawtoothBays(roofArr, glassArr, trimArr, cx, cz, w, d, yBase, yPeak, angDeg, numBays) {
    const rad = (angDeg || 0) * DEG, ca = Math.cos(rad), sa = Math.sin(rad);
    const pos = (lx, ly, lz) => [cx + lx * ca - lz * sa, ly, cz + lx * sa + lz * ca];
    const hw = w * 0.5, hd = d * 0.5, bayW = w / numBays;
    const uDepth = d / 10, slopeV = Math.hypot(bayW * 0.72, yPeak - yBase) / 8;
    for (let k = 0; k < numBays; k++) {
      // Wide 28% steep reflective north-light glazed pitch + 72% angled standing-seam back-slope!
      const xA = -hw + k * bayW, xPeak = xA + bayW * 0.28, xB = xA + bayW;
      const pA0 = pos(xA, yBase, -hd), pA1 = pos(xA, yBase, hd);
      const pP0 = pos(xPeak, yPeak, -hd), pP1 = pos(xPeak, yPeak, hd);
      const pB0 = pos(xB, yBase, -hd), pB1 = pos(xB, yBase, hd);
      pushQuad(glassArr, pA0, pA1, pP1, pP0, [0, 0], [uDepth, 0], [uDepth, 1], [0, 1]);
      pushQuad(roofArr, pP0, pP1, pB1, pB0, [0, 0], [uDepth, 0], [uDepth, slopeV], [0, slopeV]);
      pushTri(trimArr, pA0, pP0, pB0);
      pushTri(trimArr, pB1, pP1, pA1);
      // Crisp dark-bronze ridge flashing bar crowning each sawtooth crest!
      const ridgeCx = cx + xPeak * ca, ridgeCz = cz + xPeak * sa;
      addBox(trimArr, trimArr, ridgeCx, ridgeCz, 0.55, d + 0.2, yPeak - 0.12, yPeak + 0.26, angDeg, 3.0);
    }
  }

  function addSpire(arr, cx, cz, r, y0, y1, sides) {
    const s = sides || 8, tip = [cx, y1, cz];
    for (let i = 0; i < s; i++) {
      const a1 = (i / s) * Math.PI * 2, a2 = ((i + 1) / s) * Math.PI * 2;
      pushTri(arr, [cx + Math.cos(a2) * r, y0, cz + Math.sin(a2) * r], [cx + Math.cos(a1) * r, y0, cz + Math.sin(a1) * r], tip, [0, 0], [1, 0], [0.5, 2]);
    }
  }

  function addCopperDome(domeArr, trimArr, cx, cz, rBase, y0, domeH, segs) {
    const s = segs || 12, rings = 5;
    for (let ri = 0; ri < rings; ri++) {
      const t0 = ri / rings, t1 = (ri + 1) / rings;
      const r0 = rBase * Math.pow(Math.cos(t0 * Math.PI * 0.5), 0.78);
      const r1 = ri === rings - 1 ? 0.35 : rBase * Math.pow(Math.cos(t1 * Math.PI * 0.5), 0.78);
      const yy0 = y0 + domeH * Math.sin(t0 * Math.PI * 0.5);
      const yy1 = y0 + domeH * Math.sin(t1 * Math.PI * 0.5);
      for (let i = 0; i < s; i++) {
        const a1 = (i / s) * Math.PI * 2, a2 = ((i + 1) / s) * Math.PI * 2;
        pushQuad(
          domeArr,
          [cx + Math.cos(a2) * r0, yy0, cz + Math.sin(a2) * r0],
          [cx + Math.cos(a1) * r0, yy0, cz + Math.sin(a1) * r0],
          [cx + Math.cos(a1) * r1, yy1, cz + Math.sin(a1) * r1],
          [cx + Math.cos(a2) * r1, yy1, cz + Math.sin(a2) * r1],
          [i / s * 2, t0], [(i + 1) / s * 2, t0], [(i + 1) / s * 2, t1], [i / s * 2, t1]
        );
      }
    }
    addCylinder(trimArr, domeArr, cx, cz, rBase * 0.24, y0 + domeH - 0.3, y0 + domeH + 2.1, 8, 3.0);
    addSpire(domeArr, cx, cz, rBase * 0.28, y0 + domeH + 2.1, y0 + domeH + 4.5, 8);
  }

  function addCylinder(wallArr, roofArr, cx, cz, r, y0, y1, segs, floorH) {
    const s = segs || 28, vScale = (y1 - y0) / ((floorH || 3.8) * 4), circ = 2 * Math.PI * r;
    const topCenter = [cx, y1, cz];
    for (let i = 0; i < s; i++) {
      const a1 = (i / s) * Math.PI * 2, a2 = ((i + 1) / s) * Math.PI * 2;
      const x1 = cx + Math.cos(a1) * r, z1 = cz + Math.sin(a1) * r;
      const x2 = cx + Math.cos(a2) * r, z2 = cz + Math.sin(a2) * r;
      const u0 = (i / s) * (circ / 16), u1 = ((i + 1) / s) * (circ / 16);
      pushQuad(wallArr, [x2, y0, z2], [x1, y0, z1], [x1, y1, z1], [x2, y1, z2], [u0, 0], [u1, 0], [u1, vScale], [u0, vScale]);
      if (roofArr) {
        pushTri(roofArr, [x2, y1, z2], [x1, y1, z1], topCenter, [Math.cos(a2) * 0.5 + 0.5, Math.sin(a2) * 0.5 + 0.5], [Math.cos(a1) * 0.5 + 0.5, Math.sin(a1) * 0.5 + 0.5], [0.5, 0.5]);
      }
    }
  }

  function addCurvedWaveRoof(roofArr, glassArr, cx, cz, w, d, yBase, archH, angDeg) {
    const rad = (angDeg || 0) * DEG, ca = Math.cos(rad), sa = Math.sin(rad);
    const pos = (lx, ly, lz) => [cx + lx * ca - lz * sa, ly, cz + lx * sa + lz * ca];
    const hw = w * 0.5, hd = d * 0.5, segs = 14, pts = [];
    for (let i = 0; i <= segs; i++) {
      const s = i / segs, lz = -hd + s * d;
      const ly = yBase + archH * Math.pow(Math.sin(s * Math.PI), 0.78) + 1.5 * Math.sin(s * Math.PI * 2);
      pts.push([lz, Math.max(yBase, ly)]);
    }
    const uW = w / 12;
    for (let i = 0; i < segs; i++) {
      const [z0, y0] = pts[i], [z1, y1] = pts[i + 1];
      pushQuad(roofArr, pos(-hw, y0, z0), pos(-hw, y1, z1), pos(hw, y1, z1), pos(hw, y0, z0), [0, i / segs * 4], [0, (i + 1) / segs * 4], [uW, (i + 1) / segs * 4], [uW, i / segs * 4]);
      pushQuad(glassArr, pos(hw, yBase, z0), pos(hw, y0, z0), pos(hw, y1, z1), pos(hw, yBase, z1), [i / segs * 4, 0], [i / segs * 4, 1], [(i + 1) / segs * 4, 1], [(i + 1) / segs * 4, 0]);
      pushQuad(glassArr, pos(-hw, yBase, z1), pos(-hw, y1, z1), pos(-hw, y0, z0), pos(-hw, yBase, z0), [(i + 1) / segs * 4, 0], [(i + 1) / segs * 4, 1], [i / segs * 4, 1], [i / segs * 4, 0]);
    }
  }

  function addClockDial(accentArr, cx, cy, cz, r, normalX, normalZ) {
    const rx = normalZ, rz = -normalX, segs = 16, center = [cx, cy, cz];
    for (let i = 0; i < segs; i++) {
      const a1 = (i / segs) * Math.PI * 2, a2 = ((i + 1) / segs) * Math.PI * 2;
      const c1 = Math.cos(a1), s1 = Math.sin(a1), c2 = Math.cos(a2), s2 = Math.sin(a2);
      pushTri(
        accentArr, center,
        [cx + rx * c1 * r, cy + s1 * r, cz + rz * c1 * r],
        [cx + rx * c2 * r, cy + s2 * r, cz + rz * c2 * r],
        [0.5, 0.5], [0.5 + c1 * 0.48, 0.5 + s1 * 0.48], [0.5 + c2 * 0.48, 0.5 + s2 * 0.48]
      );
    }
  }

  function orientedFootprintBox(ring) {
    // 4-theta length-weighted dominant edge axis: snaps 100% square to real orthogonal building facades
    // even on chamfered, L-shaped, or irregular OSM polygons (zero diagonal rooftop boxes!)
    let sx = 0, sy = 0;
    const n = ring.length;
    for (let i = 0; i < n; i++) {
      const p1 = ring[i], p2 = ring[(i + 1) % n];
      const dx = p2[0] - p1[0], dz = p2[1] - p1[1];
      const L = Math.hypot(dx, dz);
      if (L < 0.25) continue;
      const a = Math.atan2(dz, dx);
      const w2 = L * L;
      sx += w2 * Math.cos(4 * a);
      sy += w2 * Math.sin(4 * a);
    }
    let ang = 0.25 * Math.atan2(sy, sx);
    const ca = Math.cos(-ang), sa = Math.sin(-ang);
    let minU = 1e9, maxU = -1e9, minV = 1e9, maxV = -1e9;
    for (const [x, z] of ring) {
      const u = x * ca - z * sa, v = x * sa + z * ca;
      if (u < minU) minU = u; if (u > maxU) maxU = u;
      if (v < minV) minV = v; if (v > maxV) maxV = v;
    }
    let w = maxU - minU, d = maxV - minV;
    const cu = (minU + maxU) * 0.5, cv = (minV + maxV) * 0.5;
    const ca2 = Math.cos(ang), sa2 = Math.sin(ang);
    const cx = cu * ca2 - cv * sa2, cz = cu * sa2 + cv * ca2;
    if (d > w) {
      const tmp = w; w = d; d = tmp;
      ang += Math.PI * 0.5;
    }
    return { cx, cz, w, d, angDeg: ang * RAD };
  }

  // Calibrated eave heights so spires, domes, sawtooths, drums, and A-frames rise authentically!
  const LANDMARK_EAVE_H = {
    M05: 16.0, M08: 31.5, M09: 19.5, M18: 11.8, M25: 18.5, M29: 17.5, M30: 17.0,
    M31: 17.5, M32: 19.5, M38: 16.0, M53: 10.6, M54: 15.0, M56: 16.5, M62: 4.2,
    M64: 13.5, M80: 23.5, M82: 14.5, M83: 19.5, FF09: 3.4,
  };

  function buildArchitecturalBuildingGeometry(b) {
    const wallArr   = { pos: [], norm: [], uv: [] }; // group 0: 512px PBR primary facade
    const roofArr   = { pos: [], norm: [], uv: [] }; // group 1: tactile slate/metal/gravel roof
    const trimArr   = { pos: [], norm: [], uv: [] }; // group 2: plinths, parapets, cornices, portico, ribs
    const accentArr = { pos: [], norm: [], uv: [] }; // group 3: copper domes, sawtooth glass, clock dials, MUMA glass, Purcell emerald wing

    const p = resolveProfile(b);
    const sp = p.special_massing || b.special || '';
    const totalH = b.h || 14;
    const h = LANDMARK_EAVE_H[b.id] !== undefined ? LANDMARK_EAVE_H[b.id] : totalH;
    const floors = Math.max(1, b.floors || Math.round(h / 3.8));
    const vScale = (h / Math.max(3.1, totalH / floors)) / 4.0;

    const isHistoric = ['waterhouse_sandstone', 'holy_name_sandstone_gothic', 'rylands_red_sandstone',
      'accrington_terracotta', 'edwardian_white_terracotta', 'neoclassical_brick_portland',
      'redbrick_georgian_halls', 'victorian_buff_stucco'].includes(p.facade_type);
    const isToblerone = sp === 'whitworth_toblerone' || p.roof_type === 'toblerone_aframe';
    const isGlasshouse = sp === 'firs_greenhouses' || p.roof_type === 'glass_greenhouse';

    const inners = (b.inners || []).map(r => cleanRing(ensureCCW(r)).reverse()).filter(r => r.length >= 3);
    const usedHoles = new Set();
    const cleanedOuters = [];

    for (const rawOuter of (b.outers || [])) {
      const outer = cleanRing(ensureCCW(rawOuter));
      if (outer.length < 3) continue;
      cleanedOuters.push(outer);

      let ox0 = 1e9, oz0 = 1e9, ox1 = -1e9, oz1 = -1e9;
      for (const [x, z] of outer) {
        if (x < ox0) ox0 = x; if (x > ox1) ox1 = x;
        if (z < oz0) oz0 = z; if (z > oz1) oz1 = z;
      }
      const myHoles = [];
      inners.forEach((hr, idx) => {
        if (usedHoles.has(idx)) return;
        const [hx, hz] = hr[0];
        if (hx >= ox0 && hx <= ox1 && hz >= oz0 && hz <= oz1) { myHoles.push(hr); usedHoles.add(idx); }
      });

      const extrudeWall = (ring, yStart, yEnd, targetArr, vMul) => {
        let acc = 0;
        for (let i = 0; i < ring.length; i++) {
          const p1 = ring[i], p2 = ring[(i + 1) % ring.length];
          const seg = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]);
          if (seg < 0.15) continue;
          const u0 = acc / 16.0, u1 = (acc + seg) / 16.0;
          acc += seg;
          pushQuad(targetArr, [p2[0], yStart, p2[1]], [p1[0], yStart, p1[1]], [p1[0], yEnd, p1[1]], [p2[0], yEnd, p2[1]], [u0, 0], [u1, 0], [u1, vMul], [u0, vMul]);
        }
      };

      if (sp === 'masdar_cantilever') {
        // M05 Masdar GEIC: transparent tall showcase glazed cleanroom base (0..5.8m) under bold overhanging dark charcoal upper volume!
        const insetBase = offsetRing(outer, -1.25);
        extrudeWall(insetBase, 0, 5.8, accentArr, 0.60);
        extrudeWall(outer, 5.8, h, wallArr, vScale * 0.68);
        for (let i = 0; i < outer.length; i++) {
          const ni = (i + 1) % outer.length;
          pushQuad(trimArr, [outer[i][0], 5.8, outer[i][1]], [outer[ni][0], 5.8, outer[ni][1]], [insetBase[ni][0], 5.8, insetBase[ni][1]], [insetBase[i][0], 5.8, insetBase[i][1]], [0, 0], [1, 0], [1, 1], [0, 1]);
        }
      } else if (sp === 'uni_place_drum') {
        // M18 University Place: lower podium in warm buff-sandstone/terracotta (#DFC7AC trimArr) + double-height crystal-clear glazed foyer (accentArr)!
        extrudeWall(outer, 0, 5.4, accentArr, 0.55);
        extrudeWall(outer, 5.4, h, trimArr, 0.45);
        addRingLedge(trimArr, outer, 5.1, 5.65, 0.14, -0.02);
      } else if (sp === 'whitworth_muma_wings') {
        // M64 The Whitworth: Dual-character OSM facade!
        // West Oxford Rd half (midX <= 130) = 1889 Victorian Red-Brick & Terracotta gallery;
        // East Whitworth Park half (midX > 130) = MUMA 2015 gleaming stainless-steel & full-height glass wings!
        let acc = 0;
        for (let i = 0; i < outer.length; i++) {
          const p1 = outer[i], p2 = outer[(i + 1) % outer.length];
          const seg = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]);
          if (seg < 0.15) continue;
          const u0 = acc / 16.0, u1 = (acc + seg) / 16.0;
          acc += seg;
          const midX = 0.5 * (p1[0] + p2[0]);
          const isMumaEast = midX > 130.0;
          pushQuad(
            isMumaEast ? accentArr : wallArr,
            [p2[0], 0, p2[1]], [p1[0], 0, p1[1]],
            [p1[0], h, p1[1]], [p2[0], h, p2[1]],
            [u0, 0], [u1, 0], [u1, isMumaEast ? vScale * 1.15 : vScale], [u0, isMumaEast ? vScale * 1.15 : vScale]
          );
        }
        for (const hr of myHoles) extrudeWall(hr, 0, h, wallArr, vScale);
      } else {
        extrudeWall(outer, 0, h, wallArr, vScale);
        for (const hr of myHoles) extrudeWall(hr, 0, h, wallArr, vScale);
      }

      // 1. Non-coplanar stepped architectural ground plinth (+0.11m outward)
      if (!isToblerone && !isGlasshouse && sp !== 'masdar_cantilever' && sp !== 'uni_place_drum' && h >= 8 && (isHistoric || b.val > 1100 || sp)) {
        addRingLedge(trimArr, outer, 0.02, Math.min(1.65, h * 0.12), 0.11, -0.02);
      }

      // 2. Non-coplanar signature horizontal projecting concrete slabs / limestone bands (+0.14..0.18m outward)
      if (sp === 'stopford_stepped_slabs') {
        for (let fy = 4.8; fy < h - 2.0; fy += 5.0) addRingLedge(trimArr, outer, fy, fy + 0.68, 0.18, -0.02);
      } else if (sp === 'kilburn_brick_piers') {
        for (let fy = 4.2; fy < h - 1.5; fy += 4.3) addRingLedge(trimArr, outer, fy, fy + 0.42, 0.14, -0.02);
      } else if (sp === 'sackville_palace' || sp === 'ambs_limestone_podium' || sp === 'hyatt_stepped_tower') {
        const step = sp === 'hyatt_stepped_tower' ? 9.5 : 7.5;
        for (let fy = step; fy < h - 3.0; fy += step) addRingLedge(trimArr, outer, fy, fy + 0.42, 0.13, -0.02);
      }

      // 3. Non-coplanar raised parapet coping + recessed roof deck (ZERO Z-fighting!)
      if (!isToblerone && !isGlasshouse) {
        const parapetTop = sp === 'aglc_gold_diagrid' ? h + 0.85 : h + 0.56;
        const parapetOut = isHistoric ? 0.14 : 0.10;
        addRingLedge(trimArr, outer, h - 0.12, parapetTop, parapetOut, -0.26);
        for (const hr of myHoles) addRingLedge(trimArr, hr, h - 0.10, h + 0.46, 0.08, -0.20);
      }

      // Triangulated recessed roof deck sitting at y = h + 0.02
      const contour = outer.map(pt => new THREE.Vector2(pt[0], pt[1]));
      const holeVecs = myHoles.map(hr => hr.map(pt => new THREE.Vector2(pt[0], pt[1])));
      const allPts = [...outer];
      myHoles.forEach(hr => allPts.push(...hr));
      let tris = [];
      try { tris = THREE.ShapeUtils.triangulateShape(contour, holeVecs); } catch (e) {}
      for (const [ia, ib, ic] of tris) {
        const pa = allPts[ia], pb = allPts[ib], pc = allPts[ic];
        roofArr.pos.push(pa[0], h + 0.02, pa[1], pc[0], h + 0.02, pc[1], pb[0], h + 0.02, pb[1]);
        roofArr.norm.push(0, 1, 0, 0, 1, 0, 0, 1, 0);
        roofArr.uv.push(pa[0] / 22, pa[1] / 22, pc[0] / 22, pc[1] / 22, pb[0] / 22, pb[1] / 22);
      }

      // 4. Per-Outer Roof Forms (Toblerones, Glasshouses, Historic Pitched Slate/Westmorland, Modern Penthouses)
      if (isToblerone) {
        const ob = orientedFootprintBox(outer);
        if (ob.w > 16 && ob.d > 14) {
          addPitchedRoof(roofArr, wallArr, ob.cx, ob.cz, ob.w * 0.96, ob.d * 0.90, h + 0.04, h + 11.6, ob.angDeg, 0.0);
          addBox(trimArr, trimArr, ob.cx, ob.cz, ob.w * 0.97, 0.65, h + 11.4, h + 11.95, ob.angDeg, 3.0);
        } else {
          addPitchedRoof(roofArr, wallArr, ob.cx, ob.cz, ob.w * 0.94, ob.d * 0.94, h + 0.04, h + 4.8, ob.angDeg, 0.42);
        }
      } else if (isGlasshouse) {
        const ob = orientedFootprintBox(outer);
        if (ob.w > 5 && ob.d > 4) {
          addPitchedRoof(accentArr, accentArr, ob.cx, ob.cz, ob.w * 0.92, ob.d * 0.88, h + 0.04, h + Math.min(4.2, ob.d * 0.36), ob.angDeg, 0.0);
        }
      } else if (p.roof_type === 'pitched_slate' &&
          !['whitworth_tower', 'whitworth_hall', 'john_owens_gables', 'sackville_palace', 'holy_name_spire', 'rylands_gothic', 'sam_alex_portico', 'whitworth_muma_wings', 'museum_gothic_purcell'].includes(sp)) {
        const ob = orientedFootprintBox(outer);
        if (ob.w > 8 && ob.d > 6.5 && myHoles.length === 0) {
          const rw = ob.w * 0.88, rd = Math.min(22, ob.d * 0.76);
          addPitchedRoof(roofArr, wallArr, ob.cx, ob.cz, rw, rd, h + 0.05, h + Math.min(7.2, Math.max(3.0, rd * 0.34)), ob.angDeg, 0.16);
        }
      } else if (!sp && b.val > 1300 && floors >= 3 && myHoles.length === 0) {
        const ob = orientedFootprintBox(outer);
        if (ob.w > 20 && ob.d > 15) {
          const pw = Math.min(22, ob.w * 0.38), pd = Math.min(12, ob.d * 0.30);
          addBox(trimArr, roofArr, ob.cx, ob.cz, pw, pd, h + 0.06, h + 2.3, ob.angDeg, 3.0);
          addBox(accentArr, accentArr, ob.cx, ob.cz, pw * 0.55, pd * 0.45, h + 2.3, h + 3.0, ob.angDeg, 3.0);
        }
      }
    }

    // ------------------------------------------------------------------------
    // 5. BESPOKE 3D LANDMARK ARCHITECTURAL MASSING (All 33 Researched Landmarks!)
    // ------------------------------------------------------------------------
    switch (sp) {
      case 'whitworth_tower': {
        addPitchedRoof(roofArr, wallArr, -153, 248.5, 50, 16, h + 0.05, h + 7.2, 62, 0.10);
        const tcx = -141.2, tcz = 258.7, tang = -27;
        addBox(wallArr, roofArr, tcx, tcz, 11.0, 11.4, h - 2.0, 35.2, tang, 4.0);
        addBox(trimArr, trimArr, tcx, tcz, 11.7, 12.1, 26.2, 26.9, tang, 3.0);
        addBox(trimArr, trimArr, tcx, tcz, 11.9, 12.3, 34.4, 35.4, tang, 3.0);
        const rad = tang * DEG, ca = Math.cos(rad), sa = Math.sin(rad);
        for (const f of [{ nx: ca, nz: sa, d: 5.72 }, { nx: -ca, nz: -sa, d: 5.72 }, { nx: -sa, nz: ca, d: 5.92 }, { nx: sa, nz: -ca, d: 5.92 }]) {
          addClockDial(accentArr, tcx + f.nx * f.d, 30.6, tcz + f.nz * f.d, 2.05, f.nx, f.nz);
        }
        addPitchedRoof(roofArr, roofArr, tcx, tcz, 11.6, 12.0, 35.4, 44.6, tang, 0.48);
        addSpire(trimArr, tcx, tcz, 0.85, 44.0, 47.6, 6);
        for (const [px, pz] of [[-146.5, 256.8], [-138.6, 251.6], [-134.1, 260.3], [-143.9, 265.5]]) {
          addBox(trimArr, trimArr, px, pz, 1.7, 1.7, 30.5, 36.6, tang, 4.0);
          addSpire(trimArr, px, pz, 1.25, 36.6, 40.8, 4);
        }
        break;
      }
      case 'whitworth_hall': {
        addPitchedRoof(roofArr, wallArr, -124.3, 296.1, 47.5, 18.2, h + 0.05, h + 9.8, 62, 0.0);
        addBox(trimArr, roofArr, -124.3, 296.1, 3.2, 3.2, h + 8.5, h + 13.0, 62, 3.0);
        addSpire(roofArr, -124.3, 296.1, 2.0, h + 13.0, h + 17.2, 8);
        for (const [tx, tz] of [[-108.0, 309.0], [-121.8, 316.0]]) {
          addBox(wallArr, trimArr, tx, tz, 5.2, 5.2, h - 1.5, 27.8, -27, 4.0);
          addBox(trimArr, trimArr, tx, tz, 5.7, 5.7, 27.2, 28.0, -27, 3.0);
          addSpire(roofArr, tx, tz, 3.5, 28.0, 35.2, 6);
        }
        break;
      }
      case 'john_owens_gables': {
        addPitchedRoof(roofArr, wallArr, -202, 299, 86, 13.5, h + 0.05, h + 6.6, 63, 0.06);
        addPitchedRoof(roofArr, wallArr, -226, 267, 33, 11.5, h + 0.05, h + 6.0, -27, 0.08);
        addPitchedRoof(roofArr, wallArr, -177, 337, 22, 10.5, h + 0.05, h + 5.8, -27, 0.08);
        addBox(trimArr, roofArr, -202, 299, 4.0, 4.0, h + 5.5, h + 9.2, 63, 3.0);
        addSpire(roofArr, -202, 299, 2.5, h + 9.2, h + 12.8, 8);
        break;
      }
      case 'museum_gothic_purcell': {
        // M25 Manchester Museum: Alfred Waterhouse Gothic slate roof + Purcell's 2023 emerald green-glazed terracotta extension (#3E7058)!
        if (cleanedOuters.length) {
          const ob = orientedFootprintBox(cleanedOuters[0]);
          addPitchedRoof(roofArr, wallArr, ob.cx, ob.cz, ob.w * 0.90, Math.min(20, ob.d * 0.78), h + 0.05, h + 6.8, ob.angDeg, 0.08);
        }
        // Purcell's 2023 2-storey emerald green-glazed terracotta wing projecting cleanly proud in the open SW museum courtyard!
        addBox(accentArr, roofArr, -188.2, 209.6, 24.0, 12.2, 0.04, 12.6, 60.8, 3.8);
        addBox(trimArr, trimArr, -188.2, 209.6, 24.6, 12.8, 12.3, 12.95, 60.8, 3.0);
        // Sculptural emerald terracotta entrance gallery cornice + recessed top skylight
        addBox(accentArr, accentArr, -188.2, 209.6, 14.0, 6.2, 12.95, 14.2, 60.8, 3.0);
        break;
      }
      case 'beyer_gothic':
      case 'christie_gothic':
      case 'dover_gothic_gable': {
        if (cleanedOuters.length) {
          const ob = orientedFootprintBox(cleanedOuters[0]);
          addPitchedRoof(roofArr, wallArr, ob.cx, ob.cz, ob.w * 0.88, Math.min(20, ob.d * 0.76), h + 0.05, h + 6.6, ob.angDeg, 0.08);
        }
        break;
      }
      case 'sackville_palace': {
        // M80 Sackville Street Building: Accrington red brick + Burmantofts terracotta + 4 verdigris green copper domes + central pediment + Godlee Observatory dome!
        addPitchedRoof(roofArr, wallArr, -211.3, -916.8, 112, 18.5, h + 0.05, h + 6.6, -21.5, 0.08);
        addPitchedRoof(roofArr, wallArr, -187.0, -856.0, 108, 18.5, h + 0.05, h + 6.6, -21.5, 0.08);
        addPitchedRoof(roofArr, wallArr, -249.0, -886.0, 56, 16.0, h + 0.05, h + 6.2, 68.5, 0.08);
        addPitchedRoof(roofArr, wallArr, -150.0, -898.0, 58, 16.0, h + 0.05, h + 6.2, 68.5, 0.08);
        for (const [tx, tz] of [[-257, -900], [-161, -935], [-145, -876], [-238, -842]]) {
          addBox(wallArr, trimArr, tx, tz, 12.0, 12.0, h - 1.5, 31.2, -21.5, 4.0);
          addBox(trimArr, trimArr, tx, tz, 12.8, 12.8, 30.6, 31.8, -21.5, 3.0);
          addCopperDome(accentArr, trimArr, tx, tz, 5.9, 31.8, 6.2, 12);
        }
        // Central Sackville Street Entrance Clock Gable + Copper Cupola
        addBox(trimArr, trimArr, -206, -922, 18.0, 10.0, h - 1.0, 30.2, -21.5, 4.0);
        addPitchedRoof(trimArr, trimArr, -206, -922, 18.5, 10.5, 30.2, 34.0, -21.5, 0.0);
        addCopperDome(accentArr, trimArr, -206, -922, 3.2, 33.6, 3.8, 10);
        // Iconic Godlee Observatory hemispherical green-copper dome on the south-west wing!
        addCylinder(trimArr, trimArr, -228, -860, 4.2, h + 4.5, h + 7.6, 14, 3.0);
        addCopperDome(accentArr, trimArr, -228, -860, 4.3, h + 7.6, 4.0, 12);
        break;
      }
      case 'mecd_sawtooth': {
        // M08 Nancy Rothwell (MECD): 7 bold 3D Sawtooth North-Light Glazed Factory-Heritage Roof Bays!
        if (cleanedOuters.length) {
          const ob = orientedFootprintBox(cleanedOuters[0]);
          addSawtoothBays(roofArr, accentArr, trimArr, ob.cx, ob.cz, ob.w * 0.92, ob.d * 0.84, h + 0.08, h + 7.2, ob.angDeg, 7);
        }
        break;
      }
      case 'mecd_workshop_b': {
        // M09 Engineering Building B: 3 matching bold Sawtooth North-Light Glazed Roof Bays!
        if (cleanedOuters.length) {
          const ob = orientedFootprintBox(cleanedOuters[0]);
          addSawtoothBays(roofArr, accentArr, trimArr, ob.cx, ob.cz, ob.w * 0.88, ob.d * 0.82, h + 0.08, h + 5.6, ob.angDeg, 3);
        }
        break;
      }
      case 'avila_sawtooth': {
        // M53 Avila House: Iconic 1960 4-bay modernist sawtooth north-light roofline!
        if (cleanedOuters.length) {
          const ob = orientedFootprintBox(cleanedOuters[0]);
          addSawtoothBays(roofArr, accentArr, trimArr, ob.cx, ob.cz, ob.w * 0.86, ob.d * 0.80, h + 0.08, h + 3.4, ob.angDeg, 4);
        }
        break;
      }
      case 'aqa_octagonal_pyramid': {
        // M56 AQA Building: Bold 1962 octagonal geometry + pointed olive-green pyramidal roof cap!
        if (cleanedOuters.length) {
          const ob = orientedFootprintBox(cleanedOuters[0]);
          addSpire(roofArr, ob.cx, ob.cz, Math.min(ob.w, ob.d) * 0.44, h + 0.06, h + 9.0, 8);
        }
        break;
      }
      case 'uni_place_drum': {
        // M18 University Place ("The Tin Can"): Cantilevered 36-segment Brushed Pewter Ribbed Zinc Drum (wallArr!) above warm buff-terracotta & glass podium!
        const dcx = -143.8, dcz = 144.5, dR = 18.35;
        addCylinder(wallArr, roofArr, dcx, dcz, dR, h - 0.5, 31.4, 36, 4.2);
        // Sculptural brushed silver metallic cornice & underside cantilever rings
        addCylinder(roofArr, null, dcx, dcz, dR + 0.28, h - 0.5, h + 0.55, 36, 3.0);
        addCylinder(roofArr, null, dcx, dcz, dR + 0.24, 30.8, 31.8, 36, 3.0);
        addCylinder(roofArr, roofArr, dcx, dcz, dR * 0.54, 31.4, 32.8, 24, 3.0);
        // Architectural glazed foyer skylight atrium & stepped terracotta roof ribs on podium deck behind the drum!
        addBox(trimArr, roofArr, -109.5, 121.0, 32.0, 22.0, h + 0.06, h + 1.15, -28.8, 3.0);
        addPitchedRoof(accentArr, accentArr, -109.5, 121.0, 26.0, 14.0, h + 1.15, h + 3.6, -28.8, 0.12);
        // Crisp warm-terracotta skylight structural cross-ribs
        const rRad = -28.8 * DEG, rUx = Math.cos(rRad), rUz = Math.sin(rRad);
        for (const off of [-9.0, 0.0, 9.0]) {
          addBox(trimArr, trimArr, -109.5 + rUx * off, 121.0 + rUz * off, 0.65, 14.8, h + 1.12, h + 3.72, -28.8, 3.0);
        }
        break;
      }
      case 'ngi_black_veil': {
        // M69 National Graphene Institute: Setback luminous icy-blue glazed rooftop pavilion & green roof terrace behind jet-black perforated veil!
        if (cleanedOuters.length) {
          const ob = orientedFootprintBox(cleanedOuters[0]);
          addBox(accentArr, roofArr, ob.cx, ob.cz, ob.w * 0.62, ob.d * 0.58, h + 0.08, h + 3.5, ob.angDeg, 3.5);
          addBox(trimArr, roofArr, ob.cx, ob.cz, ob.w * 0.68, ob.d * 0.64, h + 3.5, h + 4.0, ob.angDeg, 3.0);
        }
        break;
      }
      case 'aglc_gold_diagrid': {
        // M43 Alan Gilbert Learning Commons: Sleek, facade-aligned glazed skylight lantern framed by slim champagne-gold mullions (no solid beige lid!)
        if (cleanedOuters.length) {
          const ob = orientedFootprintBox(cleanedOuters[0]);
          const lw = ob.w * 0.34, ld = ob.d * 0.28;
          // Recessed gleaming skylight glass atrium box + slight pitched skylight glass roof
          addBox(accentArr, accentArr, ob.cx, ob.cz, lw, ld, h + 0.08, h + 1.85, ob.angDeg, 3.0);
          addPitchedRoof(accentArr, accentArr, ob.cx, ob.cz, lw * 0.96, ld * 0.94, h + 1.85, h + 2.75, ob.angDeg, 0.14);
          // Slim champagne-gold perimeter framing rails (open top so skylight glass gleams!)
          const rad = ob.angDeg * DEG, ux = Math.cos(rad), uz = Math.sin(rad), vx = -uz, vz = ux;
          for (const s of [-1, 1]) {
            addBox(trimArr, trimArr, ob.cx + vx * (ld * 0.5 + 0.18) * s, ob.cz + vz * (ld * 0.5 + 0.18) * s, lw + 0.72, 0.36, h + 0.08, h + 2.05, ob.angDeg, 3.0);
            addBox(trimArr, trimArr, ob.cx + ux * (lw * 0.5 + 0.18) * s, ob.cz + uz * (lw * 0.5 + 0.18) * s, 0.36, ld + 0.72, h + 0.08, h + 2.05, ob.angDeg, 3.0);
          }
          // Delicate champagne skylight ridge bar
          addBox(trimArr, trimArr, ob.cx, ob.cz, lw * 0.98, 0.32, h + 2.68, h + 2.92, ob.angDeg, 3.0);
        }
        break;
      }
      case 'sam_alex_portico': {
        // M47 Samuel Alexander Building: Historic pitched slate wings + 6-column Portland limestone portico & pediment on North front + South glass atrium!
        addPitchedRoof(roofArr, wallArr, -138, 415, 58, 16, h + 0.05, h + 4.8, -25.5, 0.14);
        addPitchedRoof(roofArr, wallArr, -148, 456, 72, 16, h + 0.05, h + 4.8, 64.5, 0.14);
        const px = -139.0, pz = 403.5, pang = -25.5;
        const rad = pang * DEG, ux = Math.cos(rad), uz = Math.sin(rad), nx = uz, nz = -ux;
        const pcx = px + nx * 2.4, pcz = pz + nz * 2.4;
        addBox(trimArr, trimArr, pcx, pcz, 20.5, 5.2, 0.02, 1.4, pang, 3.0);
        for (let ci = 0; ci < 6; ci++) {
          const off = -8.2 + ci * 3.28;
          const colX = pcx + ux * off + nx * 1.4, colZ = pcz + uz * off + nz * 1.4;
          addBox(trimArr, trimArr, colX, colZ, 1.5, 1.5, 1.4, 2.2, pang, 3.0);
          addCylinder(trimArr, trimArr, colX, colZ, 0.54, 2.2, 11.4, 12, 4.0);
          addBox(trimArr, trimArr, colX, colZ, 1.65, 1.65, 11.4, 12.2, pang, 3.0);
        }
        addBox(trimArr, trimArr, pcx, pcz, 21.4, 5.6, 12.2, 14.2, pang, 3.0);
        addPitchedRoof(roofArr, trimArr, pcx, pcz, 21.8, 6.0, 14.2, 17.6, pang, 0.0);
        addPitchedRoof(accentArr, accentArr, -114, 464, 44, 26, h - 1.2, h + 3.2, -25.5, 0.12);
        break;
      }
      case 'whitworth_muma_wings': {
        // M64 The Whitworth: 1889 Victorian Red-Brick Pitched Slate Gallery (West, x<=130) + MUMA 2015 Glass & Stainless Park Pavilion (East, x>130)!
        addPitchedRoof(roofArr, wallArr, 102, 878, 48, 22, h + 0.05, h + 5.8, -16.3, 0.14);
        addBox(trimArr, trimArr, 92, 882, 4.8, 4.8, h + 3.8, h + 7.2, -16.3, 3.0);
        addSpire(roofArr, 92, 882, 2.8, h + 7.2, h + 10.6, 8);
        // MUMA 2015 cantilevered stainless-steel & glass Landscape Gallery & Art Garden roof skylights projecting boldly on east Whitworth Park side!
        addBox(accentArr, accentArr, 152.5, 862.0, 34.0, 12.0, h + 0.06, h + 2.1, -16.3, 3.0);
        addBox(trimArr, roofArr, 152.5, 862.0, 35.2, 13.0, h + 1.95, h + 2.45, -16.3, 3.0);
        addBox(accentArr, accentArr, 154.0, 884.0, 32.0, 10.5, h + 0.06, h + 1.9, -16.3, 3.0);
        addBox(trimArr, roofArr, 154.0, 884.0, 33.0, 11.4, h + 1.78, h + 2.25, -16.3, 3.0);
        break;
      }
      case 'renold_sawtooth_concrete': {
        // M81 Renold Building: Iconic 1962 Grade II white zigzag faceted precast concrete elevation aligned dead-square to SE facade (-20.4°)!
        const sx = -156.5, sz = -725.6, ang = -20.4;
        const rad = ang * DEG, ux = Math.cos(rad), uz = Math.sin(rad);
        const nx = -uz, nz = ux; // outward toward SE Altrincham St
        for (let k = 0; k < 7; k++) {
          const cx = sx + ux * (k * 7.2) + nx * 1.15, cz = sz + uz * (k * 7.2) + nz * 1.15;
          addBox(trimArr, trimArr, cx, cz, 2.2, 2.2, 4.8, h - 0.8, ang + 45, 4.0);
        }
        // Clean rectilinear modernist rooftop concrete plant screen aligned square to -21.4° facade axes!
        if (cleanedOuters.length) {
          const ob = orientedFootprintBox(cleanedOuters[0]);
          addBox(trimArr, roofArr, ob.cx, ob.cz, ob.w * 0.40, ob.d * 0.30, h + 0.08, h + 2.9, ob.angDeg, 3.0);
          addBox(accentArr, accentArr, ob.cx, ob.cz, ob.w * 0.24, ob.d * 0.16, h + 2.9, h + 3.6, ob.angDeg, 3.0);
        }
        break;
      }
      case 'schuster_drum': {
        // M35 Schuster Building: Sculptural cantilevered circular Bragg lecture theatre drum at exact OSM arc (49.5, 131.0)!
        addCylinder(trimArr, roofArr, 49.5, 131.0, 12.15, 5.2, 19.2, 24, 4.0);
        addCylinder(wallArr, roofArr, 49.5, 131.0, 12.45, 17.8, 19.6, 24, 3.0);
        addBox(trimArr, roofArr, 52.0, 90.0, 28, 15, h + 0.08, h + 2.8, 56.5, 3.0);
        break;
      }
      case 'stopford_stepped_slabs': {
        for (const [tx, tz] of [[104, 384], [168, 412], [96, 466]]) {
          addBox(wallArr, roofArr, tx, tz, 13.5, 12.0, h + 0.08, h + 5.2, -28.6, 3.8);
          addBox(trimArr, trimArr, tx, tz, 14.0, 12.5, h + 4.8, h + 5.5, -28.6, 3.0);
        }
        break;
      }
      case 'kilburn_brick_piers': {
        if (cleanedOuters.length) {
          const ob = orientedFootprintBox(cleanedOuters[0]);
          addBox(trimArr, roofArr, ob.cx, ob.cz, ob.w * 0.42, ob.d * 0.36, h + 0.08, h + 2.8, ob.angDeg, 3.0);
        }
        break;
      }
      case 'turing_louvered_atrium': {
        // M27 Alan Turing Building: Tall louvered glass central atrium + PV roof canopy bridging both wings!
        addBox(accentArr, accentArr, 8.5, 14.5, 52.0, 14.0, 0.05, h + 2.2, -28.8, 4.2);
        addPitchedRoof(accentArr, trimArr, 8.5, 14.5, 52.5, 14.5, h + 2.2, h + 5.2, -28.8, 0.08);
        break;
      }
      case 'main_library_atrium': {
        addBox(accentArr, accentArr, -248, 418, 28, 22, h + 0.08, h + 3.2, 64.9, 3.2);
        break;
      }
      case 'holy_name_spire': {
        // M54 Holy Name Church: Warm buff-ochre Warwick sandstone Gothic nave + Adrian Gilbert Scott's monumental 1928 square-to-octagonal Gothic lantern tower!
        addPitchedRoof(roofArr, wallArr, 30, 398, 48, 19.5, h + 0.05, h + 9.6, -34, 0.04);
        addPitchedRoof(roofArr, wallArr, 28, 400, 22, 34, h + 0.05, h + 8.6, -34, 0.04);
        // Monumental square-to-octagonal Gothic crossing lantern tower (rising cleanly to ~45m!)
        addBox(wallArr, trimArr, 10.4, 406.0, 12.2, 12.2, h - 1.5, 29.0, -33, 4.0);
        addBox(trimArr, trimArr, 10.4, 406.0, 12.8, 12.8, 28.4, 29.4, -33, 3.0);
        addCylinder(wallArr, trimArr, 10.4, 406.0, 6.2, 29.4, 41.5, 8, 4.0);
        addCylinder(trimArr, trimArr, 10.4, 406.0, 6.6, 40.8, 42.2, 8, 3.0);
        addSpire(roofArr, 10.4, 406.0, 5.4, 42.2, 47.0, 8);
        // 4 Corner turret pinnacles on the square tower stage
        for (const [dx, dz] of [[-5.6, -5.6], [5.6, -5.6], [5.6, 5.6], [-5.6, 5.6]]) {
          addSpire(trimArr, 10.4 + dx, 406.0 + dz, 1.35, 29.4, 34.8, 4);
        }
        break;
      }
      case 'rylands_gothic': {
        // M83 John Rylands Library (Deansgate): Deep Penrith Red Sandstone Gothic cathedral roof + twin front lantern towers + side buttresses!
        if (cleanedOuters.length) {
          const ob = orientedFootprintBox(cleanedOuters[0]);
          addPitchedRoof(roofArr, wallArr, ob.cx, ob.cz, ob.w * 0.90, Math.min(20, ob.d * 0.76), h + 0.05, h + 8.6, ob.angDeg, 0.04);
          const rad = ob.angDeg * DEG, ux = Math.cos(rad), uz = Math.sin(rad), nx = -uz, nz = ux;
          for (const side of [-1, 1]) {
            const tx = ob.cx + side * ob.w * 0.32 * ux, tz = ob.cz + side * ob.w * 0.32 * uz;
            addBox(wallArr, trimArr, tx, tz, 7.6, 7.6, h - 1.5, 29.2, ob.angDeg, 4.0);
            addBox(trimArr, trimArr, tx, tz, 8.2, 8.2, 28.6, 29.5, ob.angDeg, 3.0);
            addSpire(roofArr, tx, tz, 4.8, 29.5, 36.2, 8);
          }
          for (let k = -2; k <= 2; k++) {
            for (const s of [-1, 1]) {
              const bx = ob.cx + k * 8.2 * ux + s * (ob.d * 0.5 + 0.65) * nx;
              const bz = ob.cz + k * 8.2 * uz + s * (ob.d * 0.5 + 0.65) * nz;
              addBox(trimArr, trimArr, bx, bz, 1.4, 1.5, 0.02, h + 1.2, ob.angDeg, 4.0);
              addSpire(trimArr, bx, bz, 0.95, h + 1.2, h + 3.6, 4);
            }
          }
        }
        break;
      }
      case 'aquatics_wave': {
        if (cleanedOuters.length) {
          const ob = orientedFootprintBox(cleanedOuters[0]);
          addCurvedWaveRoof(roofArr, accentArr, ob.cx, ob.cz, ob.w * 0.94, ob.d * 0.88, h + 0.05, 8.6, ob.angDeg);
        }
        break;
      }
      case 'hyatt_stepped_tower': {
        if (cleanedOuters.length) {
          const ob = orientedFootprintBox(cleanedOuters[0]);
          addBox(accentArr, roofArr, ob.cx, ob.cz, ob.w * 0.76, ob.d * 0.72, h + 0.08, h + 3.8, ob.angDeg, 3.8);
          addBox(trimArr, trimArr, ob.cx, ob.cz, ob.w * 0.80, ob.d * 0.76, h + 3.5, h + 4.1, ob.angDeg, 3.0);
        }
        break;
      }
      case 'royce_fin_tower': {
        if (cleanedOuters.length) {
          const ob = orientedFootprintBox(cleanedOuters[0]);
          addBox(accentArr, roofArr, ob.cx, ob.cz, ob.w * 0.68, ob.d * 0.64, h + 0.08, h + 4.2, ob.angDeg, 4.2);
          addBox(trimArr, roofArr, ob.cx, ob.cz, ob.w * 0.72, ob.d * 0.68, h + 3.9, h + 4.5, ob.angDeg, 3.0);
        }
        break;
      }
      case 'ambs_limestone_podium': {
        if (cleanedOuters.length) {
          const ob = orientedFootprintBox(cleanedOuters[0]);
          addBox(trimArr, roofArr, ob.cx, ob.cz, ob.w * 0.56, ob.d * 0.48, h + 0.08, h + 2.6, ob.angDeg, 3.0);
        }
        break;
      }
      default:
        break;
    }

    // Merge 4 material groups cleanly into single BufferGeometry
    const groups = [wallArr, roofArr, trimArr, accentArr];
    let totalFloats = 0, totalUVFloats = 0;
    for (const g of groups) { totalFloats += g.pos.length; totalUVFloats += g.uv.length; }
    const pos = new Float32Array(totalFloats);
    const norm = new Float32Array(totalFloats);
    const uv = new Float32Array(totalUVFloats);

    const geo = new THREE.BufferGeometry();
    let pOff = 0, uOff = 0, vStart = 0;
    for (let gi = 0; gi < groups.length; gi++) {
      const g = groups[gi];
      const vCount = g.pos.length / 3;
      if (vCount > 0) {
        pos.set(g.pos, pOff); norm.set(g.norm, pOff); uv.set(g.uv, uOff);
        geo.addGroup(vStart, vCount, gi);
        pOff += g.pos.length; uOff += g.uv.length; vStart += vCount;
      }
    }

    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('normal', new THREE.BufferAttribute(norm, 3));
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    geo.computeBoundingBox();
    geo.computeBoundingSphere();

    if (geo.boundingBox) _buildingTopY[b.id] = geo.boundingBox.max.y;
    return geo;
  }

  function getBuildingTopY(b) {
    if (b && _buildingTopY[b.id] !== undefined) return _buildingTopY[b.id];
    return (b && b.h) || 16;
  }

  // --------------------------------------------------------------------------
  // Bespoke Real-Manchester Architectural Elevation SVG Generator (.pc-card)
  // --------------------------------------------------------------------------
  function makeBannerSVG(b, isNight, catColor) {
    const night = isNight !== undefined ? !!isNight : _isNight;
    const p = resolveProfile(b);
    const sp = p.special_massing || b.special || '';
    const accentCol = catColor || '#5b1f82';

    const skyTop = night ? '#141c30' : '#cfe2f3';
    const skyBot = night ? '#242e47' : '#f4eee0';
    const turfCol = night ? '#273824' : '#90ab67';
    const wall = p.wall_hex || '#b89674';
    const trim = p.trim_hex || '#e2d7c5';
    const roof = p.roof_hex || '#4d5560';
    const winCol = p.window_hex || '#2c3f50';
    const lit = (idx) => (night && (idx % 3 !== 1)) ? (p.night_emissive_hex || '#ffdf96') : winCol;

    let hero = '';
    if (sp === 'whitworth_tower' || b.id === 'M32') {
      hero = `
        <rect x="64" y="64" width="166" height="48" fill="${wall}" stroke="${trim}" stroke-width="1.2"/>
        <polygon points="60,64 147,48 234,64" fill="${roof}"/>
        <rect x="192" y="24" width="38" height="88" fill="${wall}" stroke="${trim}" stroke-width="1.4"/>
        <polygon points="189,24 211,4 233,24" fill="${roof}"/>
        <polygon points="190,24 193,14 196,24" fill="${trim}"/>
        <polygon points="226,24 229,14 232,24" fill="${trim}"/>
        <circle cx="211" cy="40" r="8.5" fill="${night ? '#ffe7a6' : '#f7f0dc'}" stroke="#bfa05a" stroke-width="1.8"/>
        <line x1="211" y1="40" x2="207" y2="37" stroke="#222" stroke-width="1.4"/>
        <line x1="211" y1="40" x2="215" y2="36" stroke="#222" stroke-width="1.2"/>
        ${[76, 98, 120, 142, 164].map((x, i) => `<path d="M${x},102 V76 Q${x + 6},68 ${x + 12},76 V102 Z" fill="${lit(i)}"/>`).join('')}
      `;
    } else if (sp === 'sackville_palace' || b.id === 'M80') {
      hero = `
        <rect x="62" y="54" width="220" height="58" fill="${wall}" stroke="${trim}" stroke-width="1.4"/>
        <rect x="62" y="72" width="220" height="5" fill="${trim}"/>
        <rect x="62" y="92" width="220" height="4" fill="${trim}"/>
        <rect x="54" y="42" width="32" height="70" fill="${wall}" stroke="${trim}" stroke-width="1.4"/>
        <path d="M56,42 Q70,18 84,42 Z" fill="#4C8C77" stroke="#366556" stroke-width="1"/>
        <rect x="258" y="42" width="32" height="70" fill="${wall}" stroke="${trim}" stroke-width="1.4"/>
        <path d="M260,42 Q274,18 288,42 Z" fill="#4C8C77" stroke="#366556" stroke-width="1"/>
        <polygon points="148,54 172,34 196,54" fill="${trim}" stroke="${wall}" stroke-width="1"/>
        <path d="M164,34 Q172,20 180,34 Z" fill="#4C8C77"/>
        ${[96, 116, 136, 196, 216, 236].map((x, i) => `
          <rect x="${x}" y="59" width="11" height="11" rx="3" fill="${lit(i)}" stroke="${trim}" stroke-width="1"/>
          <rect x="${x}" y="79" width="11" height="11" rx="1" fill="${lit(i + 2)}" stroke="${trim}" stroke-width="1"/>
          <path d="M${x},112 V100 Q${x + 5.5},95 ${x + 11},100 V112 Z" fill="${lit(i + 1)}"/>
        `).join('')}
      `;
    } else if (sp === 'mecd_sawtooth' || sp === 'mecd_workshop_b' || b.id === 'M08' || b.id === 'M09') {
      const bays = [66, 98, 130, 162, 194, 226, 258];
      hero = `
        ${bays.map(x => `<polygon points="${x},48 ${x + 8},32 ${x + 32},48" fill="${roof}" stroke="#2D3138" stroke-width="0.9"/>
          <polygon points="${x},48 ${x + 8},32 ${x + 8},48" fill="${night ? '#ffe19c' : '#8AB0C8'}"/>`).join('')}
        <rect x="64" y="48" width="224" height="64" fill="${wall}" stroke="#2D3138" stroke-width="1.4"/>
        ${bays.map((x, i) => `
          <rect x="${x + 5}" y="54" width="22" height="24" fill="${lit(i)}" stroke="#2D3138" stroke-width="1.2"/>
          <rect x="${x + 5}" y="82" width="22" height="24" fill="${lit(i + 1)}" stroke="#2D3138" stroke-width="1.2"/>
        `).join('')}
      `;
    } else if (sp === 'ngi_black_veil' || b.id === 'M69') {
      hero = `
        <rect x="108" y="34" width="128" height="14" fill="${night ? '#BFE0FA' : '#8db3ce'}" opacity="0.86"/>
        <rect x="78" y="46" width="188" height="66" rx="2" fill="#1B1E24" stroke="#3c4552" stroke-width="1.5"/>
        <rect x="86" y="54" width="172" height="50" fill="${night ? '#BFE0FA' : '#6f97b5'}" opacity="${night ? 0.36 : 0.22}"/>
        ${Array.from({ length: 14 }, (_, c) => Array.from({ length: 5 }, (_, r) =>
          `<circle cx="${90 + c * 12.6}" cy="${56 + r * 11}" r="${1.1 + ((c + r) % 3) * 0.45}" fill="${night ? '#d2efff' : '#96bad4'}" opacity="${night ? 0.88 : 0.46}"/>`
        ).join('')).join('')}
      `;
    } else if (sp === 'aglc_gold_diagrid' || b.id === 'M43') {
      hero = `
        <defs><clipPath id="aglcClip"><rect x="76" y="44" width="192" height="68" rx="2"/></clipPath></defs>
        <rect x="76" y="44" width="192" height="68" rx="2" fill="${night ? '#5a6e82' : '#3d5e78'}"/>
        ${night ? '<rect x="82" y="50" width="180" height="56" fill="#ffdf94" opacity="0.46"/>' : ''}
        <g clip-path="url(#aglcClip)" stroke="#C7A65E" stroke-width="3.2">
          ${[-40, 0, 40, 80, 120, 160, 200, 240, 280].map(x => `<line x1="${x}" y1="44" x2="${x + 70}" y2="114"/><line x1="${x + 70}" y1="44" x2="${x}" y2="114"/>`).join('')}
        </g>
        <rect x="76" y="44" width="192" height="68" rx="2" fill="none" stroke="#DEC17C" stroke-width="2.4"/>
      `;
    } else if (sp === 'uni_place_drum' || b.id === 'M18') {
      hero = `
        <rect x="64" y="84" width="216" height="28" fill="#DFC7AC" stroke="#c8b094" stroke-width="1.2"/>
        <rect x="72" y="88" width="200" height="20" fill="${night ? '#ffe19e' : '#537b96'}" opacity="0.80"/>
        <rect x="108" y="30" width="128" height="58" rx="14" fill="#B4BDC4" stroke="#dfe6ec" stroke-width="1.6"/>
        ${[38, 46, 54, 62, 70, 78].map(y => `<line x1="110" y1="${y}" x2="234" y2="${y}" stroke="#7b8691" stroke-width="1.2"/>`).join('')}
        <rect x="114" y="48" width="116" height="10" rx="3" fill="${night ? '#ffdf96' : '#2d4456'}"/>
        <rect x="114" y="66" width="116" height="10" rx="3" fill="${night ? '#ffdf96' : '#2d4456'}"/>
      `;
    } else if (p.facade_type === 'metallic_mosaic_cladding' || b.id === 'M51') {
      // M51 Michael Smith: Shimmering anodised silver aluminium patchwork tiles!
      const tones = ['#DCE2E7', '#BEC7CE', '#9CA7B0', '#CFD6DC'];
      hero = `
        <rect x="66" y="46" width="212" height="66" fill="#68727b"/>
        ${Array.from({ length: 16 }, (_, c) => Array.from({ length: 5 }, (_, r) =>
          `<rect x="${68 + c * 13}" y="${48 + r * 12.5}" width="11.5" height="11" fill="${tones[(c * 3 + r * 5) % 4]}"/>`
        ).join('')).join('')}
        <rect x="74" y="68" width="196" height="9" fill="${night ? '#E2F2FF' : '#2f4556'}"/>
        <rect x="74" y="90" width="196" height="9" fill="${night ? '#E2F2FF' : '#2f4556'}"/>
      `;
    } else if (sp === 'museum_gothic_purcell' || b.id === 'M25') {
      // M25 Manchester Museum: Waterhouse Sandstone + Purcell 2023 Emerald Green-Glazed Terracotta Wing!
      hero = `
        <rect x="62" y="54" width="146" height="58" fill="${wall}" stroke="${trim}" stroke-width="1.3"/>
        <polygon points="58,54 135,34 212,54" fill="${roof}"/>
        ${[76, 104, 132, 160, 184].map((x, i) => `<path d="M${x},102 V72 Q${x + 6},63 ${x + 12},72 V102 Z" fill="${lit(i)}"/>`).join('')}
        <rect x="208" y="72" width="76" height="40" fill="#3E7058" stroke="#6aa386" stroke-width="1.5"/>
        ${[220, 240, 260].map((x, i) => `<rect x="${x}" y="80" width="12" height="22" fill="${lit(i)}"/>`).join('')}
      `;
    } else if (sp === 'whitworth_toblerone' || b.id === 'M62') {
      hero = [66, 138, 210].map((x, i) => `
        <rect x="${x}" y="88" width="62" height="24" fill="${wall}"/>
        <polygon points="${x - 3},88 ${x + 31},44 ${x + 65},88" fill="${roof}" stroke="${trim}" stroke-width="1.2"/>
        <rect x="${x + 10}" y="94" width="12" height="10" fill="${lit(i)}"/>
        <rect x="${x + 40}" y="94" width="12" height="10" fill="${lit(i + 1)}"/>
        <rect x="${x + 24}" y="70" width="14" height="11" fill="${lit(i + 2)}" stroke="${trim}" stroke-width="1"/>
      `).join('');
    } else if (sp === 'sam_alex_portico' || b.id === 'M47') {
      hero = `
        <rect x="60" y="54" width="224" height="58" fill="${wall}" stroke="${trim}" stroke-width="1.2"/>
        <polygon points="56,54 172,38 288,54" fill="${roof}"/>
        ${[74, 94, 232, 252].map((x, i) => `
          <rect x="${x}" y="64" width="12" height="16" fill="${lit(i)}" stroke="${trim}" stroke-width="1"/>
          <rect x="${x}" y="86" width="12" height="16" fill="${lit(i + 1)}" stroke="${trim}" stroke-width="1"/>
        `).join('')}
        <polygon points="122,56 172,36 222,56" fill="${trim}" stroke="#bdb29e" stroke-width="1.2"/>
        <rect x="124" y="56" width="96" height="7" fill="${trim}"/>
        ${[131, 147, 163, 179, 195, 211].map(x => `<rect x="${x}" y="63" width="5" height="44" fill="#ece4d4" stroke="#c7bba6" stroke-width="0.7"/>`).join('')}
        <rect x="120" y="107" width="104" height="5" fill="${trim}"/>
      `;
    } else if (sp === 'whitworth_muma_wings' || b.id === 'M64') {
      hero = `
        <rect x="60" y="58" width="136" height="54" fill="${wall}" stroke="${trim}" stroke-width="1.3"/>
        <polygon points="56,58 128,36 200,58" fill="${roof}"/>
        <rect x="118" y="24" width="20" height="18" fill="${trim}"/>
        <path d="M120,24 Q128,12 136,24 Z" fill="${roof}"/>
        ${[72, 96, 120, 144, 168].map((x, i) => `<rect x="${x}" y="70" width="14" height="24" rx="4" fill="${lit(i)}" stroke="${trim}" stroke-width="1"/>`).join('')}
        <rect x="196" y="72" width="90" height="40" fill="${night ? '#9abbd1' : '#7398b0'}" stroke="#e2e8ee" stroke-width="2.2"/>
        ${[214, 232, 250, 268].map(x => `<line x1="${x}" y1="72" x2="${x}" y2="112" stroke="#e2e8ee" stroke-width="1.4"/>`).join('')}
      `;
    } else if (sp === 'aquatics_wave' || b.id === 'M82') {
      hero = `
        <path d="M56,74 Q125,28 192,52 Q245,68 290,46 L290,112 L56,112 Z" fill="${night ? '#4d87a3' : '#5897b3'}" stroke="#e4ebf0" stroke-width="1.5"/>
        <path d="M50,76 Q125,24 192,48 Q245,64 294,42 L294,50 Q245,72 192,56 Q125,34 50,82 Z" fill="#cfd8e0" stroke="#96a3ae" stroke-width="1"/>
        ${[82, 112, 142, 172, 202, 232, 262].map(x => `<line x1="${x}" y1="54" x2="${x}" y2="112" stroke="#e2ebf0" stroke-width="1.4" opacity="0.8"/>`).join('')}
      `;
    } else if (sp === 'holy_name_spire' || b.id === 'M54') {
      // M54 Holy Name Church: Warm buff-ochre Warwick sandstone + monumental 1928 octagonal lantern tower!
      hero = `
        <rect x="74" y="60" width="196" height="52" fill="${wall}" stroke="${trim}" stroke-width="1.2"/>
        <polygon points="70,60 172,38 274,60" fill="${roof}"/>
        <rect x="148" y="34" width="48" height="78" fill="${wall}" stroke="${trim}" stroke-width="1.3"/>
        <rect x="154" y="16" width="36" height="22" fill="${wall}" stroke="${trim}" stroke-width="1.2"/>
        <polygon points="154,16 172,4 190,16" fill="${roof}"/>
        ${[88, 112, 162, 214, 238].map((x, i) => `<path d="M${x},102 V74 Q${x + 6},64 ${x + 12},74 V102 Z" fill="${lit(i)}" stroke="${trim}" stroke-width="0.9"/>`).join('')}
      `;
    } else if (sp === 'rylands_gothic' || b.id === 'M83') {
      hero = `
        <rect x="78" y="54" width="188" height="58" fill="${wall}" stroke="${trim}" stroke-width="1.2"/>
        <polygon points="74,54 172,30 270,54" fill="${roof}"/>
        <rect x="84" y="28" width="26" height="84" fill="${wall}" stroke="${trim}" stroke-width="1.2"/>
        <polygon points="82,28 97,8 112,28" fill="${roof}"/>
        <rect x="234" y="28" width="26" height="84" fill="${wall}" stroke="${trim}" stroke-width="1.2"/>
        <polygon points="232,28 247,8 262,28" fill="${roof}"/>
        ${[122, 146, 170, 194, 214].map((x, i) => `<path d="M${x},102 V68 Q${x + 6},58 ${x + 12},68 V102 Z" fill="${lit(i)}" stroke="${trim}" stroke-width="0.9"/>`).join('')}
      `;
    } else if (sp === 'stopford_stepped_slabs' || b.id === 'M59') {
      hero = `
        <rect x="64" y="42" width="216" height="70" fill="${wall}"/>
        ${[42, 58, 74, 90, 106].map(y => `
          <rect x="60" y="${y}" width="224" height="5.5" fill="${trim}"/>
          ${y < 100 ? `<rect x="68" y="${y + 6.5}" width="208" height="8.5" fill="${night ? '#ffd98a' : winCol}" opacity="${night ? 0.65 : 0.9}"/>` : ''}
        `).join('')}
        <rect x="112" y="28" width="28" height="14" fill="${wall}" stroke="${trim}" stroke-width="1"/>
        <rect x="218" y="30" width="26" height="12" fill="${wall}" stroke="${trim}" stroke-width="1"/>
      `;
    } else if (sp === 'kilburn_brick_piers' || b.id === 'M20') {
      // M20 Kilburn: Rhythmic red-brown brick vertical piers & narrow slit windows!
      hero = `
        <rect x="64" y="48" width="216" height="64" fill="${winCol}"/>
        ${Array.from({ length: 14 }, (_, i) => `<rect x="${64 + i * 16}" y="48" width="10" height="64" fill="${wall}"/>`).join('')}
        ${[48, 70, 92].map(y => `<rect x="62" y="${y}" width="220" height="4" fill="${trim}"/>`).join('')}
      `;
    } else if (sp === 'renold_sawtooth_concrete' || b.id === 'M81') {
      // M81 Renold: Grade II white zigzag faceted precast concrete!
      hero = `
        <rect x="66" y="40" width="212" height="72" fill="${winCol}"/>
        ${Array.from({ length: 9 }, (_, i) => `
          <polygon points="${70 + i * 23},42 ${80 + i * 23},42 ${80 + i * 23},106 ${70 + i * 23},106" fill="${trim}"/>
          <polygon points="${80 + i * 23},42 ${87 + i * 23},42 ${87 + i * 23},106 ${80 + i * 23},106" fill="#bab5aa"/>
        `).join('')}
        <rect x="64" y="36" width="216" height="6" fill="${trim}"/>
      `;
    } else if (sp === 'aqa_octagonal_pyramid' || b.id === 'M56') {
      hero = `
        <polygon points="96,54 172,22 248,54" fill="#6C735D" stroke="#4f5644" stroke-width="1.2"/>
        <rect x="96" y="54" width="152" height="58" fill="${wall}" stroke="${trim}" stroke-width="1.2"/>
        ${[64, 82, 98].map(y => `<rect x="104" y="${y}" width="136" height="9" fill="${night ? '#ffd996' : winCol}"/>`).join('')}
      `;
    } else {
      const floors = Math.max(2, Math.min(10, b.floors || 4));
      const bh = Math.min(82, 34 + floors * 6.5);
      const by = 112 - bh;
      const bw = floors >= 9 ? 124 : 196;
      const bx = (344 - bw) * 0.5;
      const rows = Math.min(6, floors), cols = floors >= 9 ? 6 : 8;
      const rw = (bw - 18) / cols, rh = (bh - 14) / rows;
      const isPitched = p.roof_type === 'pitched_slate' || p.roof_type === 'gothic_spire';
      const isPointed = p.window_pattern === 'gothic_lancet';
      let wins = '';
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const wx = bx + 10 + c * rw, wy = by + 8 + r * rh;
          wins += `<rect x="${wx.toFixed(1)}" y="${wy.toFixed(1)}" width="${Math.max(4, rw - 5).toFixed(1)}" height="${Math.max(4, rh - 5).toFixed(1)}" rx="${isPointed ? 3 : 1}" fill="${lit(r * 7 + c * 3)}"/>`;
        }
      }
      const roofEl = isPitched
        ? `<polygon points="${bx - 6},${by} 172,${by - 18} ${bx + bw + 6},${by}" fill="${roof}"/>`
        : `<rect x="${bx - 3}" y="${by - 5}" width="${bw + 6}" height="6" rx="1.5" fill="${trim}"/>`;

      hero = `
        <rect x="${bx}" y="${by}" width="${bw}" height="${bh}" rx="2" fill="${wall}" stroke="${trim}" stroke-width="1.4"/>
        ${roofEl}
        ${wins}
        <rect x="158" y="94" width="28" height="18" rx="2" fill="${accentCol}" opacity="0.88"/>
      `;
    }

    return `<svg class="pc-banner-svg" viewBox="0 0 344 138" preserveAspectRatio="xMidYMid slice">
      <defs>
        <linearGradient id="bsky-${b.id}" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="${skyTop}"/>
          <stop offset="100%" stop-color="${skyBot}"/>
        </linearGradient>
      </defs>
      <rect width="344" height="138" fill="url(#bsky-${b.id})"/>
      <circle cx="298" cy="30" r="16" fill="${night ? '#e8e2c5' : '#fff6d8'}" opacity="${night ? 0.34 : 0.88}"/>
      <ellipse cx="172" cy="126" rx="212" ry="30" fill="${turfCol}"/>
      <rect x="0" y="112" width="344" height="26" fill="${turfCol}" opacity="0.90"/>
      <rect x="14" y="76" width="42" height="38" rx="2" fill="${night ? '#20283c' : '#d5cec2'}"/>
      <rect x="290" y="68" width="42" height="46" rx="2" fill="${night ? '#20283c' : '#d5cec2'}"/>
      <circle cx="44" cy="96" r="14" fill="${night ? '#30452b' : '#7ba152'}"/>
      <circle cx="56" cy="100" r="10" fill="${night ? '#293b24' : '#8cb061'}"/>
      <circle cx="298" cy="96" r="13" fill="${night ? '#30452b' : '#7ba152'}"/>
      ${hero}
    </svg>`;
  }

  // --------------------------------------------------------------------------
  // Initialization & Public `window.UOM_ARCH` Export (Contract #6)
  // --------------------------------------------------------------------------
  function init(rendererOrOpts, maybeOpts) {
    let renderer = null;
    let opts = maybeOpts || {};
    if (rendererOrOpts && rendererOrOpts.capabilities) {
      renderer = rendererOrOpts;
    } else if (rendererOrOpts && typeof rendererOrOpts === 'object') {
      opts = rendererOrOpts;
      renderer = opts.renderer || null;
    }
    if (opts.maxAnisotropy) {
      _maxAnisotropy = Math.max(1, Math.min(16, opts.maxAnisotropy));
    } else if (renderer && renderer.capabilities && renderer.capabilities.getMaxAnisotropy) {
      _maxAnisotropy = Math.max(4, Math.min(16, renderer.capabilities.getMaxAnisotropy()));
    }
    if (opts.isNight !== undefined) {
      setArchTheme(!!opts.isNight);
    }
  }

  global.UOM_ARCH = {
    init,
    buildArchitecturalBuildingGeometry,
    getArchMaterials,
    getZoningMaterials,
    setArchTheme,
    getBuildingTopY,
    makeBannerSVG,
    resolveProfile,
  };
})(window);
