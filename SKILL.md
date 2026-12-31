---
name: image-to-lowpoly
description: Make a game-ready low-poly 3D prop for free from a text idea or one picture - concept image, AI image-to-3D, hand-built low poly (a few hundred triangles), baked normal and ORM maps, sharp materials from a free scan library or from the concept picture, optional parallax occlusion mapping (POM) for depth without triangles, GLB export, and a web page to view it without opening Blender. Use when the user wants a 3D asset, prop or model for a game, wants to turn an image into 3D, asks to lower the triangle count or bake a high-poly GLB onto a low-poly one, or wants to preview a GLB in the browser. Tested on props only; characters need extra work.
---

# Image to low-poly 3D

The AI makes a detailed model of about 90,000 triangles. That model is only a source of detail. You build a small clean shape over it, bake the detail into textures, and then put a sharp material on it, because the AI's own colours come out dark and blurry. The example chest has 247 triangles and the example barrel 220.

Start every command block with this line. `S` is this skill's own folder, the base directory shown when the skill loads, written with forward slashes. `B` is Blender. `W` is the project folder as a full path, because Blender does not understand the short paths of Git Bash.

```bash
S="<this skill's folder>"; B="$(python "$S/scripts/find_blender.py")"; W="$(pwd -W 2>/dev/null || pwd)"
```

The first time on a computer, run `python "$S/scripts/check_setup.py"`. It lists what is missing and how to get it. Pass that on to the user and stop until the required parts are there. Work in the project folder, not in this skill. Where `python` does not exist, use `python3`.

## Steps

1. **Picture.** Use the user's picture, or make one as [references/pictures.md](references/pictures.md) describes. Best input: one object, whole object in frame, three-quarter view, lids and doors closed, plain background. Show it to the user before going on; the shape is hard to change later.

2. **Detailed model.** About 40 seconds.
   ```bash
   PYTHONUTF8=1 python "$S/scripts/to3d.py" picture.png name-raw.glb
   "$B" -b --factory-startup -P "$S/scripts/inspect3d.py" -- "$W/name-raw.glb" "$W/name-views.png"
   "$B" -b --factory-startup -P "$S/scripts/surface.py" -- "$W/name-raw.glb" "$W/name-surface.png"
   ```
   Read both pictures. The views show holes, melted parts and a wrong back. The surface picture is bare grey under low light; it shows gouges and lumps that the colour hides, and the bake copies those. Results vary between runs: the first chest had gouged sides, a second run on nearly the same picture was clean. So when the surface has holes or deep gouges, make one more model before building. Ripples along planks are fine; `comb` removes them.

   Stick to the concept: when the model adds holes, dents or parts that are not in the picture, leave them out in step 4.

   When the free online limit is used up, and `TRELLIS_DIR` is set, use this PC instead. It takes 6 to 9 minutes on a 4 GB card, so run it in the background. Its colours are poor, but step 6 replaces them.
   ```bash
   python "$S/scripts/cutout.py" picture.jpg name-cutout.png      # look at it: a slit becomes a hole
   bash "$S/scripts/to3d_local.sh" name-cutout.png name-raw.glb
   ```

3. **Measure.** Prints tables of where the surface is, in thousandths.
   ```bash
   "$B" -b --factory-startup -P "$S/scripts/measure.py" -- "$W/name-raw.glb" 15
   ```
   The scripts need the front at +X. If it faces another way, pass the turn in degrees here and to `open_high(path, turn)`.

