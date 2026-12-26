# Writing the SVG

What the verifier rejects is marked with **(V)**. The rest you check yourself.

## Limits
- **(V)** Valid XML in UTF-8, with `<svg xmlns="http://www.w3.org/2000/svg">` as root, and up to 200,000 bytes. Aim for less than 60 KB; a traced figure with several poses can reach 120.
- **(V)** No `<script>`, `<foreignObject>`, `on…` attributes, DOCTYPE or entities.
- **(V)** Nothing from outside: no remote fonts or images, `@import` or `url()` to another file. References to the file itself (`url(#id)`, `href="#id"`) are fine.
- **(V)** No `<animate>`, `<animateTransform>`, `<animateMotion>` or `<set>`: reduced motion cannot stop them. CSS animations only.
- Escape `&`, `<` and `>` in any text taken from the repo.
- Numbers with one decimal at most, and `<use>` for repeated shapes.

## Skeleton
A cover for a fictional clinic, with everything a piece needs. Copy the structure, not the drawing.

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 480" role="img" aria-labelledby="t d">
<title id="t">Turnero</title>
<desc id="d">Two booking requests drop into the free gaps of a clinic's day.</desc>
<style>
.n{font:600 104px system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
.p{font:400 44px system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
@media (prefers-reduced-motion:no-preference){
.drop{animation:drop 10s linear infinite both}
@keyframes drop{0%,8%{transform:translateY(-420px);animation-timing-function:cubic-bezier(.55,0,.9,.5)}14%{transform:none;animation-timing-function:cubic-bezier(.2,.7,.3,1)}15.5%{transform:translateY(-10px);animation-timing-function:cubic-bezier(.55,0,.9,.5)}17%,88%{transform:none;opacity:1}92%{transform:none;opacity:0}93%,100%{transform:translateY(-420px);opacity:0}}
*{animation-delay:calc(var(--d,0s) - var(--t,0s))!important}
}
</style>
<defs><clipPath id="card"><rect width="1200" height="480" rx="12"/></clipPath></defs>
<g clip-path="url(#card)">
<rect width="1200" height="480" fill="#f6f8f7"/>
<g fill="#f6f8f7" stroke="#1d3a33" stroke-width="2.5" stroke-linejoin="round">
<path fill="#e6ece9" d="M-9 300H1209V424H-9Z"/>
<path d="M-9 312H246V404H-9ZM386 312H640V404H386ZM780 312H1209V404H780Z"/>
<path fill="none" stroke="#9fb3ac" stroke-width="2" d="M66 300v-14M226 300v-14M386 300v-14M546 300v-14M706 300v-14M866 300v-14M1026 300v-14"/>
<g fill="#d5ebe4" stroke="#0f766e">
<path class="drop" d="M254 312H378V404H254ZM274 338H342M274 360H320"/>
<path class="drop" style="--d:.9s" d="M648 312H772V404H648ZM668 338H736M668 360H714"/>
</g>
</g>
<text class="n" x="62" y="142" fill="#1d3a33" textLength="396" lengthAdjust="spacingAndGlyphs">Turnero</text>
<text class="p" x="66" y="212" fill="#4f665f">Every request finds its gap</text>
</g>
</svg>
```

- **Canvas:** `viewBox` always 1200 wide, without `width` or `height` on the root.
- **Accessible name:** `<title>` with the project's name and `<desc>` with what is seen, in the documentation language.
- **Rounded corners:** clip everything with the card, as above. A rectangle that reaches the edge otherwise covers the corner.
- **Order:** background, scene, text. What moves goes behind the text or, better, where there is none: crossing it lowers its contrast.

## Text
- **Minimum 44 units**, which is about 13 px on a phone. Nothing smaller, not even "decorative" text.
- `<text>` uses the reader's fonts, and its width changes between systems: up to 21 % wider in our measurements (system font against Verdana). Leave that room, or fix the line with `textLength` and `lengthAdjust="spacingAndGlyphs"`.
- For code: `ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace`, with `xml:space="preserve"`.
- **Lettering of its own:** draw the name with the line of the scene. The simplest way is one stroke per letter: a path for each letter on a grid (lowercase 100 units tall, capitals 140), scaled, with `fill="none"` and a stroke of 7 to 12 units. Rounded or square ends, straight or shaky lines already give very different voices. A system serif or monospace is also a voice. Convert a font to paths only if it is in the repo, its license allows it and a tool for it is already installed. Do not install one, and never embed the font file.
- Text drawn as paths does not exist for a screen reader: repeat it in `<title>` and in `alt`.
- **(V)** Contrast on a flat background: 4.5 for normal text and 3 for large text (from 24 units). The verifier only warns, and it does not measure text over a background drawn as a path, over drawings or moving elements, or drawn as paths itself: check those yourself.

## Volume with thin lines
Depth comes from what covers what, not from shadows:
- **Fill with the background.** Draw from back to front and give each shape the background as fill: it hides the lines behind it.
- **One shade** for the sides of an object; its top keeps the background.
- **From above:** circles become ellipses with the same flattening in the whole piece (about a third), and the sides are vertical.
- **A floor:** calculate it, do not guess it. With `z` growing with distance, `x = center + side * scale / z` and `y = horizon + height / z`.
- Repeat with `<use>`, and generate the coordinates with a script: parallel lines, threads, teeth and meshes only convince when they are exact.

## Light and dark
- Two files with the same story: `cover-light.svg` and `cover-dark.svg`.
- The drawing is the same; each color is chosen again for its theme, never inverted. Shade is darker than the paper in one and lighter in the other.
- If the light belongs to the story, change it too: a garden has a sun by day and a moon at night.
- The accent keeps its hue with another lightness. An orange that works on black can lack contrast on white.
- On GitHub the page is `#ffffff` or `#0d1117`. With a background of its own, the piece needs an intentional edge; without it, every element must work on the page color.

## Motion
1. **The drawing without animation is the whole scene.** Attributes describe it and the keyframes say how it got there. Whoever stops the motion sees the complete piece.
2. **(V)** Everything that moves goes inside `@media (prefers-reduced-motion:no-preference)`.
3. **Tell one use of the project,** in one of two ways:
   - *A story* of 10 to 14 seconds: beginning, change and rest. The scene rests complete for at least 3 seconds in a row, enough to read the phrase.
   - *A machine that never stops*, if that is how the project works: slow, and with an end identical to its beginning.
4. **Give things weight.** What falls accelerates (`cubic-bezier(.55,0,.9,.5)`) and bounces once; what a hand moves starts and ends softly; what the wind moves never stops at once. To appear by fading is the last option.
5. **Respect cause and order.** The ball leaves the hand before it flies; a pile refills from the bottom. When many elements share a cycle, write their moments in seconds and convert them to percentages, instead of delaying a common animation: with delays they also leave in the order they came.
6. A small secondary motion can go on during the rest (a breeze, a stream) if it is quieter than the story.
7. Animate `transform`, `opacity` and `stroke-dashoffset`. Add `transform-origin` in canvas units when you scale or rotate.
8. **Delays only with `--d`**, never inside `animation`, and always with `both`. The last rule of the skeleton adds it to `--t`, which lets the review freeze any moment. `--d` is inherited: set `--d:0s` in a child with its own animation.
9. Close the loop: 100 % equals 0 %, or the jump happens outside the canvas or behind something. What left the canvas goes back in one jump (`animation-timing-function:step-end`): without it, it crosses the whole scene in reverse. `opacity` has no effect inside a `<clipPath>`: fade the clipped group.
10. No more than 3 flashes per second, and no large areas that blink. Up to about 400 animated elements.

| To tell | Technique |
|---|---|
| Something is revealed | A `<clipPath>` with a `<rect>` that grows with `scaleY` or `scaleX` |
| A line is drawn | `pathLength="1"`, `stroke-dasharray="1"` and `stroke-dashoffset` from 1 to 0 |
| Pieces rearrange | Each one with its origin in `style="--x:…px;--y:…px"` and one shared keyframe |
| Something follows a path | Keyframes with `translate` sampled along the path, at constant speed |
| A character moves | 4 to 9 drawn poses that take turns with `visibility` and `step-end`; traced from the product's own model if it has one |
| A lid opens | `scaleY` from its hinge, from a negative value to 1 |
| A cord stretches | `scaleY` from the end that is fixed |
| A command is typed | A `<clipPath>` that grows with `steps(N)`, N being the number of characters |

## Embedding
Save the pieces in the repo's image folder, or in `docs/images/` if there is none. **(V)** Both versions and the alternative text are required.

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/cover-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/cover-light.svg">
  <img src="docs/images/cover-light.svg" alt="Turnero: booking requests drop into the free gaps of a clinic's day" width="100%">
</picture>
```

- `alt` says what the piece tells, in the documentation language, without "image of". In flow and architecture, it lists the steps or components in order.
- The README must make sense with every image removed: the important facts are also text.
