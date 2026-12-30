# Tiki Bar: notes for Claude

Read `README.md` first (controls, layout, commands, tests owed). Placeholder name.

## The user's calls (2026-12-26, through the orchestrator)

- A small 3D tiki bar in Godot, like their other games, phone first; the list of cocktails is **just for them**.
- First "a page on the site" "instead of a cart"; then, replacing that: "Yes save it to your account, and it should be an
  arcade cart and just give a me a link straight to its page". So it is **a cart AND a page**: the cart (`games.tsx`, open
  to everyone, no scores) opens `/tiki-bar` in the cabinet. It must read well in a full desktop page and phone portrait.
- Published 2026-12-26 on their "Push": public repo Sclondon/TikiBar (Pages serves `build/`), site page `/tiki-bar`. Bump `?v=` in the site's `src/pages/TikiBar/page.tsx` with each game push.
- Stage: layout. They are still shaping it, so no test suites yet (the owed list is in the README).

## The finished room (started 2026-12-28, live the same day)

The user's calls:
- "Yes" (2026-12-28), asked whether they are happy with the round layout and the look of the concept picture
  (`art/concept/tiki_bar_concept_01.png`, not in git), with the jukebox staying on the tower and the totems moving to
  the walls. **All four are approved.** The picture is for look and contents; our layout stands; no ink outlines.
- "The outer ring needs booth seating" (same day).
- "And it needs to be a more realistic bar with space behind the bar and all things bars have" (same day).
- "The booths should be rounded and interconnected" (same day, on seeing the first layout pictures, which had eight
  separate square booths; they said nothing against the rest of that layout, so it went ahead).

Claude's arrangement for the last three (our pick, **not yet approved**; the numbers are in `tools/room_shapes.py`, "the plan"):
- The bar, from the middle out: back bar (cupboards and a counter 0.92 m high, r 1.05; three lit bottle shelves above;
  the jukebox on the lid at 2.56 m, same footprint as before), a walkway 1.0 m wide, a steel worktop 0.9 m high, then the
  bar top 1.1 m high and 0.6 m deep, r 2.36 to 2.97. A 0.8 m lift-up flap with a low door is at the back (180 degrees).
- 56 drinks in ONE row at r 2.73, 0.29 m apart, same order as before, none on the flap. Tools stand on the bar top's inner
  strip, behind the drinks, in four stations (mixing, garnish, beer taps, till), none behind the first six.
- The room is 19.4 m across, walls 5 m. The seating is **one unbroken wave** round the wall: eight deep round bays, one under
  each porthole with a table in it, whose backs run into each other. Between bays the back dips to 0.72 m round a planter
  where the totem stands (`place_totem_0..7`, 0.45 m up on the soil, room for 3.6 m tall, 0.9 m wide), with a palm one side
  and a lantern, small palm or drum the other. One bay model repeated eight times: its line is `BAY_LINE` in room_shapes.py.
- **Keep r 3.7 to 7.4 clear above 0.8 m**: the camera goes round there (it reaches 7.33). Seat fronts and tables start at 7.4
  and 7.75; stools stand at 3.4. Hanging things on the wall side stay at r 8 or more.
- Four slim canopy posts at the shelves' rim. Glass racks hang at the two back posts.
- Built: `models/tiki_room.glb` (shell, counter, back bar), `canopy.glb` (2,000 separate thatch blades), `barware.glb`,
  `decor.glb` (a library; `_furnish()` in bar_room.gd says where each thing goes and melts them by quarters of the room, so
  what is behind the camera is not drawn). Small things share one sheet, `textures/bits.png` (cells in `tools/bits_sheet.py`).
  Lamp light on the floor and tables is an added picture (`pool`), not real lights.
- Retired in place, out of the web export: `round_bar`, `totem`, `palm`, `blockout`, `jukebox` (the carved totems and jukebox replaced them).
- Budget: see The joined room.

## The moods (2026-12-28, live the same day)

The user's words: "we need port hole windows that we can put different scenes in the window, and a hologram jukebox
projector to display different animated models that match the mood of the lighting, music, and outside scene". They were
told the first three would be sunset lagoon, stormy night and deep sea and did not object. **Everything below is our pick,
not theirs**, and nobody has listened to the music.

- One mood = one file in `moods/` (`scripts/room_mood.gd`: light, outside, hologram, glow colour, music). A new one:
  copy a file, change it, add its path to `Moods.LIST`, and give its button symbol to `tiki_icon.gd` and the button sheet.
  `scripts/moods.gd` runs them: the light turns over 1.6 s, the portholes' glass clouds over while the view behind it is
  swapped (0.6 s each way), the hologram sinks and rises, the music crossfades. Only the mood that is on is held in memory.