4. **Build the low poly.** Spend few triangles: 200 to 300 for a simple prop, and at most 600 for one with many parts, unless the user names a number. Small parts that lie on a bigger one belong in the maps.

   First decide what to bake from. When the detailed model is clean, bake from it, as described below. When it has melted, floating or torn parts, or lost parts that the picture shows, do not repair it and do not write your own mesh code: rebuild the prop with `scripts/shapes.py`. `turned` (round parts), `tube` (rings, handles) and `box` each make the smooth shape to bake from and the low poly over it in one call. Take the sizes from step 3 and the parts from the picture. Its first lines and `examples/potion.py` show every call. `finish` bakes each part apart from the others, prints the triangles per part, and refuses too many. Use `size=512` while you shape and 2048 for the last bake, then go on with step 6. Parts it cannot make, such as a flat cut-out, can be added with `P.L.face` below.

   For a clean detailed model: copy `examples/chest.py` (box with a lid) or `examples/barrel.py` (round, 220 triangles) to the project and rewrite the shape for this object. Read that file first; it shows every call. The library is `scripts/lowpoly.py`:
   - `L.face(points)` for a flat face, `L.strip(rowA, rowB)` for a curved band, `L.boss(outline, x0, x1)` for a raised plate on the front. Corners run anticlockwise seen from outside.
   - `L.wall(points, like=face)` for the thin side walls of raised pieces. They are not baked, because the bake would look under the next surface and come out black. They mirror the metal beside them. `boss` does this by itself.
   - Keep raised outlines about 0.003 inside the real edge, or a line of the wrong colour shows.
   - `part=0, 1, ...` puts faces in separate objects. Name a part `something_lid` and give its hinge as pivot, and the preview page can open it.
   - Spend triangles on the outline. Rivets, planks and grooves come from the normal map. Anything that sticks out more than about 1% of the object's size and crosses the outline, such as the hoops of a barrel, needs real triangles: neither a normal map nor POM (a shader that shifts the texture with a height map) can change the outline. Measured on the test barrel: hoops stand out 14-16 mm on the detailed model, 1-4 mm with POM, 14-18 mm with real bands (702 triangles instead of 220).
   - The AI model has no usable inside. Add inside faces after the bake and reuse a baked wood or metal area, as the chest does.

5. **Bake and export.** `L.build`, `bake`, `export`, about 10 seconds in total.
   ```bash
   "$B" -b --factory-startup --python-exit-code 1 -P name.py -- "$W/name-raw.glb" "$W/name_lowpoly"
   ```
   For planks, pass `comb=45` to `bake`. It smooths dents and ripples along the grain and leaves metal alone. Do not use it on parts whose non-metal detail does not run along the piece, such as cloth or carved wood.
   Stop and fix when `inside_out_at` is not empty (reverse those corners) or `WARNING: the bake missed` appears (move the shape closer, or raise `reach` a little). Too much `reach` picks up neighbouring parts.

