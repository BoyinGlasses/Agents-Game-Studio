# 3D Asset Production, Rigging & Blender Workshop (`ags-art-ux`)

Eliminates raw 100k-tri AI mesh dumps, broken UVs, 100x cm/m FBX scale bugs, floating/sinking pivots, sRGB normal-map tilt, and bloated embedded 4K VRAM textures.

## 1. Reference-Locked Generation & Raw Staging
- Lock `design/art/style-bible.yaml` (`assets_3d.*`) and `design/art/anchors/anchor_<entity>_turnaround.png` (`VC-VISUAL-QA: APPROVE`) before generating or modeling 3D assets.
- **NEVER drop raw AI `.glb`/`.fbx` meshes directly into engine scenes**, and **NEVER keep `_raw` backups inside `assets/`/`Assets/`/`Content/`** (engines automatically double-import them into builds). Archive untouched originals strictly under `design/assets/raw/<name>_raw.<ext>`.

## 2. Static vs Skinned-Rig Post-Processing (`ags media process clean-3d`)
When Blender CLI is installed, `clean-3d` archives the raw mesh to `design/assets/raw/` and branches cleanly:

### A. Static Props & Environment Chunks
1. **Topology & Decimation**: Merge vertices by distance; decimate to `style-bible.yaml` tri cap (`prop_max_tris` / `env_chunk_max_tris`) **with `delimit={'UV', 'MATERIAL', 'SEAM'}`** so `COLLAPSE` decimation never rips baked Meshy/Tripo `TEXCOORD_0` texture seams.
2. **Normals & Auto-Smooth**: Recalculate weighted face-area outward normals and apply version-safe smoothing (`bpy.ops.object.shade_smooth_by_angle(angle=0.523599)` on Blender `>= 4.1` vs `use_auto_smooth` on `3.6 LTS`).
3. **Transform & Bottom-Center Pivot**: Apply Rotation & Scale to `(1, 1, 1)` (eliminating nested node scale distortion) and snap object origin to world bottom-center `min_y = 0.0` so props sit flush on floors.
4. **UV Preservation & Lightmap UV2**: Preserve existing `TEXCOORD_0` whenever a `baseColorTexture` is bound (run Smart UV Project on `UV0` ONLY if missing); generate non-overlapping lightmap UVs on `TEXCOORD_1`.
5. **Export & Turntable**: Export glTF 2.0 `.glb` with tangents + LOD0/LOD1/LOD2 (probing `bpy.ops.export_scene.gltf.get_rna_type().properties` for Blender 3.6 vs 4.x kwargs) and render a 4-angle + top orthographic turntable PNG to the default `production/qa/evidence/<name>_turntable.png` (cite this path directly in story `## Test Evidence` or move it under `production/qa/evidence/<story-slug>/`).

### B. Skinned Character Rigs
- Preserve `Armature`, vertex groups, shape keys, and baked `TEXCOORD_0` (never run destructive static collapse over a skinned mesh).
- Validate root bone at `(0, 0, 0)` with uniform `1.0` meter scale inside `assets_3d.unit_height_range_m` (`hero: 0.4-4.5m`, catching 100x cm/m exports).
- Cap bone weights to `<= 4` influences/vertex and total joints `<= max_skin_joints` (`128`).
- Enforce 3D animation blend budgets: `0.12-0.20s` smooth locomotion crossfades, `0.03-0.06s` snappy attack entry, Foot IK / velocity stride sync (zero skating), and subtle breathing + look-at life during idles.

## 3. Stylized & Painterly 3D Character / Prop Craft Standards

Technical mesh hygiene alone still produces lifeless "plastic PBR" assets. Apply these studio craft laws during modeling, texturing, and look-dev:

