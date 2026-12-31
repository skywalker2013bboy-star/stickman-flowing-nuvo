# Flowing Nuvō (Blue Scarf Stickman × GS Ghost Fusion)

> **Lore:** *When focus reaches its absolute peak, the player (Blue Scarf Stickman) and his ghost guide (GS Ghost) fuse into the **nuvō** flow state.*

![Flowing Nuvō — Dark Cinematic Hero Render](renders/hero_dark.png)

## Design Highlights

- **Fusion Concept:** Combines the **Blue Scarf Stickman** silhouette and 1.5× heroic articulated 5-finger white hands with **GS Ghost**'s wrap-around visor and ethereal presence.
- **Serious Flow-State Visor:** Wide, centered obsidian wrap-around visor with a crisp silver-white bezel highlight and bright glowing white slit eyes, equipped with **5 shape-key expressions** (`FlowFocus`, `FlowCalm`, `FlowIntense`, `Blink`, `Neutral`).
- **Polished Void-Black Scarf + White Cel Aura:** Glossy void-black scarf with a sharp white cel-shaded rim aura (`ScarfBand_Aura`, `ScarfTail_Aura`) lifting gently in an updraft.
- **Toggleable Calm White Mist Aura (`Nuvo_Aura`):** Separate, non-destructive mesh object composed of 50+ curved billowy mist plumes with a 3-band cel-stepped procedural smoke shader and animated upward flow shape keys (`Aura_Flow_A`, `Aura_Flow_B`). Hide or disable `Nuvo_Aura` at runtime to toggle the aura cleanly.
- **Heavy Dark Cinematic Cel Shading:** Deep stepped shadows, crisp specular streaks, strong white back-rim lighting, and thick black outlines.

---

## Gallery

### Head & Visor Close-Up + Light Studio Hero
| Head & Visor Close-Up | Light Studio Hero |
| :---: | :---: |
| ![Head & Visor Close-Up](renders/closeup_head_visor.png) | ![Light Studio Hero](renders/hero_light.png) |

### 360° Turntable Sheet
![360° Turntable Sheet](renders/turntable_360.png)

![360° Looping Turntable GIF](renders/turntable_360.gif)

### Visor Expression Shape Keys
![Visor Expression Sheet](renders/expressions_sheet.png)

### Orthographic & Reference Views
| Front | Three-Quarter | Side | Back |
| :---: | :---: | :---: | :---: |
| ![Front](renders/view_front.png) | ![Three-Quarter](renders/view_3quarter.png) | ![Side](renders/view_side.png) | ![Back](renders/view_back.png) |

### Transparent Game Sprites (Aura On / Off)
| With `Nuvo_Aura` | Without `Nuvo_Aura` |
| :---: | :---: |
| ![Stance With Aura](sprites/nuvo_stance.png) | ![Stance Without Aura](sprites/nuvo_stance_no_aura.png) |

---

## 3D Model Downloads (`models/`)

| File | Format | Notes |
| --- | --- | --- |
| [`flowing_nuvo.blend`](models/flowing_nuvo.blend) | Blender 5.3+ | Full source scene: `NuvoRig` (52 bones), all 5 actions, shape keys, cel shaders, toggleable `Nuvo_Aura` |
| [`flowing_nuvo.glb`](models/flowing_nuvo.glb) | glTF 2.0 Binary | Ready for Godot, Unity, Unreal, Three.js, PlayCanvas (rigged + animations + morph targets) |
| [`flowing_nuvo.gltf`](models/flowing_nuvo.gltf) + [`.bin`](models/flowing_nuvo.bin) | glTF 2.0 Separate | Editable JSON + binary buffer for web engines |
| [`flowing_nuvo.fbx`](models/flowing_nuvo.fbx) | Autodesk FBX | Rigged skeleton + baked animations for Unity / Unreal |
| [`flowing_nuvo.obj`](models/flowing_nuvo.obj) + [`.mtl`](models/flowing_nuvo.mtl) | Wavefront OBJ | Posed stance static mesh |

---

## Rig, Animations & Shape Keys

- **Armature:** `NuvoRig` — **52 deform bones** (full stickman body + scarf chain + 32 articulated finger/wrist bones across `Hand.L` / `Hand.R` + `aura` root bone)
- **Geometry:** 13 clean meshes · 30,731 vertices · 30,092 polygons
- **Included Actions (NLA-backed):**
  - `Nuvo_Stance` — Signature settled 3/4 martial stance (right hand raised beside visor palm-out, left hand relaxed open, feet planted)
  - `Nuvo_Idle` — 48-frame calm breathing, scarf drift & mist sway loop
  - `Nuvo_Aura_Flow` — 48-frame upward mist aura flow loop
  - `Nuvo_Strike` — 24-frame flowing palm strike
  - `Rest_APose` — Clean neutral bind pose
- **Visor Eye Shape Keys (`Nuvo_Eyes`):** `Basis` (`FlowFocus`), `FlowCalm`, `FlowIntense`, `Blink`, `Neutral`
- **Mist Aura Shape Keys (`Nuvo_Aura`):** `Basis`, `Aura_Flow_A`, `Aura_Flow_B`

### Toggling `Nuvo_Aura` in Your Engine
`Nuvo_Aura` is a standalone skinned mesh parented to `NuvoRig` (bound to the `aura` bone). Toggle its visibility/active flag in Godot, Unity, Unreal, or Three.js to transition smoothly into and out of the Flowing Nuvō state.

---

## Repository Structure

```
stickman-flowing-nuvo/
├── models/
│   ├── flowing_nuvo.blend
│   ├── flowing_nuvo.glb
│   ├── flowing_nuvo.gltf / flowing_nuvo.bin
│   ├── flowing_nuvo.fbx
│   └── flowing_nuvo.obj / flowing_nuvo.mtl
├── renders/
│   ├── hero_dark.png
│   ├── hero_light.png
│   ├── closeup_head_visor.png
│   ├── turntable_360.png / .mp4 / .gif
│   ├── expressions_sheet.png
│   └── view_front.png / view_3quarter.png / view_side.png / view_back.png
├── sprites/
│   ├── nuvo_stance.png
│   ├── nuvo_stance_no_aura.png
│   └── nuvo_idle_01.png .. nuvo_idle_04.png
├── scripts/
│   ├── build_nuvo.py
│   ├── render_phase_a.py
│   ├── export_and_render_phase_b.py
│   ├── reexport_models.py
│   ├── render_idle_sprites.py
│   └── compose_sheets.py
└── README.md
```