6. **Material.** Replace the baked colour of every large surface. Bolts, edges and grooves stay from the bake.
   1. Look in the scan library first (Poly Haven, CC0). Real scans also bring real bumps and shine.
      ```bash
      python -I "$S/scripts/library.py" find "$W/wood.png" wood grain
      python -I "$S/scripts/library.py" get "$W/lib/walnut" black_walnut_veneer_02
      python -I "$S/scripts/library.py" get "$W/lib/iron" green_metal_rust          # the two scans of the barrel example
      ```
      Read the sheet. Compare grain, wear and paint with the concept, not colour: the recipe sets the colour. Avoid scans with board gaps, because the script makes the gaps. Find a scan for the metal too.
   2. If no scan has the concept's look, such as worn paint or a painted style, make the material from the concept. Cut the flat parts out of the picture, then let the image AI paint a sharp version. This needs the Cloudflare keys.
      ```bash
      python "$S/scripts/flatten.py" picture.jpg ref.jpg "x,y x,y x,y x,y" "..."
      python "$S/scripts/picture.py" "PROMPT" board.png 1:1 33 --ref=ref.jpg
      ```
      PROMPT for wood: "Sharp high resolution texture of one single wide wooden board, the same [colour, wear] and the same hand painted realistic game art style as image 1. The board fills the whole picture from edge to edge with no gaps and no board edges. Crisp fine straight wood grain and a few thin dark grain lines run from left to right. Soft even flat light. No knots, no holes, no nails, no dents, no text." Make 3 seeds and read them. List the rows without knots or seams as `pieces`.
   3. Write a recipe and apply it. The first lines of `material.py` explain every field; `examples/chest-material.json` (material made from the concept) and `examples/barrel-material.json` (two library scans, `black_walnut_veneer_02` and `green_metal_rust`, with marks) are full examples.
      ```bash
      python "$S/scripts/material.py" name_lowpoly/name_low.glb name_low.glb name-material.json
      ```
      Read the `-colour.png`: grain along the boards, gaps where the shape has them. For `color`, start with the middle colour of the concept's front side.
      Lessons from the barrel:
      - Round things: set `boards` to the width of one side, so that the gaps fall on the edges of the low poly. `auto` found nothing useful there.
      - A library scan looks flat and plastic at first. `contrast` 2 to 3 on wood fixed that. Raise `metres` (1.3 here) when the grain is finer than in the concept. On metal use about 0.4, or every strip gets its own brightness and stains.
      - `gap` about 1 matched thin dark lines between boards; 2 looked like black stripes.
      - A yellow or dark spot in a bad place moves away with another `seed`.
   4. Damage: when the concept has small holes, knots, chips or stains, add `marks`. They are cut from the concept picture and pressed into a height map a few millimetres deep. The colour, normal map and shadow come from that height, so no triangle moves.
      - Enlarge the concept, note centre and size of 10 to 20 marks, and look at every cut before using it. Leave out cuts that contain a hoop or a second object.
      - Do not ask the image AI for a sheet of damage marks. It painted log slices, big holes and stones. The free libraries have only leaks and road lines.
      - Add `shadow` and `contact` on wood and `edge` on metal (0.3 to 0.6). Without them the parts look pasted on.
      - Read `-height.png`: middle grey is the flat surface, black is 8 mm lower. It is only a check picture; GLB has no slot for it. Rivets and hoops are not in it, they come from the bake.
   5. Compare on the preview page beside the concept, and correct `color` by the measured difference. If the user has not chosen a look yet and both a scan and a generated material fit, show both.

   6. Depth with POM, only when the user wants more depth in live 3D (web page or game). On the barrel it ran smoothly on a phone. Skip it when the model is only a source for rendered pictures: render the detailed model instead.
      ```bash
      "$B" -b "$W/name_lowpoly/name.blend" --python-exit-code 1 -P "$S/scripts/pom_height.py" -- "$W/name_height.png" --marks "$W/name_low-height.png"
      ```
      - Leave out `--marks` when the baked material was kept.
      - Read the picture: white sticks out, black goes in. Black patches on bands that lie on top are holes in the detailed model; add `--metal-min -0.006` (metres). Do not use it on metal with real holes, such as a keyhole.
      - Show it beside the flat version. Put the printed `POM` line into the entry in `models.json`, and publish the picture with `pom.js`:
        `"models":["flat","pom","high"],"names":{"flat":"Flat","pom":"POM"},"files":{"flat":"name_low","pom":"name_low"},"pom":{"pom":{"height":"name_height.png","range":[-0.0193,0.0178]}}`
      - Look at the outline and at hard corners from a low angle. Thin dark strips there are the known flaw.
      - For a game, take the shader from `assets/preview/pom.js` (three.js). Keep its fixed number of steps: with an early stop, one phone drew dotted rings on metal. The cost grows with the pixels the object covers.

7. **Look and compare.** `look.py` is the camera for the whole job. Use it after every change in steps 4 to 6 too, and for the pictures you give the user, so do not write your own render script. It takes 5 to 10 seconds, follows each side with the light, and gives metal something to reflect.
   ```bash
   python "$S/scripts/look.py" sides name-compare.png name-raw.glb name_low.glb picture.jpg      # five sides of each model, triangles, open lid, concept
   python "$S/scripts/look.py" close name-close.png name_low.glb                                  # six general close-ups
   python "$S/scripts/look.py" close name-close.png name_low.glb "Lock:0,5,0,-.5,.1,.4" "..."      # or your own: name:az,el,x,y,z,width (its first lines explain them)
   ```
   Look in the close-ups for black slits, missing faces and wrong colours along the raised edges, on every side and with the lid open; `sides` is too small to show them. Read the basecolor and normal pictures, and run `surface.py` on `name_low.glb` once at the end.