### A. Silhouette, Echoing Forms & Value Gradient (*Team Fortress 2* — Mitchell & Francke / Valve)
- **Silhouette-First Readability**: Render the model solid black against a white backdrop from gameplay camera angle and 25% thumbnail scale — class role, personality, and weapon MUST read instantly without color or texture.
- **Echoing Forms**: Secondary shapes (belts, shoulder pads, cloth folds, buckles) must repeat the primary macro shape rhythm (angular, chunky, sweeping, or tapered) rather than pasting unrelated kitbash noise.
- **Bottom-to-Top Value Gradient**: Keep feet, boots, and lower legs darker and lower contrast so the character anchors into the floor; steadily ramp value brightness and local contrast upward toward the **chest, weapon, and face** to pull the player's eye automatically to the focal read zone.
- **Detail Rest Areas**: Leave clean, broad low-frequency planes across torso/cloak/armor slabs so eyes rest; concentrate high-frequency micro-detail strictly near joints, collars, hands, weapons, and faces.

### B. 60-30-10 Focal Hierarchy & Clustered Detail (*Overwatch* — Arnold Tsang / Blizzard)
- Enforce **`60%` Primary Identity Hue** (faction/character silhouette read), **`30%` Secondary Structural Breakup** (complementary/neutral armor or cloth panels), and **`10%` High-Saturation Focal Accent** placed strictly on the face, energy core, visor, or weapon tip.
- Cluster small rivets, decals, emblems, and wear marks into intentional focal nests rather than smearing uniform noise across the entire UV atlas.

### C. Angular Planar Shading & Painterly Chiaroscuro (*Arcane* — Fortiche Production)
- **Sculpt Angular Light-Catching Planes**: Carve deliberate beveled planes across cheekbones, brow ridges, hair clumps, and cloth drapery so directional lighting creates crisp graphic shadow shapes instead of mushy soft blobs.
- **Hand-Painted Surface Brushwork (Ban "Plastic PBR")**: Paint directional brushstrokes, subtle edge-wear highlights, and micro-roughness variation into albedo and roughness maps so materials feel hand-crafted under motion.
- **Painterly Chiaroscuro & Bounce Bleed**: Embed warm/cool atmospheric bounce bleed into shadow crevices and rim planes rather than relying on dead-neutral grey roughness defaults.

### D. Edited Vertex Normals & Variable Line-Weight (*Guilty Gear Xrd* — Junya Motomura)
- **Custom Vertex Normal Editing**: Transfer or manually orient face, brow, and hair vertex normals toward simplified sphere/cylinder proxies so stylized toon/cel shadow terminators glide smoothly across faces without jagged nose/jaw polygon shadows.
- **Vertex-Color Shadow & Line-Weight Masks**: Pack artist control directly into vertex color channels (paired with `ags-vfx` Shader Recipes 3 & 12):
  - **Shadow-Nudge Channel**: Permanently biases `N·L` before the Colored-Shadow Ramp LUT so under-chin, collar, and fold shadows stay crisp at any light angle (never post-multiplying muddy grey AO).
  - **Variable Line-Weight Channel**: Scales inverted-hull outline extrusion per vertex — **bold contours** on outer silhouettes and macro limbs, **razor-thin or zero lines** on delicate facial features and interior creases.

## 4. PBR Data-Map & Normal Handedness Law
- **Linear / Non-Color Data Maps (`sRGB = false`)**: ALL `*_normal`, `*_nrm`, `*_orm`, `*_roughness`, `*_metallic`, `*_ao`, `*_height`, and `*_mask` textures MUST import as Linear / Non-Color (`srgb=0` in Godot `.import`, `sRGBTexture: 0` in Unity `.meta`, `sRGB = false` in Unreal). Importing a normal map as sRGB tilts surface normals ~45°!
- **Normal Green-Channel Handedness**:
  - **OpenGL `+Y`**: Godot, Unity, Blender, glTF 2.0, Bevy, Web.
  - **DirectX `-Y`**: Unreal Engine (`bFlipGreenChannel = true` when importing OpenGL/glTF normal maps).

## 5. Verification & Independent Critique
1. Run `python .ags/cli.py media check gltf <mesh.glb> --category hero|prop|env` (verifies world-space hierarchy AABB `min_y` + meter height, tri cap, `NORMAL`/`TEXCOORD_0`, material/skin joint caps, and embedded texture pixel caps against 4K VRAM bombs).
2. Run `python .ags/cli.py media check all` (checks PBR data-map `.import`/`.meta` linear compliance and turntable 4-quadrant silhouette occupancy).
3. Dispatch read-only `visual-critic` (`VC-VISUAL-QA`) on the turntable PNG + full `media_hash`.
