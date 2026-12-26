# Review with captures

Code that parses can still look wrong. Look at every piece before handing it over.

## Find a browser
Use the first one that exists, without installing anything: a browser tool of this session, Playwright already installed, or a Chromium browser (Chrome, Edge, Brave, Chromium) from the command line. **With none, skip the captures, check the list below by reading the code, and write "sin revisión visual" (or "no visual review" in English) in the report.**

Work in a temporary folder outside the repo, on local files only. From the command line, with `$BROWSER` as the path of the browser:

```bash
TMP="$(mktemp -d)"   # put page.html and the copies of the pieces here
"$BROWSER" --headless --hide-scrollbars --user-data-dir="$TMP/profile-1" --force-prefers-reduced-motion \
  --window-size=1280,900 --screenshot="$TMP/desktop.png" "file://$TMP/page.html"
```

- `page.html` shows the pieces with `<img>`, never inline, 840 px wide, on `#ffffff` for the light ones and `#0d1117` for the dark ones. That is how GitHub shows them.
- For the phone, show them 360 px wide. Headless Chrome does not open windows narrower than 500 px: set the width on the image, not only on the window.
- Use a different `--user-data-dir` for each browser that runs at the same time.

## Frames of the animation
A capture "after 4 seconds" is not reliable: headless browsers mix moments of different elements. With the skeleton of [svg.md](svg.md), freeze a **temporary copy** instead: add this rule at the end of its `<style>` and capture it.

```css
svg{--t:4s} *{animation-play-state:paused!important}
```

Capture without `--force-prefers-reduced-motion`, at each moment of the story (what arrives, what changes, the rest, the way back) and every half second of the last two seconds of the cycle, where things that return the wrong way hide. The frames at 0 % and 99 % must match.

Playwright's `reduced_motion` option does not reach an SVG inside an `<img>`: open the SVG directly, or start Chromium with `--force-prefers-reduced-motion`.

## What to look at
Per piece: still scene at 840 and 360 px, in both themes, and the frames of the animation in one theme.

- [ ] **Five seconds:** looking only at the image, you can say what the project does. Write that sentence and compare it with the story.
- [ ] **Whole story:** point at what the user brings and at what they get. Both are drawn.
- [ ] **Swap the name:** with another project's name it would stop making sense.
- [ ] **Character:** each of the five answers can be seen, in the amount you wrote, and each has its evidence.
- [ ] **Sober:** it is inside the limits of section 3. Cover the accent with your thumb: what remains is ink and grays.
- [ ] **Measured:** width and height of the name, minimum text and strokes, compared with the limits as numbers and not by eye.
- [ ] **Biggest shape:** it has parts someone would recognize.
- [ ] **Phone:** everything written can be read at 360 px.
- [ ] **Still:** with reduced motion nothing is missing, cut or half drawn.
- [ ] **Any moment:** no frame looks broken, empty or unreadable. The name is visible in all of them.
- [ ] **Cause:** nothing floats, passes through another thing or arrives before what brings it.
- [ ] **Loop:** the end meets the beginning without a visible jump.
- [ ] **Light theme:** it looks designed, not inverted or washed out.
- [ ] **Dark theme:** squint. The accent is the first thing you see, not a light plane.
- [ ] **Edges:** no text is cut or touches another element, also with a wider font.
- [ ] **Set:** the pieces side by side look like the same project.
- [ ] **Truth:** each color, name, command and number has its file.

Fix the worst problem first and capture again. Two rounds are normal; if the third still fails on the first two points, the direction is wrong: go back to the candidates.

## Tells of a generic design
One is enough to correct the piece.

| Tell | What to do |
|---|---|
| Purple to blue gradient, neon over black, glass panels, blurry blobs | Colors from the repo or the materials of its domain |
| Isometric cubes, floating planets, networks of dots, brains, robots, rockets, lightning bolts | The object the user really handles |
| A huge name, thick filled silhouettes, heavy outlines: it looks like a cartoon | Smaller name, thin lines, volume by covering, one accent |
| An icon next to the name: a symbol of the topic, with no detail | The real object, with its parts, doing its job |
| The biggest shape is an empty rectangle | Its parts: fold, frame, print, joint, wear |
| Everything appears by fading | Weight, order and cause |
| The name in the system font, when the project has a voice | Lettering with the line of the scene |
| Rows of equal rounded cards | Different silhouettes, or no container |
| Emoji or library icons as illustration | Draw with the shapes of the repo |
| Small uppercase label with wide spacing over the title | Delete it |
| Everything floats, pulses or shines without end | Only move what tells the story |
| Fake code, random letters, charts with invented data | Real content, or an abstract shape that does not pretend to be data |
| "Fast", "powerful", "made easy" in the phrase | What the user achieves |
| The dark theme with its colors inverted | Choose each color again |
| The same layout as the last README you made | Another viewpoint or another axis |
| Black window with three colored dots | A frame with the repo's identity |
| Beige background with a serif and an orange accent, for no reason in the repo | Colors from the inventory |
