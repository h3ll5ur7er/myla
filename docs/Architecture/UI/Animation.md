# Animation

How lib/ui animates changes ([[MYLA-1850]] to [[MYLA-1852]]; `lib/ui/motion.my`). What a program writes is on [[Language/UI-library#animation]].

[TOC]

## The model

**What is animated is the display list.** A change is matched and laid out once, as any change is. `Runtime.nodes` are then the new nodes: hit testing, focus, the semantic tree, the audit and the bridges see the end of the change from its first frame. What is painted is another list, `Runtime.shown`: each node that changed drawn between what it was and what it is, until it arrives. Without an animation the two are one list.

```mermaid
flowchart LR
    B[body, matching, layout] -->|once a change| N[nodes: the end]
    N -->|Motion.turn| M[Motion: who left what, when, how]
    M -->|Motion.present, each frame| S[shown]
    S --> D[damage against the last shown] --> P[painting]
```

So everything in a node's drawing can move with no code for it: a box's place and size, a fill's, a border's or a text's colour, corner radius, border width, shadow, a clip, an opacity, an image's rectangle. A control's look is made of the same nodes, so a switch or a progress bar needs one `.animation(…, value:)` in its style.

**From the old look to the new one** (`Look`, `mix_look`). A node's operations before and after its children are paired in order, by kind; a pair is mixed number by number. An operation only the new node has fades in, one only the old had fades out. The clips and layers are the new node's, so they always nest; its own opacity is taken as one number (the product of its layers), so `.opacity(1.0)`, which writes no layer, goes to `.opacity(0.3)`.

**What doesn't mix.** A text is laid out once, in its new box: it moves and changes colour, and its words, its size and its line breaks are the new ones at once. A picture that appears inside a node that stays is there at once (it has no colour to fade); a view with one that is added fades as any view does.

**On whole pixels.** What is between two places is a whole number of device pixels from the end. Text stays sharp, glyphs come from the cache, plain rectangles keep their fast path, and what moves by the same distance never wobbles against its neighbour.

## What starts one

| In the program | In the library |
| --- | --- |
| `with_animation(a, action)`, `binding.animation(a)` | the `Action` carries `a`; the runtime fires actions through `Runtime.fire`, which gives it to `Motion.ask`. An action made of others when it fires (an action block, `then`, a picker's choice) keeps them as `parts`, so one inside a block is found (`view.fired`) |
| `cx.animate(a)`, returned from `update` | a `Job` that does no work: `Runtime.apply` asks for `a` |
| `.animation(a, value: v)` | `Mod.Animation(a, hash of v)`. The layout notes it with its node (`Engine.tells`); `Motion` compares the hash with the element's last. The innermost part whose value changed decides for the nodes in it |
| `.transition(t)`, `.transition(t, animation: a)` | `Mod.Transition`, noted the same way; with `a` the view comes and goes so in every change |

What was asked for holds for the next rebuild and is then gone. A rebuild in the middle of an animation that nobody asked to animate (a hover, a tick) leaves what is on its way going, to where it now belongs.

**Views that come and go.** An element with no old node, whose parent has one, comes: its subtree is drawn through a layer whose opacity goes from 0 to 1, moved by its transition. An element that has gone leaves a *ghost*: its nodes as they were shown, spliced into the painted list after the sibling before it, inside its parent's clips. A ghost is in no other list, so it takes no input and no test finds it. Only the outermost added or removed view has a transition; what is inside goes with it.

**Identity decides what moves.** The framework matches views without a key by position among those of one kind ([[Architecture/UI#identity-and-the-element-tree]]), so in `if open { text("a") }; text("b")` the new "a" would take the element of "b". `.transition(…)` therefore gives a view without a key one (`ui.transition`). Rows need keys, as always.

## Curves and time

`Animation` is an enum: `Linear`, `EaseIn`, `EaseOut`, `EaseInOut` (cubic) with their seconds, `Spring(seconds, bounce)`, `After(seconds, a)`, `Default` (an ease out of 0.2 s). `at(t)` is a closed formula of the time since the start, never a step from the last frame: a frame at 100 ms is the same picture whether 1 or 10 came before it. A spring is a damped oscillator of damping ratio `1 - bounce`, over when what is left is under a thousandth.

**All time is the frame clock's** (`Runtime.clock`, set by `tick`): the test driver's `advance`, a headless window's virtual clock and the automation server's `advance` step it, and a replay gives the same bytes. The mathematics is std.math's, Myla on every target.

**Interruption** (`Leg`, `look_at`). An element keeps the changes it is still in. For its place, what is left of each is added up: `end + Σ (left_i − next_i)(1 − p_i)`. For the rest, each change's look is mixed into the next one's. Either way there is no jump when a change is turned round, and the speed carries over: an ease in and out slows before it goes back. The place is added up on its own so that an element that also changes its colour in the second change stays beside those it moves with. More than four at once are made one, from where the element is.

## Frames

`Runtime.wake` is one frame ahead while anything is on its way, and the loop asks the window for a frame as it does for a caret. Such a frame runs neither `body` nor matching nor layout: `tick` marks a *step*, `frame` calls `show`, which mixes, compares with the last painted list and paints the damage. When the last element arrives, its flight is dropped, the painted list is the nodes again, and no frame is asked for. While something moves, a scroll view's pixels aren't moved (`scroll_damage`): the lists are compared whole.

## What it costs

Changes that move the layout and changes of colour cost the same, as neither lays out again: a frame costs mixing the nodes that change and painting what they cover. Measured with `tests/ui/motion_bench.my` (960×640 at scale 1, 40 rows of cards; 2026-12-22, x86-64), a whole frame laid out and painted taking 8.4 ms:

| Moving | Native | Interpreted |
| --- | --- | --- |
| a switch | 0.22 ms | 0.31 s |
| every row (the whole window repainted) | 7.9 ms | as a whole frame, about 18 s |
| a sheet over the dimmed window | 12.4 ms | the same |
| nothing | 0 | 0 |

A fade costs a layer the size of what fades; a view of one colour alone (the scrim behind a sheet) fades its colour instead. Where a frame takes longer than a sixtieth of a second fewer are shown, and the change still ends on time: interpreted, a switch is there after a frame or two.

**Rejected: mixing the views' modifiers and laying out each frame**, as SwiftUI's animatable data allows. Text would wrap anew as its box grows, but each frame would match and lay out the window, every kind of view would need its own code, and interpreted no frame would come in time. The one thing lost: what depends on a size in between.

## Less motion

`Motion.reduced` shows each change's end at once, transitions included; `Env.reduce_motion` tells a program. `motion_reduced` decides when a run starts: `MYLA_UI_MOTION` (`full` or `reduced`), then `Options.motion`, then the system (`Window.reduces_motion`: Windows' `SPI_GETCLIENTAREAANIMATION`; a page's host passes `prefers-reduced-motion` as `MYLA_UI_MOTION`). X11 has no such setting; GNOME's and KDE's aren't read ([[MYLA-1854]]).

A headless window and `ui.test` are reduced unless told otherwise. Nobody watches them, and every test written before animations, a program's own included, keeps its pictures and needs no `advance`. `.motion(.Full)` on the driver, or `MYLA_UI_MOTION=full` with the automation server, lets `advance` step through one. A caret's blink and an indeterminate progress bar go on: they say something.

## In lib/ui itself

| Control | What moves |
| --- | --- |
| switch | the knob and the track, 0.2 s |
| checkbox | the fill and the mark, 0.12 s |
| segmented picker, progress bar | the segments' colours; the bar's length, 0.2 s |
| tree | rows of a node opened or closed; what is below slides, 0.2 s |
| dialog, sheet, alert | fade in from 12 points below, the scrim fades, 0.15 s |
| popover | fades, 0.15 s |

Menus, tooltips, the palette, hover and press looks, and scrolling are there at once: they answer the hand.

`.scroll_to(id)` inside a `with_animation` moves the content of a `scroll_view`. In a `list`, whose rows far away aren't built, the rows leaving and coming fade over one another.