8. **Preview page.** `assets/preview/` is a web page that shows the models in 3D. Keep one page for all assets.
   - If you can publish private web pages (artifacts), publish the whole `assets/preview/` folder with a `models.json` and the files below. Write the link to `~/.config/image-to-lowpoly/page.txt`. When that file exists, add to that page and do not make a new one: read its `models.json`, keep the old entries, and publish only the new files.
   - Otherwise copy `assets/preview/` to `preview/` in the project, put the files there, run `python -m http.server 8000 --bind 127.0.0.1 --directory preview` in the background, and give the user `http://127.0.0.1:8000`.
   - `models.json` is a list with one entry per asset. `name_low.glb` and `name_high.glb` go beside it, and the file names must match the id:
     `{"id":"name","label":"Shown name","models":["low","high"],"note":"","steps":[{"src":"steps/name-01.webp","label":"Concept picture","note":"Chosen"}]}`
   - `steps` is the strip under the 3D view. Put every picture of the process there, in order: ideas (also the rejected ones), views, accessories, sheet, 3D checks, maps, comparison. Save each as WebP, at most 1600 pixels, with a short label and a note on what was chosen or failed.
   - `models` lists only the GLBs that exist, and may be empty. So add the asset as soon as there are pictures, and update it at each step.
   - A place instead of an object also needs a `scene` entry (viewpoints, mist, water); the comment in `index.html` lists the fields. Always give an environment a real 3D view, not only renders. Script-made Blender materials do not export, so bake colour and light first. Add `live` to `scene` for lit fog, beams, dust and grade (`live.js`, publish it with the page). A baked picture alone looks blurry and flat up close, so also add `surface` (`surface.js`, its first lines list the fields): repeating bump and grain maps from `scripts/surface_tiles.py <page>/surface`, a baked roughness map per part, wet reflections, and leaf cut-outs with veins. Publish the whole `surface/` folder. Compare turning speed before and after; keep depth-first drawing and use `water.hide` for parts too small to see in the mirror. A step can also be an `.mp4` with a `poster`.
   - A detailed model that never went through `export` must face the camera: its front is -Y in Blender. Check it on the page in a fresh tab.
   - Take a screenshot of the page to check that it loads.

Send the user the low GLB and the comparison sheet. State the triangle count, map size and visible flaws.

## Good to know

- Free GPU time is 5 minutes a day with a Hugging Face account. A run starts only when at least 45 seconds are left, and uses about 25, so expect about 10 models a day. Pictures made on Hugging Face use the same time. When it is refused, say so and stop; do not try to get around the limit.
- The picture goes to a public third-party app. Do not send private or client pictures without asking.
- Do not feed in another studio's art. Study other games for feel, then make your own picture.
- Never print a key or ask for one in chat. The user sets keys and runs `hf auth login` themselves.
- Use a normal map by default. GLB has no slot for a height map, so POM needs its own picture and shader (step 6).
- Do not swap the texture layout for Blender's own unwrap and pack. On these many-piece meshes it shrank everything to about 5% of the texture, and the bake came out black.
- Known flaws of the method: flat outline up close, and thin grey lines at some hard edges.
- Advise against furry characters in 3D: the one tested looked bad. Suggest a smooth-skinned or armoured character, or keep the furry one as 2D art.
- Fur, hair, threads and whiskers become a cloud of spikes in the detailed model. For those, make a second picture just for step 2 with `picture.py --ref`: same design, "smooth solid resin statue, very short sleek fur, tail as one solid shape with painted rings". Keep the face lit and the ears clear of a hat brim. Check that this version did not turn into a cartoon.
- Characters are not finished yet. A robed raccoon in a front A-pose gave a good body, hands and feet; only the furry tail and the ears under the hat failed. They need about 1,500 or more triangles, loops at the joints, and a rig. Use a character modelling skill and a rigging skill if they are installed, then use steps 2 and 5 to 8 here. `bake` accepts any mesh with its own UV map if you set `low["cover"]` to the used share of the texture and `low["walls"]` to `"[]"`, and leave `comb` off; `export` also needs the `part` face layer.

After changing the library, run the self-test (about 10 seconds):
`"$B" -b --factory-startup --python-exit-code 1 -P "$S/scripts/selftest.py" -- <empty folder>`
Then `python "$S/scripts/selftest_material.py" <that folder>/box_low.glb`.
After changing `pom_height.py` or `shapes.py`: the same Blender command with `-P "$S/scripts/selftest_pom.py"` or `selftest_shapes.py`.
