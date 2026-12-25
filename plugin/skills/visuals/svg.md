# Writing the SVG

What the verifier rejects is marked with **(V)**. The rest you check yourself.

## Limits
- **(V)** Valid XML in UTF-8, with `<svg xmlns="http://www.w3.org/2000/svg">` as root, and up to 200,000 bytes. Aim for less than 60 KB.
- **(V)** No `<script>`, `<foreignObject>`, `on…` attributes, DOCTYPE or entities.
- **(V)** Nothing from outside: no remote fonts or images, `@import` or `url()` to another file. References to the file itself (`url(#id)`, `href="#id"`) are fine.
- **(V)** No `<animate>`, `<animateTransform>`, `<animateMotion>` or `<set>`: reduced motion cannot stop them. CSS animations only.
- Escape `&`, `<` and `>` in any text taken from the repo.
- Numbers with one decimal at most, and `<use>` for repeated shapes.

## Skeleton
A cover for a fictional clinic, with everything a piece needs. Copy the structure, not the drawing.

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 520" role="img" aria-labelledby="t d">
<title id="t">Turnero</title>
<desc id="d">Loose booking requests drop into the free gaps of a clinic's day.</desc>
<style>
.name{font:800 190px system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
.phrase{font:600 48px system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
@media (prefers-reduced-motion:no-preference){
.drop{animation:drop 8s cubic-bezier(.2,.8,.2,1) infinite both}
@keyframes drop{0%,8%{transform:translateY(-540px)}26%,92%{transform:none}100%{transform:translateY(-540px)}}
*{animation-delay:calc(var(--d,0s) - var(--t,0s))!important}
}
</style>
<rect width="1200" height="520" rx="24" fill="#10312b"/>
<path d="M0 392H1200V520H0Z" fill="#f3efe4"/>
<path d="M0 392H880V520H0ZM1010 392H1030V520H1010ZM1160 392H1200V520H1160Z" fill="#2f7d6b"/>
<g fill="#ffb84d">
<rect class="drop" x="888" y="392" width="114" height="128"/>
<rect class="drop" style="--d:.6s" x="1038" y="392" width="114" height="128"/>
</g>
<text class="name" x="60" y="220" fill="#f3efe4" textLength="800" lengthAdjust="spacingAndGlyphs">Turnero</text>
<text class="phrase" x="66" y="312" fill="#f3efe4">Every request finds its gap.</text>
</svg>
```

- **Canvas:** `viewBox` always 1200 wide, without `width` or `height` on the root.
- **Accessible name:** `<title>` with the project's name and `<desc>` with what is seen, in the documentation language.
- **Order:** background, scene, text. What moves goes behind the text or, better, where there is none: crossing it lowers its contrast.

## Text
- **Minimum 44 units**, which is about 13 px on a phone. Nothing smaller, not even "decorative" text.
- `<text>` uses the reader's fonts, so its width changes by up to 15 % between systems. Leave that room, or fix a one-line name with `textLength` and `lengthAdjust="spacingAndGlyphs"`.
- For code: `ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace`, with `xml:space="preserve"`.
- **Lettering of its own:** to make the name part of the identity, draw it as paths with the module or stroke of the scene. Convert a font to paths only if it is in the repo, its license allows it and a tool for it is already installed. Do not install one, and never embed the font file.
- Text drawn as paths does not exist for a screen reader: repeat it in `<title>` and in `alt`.
- **(V)** Contrast on a flat background: 4.5 for normal text and 3 for large text (from 24 units). The verifier only warns, and it does not measure text over gradients, drawings or moving elements, or drawn as paths: check those yourself.

## Light and dark
- Two files with the same story: `cover-light.svg` and `cover-dark.svg`.
- Change the light of the scene, not only the colors: a lamp becomes sun, a glow becomes a shadow, a neon line becomes paint.
- The accent stays. Check it again: an orange that shines on black can lack contrast on white. Then use it for shapes, and ink for text.
- On GitHub the page is `#ffffff` or `#0d1117`. With a background of its own, the piece needs an intentional edge; without it, every element must work on the page color.

## Motion
1. **The drawing without animation is the final frame.** Attributes describe the end and the keyframes say where it comes from. Whoever stops the motion sees the complete piece.
2. **(V)** Everything that moves goes inside `@media (prefers-reduced-motion:no-preference)`.
3. **One cycle for the whole piece**, from 6 to 10 seconds, with beginning, change and rest. The rest lasts at least 40 % of the cycle.
4. Animate `transform` and `opacity`. Add `transform-origin` in canvas units when you scale or rotate.
5. **Delays only with `--d`**, never inside `animation`, and always with `both`: without it, an element waits for its turn in its final position, already told. The last rule of the skeleton adds it to `--t`, which lets the review freeze any moment.
6. Close the loop: the state at 100 % is the state at 0 %.
7. No more than 3 flashes per second, and no large areas that blink.
8. Up to about 400 animated elements. Above that, group them.

| To tell | Technique |
|---|---|
| Something is revealed | A `<clipPath>` with a `<rect>` that grows with `scaleY` or `scaleX` |
| A line is drawn | `pathLength="1"`, `stroke-dasharray="1"` and `stroke-dashoffset` from 1 to 0 |
| Pieces rearrange | Each one with its origin in `style="--x:…px;--y:…px"` and one shared keyframe |
| Something follows a path | Keyframes with `translate` sampled along the path, at constant speed |
| A character moves | 4 to 8 drawn poses that take turns with `visibility` and `step-end` |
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
