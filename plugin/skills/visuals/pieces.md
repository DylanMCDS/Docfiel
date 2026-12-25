# The pieces

All of them use a canvas 1200 units wide (see [svg.md](svg.md)). GitHub shows it about 840 px wide on a desktop and about 360 px on a phone: everything shrinks to 30 %.

| Piece | Draw it when | Moves | Canvas height |
|---|---|---|---|
| Cover | Always | Yes | 480 to 600 |
| Flow | Data or a user follows one clear path of 3 or more steps | Only if the change along the way needs it | 320 to 480 |
| Terminal | It is a CLI or a library, with real commands | Yes, if the cover leaves room for it | 400 to 600 |
| Architecture | There is more than one component | Never | 480 to 720 |

A piece that does not apply is omitted, with its reason in the report.

## Cover
**Shows** the story of section 2, the name and one phrase.

- **One focal point.** Squint: one shape must win. The name is second, the phrase third.
- **The name** is at least 120 units tall in its capitals. It can be part of the scene: built with its modules, crossed by it, lit by it.
- **The phrase** says what the user achieves, in 3 to 7 words and in the documentation language. If the repo has a good one, use it.
- **Nothing else in text:** no version, badges, features, technologies or buttons.
- **Composition:** let the story choose. A path runs across the whole width; a comparison splits the canvas; an object fills the center and cuts the edges; a crowd becomes a texture behind the name. Text on one side and a drawing on the other is the last option, not the first.
- **Bleed:** at least one element touches or crosses an edge. A drawing floating in the center looks like clip art.

## Flow
**Shows** the same object changing at each real step, not boxes with names.

- 3 to 5 steps, in the order of the code. Each one has a drawing, a label of 1 to 3 words and a source in the repo.
- What travels is always the same thing (the photo, the order, the line), recognizable in every step.
- With 4 or 5 steps, use two rows: at 390 px a single row leaves the labels unreadable.
- If it moves, one element travels the path once per cycle and each step reacts when it arrives.
- Error branches belong in `docs/`, unless recovering from them is what the project does.

## Terminal
**Shows** how it is used, with commands that exist.

- Commands come from facts, exactly as they are typed. 1 to 4 lines, up to 42 characters each; break longer ones where the shell allows it.
- **Output only from a real, recorded run** (the `writing` skill says what counts as one). Without it, draw the commands and nothing else: no invented progress bar, "success" or time.
- The prompt is a neutral `$` or `>`. No user, computer or path of anyone.
- Use the frame of the repo's identity. The black window with three colored dots is the generic version.
- Motion: each command is typed, there is a pause to read, and the next one starts. The final frame shows them all.
- Every command also appears as text in the README: nobody can copy from an image.

## Architecture
**Shows** the real components and what travels between them.

- Up to 7 nodes. Each one is something with its own process or folder, or an outside service the code calls. Libraries are not nodes.
- Label nodes with the name used in the code, and arrows with what travels ("frames", "session JSON"), not with "uses" or "calls".
- **Position means something:** left to right for the path of the data, or layers from the user to storage. Say it with the layout, not with a legend.
- Separate what the project owns from what it only uses: solid shape against outline. Never by color alone.
- Arrows do not cross nodes or labels. If two cross, move a node.
- Outside services by name in text, without their logo.
- Give each kind of node a silhouette of its own (a screen, a drum, a queue) before making them all the same rounded rectangle.
