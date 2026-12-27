# Tiki Bar: notes for Claude

Read `README.md` first (controls, layout, commands, tests owed). Placeholder name.

## The user's calls (2026-12-26, through the orchestrator)

- A small 3D tiki bar in Godot, like their other games, phone first; the list of cocktails is **just for them**.
- First "a page on the site" "instead of a cart"; then, replacing that: "Yes save it to your account, and it should be an
  arcade cart and just give a me a link straight to its page". So it is **a cart AND a page**: the cart (`games.tsx`, open
  to everyone, no scores) opens `/tiki-bar` in the cabinet. It must read well in a full desktop page and phone portrait.
- Published 2026-12-26 on their "Push": public repo Sclondon/TikiBar (Pages serves `build/`), site page `/tiki-bar`. Bump `?v=` in the site's `src/pages/TikiBar/page.tsx` with each game push.
- Stage: layout. They are still shaping it, so no test suites yet (the owed list is in the README).

## Claude's picks (not the user's: change freely if they say so)

- Seeding a first visit with six classics (Mai Tai, Zombie, Painkiller, Jungle Bird, Navy Grog, Daiquiri), specs
  from the usual published versions, ratings and notes left empty for the user.
- Which glass each seed sits in, the six glass kinds, the ten liquid colours, the 28 places (bar top plus three
  shelves, seven each), glasses at about 2x life size (models 1.5x, `glass_scale` 1.3) so they read on a phone.
- The room: woven walls, plank floor, bamboo-fronted bar with a koa top, shelves on tapa cloth, thatch on a bamboo
  beam held by two carved tiki posts, three glass-float lanterns. Warm lamp light plus a faint teal fill.
- Fonts Kavoon (names) and Fredoka (text), both OFL.
- Data format (`user://cocktails.json`): `{version: 2, deleted: {id: edited}, drinks: [{id, name, glass, colour "#rrggbb",
  ingredients [{amount, item}], method, garnish, notes, rating 0-5, edited}]}`. Amounts are free text ("3/4 oz", "6 drops").

## UI concept (made before building, as the user asks for game UI)

A cream menu card in a lashed bamboo frame (drawn in code, `drink_card.gd`), round carved-coaster buttons (koa disc,
bamboo-gold rim, cream symbol; `tiki_button.gd`), one hibiscus-coral button for add and for confirming. Symbols
instead of words everywhere: section marks are a jigger (ingredients), a shaker (method), a lime wheel (garnish) and
a note (notes); buttons are pencil, bin, tick, cross, plus; glasses are picked by their silhouettes. The only words on
screen are the drinks' own text and two field hints ("Name", "1 oz"). Palette in `tiki_style.gd`: teak, koa, bamboo
gold, cream paper, ink brown, hibiscus coral, lagoon teal (amounts), star amber. Phone: the card is a bottom sheet
(60% of the height) and the camera puts the drink above it; wide screens: the card sits on the right and the drink
on the left.

## How it is built (follow this)

- Models are Blender scripts (`tools/build_bar.py`, `tools/build_glasses.py`, shared `tools/tiki_shapes.py`), saved as
  editable .blend with every part separate, then joined one mesh per material for the .glb (about 14 draws for the
  room). UVs are laid in the scripts (round and along poles, flat per face elsewhere).
- All colour is in the tiling pictures in `textures/` (painted by `tools/make_textures.py`); no custom shaders at all.
  Godot draws everything with StandardMaterial3D: the imported ones, one shared glass material, one liquid material
  per colour, one unshaded material for the lantern glass.
- After any model change: `inside_out.py` (all 341 closed pieces faced outward on 2026-12-26) and `look.py` from
  four sides and the top.
- Bamboo poles get a node bulge every 0.35 m and the picture's node ring is laid on each bulge.
- The bar's front faces Blender -Y, which is Godot +Z (toward the camera). Empties in bar.glb: `row_bar`,
  `row_shelf1..3` (+ `_end`) for the drink places, `lamp_0..2` for the lantern lights.
- Web: `textures/vram_compression/import_etc2_astc` is on (export refuses without it); patch `index.js` with
  `tools/patch_web_gl.js` after every export. Saving checked in headless Chrome inside an iframe: the file lands in
  IndexedDB (`/userfs/godot/app_userdata/Tiki Bar/cocktails.json`).

## Saving to the account (2026-12-26: the user asked for it; the rules are Claude's)

- Path: `drink_book.gd` -> `account_link.gd` -> window messages -> the site's `src/pages/TikiBar/page.tsx` ->
  `usePetSave(session, "tikibar", 0)` -> `/pet-save/tikibar` (table `pet_saves`, one JSON for each account).
- Never lose the list: nothing is sent until the account's list has been fetched and joined in; a failed fetch is asked
  again every 20 s. Each drink carries `edited` (ms; 0 = an untouched starter). Joining: the newest copy of a drink
  wins; one found on only one side is kept, except untouched starters, which never add to an account's list.
- `deleted` holds which edit was thrown away, not when: a deletion never takes a copy edited since on another device.
- Files: `cocktails.json` (signed out), `cocktails_<account>.json`, `cocktails_last.json` (whose to show at start). The
  signed-out list goes to the first account to sign in on that browser and is then marked `claimed_by`. Version 1 files
  (no edit times) are compared with the starters, so never change a starter's text without keeping the old one to compare.
- Why joined drink by drink and not "last save wins": an old tab on a phone would wipe what was added on the PC. The game
  asks again whenever its page comes back to the front.
- Known limits: a whole drink wins, not each field; past 28 drinks (two lists joined) the rest are kept but not shown.

## Gotchas met here

- Godot 4.8 treats "variable type inferred from a Variant" as an error in this project's defaults: type the result of
  `Callable.call()` (`var body: PackedVector2Array = P.call(...)`).
- A prism's side faces must run against its front cap's edge order, or the inside-out check finds a third of them
  reversed (fixed in `tiki_shapes.prism`).
- In headless Chrome the game can take over 15 s to say TIKIBAR_HELLO: wait for the message, not a time.
- `tests/shots.gd` reads the real save file (the user's list on this PC), so it must never write.

## State (2026-12-26)

First pass done: the bar, six classics, card view/edit/add/delete/rate, dev panel, web export checked in a browser.
Not yet: the owed tests (README), a real phone. Account saving and the cart were added
the same day (tested with `tests/save.gd` and in a browser with a stand-in account; no real signed-in save checked yet).
Portrait overview (orchestrator follow-up, same day): the camera starts close (`phone_width` 1.75 m across, target
`phone_target`) so the counter, drinks and shelves fill a phone, the bar's ends cropped; one-finger drag there slides
along the bar (to x ±1.3, past the end drinks at ±1.25) and tilts a little instead of orbiting. Wide screens keep the
whole-bar framing and orbit. Pinch or a tapped drink leaves the slide for the usual orbit.