- **Sunset lagoon**: golden amber light; low sun on one side, palm islands; a macaw in a hoop, turquoise; a slow
  beguine in F (flute, marimba, harp, hand drums; small waves). **Stormy night**: lights low, heaving sea, rain falling and
  on the glass, one slow far lightning glow every 9 to 17 s (never a flicker); an octopus, violet; cello and recorder in
  D minor (rain, far thunder). **Deep sea**: blue room light against warm lanterns, coral, shafts of light, 32 fish, blue
  light in the portholes and on the floor; a jellyfish, blue; chimes, harp and glass in three (bubbles).
- From the bar the camera is always 12 m or more from a porthole and looks across the room through it, so outside is rings
  of real geometry round the room (`tools/build_outside.py`): the near things at 11 to 17 m, the sky at 48 m. Sea and reef
  floor rise away like a dish, or the horizon would hide below the porthole.
- Holograms (`tools/build_holograms.py`) are the user's own creatures from GameCommon: sea nettle and Warren's octopus on a
  small skeleton keyed in Blender as a 4 s loop, the scarlet macaw with its own clips. Fish: `tools/make_fish.gd`.
- **Jukebox glow**: `Looks.set_glow(colour)` colours every material named in `Looks.GLOWS` (tubes, plate, beam).
- **Totems** (`totem_a..d`, each twice): how they are lit is under The totems' lamps and glow. The palms beside them are smaller so no frond crosses a face.
  The light over the bottles no longer reaches the canopy (`CANOPY_LAYER`): so near, it made the straw outshine the hologram.
- **Decision: two small shaders** (Claude's pick; the first of the project's five: these, two for the drinks, one for the totems). `shaders/hologram.gdshader`: brighter at the edges,
  climbing bands, drawn up from the projector, and dimming what is behind it; a standard material can only add light, which
  bright straw drowned. `shaders/outside.gdshader`: one program for sky, sea, islands, reef and fish, each with a picture and
  numbers; waves, sway and tails must move live and are per-point sums. Rain, light shafts, sun and daylight are plain
  materials whose picture slides or fades. **Warm-up**: every mood uses both shaders, and every other kind of material
  is on screen from the first frame (the clouded glass, the beam, the daylight), so a first change compiles nothing new.
  Keep it so: a new mood must reuse them. The practice followed: few shared materials with numbers, everything shown once
  at the start.
- **Sound**: `scripts/bar_sound.gd`, streamed (a loop unpacked is 27 MB), nothing before the first press. While the page is
  hidden or the phone locked, a few lines in the export's `html/head_include` rest the page's sound and wake it again on
  return or on the next touch. `output_latency.web` is 150 ms: only music plays, and it must ride over slow frames.
  Made by `tools/make_music.js` with the user's audio workshop (`C:\Projects\AudioWorkshop`; CC0 samples from VCSL and
  VSCO 2 CE, thanks to Versilian Studios, Sam Gossner, Ivy Audio and Simon Dalzell). Tunes written for this bar.
- Mood and sound choice: `user://bar_room.cfg`, never the cocktails file. Tests set `main.moods.keep_in = ""`.
- **Always-on buttons come from one picture** (`textures/buttons.png`, `tools/bake_buttons.gd`): drawn as shapes each cost
  over 20 draws a frame. The card's own buttons still are, but the card is only redrawn when it changes (an open card at rest: about 125 draws in all; 223 before).
- Turning off shadow meshes, detail levels and tangents in the models' imports saved 3 MB; new models want the same.

## The backlit bar and the moods' light (2026-12-29, live the same day)

The user's words (through the orchestrator): "The drinks on the bar should be back lit like at fancy bars, and the lighting
in the bar needs to change to match the mood". **Everything below is our pick**, not seen by them yet:

- A strip of lit stone in the bar top under the drinks, a low lit panel behind them under a bamboo rail, and hidden strips
  that wash the bar's front, the inside of the canopy and the foot of the seating (`tools/build_bar_glow.py`).
- Sunset: golden amber, coral stone. Storm: lamps low and amber, violet stone and shelves. Deep sea: blue lamps, aqua stone and
  shelves, the lanterns left warm. All of it is numbers in `moods/*.tres` (`backlight`, `cove`, `shelf`, lamps, roof...), turning
  over with the mood.
- How it is faked: the stone and shelf panels are one pale picture (`onyx.png`) coloured by the mood; spilled light is
  added pictures (`bar_wash`); drinks, ice and glass get the uniform `back` in the two drink shaders, which brings out the
  drink's **own** colour, brightest at its foot. Light cannot pass a mug, so one round light in the middle, that only the
  counter's drinks are on (`BACKLIT_LAYER`), draws their rims. No new shader programs (126 before and after).
- The lamps' colour reaches drinks only by a quarter (`DrinkModels._calm`), or a red drink went grey in the blue room.
- Anything added must be drawn below render priority 20, so the dark sheet behind an open drink covers it. A drink over its
  card gets no backlight (`Moods._backlight`, by `main.light.on`).

## The glasses and what stands in them (2026-12-28, live the same day)

