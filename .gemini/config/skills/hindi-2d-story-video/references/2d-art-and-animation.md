# 2D Art Direction, Parallax Sets & Animation Guide

## 1. Visual Aesthetic & Color Rules
- **Bold 2D Vector + Soft Shading**: Use clean dark ink outlines (`2.5–3.5 px` stroke), warm skin shading, and high-saturation character colors (hot pink `#FF1E7A`, crimson `#D92626`, royal blue `#1E5CE6`, purple saree `#7B1FA2`, lime green `#43A047`, golden yellow `#F5C400`) so characters pop cleanly against earthy village backgrounds.
- **Signature Cultural Props**:
  - White/red `gamcha` towel over the vendor's shoulder.
  - Women in patterned sarees with `pallu`, red `bindi`, bangles, and braided hair.
  - Wooden spoked-wheel `thela` food cart with blue LPG gas flame, giant black `tawa` / double-tier `momos` steamer, red & green sauce bottles, steel bowls of chopped cabbage/onions/peas, and paper-wrapped rolls.

## 2. Three-Layer Parallax Environments
Every set in `scripts/render_2d_story.py` is composited in 3 distinct depth layers (`sky_far`, `midground_props`, `foreground_stage`) so subtle camera pans create genuine 2.5D depth:
1. **`food_cart_thela`** — Sky & clouds + distant green village fields (far) -> Village huts, banyan/mango trees, blue tarp shade (mid) -> Dirt road + detailed wooden `thela` cart with spoked wheels, glowing blue flame, cooking vessels, food platters, sauce bottles, rising animated steam wisps, and Hindi stall signboard (fore).
2. **`village_chowk`** — Distant fields & huts (far) -> Large gnarled banyan tree with hanging aerial roots and layered green canopy (mid) -> Curved dirt village path (fore).
3. **`police_station`** — Exterior window sky/tree view (far) -> Cream & blue dado wall, barred window, framed portrait, red/blue `ग्राम पुलिस स्टेशन` signboard, potted plant (mid) -> Wooden desk with stacked red/blue ledgers & chairs (fore).
4. **`home_interior`** — Warm ochre plaster wall, wall niche (`almirah`) with clay pots, wooden cupboard (mid) -> Woven `charpai` cot with blue cover & floor mat (fore).

## 3. Modular 2D Character Rig & Lip-Sync
Each 2D character is drawn hierarchically in PyCairo:
- **Blinking Eyes**: Natural periodic blink every ~75 frames (3-frame eyelid close).
- **5-Viseme Lip-Sync (`0..4`)**: Driven by 24 FPS RMS audio amplitude envelopes in `timeline.json`:
  - `0`: Closed mouth / relaxed smile line
  - `1`: Slightly parted lips
  - `2`: Medium oval vowel mouth
  - `3`: Wide open `ah` with tongue & upper teeth highlight
  - `4`: Rounded `oo` shape
- **Expressive Arm Poses**: `idle`, `talk_gesture` (animated hand wave), `cook_flip` (spatula/ladle motion over tawa/steamer), `plead` (raised palms), `point` (accusing/explaining gesture), `shiver`.
- **Sine-Wave Walk Cycle**: Vertical body bob + alternating leg/arm swing (`walk: true`) when characters enter or cross a scene.

## 4. 2D Camera Grammar
Cycle camera presets every 3–5 seconds (`wide`, `medium_two`, `ots_left`, `ots_right`, `closeup`, `food_insert`, `hero`) with a subtle `1.00 -> 1.04` push-in zoom across each shot so frames never feel static.

## 5. High-CTR Thumbnail System (`1280x720`)
- **Style B (`white_banner`, Gomu Toons style)**: Crisp white rounded top banner with alternating black (`#111111`) and red (`#E10600`) Devanagari headline (`गरीब चाऊमीन रोल वाला`) over a saturated food-cart hero scene.
- **Style A (`yellow_outline`, Hindi Kahaniya style)**: Massive `#FFE600` Devanagari headline in top-right/top with thick black outline (`stroke_width=8`) and drop shadow (`गाँव में मोमोस`).
