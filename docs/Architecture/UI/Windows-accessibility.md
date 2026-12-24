# Windows accessibility

How a lib/ui window is read and operated by a screen reader on Windows ([[MYLA-1591]], [[MYLA-1815]] to [[MYLA-1817]]): UI Automation's provider interfaces, answered by a task of the program from the accessibility snapshot ([[Architecture/UI#the-snapshot-and-the-bridges-api]]). The counterparts are Linux's AT-SPI2 bridge and the browser's mirror ([[Architecture/UI#the-at-spi2-bridge]], [[Architecture/UI#the-browsers-mirror]]). What a screen reader *says* is unverified until someone with NVDA or Narrator checks ([[MYLA-1592]]).

[TOC]

## Which interface: UI Automation

Windows has two: MSAA (`IAccessible`, oleacc.dll) and UI Automation (provider interfaces, uiautomationcore.dll). D454 chose MSAA first, because its 21 methods in one object looked like the most that could be written as routines of the runtime. With the calls handed to a task instead (below), the number of methods no longer counts in assembly but in ordinary Myla, and UI Automation is the better choice (D554, proposed):

| | MSAA | UI Automation |
| --- | --- | --- |
| Narrator | through UI Automation's proxy, with what `IAccessible` can say | directly |
| NVDA | works | used whenever a window has providers of its own |
| Older clients that know MSAA only | directly | through Windows' own bridge from UI Automation to MSAA |
| Toggle, expand, range, selection, place in a list, heading level, live regions, notifications | a default action and state bits; the rest not at all | patterns and properties of their own |
| The text pattern (caret, words, lines), wanted next | none | `ITextProvider` ([[MYLA-1593]]) |
| Wine 9 (what this container and CI's Linux jobs can check) | implemented | the tree, properties and automation events across processes; not patterns, property events, tree walkers |

## How a call is answered

A COM object is a pointer to a table of functions, and the system calls them on threads of its own (or on the window's), whose caller waits. No Myla code can run there: such a thread has no state block of the runtime's. The runtime offers what is needed and no more, a **call handed to a task**:

```mermaid
sequenceDiagram
    participant C as screen reader
    participant U as uiautomationcore (its own thread)
    participant S as a stub of the runtime
    participant B as the bridge's task
    participant L as UI task (ui_loop)
    C->>U: Name of element 7?
    U->>S: GetPropertyValue(30005, where)
    S->>B: the call in the port's list, the event set
    Note over S: asleep, 2 s at most
    B->>B: UiaTree.answer, from the latest snapshot
    B->>S: the answer written, the caller woken
    S-->>U: S_OK
    U-->>C: "Buy pears"
    C->>U: Toggle
    U->>S: Toggle()
    S->>B: the call
    B-->>S: S_OK (at once)
    B->>L: port.act(7, .Toggle)
    L->>B: Update { changes }
    B->>U: UiaRaiseAutomationPropertyChangedEvent (on a pool thread)
```

- **The runtime's part** (`emit_windows_com`, [[selfhost/runtime_x86.my]]; emitted only in a program that names it): 24 stubs, one a slot of a vtable, each of which puts the call (its slot, its object, its arguments, two of them also as doubles) in the list of the object's **port**, sets the port's event and sleeps on a condition variable until a task has answered, the port is closed or the time is over; `AddRef` and `Release`, which count where they are called; `WM_GETOBJECT`'s answer; and a loop that makes a list of system calls on a thread of Windows' pool. Nothing of UI Automation is in it but the two error codes. D454's fear that a call would wait for the UI task doesn't hold: the bridge is a task of its own, on another worker.
- **The window's part**: the window record has a word for the port (`WB_OBJECTS`, [[lib/std/platform/platform_windows.my]]); `__win_wndproc` answers a `WM_GETOBJECT` for UI Automation's root (`UiaRootObjectId`) through it where it is set, and leaves every other one to `DefWindowProcW`.
- **`std.window.com`**: the same in Myla: `serve` gives a window a `ComServer`; `wait`, `take` and `answer` its calls; `object` makes an object with a number and sixteen interfaces, which all have one vtable (a call says which *cell* of the object it came through); `post` makes system calls that may call back; BSTRs, SAFEARRAYs, GUIDs and UTF-16 at an address. An answer is written under the port's lock, and only if the caller still waits.
- **`ui/uia.my`**: the bridge. `UiaTree.answer` (a method, by interface and slot), `UiaTree.property` and `uia_events` are pure functions of the snapshot, tested on every target; an actor (`Provider`) turns their values into COM's.

**Events go out on a pool thread.** While `UiaRaise…` runs, the system (or a screen reader's code in this process) may ask the elements for more, and only the bridge's task can answer. So the events of an update are one batch on a pool thread (`post`), the next batch waits for the last, and what a batch holds (texts, `VARIANT`s, the elements' references) is freed after it.

**Lifetimes.** An element's object is made when it is first handed out and has the element's number, so an element is the same object for as long as it lives. Its count can fall to 0 without freeing it; after an update the bridge frees the objects of elements that are gone and that nobody holds. An object somebody still holds answers "element not available" (`0x80040201`). When the run ends the port is closed: whoever waits, and every later call, gets the same answer.

## When it runs

- `ui_loop` starts it for every window of Windows' own (`uia.ON_WINDOWS`, so no other target's program carries it), not for a headless one; `MYLA_UI_ACCESSIBILITY=off` turns it off, as every bridge (D456, D490).
- Until the system asks for the window's root it has done nothing but set the port and say once that the focus is here (`NotifyWinEvent`, so that a screen reader that looked before the port was there looks again; unverified). uiautomationcore.dll and oleaut32.dll are loaded at that first question (`LoadLibraryExW` from System32 only), so no program imports them, and a function an older Windows lacks (`UiaRaiseNotificationEvent`, before Windows 10 1709) is just missing.
- That question is the first sign of a client: `port.listen()`; the first call that needs the tree waits for the loop's first snapshot (1.5 s at most).

## The mapping

Element 0 is the window: the fragment's root, a `Window` named by the title; Windows' own provider for the HWND says the rest (the frame, the title bar, the process). The runtime id of an element is its number after `UiaAppendRuntimeId`.

| lib/ui `Role` | Control type | Patterns |
| --- | --- | --- |
| `Group` | `Group`; raw view only when it has no name and takes nothing | |
| `Text` | `Text`, with `HeadingLevel` where it has a level | |
| `Image` | `Image` | |
| `Shape` | left out | |
| `Button` | `Button` | Invoke; a menu's button also ExpandCollapse |
| `Toggle` | `CheckBox` | Toggle |
| `TextField`, `TextArea` | `Edit`, `IsPassword` for a secure field | Value (a secure field's as dots) |
| `Slider` | `Slider` | RangeValue, Value (its text, read-only) |
| `Stepper` | `Spinner` | RangeValue (read-only: its minus and plus are buttons) |
| `Picker` | `Group`; its segments `RadioButton`s | Selection; the segments SelectionItem |
| `Progress` | `ProgressBar` | RangeValue, Value (read-only); without an end, `AriaProperties` `busy=true` |
| `Link` | `Hyperlink` | Invoke |
| `ScrollView` | `Pane`; raw view only, like a group | |
| `List` | `List`; `Tree` when its rows have levels | Selection |
| `Row` | `ListItem`; `TreeItem` with a `Level` | SelectionItem; a tree's ExpandCollapse |
| `Menu`, `MenuItem` | `Menu`, `MenuItem` | Invoke |
| `Dialog` | `Window` with `IsDialog` | |
| `Tooltip` | `ToolTip` | |
| `TabList`, `Tab` | `Tab`, `TabItem` | Selection; SelectionItem |
| `Separator` | `Separator`, no content element | |

What can be pressed is a `Button` whatever it looks like (a tappable text or group), as in the mirror. Everything inside something that scrolls has ScrollItem.

| `Semantic` | Property |
| --- | --- |
| `label` | `Name`; an item without one is named by the labels inside it (below) |
| `hint`, `id` | `HelpText`, `AutomationId` |
| `disabled` | not `IsEnabled`; its Invoke stays and is refused with "element not enabled" |
| focus | `HasKeyboardFocus`, the root's `GetFocus`; on the item selected where a list has the focus (below) |
| `Focusable` | `IsKeyboardFocusable` |
| `rect` | `BoundingRectangle` in screen pixels; `IsOffscreen` when nothing of it is inside the window and everything around it that scrolls |
| `index`, `count`, `level` | `PositionInSet`, `SizeOfSet`, `Level` or `HeadingLevel` |
| `live` | `LiveSetting` |
| `lang` | `Culture`, the locale's number (none for a locale without one) |

**Names of items** (D555, proposed). lib/ui's rows have no label of their own; a screen reader reads a `ListItem` by its `Name` alone, so a row without a label is named by the labels inside it, as a browser names an `option` or a `treeitem`. Other groups stay unnamed, as decided for the other bridges.

**The focus is on the item** (D556, proposed). lib/ui's focus is on a list, a tab list or a picker, and its arrow keys move the selection. UI Automation's clients follow the focus, so the element said to have it is the item selected, where there is one, and a moved selection is a focus event. Focusing an item focuses its list.

**Actions**: Invoke is `Press`; Toggle `Toggle`; `SetValue` `SetText` or `SetValue`; Expand and Collapse `Expand`, `Collapse`, or for a menu's button `ShowMenu` and `Press`; Select `Select`, or `Press` for a segment; `ScrollIntoView`; `SetFocus` `Focus`. Each is answered at once and done by the loop at its next turn; what the element doesn't offer is refused (`0x80131509`), a value outside the range too (`0x80070057`).

**Events** (`uia_events`):

| Change | Event |
| --- | --- |
| elements came or went | `StructureChanged` (children invalidated), once a parent; a menu, a dialog or a tooltip also `MenuOpened`, `WindowOpened`, `ToolTipOpened`, a menu gone `MenuClosed` |
| name, hint, value, text, number | `PropertyChanged` of `Name`, `HelpText`, `Value.Value`, `RangeValue.Value`, from and to |
| a state | `PropertyChanged` of `IsEnabled`, `ToggleState`, `ExpandCollapseState`, `IsSelected`, `Value.IsReadOnly`, `IsKeyboardFocusable`; selected: also `SelectionItem_ElementSelected` |
| the focus moved, or the window became active | `AutomationFocusChanged` |
| something said (`cx.announce`, `.live`) | `UiaRaiseNotificationEvent`, `ImportantAll` when assertive, `All` when polite; before Windows 10 1709 `LiveRegionChanged` |
| the title | `PropertyChanged` of the window's `Name` |

## What is verified, and where

`tests/burn/test_window_uia.py`, on the window of `data/uia_window.my`:

| | Unit tests (`tests/ui/uia_test.my`), every target | Wine 9 | Windows itself (CI's burn-windows job) |
| --- | --- | --- | --- |
| Tree, properties | yes | through uiautomationcore from another process (`uia_client.c`) | .NET's client (`uia_client.cs` in Windows PowerShell), the control view |
| Patterns, hit test, focus, refusals | yes | called through the vtables on a foreign thread of the program (`uia_probe.c`, a DLL loaded into it) | patterns and a refusal, by the client |
| Reference counts, an object's identity | | yes, by the probe | |
| Focus, selection and menu events | yes | heard by another process | heard |
| Property, structure, notification events | yes | the calls and their arguments, in Wine's trace (it doesn't pass them on) | name, toggle, value, range and structure heard; notifications not |

Only real Windows shows that its uiautomationcore takes the objects, passes patterns and property events on, and turns the refusals into the client's errors. Not checked anywhere: that a notification is spoken, `NotifyWinEvent`'s use at the start, MSAA clients through Windows' bridge, a window with a high-DPI scale, more than one screen.

**Cost** (2026-12-22). The to-do list for Windows grows from 2,079,744 to 2,150,912 bytes (+71 KB: `ui.uia` 53 KB, `std.window.com` 6 KB, the runtime's routines 1 KB, the rest what they use of std); Linux's, wasm32's and aarch64's not at all. A program nobody reads has one task more, asleep. A call takes 77 to 420 µs under Wine on the shared container, waking the task included.

## Limits

- One worker (`MYLA_THREADS=1`, or a machine with one processor): the bridge's task answers only while the UI task isn't running. A call then waits for a frame, and a system call the UI task makes *to* the window's thread while that thread waits for an answer (`SetWindowTextW`) holds both until the call's time is over (2 s).
- The text pattern isn't there: a field's value is read and set whole, the caret and the selection aren't told ([[MYLA-1593]]).
- The Scroll pattern ([[MYLA-1818]]), a list that takes more than one row (`CanSelectMultiple` is always false: the tree doesn't say), tables, relations.
- A program can't leave the bridge out of its binary yet ([[MYLA-1739]]).