The user's words, through the orchestrator (2026-12-28): "Lets make high quality tiki theme cocktail glasses and classic
cocktail glasses as well"; then "Sure lets do accessories, ice, garnishes,umbrellas, frozen drinks". **Everything else here
is our pick**, and they have not seen it yet: which vessels, every design, the word rules, the limits, the colours.

- **26 vessels**, by the names they are saved under (never rename one; the first six are the first version's). Tiki:
  tiki_mug, long_face_mug, barrel_mug, bamboo_mug, coconut, pineapple_mug, puffer_mug, parrot_mug, conch_shell, volcano_bowl.
  Classic: rocks (cut), highball, collins, coupe, martini, nick_nora, margarita, hurricane, flute, wine, snifter, sour,
  pilsner, shot, julep_cup, mule_mug. Original designs, no real bar's mugs.
- **How a mug is made**: `tools/mug_designs.py` presses it in a block of clay cells (`sculpt.py`; faces are carved on a sheet
  with the totems' `carve.py`), `build_mugs.py` takes a light mesh off it and asks the clay for every pixel's facing, colour
  and depth, so nothing is baked with rays. One sheet for all ten; roughness is in the picture's alpha. Run `make <name>` for
  each changed mug (cached in `tools/_mugs/`, not in git: a fresh checkout must make all ten first), then `join`, then
  `build_classics.py`, which also makes every drink's liquid and writes `glass_kinds.gd` (places and symbols).
- **Every piece has a light twin** (`<name>_lo`). `drink_shelf.gd` melts the counter's drinks into a few meshes for each quarter
  of the ring; only the drink off the counter is a model of its own, in full detail (`main.gd`, `_take_off` / `_put_back`).
- **Dressing** (`drink_dress.gd`): with no `dress` field a drink reads its own method and garnish ("strain over fresh ice" is
  ice, "shake with ice, strain" is none), and nothing is saved. A choice in the editor saves `dress: {ice, bits, umbrella}`,
  which then wins, even empty; the sparkles erase it. Limits so it is never a pile: 2 on the lip, 2 or 3 leaning, 2 lying on
  the drink, fewer in small glasses. `tests/glasses.gd --do=fit` checks nothing in a clear glass comes through it.
- **While editing**, the drink over the card follows every choice (`DrinkCard.tried`), typed words when their field is left;
  cancel puts it back. A new drink floats over the place it will get.
- **Decision: two more small shaders** (Claude's pick). `drink_glass`: glass must fade face on and be bright and solid at its
  edges, which depends on the angle it is seen from and a standard material cannot do. `drink_sheen`: drink, slush, ice, metal, paper and
  plastic in one material, so a whole quarter's drinks are one draw; its UV says what each corner is (list in
  `build_classics.py`). Both read one small painted picture of the room (`drink_shine.png`) instead of adding up the lamps, which costs a
  phone less than the lit see-through material they replaced; `main.gd` tells them the lamps' light, so moods tint them.
- **The editor's symbols** (`symbol_strip.gd`) are drawn once into a picture: as shapes a page of them was hundreds of draws.
- An unknown glass or field from a newer version is drawn as a rocks glass or ignored, but **kept in the save**. The first live version
  turns unknown glasses to `rocks` and drops unknown fields without changing `edited`; `merge` mends that from a device
  that still has the full copy (`_worn_down`). A device that never had it cannot.

## The joined room, and what it costs

- **Live since 2026-12-29** (loading totem, backlit bar, spotlight, menu card, recipe screen, totem lights). At
  390x844: six drinks 99 to 101 draws and 282k to 293k triangles by mood; 56 dressed drinks up to 127 draws and 337k; an open card at
  rest about 125 draws. 126 programs at first load, as before. Game file 17.1 MB, and 0.4 MB of loading pictures. How long it takes to open: see How it loads fast.
- The version before, 2026-12-28: six drinks 87 to 89 draws and 272k to 283k triangles by mood (deep sea dearest); 56 dressed
  drinks up to 117 draws and 338k. Game file 16.5 MB. **Aim (ours): under 320k in the opening view, file under 20 MB.**
  `tests/costs.gd` lists what each thing in the opening view costs.
- What was thinned because the camera never comes near it: parts named in `light={...}` in the build scripts' `S.export` (the .blend
  keeps them whole), shelf bottles 12 sides instead of 16, the reef in four quarters, and the bay of bottles behind the
  tower is not drawn. The totems' picture is imported at 1024 (`process/size_limit`), and the tiling pictures with
  `rdo_quality_loss=3`. `glaze`, `tapa` and `weave` are left out of the web export: nothing in the room uses them (put one back in
  `export_presets.cfg` before using it).
- Bottles are lit by the panel behind them: `moods.gd` gives them its colour. Bottles, fruit and leaves have the same kind of material on
  purpose: every different kind is several programs for the browser to compile, and that is nearly all of the first load
  (126 programs; desktop Chrome on this PC: about 30 s the first time, 3 s after; the live version 26 s and 78 programs).
- A model whose name ends in `_wheel` vanishes on import (Godot makes it a vehicle's wheel): keep `nodes/use_name_suffixes=false`.

## How it loads fast (2026-12-29, live the same day)

The user's words: "Can we speed up the loading without compromising any visuals?" (they play on an iPhone). The way is Claude's pick.

- **What it was**: of 126 drawing programs 38 were ever drawn with. Godot's Compatibility renderer makes each lit material's plain and
  instanced versions with every kind of light the moment the material appears, about 1.1 s each in Chrome, then the one it uses. The 89
  never used were 22 of the 24 s spent on programs.
- **Decision: programs are made on first draw, and the known ones while the game downloads.** Sirocco's page glue (live there since 2026-12-26; its
  `docs/notes/phone-speed.md`), in `tools/patch_web_gl.js`; the engine is the stock one. `tools/web_shaders.json` is the list, all asked for at
  once before the engine starts (`web/shell.html`), compiled by the browser's own threads. **When a shader or a kind of material or light changes, record it
  again** (`tools/record_shaders.js` says how); an old list costs only time. Turned down: drawing materials fewer kinds of ways (changes the look), a
  black lamp over everything (still makes the unused ones), a custom engine build (the user's to decide).
- **The list must fit every browser.** Godot puts a few lines for headsets in each source if the browser has the multiview extension. Chrome has it, WebKit
  does not, so a list from Chrome matched 0 of 36 there and everything was made twice. `S.same` in the patch gives both the same words.
- **A second file**, `index.later.pck` (3.4 MB, `scripts/later.gd`, made by `tools/pack_later.gd`): all the music and the views of every mood but the first, fetched while the
  engine starts. Until it is there a changed mood keeps its glass clouded and the music waits; a kept storm or deep sea keeps the totem up for it. The game asks for the file itself if the page did not (an old page kept by the browser: Pages lets it for ten minutes). **New music or a new mood's
  models and pictures**: add them to `Later.THINGS` and to `exclude_filter` (the packer refuses if one is missing).
- **Export with `sh tools/export_web.sh`**: an export by hand leaves the second file and the patches out.
- Checks: `tests/load_time.cjs` (where the wait goes, first and second visit, slower lines, the longest frame of each first thing) and
  `tests/same_picture.cjs` (two builds with the same clock and dice, compared pixel by pixel; run a build against itself for the graphics card's own noise).
- Before and after on this PC, first visit: Chrome 26 to 2.7 s, WebKit 27 to 2.6 s; WebKit took 27 s on every visit, now about 3.3 s. At 20 Mbps: 37 to 12 s.
- **Do not listen in on the sound (`AudioNode.prototype.connect`) in a WebKit check**: it freezes Playwright's WebKit here, whatever the build. It cost a needless
  step back to the old build on the day this went live. Watch a page from the test's own clock, never by the page's.
- What is left: the download (9.7 MB engine, 13.5 MB game), then about 2 s of engine start, building the room and first frames on this PC. Joining the
  room's models on whole arrays instead of SurfaceTool, or ahead of time, was dropped: 0.1 to 0.4 s, against more to download or a gain within the noise.

## The loading screen (2026-12-29, live the same day)

The user's words: "Can we make the loading screen the totem pole rotating". The rest is our pick: the round-eyed totem with the
grinning head (`totem_b`, the one that reads best small), a 7.5 s turn, the lamp glow, a gold line while files download.

- `web/shell.html` is the export's page (`html/custom_html_shell`): Godot 4.8's own page with the totem over the game. On an engine
  update, compare it with Godot's new default page. `head_include` (the moods' sound lines) still goes into it.
- It lifts when `main.gd` says three frames are drawn (`window.barOpen`), or 20 s after the engine says it has started. Before this,
  the page was black for the whole freeze. An error hides the totem and shows Godot's message.
- **Decision: 60 pictures, each its own layer, shown in turn by a CSS animation of opacity only** (Claude's pick). Building the
  drawing programs freezes the page's scripts for nearly all of the wait, so the browser must run the turn elsewhere. Not `steps()` on a
  strip: Safari runs that in the frozen part (WebKit's GraphicsLayerCA.cpp refuses steps timing). Not a video: Safari's low
  power mode stops it starting. Measured in Chrome on this PC: over 320 new pictures during a 29 s freeze, with stops of up to 1.4 s, because the
  graphics process that draws the page is also the one building the programs.
- Playwright's WebKit on Windows runs every animation in the page's own thread, even a plain spin or a video, so it always shows the
  totem standing still in the freeze. It says nothing about an iPhone: **only a real one can show that.**
- Pictures: `sh tools/make_loading_sheet.sh <scratch folder>` -> `build/loading_totem.avif` (370 KB) and `.webp` (573 KB, only for
  browsers without AVIF). An export does not touch them. Check: `node tests/loading.cjs build <out> chrome 390x844 3 page`.

## A drink in the spotlight (2026-12-29, live the same day)

The user's words: "When you focus in on a drink the background should go dim and a spot light should shine on the drink, and
it should slowly rotate if you are not interatcing with it". The numbers and the way are ours.

- `scripts/drink_light.gd`. **The dimming is one see-through black sheet** hung just behind the drink and run down under it to
  below the camera (dim 0.82), so lamps, lanterns, hologram, portholes and the other drinks go dark alike in any mood, and no
  light of the room is changed: a mood changed meanwhile cannot undo it, closing only fades it out. The chosen drink's own
  glass is drawn after it (`render_priority`), so its materials are copies of the counter's (`_shown`).
- **One number everything reads: `main.light.on`** (0 = the bar, 1 = a drink in its light). New lights and glowing things need nothing:
  the sheet covers them. Only a light that reaches the shown drink itself steps back by it: `energy * (1.0 - 0.7 * main.light.on)`.
- The warm light from above is the old round lamp moved overhead, never a SpotLight3D: the room has none, and the first would
  have the browser compile every material again. Glass, ice and liquid are told of it by `on_drink`. A soft shaft behind.
- "While rotating the drinks should tilt slightly down so you can see in the glass" (the user, 2026-12-29): the rim leans 22 degrees toward
  the camera (0.85 to 1.4 times that, by how tall the glass is), and it spins about its own upright, so it never wobbles.
- It turns 22 degrees a second, stops under a finger on the drink, starts again 2 s after the last is lifted; also while the card is
  read, scrolled or edited. All of these are in the dev panel. `tests/focus.gd` checks and photographs it.

## The menu card (2026-12-29, live the same day)

The user's words: "The recipe pops up too fast, or the camera moves to slow (the drink shouldnt be hidden in the transition) the
recipe ui should be a 3d diagetic menu card that slides up not just an image". The way it is done is ours.

- **The card** (`scripts/menu_card.gd`, a kit from `tools/build_menu_card.py`): a koa board, four bamboo poles and rope lashings, lit by the
  bar's lamps and the drink's light. Poles and board are stretched to whatever size `Hud._card_rect` asks for. It leans back 4 degrees.
- **The opening** is one move of about 0.8 s: camera 0.45 to 0.65 s (longer from the far side; `OrbitCam._set_off`), drink and dimming beside it,
  and the card starts only when the camera is 70% there **and its own place is clear of the drink on screen**. While anything moves it is also
  pushed down out of the drink's way, measured from the drink's own model. So no two timers can get out of step: `tests/opening.gd`
  measures the real models at every frame, also at 12 frames a second. Another drink tapped meanwhile: the card goes down and comes back changed.
- **Decision: a GUI in 3D** (method Claude's pick). Godot's usual pattern (its "GUI in 3D" demo): the Control tree in a SubViewport, its
  picture on a mesh, touches turned into places on the mesh and pushed in. Ours differs in four ways. No Area3D: a ray against the card's
  plane is enough. The picture is drawn at the size it has on screen (sharp at 3x) and **only when something on it changes**, so a resting card is
  about 125 draws in all, not 223. Its face wears `outside.gdshader` with `as_drawn` (undoes the filmic tone curve, or small print goes
  pale), so it needs no program of its own: 126 at first load and 127 after the first opening, as before. And the keyboard:
- **Phone keyboard**: Godot gives a browser keyboard's words to the window's own focus, and allows one focus a window, so a field in a
  SubViewport never hears them. `_listen_to_page` reads them from the page's hidden text boxes too. Never give a window control the focus to
  relay them: it takes the focus from the field and hangs. With a keyboard up, the field typed in is scrolled to the card's top.
- On a phone on its side the card is held up to 1.6 times bigger (`zoom`, set by the Hud), or its symbols would be 24 page pixels.
- Alternatives turned down: the flat panel swapped in when the card is at rest (it jumps, and is an image again); a Label3D card (no fields).
- Buttons and rows on the card are still drawn as shapes, but only while it is redrawn. `tests/menu.gd` works all of it by touch.

## Making a recipe (2026-12-29, live the same day)

The user's words: "The making a new recipe ui needs work as well". They did not say what was wrong; the design is ours (they were shown a
mockup of the first page and the picker).

- `scripts/ui/drink_editor.gd`, on the menu card. One thing at a time: four paper tabs in any order (name and ingredients; glass and
  colour; ice, garnish, extras; stars, method, garnish words, notes). Glasses and garnishes stand in grids that fit
  the page: six or seven to a row, whichever lets the symbols be bigger without scrolling (`_fit`; about 48 px on a phone). The umbrella's papers
  come up between the cross and the tick, so nothing moves when they do.
- **An ingredient**: a picture picked, then its amount by tapping a number and a unit; the plus between cross and tick goes straight to the
  next. The picker offers the ingredients already on the bar first, in the user's own spelling, then `OFFERED` (every name there must find
  a picture; the test checks). Words typed that are no match can be taken as they are. Lines are dragged by their handle.
- **The cross is always bottom left, the tick bottom right**, also on the two pages that open over the first, where the cross only undoes
  that ingredient. Leaving with changes asks in the same row: pencil (go on, under the finger), bin (throw away), tick (save).
  A page reloaded in the middle of an edit still loses it. The tick without a name goes to the name.
- **Nothing is rewritten that was not touched**: `drink` is changed only by a choice or a key, words are trimmed only where changed, an amount that
  is no common measure stays as it is until one is tapped. `tests/new_drink.gd` opens, looks through and saves every starter and an awkward
  drink and compares them to the letter.
- A whole drink (name, four ingredients, glass, colour, ice, two garnishes, method, stars) is 27 taps and 16 letters; before, about 21 taps,
  a few swipes and 90 letters.
- A field filled from outside (`MenuCard.typed`) does not say `text_changed` by itself: it is said for it.

## The totems' lamps and glow (2026-12-29, live the same day)

The user's words: "The tikis need spot lights from below looking up at them and like glowing eyes or mouths or led rim
enhancements (also keep the plain wood versions)". Which totem glows how, the colours and strengths are our pick; so is all eight glowing.

- **Snarler (a)**: ember eyes on both faces. **Shouter (b)**: fire down the throat, teeth and tongue dark against it, the small grin lit from behind, a
  point in each drilled eye. **Dreamer (c)**: thin lines of light along the leaf, the brow, the lids and the beard. **Grinner (d)**: lit rings in
  the belly, both eyes lit whole, a glint up each front feather. Drawn in `GLOWS` in `tools/bake_totem_light.py`.
- **Plain or glowing, by place**: `TOTEM_GLOWS` in `bar_room.gd` (0 at the back, on round by the left; k and k + 4 are the same carving), or
  `room.glow_totem(k, false)`. Same model and wood picture either way: the models, .blend and pictures of the plain ones are untouched.
- **No real lights.** `textures/totems_light.png` holds, for every spot of the carving: red = the light of two lamps at the foot, with its shadows;
  green = what glows; blue = that glow on the wood round it. Lamps and glow were really there in Cycles. The brass lamps are
  `models/totem_uplight.glb` (their places must match `LAMPS` in the bake); their lenses and haze are the `halo` picture, added.
- The old warm light (`faces`, `TOTEM_LAYER`) is off while the lamps are on, and comes back as the dev panel's "Totems: uplights" goes to 0.
- Colours: `totem_uplight` and `totem_glow` in the mood files. Strengths and breathing: `Looks.uplight`, `totem_glow`, `totem_breath`.
  An open drink's dark sheet covers them by itself.
- **Decision: one more small shader, `shaders/totem.gdshader`** (Claude's pick), for the totems AND the jukebox's body, instead of the standard
  material they shared. A standard material can add one light picture in one colour; this needs two colours, or a second skin drawn over each
  totem. Swapping both keeps the first load at 126 programs. Keep them on the same one.
- On a phone's opening view no totem shows: one is straight behind the bottle tower and the next two are off the sides. They show from about 15 degrees round.

## The round bar (built 2026-12-26, live 2026-12-27, layout stage)

The user's words (through the orchestrator): "We'll need bottles for all the different types of alcohol to put on the
shelves, we need port hole windows that we can put different scenes in the window, and a hologram jukebox projector to
display different animated models that match the mood of the lighting, music, and outside scene. Then we need to be able
to click on cocktails to view the models and ingredients list. we should also make concept art for this. The totems need
proper high quality models as well as better thatching, indoor palms and other decorative elements. Rather than a
straight bar, it should be a circular bar you can go all the way around."

Claude's picks for it (sizes, totems and drink rows are replaced by the finished room above):
- Drinks stand only on the ring counter (the old shelves now hold bottles). 56 places: the first 28 in an outer row, in
  the list's order (the first six across the front, left to right, then on round to the right), the next 28 in an inner
  row that stands in the outer row's gaps.
- The hologram jukebox crowns the bottle tower in the middle, so the hologram shows from every side and fills the tall
  phone screen. Four totems stand between the bottle bays, faces outward, and carry the canopy.
- The room is 15 m across so the camera never meets the wall. **Keep r 2.2 to 6.1 clear up to 4.4 m high**: the
  camera goes there. Tall things go at the wall (r 6.2+), at the tower, or overhead.
- The camera always looks inward at a point on the drinks' ring (`orbit_cam.gd`); yaw has no ends.
- With a card open, the chosen drink floats out over the counter's edge above (phone) or beside (wide) the card, and a
  drag turns it instead of the bar. It is the bar's own model, not a second view in the card:
  no extra viewport to draw.
- 32 bottle kinds (28 at first); 84 bottles on three shelves, opaque and painted
  (liquid, clear glass above it, label, cap in one picture), not see-through: 72 clear bottles would not sort and
  would cost a phone too much.
- A concept picture (`art/concept/`, not in git; its look approved 2026-12-28) shows the jukebox on the floor by the wall instead;
  from the opening view on a phone the bar would hide it there.
- Eight portholes, real holes in the wall. What is outside belongs to the mood.

How it is put together:
- `scripts/bar_room.gd` builds the room (then from `models/round_bar.glb`) and stands separate models on its marked places
  (empties): `place_totem_0..3`, `place_palm_0..7`, `place_jukebox`, `place_hang_0..7` (canopy edge),
  `place_ceiling_0..7`, `drink_00..55`, `lamp_0..3`, `porthole_0..7`. `room.places("place_hang_")` gives them, turned
  to face outward (wall ones face the bar). `room.hologram` is where a hologram stands (0.8 m tall, 0.9 m wide).
- **Outside scene**: `room.outside.scene = <PackedScene>` swaps it (`scripts/outside_view.gd`; examples in
  `scenes/outside/`).
- New models carry material names only; `scripts/looks.gd` gives each name its shared look, so a picture loads once. A
  name it does not know keeps the model's own material. (So the .glb looks plain in the editor's own preview.)
- Only the drinks and the carved wood of the counter cast shadows, from one light over the tower. If the shelves or
  thatch cast too, the drinks stand in the shadow of the top shelf.
- New bottle kind: add a row at the end of `tools/bottle_kinds.py`, then run `make_bottle_atlas.py` and
  `build_bottles.py`.
- Retired, kept in place, left out of the web export: `models/bar.glb`, `bar_*.png` and `tools/build_bar.py`.

## Claude's picks (not the user's: change freely if they say so)

- Seeding a first visit with six classics (Mai Tai, Zombie, Painkiller, Jungle Bird, Navy Grog, Daiquiri), specs
  from the usual published versions, ratings and notes left empty for the user.
- Which glass each seed sits in, the ten liquid colours, the 56 places, glasses at about 2x
  life size (models 1.5x, `glass_scale` 1.3) so they read on a phone.
- Woven walls, plank floor, bamboo front, koa tops, tapa cloth, warm lamp light with a faint teal fill.
- Fonts Kavoon (names) and Fredoka (text), both OFL.
- Data format (`user://cocktails.json`): `{version: 2, deleted: {id: edited}, drinks: [{id, name, glass, colour "#rrggbb",
  ingredients [{amount, item}], method, garnish, notes, rating 0-5, edited, dress?}]}`. Amounts are free text ("3/4 oz", "6 drops").

## UI concept (made before building, as the user asks for game UI)

A cream menu card in a lashed bamboo frame (modelled: The menu card; its face is `drink_card.gd`), round carved-coaster buttons (koa disc,
bamboo-gold rim, cream symbol; `tiki_button.gd`), one hibiscus-coral button for add and for confirming. Symbols
instead of words everywhere: section marks are a jigger (ingredients), a shaker (method), a lime wheel (garnish) and
a note (notes); buttons are pencil, bin, tick, cross, plus; glasses, ice and garnishes are picked by symbols traced from
their own models, in grids (chosen = pale with a coral ring). The only words on
screen are the drinks' own text, the ingredients' names, the measures and one field hint ("Name"). Palette in `tiki_style.gd`: teak, koa, bamboo
gold, cream paper, ink brown, hibiscus coral, lagoon teal (amounts), star amber. Phone: the card is a bottom sheet
(60% of the height) and the camera puts the drink above it; wide screens: the card sits on the right and the drink
on the left.

## How it is built (follow this)

- Models are Blender scripts (`tools/build_*.py`, shared `tools/tiki_shapes.py`), saved as
  editable .blend with every part separate, then joined one mesh per material for the .glb (about 14 draws for the
  round room). UVs are laid in the scripts (round and along poles, flat per face elsewhere).
- All colour is in the tiling pictures in `textures/` (painted by `tools/make_textures.py`); custom shaders only where a
  standard material cannot do it: two for the moods, two for the drinks, one for the totems (see their sections).
- Pictures are imported as Basis Universal (`compress/mode=4` in `textures/*.import`): less than half the size and
  it looks the same. New pictures need that setting too, with mipmaps on; the default is neither.
- After any model change: `inside_out.py` and `look.py` from
  four sides and the top.
- Bamboo poles get a node bulge every 0.35 m and the picture's node ring is laid on each bulge.
- The bar's front faces Blender -Y, which is Godot +Z (toward the camera).
- Web: `textures/vram_compression/import_etc2_astc` is on (export refuses without it); export with `sh tools/export_web.sh`, which
  also makes the second file and patches `index.js`. Saving checked in headless Chrome inside an iframe: the file lands in
  IndexedDB (`/userfs/godot/app_userdata/Tiki Bar/cocktails.json`).

## One bar for everybody (live since 2026-12-29, site PR #345)

The user's words: "It shouldn't be per account, everyone should see the recipes that I get to make". Then, told that going by the site's
admin list means every admin could edit it and not only him: "Use the admin list". So everybody sees one bar and opens its cards; the site's admins
add, edit, delete and star; nobody else has a plus, pencil, bin or star to tap (stars given do show).

- **Who may edit** is the server's to say: `isAdminUser` (`ADMIN_USER_IDS` / `ADMIN_EMAILS` on Railway), never an agent key. Not confirmed that the
  user's own account is on that list (he asked to be on 2026-11-30; it had not been done that day).
- **Where it is kept**: one row, `tiki_bar` (site: `server/db/migrations/20261230_tiki_bar.sql`, `server/routes/tikiBar.js`), as {drinks, deleted}.
  `GET /tiki-bar/drinks` gives anybody the drinks alone; `POST /tiki-bar/open` and `PUT /tiki-bar/drinks` are for admins.
- **Joined drink by drink, on the server, one at a time** (row lock), so two admins at once lose nothing. `server/tikiBar/bar.js` `merge` and
  `DrinkBook.merge` are the same sums: each drink carries `edited` (ms; 0 = an untouched starter) and the newest copy wins; `deleted` holds which edit was
  thrown away, not when, so a copy changed since by somebody who had not heard is kept. Why not "last save wins": an old tab on a phone would wipe
  what was added on the PC.
- **Lists from before** (everybody had one, in `pet_saves` and on their devices): an admin's join the bar when they open it (`joinOld` in bar.js), as often as
  they like with the same result. It only adds; whose starter was whose is remembered in `joined`. Two admins who both rewrote the same starter
  get two; one only starred by the later admin does not come again if the bar's has been changed or taken off. The old rows and files are never
  written again. Everybody else's are left alone.
- In the game: `DrinkBook.can_edit`. In the browser it is false until the page says `canEdit: true`; while false nothing can be changed or sent.
  An admin's changes that have not got through wait in `cocktails_edit_<account>.json` and go up next time.
- A new drink field must also be let through by `publicDrinks` in bar.js, or visitors will not get it. If a starter's recipe changes here, change
  `server/tikiBar/starters.js` with it.
- Not fetched: the last list shown on that device, or an empty counter; asked again every 20 s. Starters while nobody has put a drink on the bar.
- A game kept by a browser from before (it says HELLO with no `version`) is answered as it always was: a list of its own at `/pet-save/tikibar`.
- If the messages change again: the site goes live first (its `?v=` is the game's commit), then the game straight after.
- Known limits: a whole drink wins, not each field; past the counter's 56 places the rest are kept but not shown.

## Gotchas met here

- Godot 4.8 treats "variable type inferred from a Variant" as an error in this project's defaults: type the result of
  `Callable.call()` (`var body: PackedVector2Array = P.call(...)`).
- A prism's side faces must run against its front cap's edge order, or the inside-out check finds a third of them
  reversed (fixed in `tiki_shapes.prism`).
- In headless Chrome the game can take over 15 s to say TIKIBAR_HELLO: wait for the message, not a time.
- **Never ask for finger number 0.** iPhone Safari numbers every touch differently (big, even negative), and Godot's web
  build passes that on as `event.index` (godot issue 95941). Until 2026-12-28 `main.gd` took taps only from index 0, so
  drinks could not be tapped on the user's iPhone while dragging and the buttons worked. A browser test must send made-up
  touches with odd identifiers: Playwright's own taps are number 0 and hide it.
- Godot turns the mouse into touches only when there is no touch screen, so a touch-screen laptop's mouse did nothing;
  `main.gd` now switches it on always, and ignores the mouse for 0.8 s after a finger so one tap is not two.
- Tap sizes are in the page's own pixels (`_screen_px()`), not UI units: 14 units was 8 px on a phone, 4 px on its side.
  The bar stays put until a press has moved past the tap wobble; before that a slightly shaky tap flung it round.
- iPhone Safari zooms in on a text field under 16 px, and Godot's hidden ones are 13: `head_include` sets them to 16.
- `tests/shots.gd` reads the real save file (the user's list on this PC), so it must never write.

## State (2026-12-29)

**Live since 2026-12-29**, on the user's "Push" (through the orchestrator): the loading totem, the backlit bar, the spotlight and menu card, the
recipe screen and the totems' lights, together with a bamboo door into the bar on the Wayside Station. Checked before it went: `save`, `taps`, `menu`, `new_drink`, `opening`
(three sizes), and one run each in Chrome and WebKit with odd finger numbers on a list saved by the live version: nothing lost, a new drink saved
whole. **Not checked**: a real iPhone (does the totem turn while loading, frame rate, typing, no zoom), a real signed-in save.

**Before that, from 2026-12-28: the joined room** (finished room, moods, glasses and dressing, ingredients), on the user's "Push"
(through the orchestrator). The commit is the one in the site page's `?v=`; site PRs are listed in the notes file (`tiki-bar.md`).
Before it: the round bar (2026-12-27), account saving and the cart (2026-12-26).

Checked for that release in Chrome on this PC, inside a page, with made-up finger numbers: opening, a card, edit and cancel, a mood,
and lists saved by the version before it (signed out, and on a stand-in account) opened with nothing lost or changed.
**Not checked**: a real phone (load time, frame rate, typing), a real signed-in save, anyone listening to the music. Owed tests: README.
