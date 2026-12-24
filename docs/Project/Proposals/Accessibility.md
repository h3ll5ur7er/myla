# Accessibility

The design round of the second half of step 4 of the GUI plan's order ([[Project/GUI-plan#where-the-plan-stands-2026-12-06]]): "the system's accessibility interface on top of the same semantic tree". It is about how a lib/ui program becomes usable with a screen reader (Orca on Linux, Narrator and NVDA on Windows, VoiceOver, NVDA or JAWS in a browser) and other assistive technology (magnifiers, switch access, voice control). Written on 9 December 2026 at `482342f6` ([[MYLA-1594]]); nothing here is decided. Part of [[Project/Proposals]].

[TOC]

> [!NOTE]
> **Status (2026-12-22).** Windows' bridge is built, in review ([[MYLA-1591]], [[Architecture/UI/Windows-accessibility]]): UI Automation's providers rather than MSAA first (D554, proposed, in place of D454's order), answered by a task to which the runtime hands each call, so what this page calls the hard part (threads, assembly for every COM method) came out as 1 KB of routines. Next are the owner's check ([[MYLA-1592]]) and the text pattern ([[MYLA-1593]]).

> [!NOTE]
> **Status (2026-12-10).** The bridges' prerequisites in std are built, in review: `std.dbus` ([[MYLA-1584]], [[Language/Standard-library/Dbus]]), the probe's peer made a module (the wire format both ways, `AUTH EXTERNAL` with the new `std.process.uid()`, a connection task with async calls, signals, subscriptions, exported objects with `Properties`, `Introspectable` and `Peer`; tested against a private `dbus-daemon`, `dbus-send` and `gdbus`, and a hostile bus), and std.window's `origin()` ([[MYLA-1590]]: X11's TranslateCoordinates and ConfigureNotify; Windows' ClientToScreen, [[MYLA-1615]]; headless; `None` in a page). The AT-SPI2 bridge itself ([[MYLA-1585]]) is next. The browser's mirror is built, in review ([[MYLA-1588]], [[MYLA-1589]], [[Architecture/UI#the-browsers-mirror]]): lib/ui starts it on every page's window, Chromium's tree of it is tested against the automation protocol's for the website's demos at scales 1 and 2, presses, toggles, focus and text come back as actions by element number, fields are `<input>`s and `<textarea>`s; what a screen reader says is [[MYLA-1592]]'s check, a screen reader's own caret moves [[MYLA-1685]].

> [!NOTE]
> **Status (2026-12-10, later).** The AT-SPI2 bridge is built, in review ([[MYLA-1585]], [[MYLA-1586]], [[MYLA-1587]]; [[Architecture/UI#the-at-spi2-bridge]]): lib/ui starts it on Linux, it registers with the registry, serves `Accessible`, `Application`, `Component`, `Action`, `Value`, `Selection`, `Text` and `EditableText` from the snapshot and emits the diff's events. Checked against libatspi 2.52 and at-spi2-core's registry on a private bus: the to-do list's and Genbeya Lite's trees walked and compared with `tree()`, a check box toggled, a button pressed, text typed, and the events of each heard; aarch64 under qemu too. This settles several of the details marked unverified below: the bus found through `AT_SPI_BUS_ADDRESS`, `Socket.Embed` with `(so)` answered by the desktop's reference, the event signature `(siiva{sv})` (libatspi also takes `(siiv(so))`), the roles' and states' numbers (from `atspi-constants.h`), and that libatspi first asks the application for `org.a11y.atspi.Cache.GetItems` (`a((so)(so)(so)iiassusau)`). Still unverified: everything Orca says and needs ([[MYLA-1592]]).

> [!IMPORTANT]
> No screen reader runs in this container and it has no web access. What the platform sections say about AT-SPI2, UI Automation, MSAA and ARIA is written from knowledge and marked **(unverified)** where a detail matters and wasn't checked here. What *was* checked here is under [[#the-probes]]: a D-Bus peer in plain Myla serving AT-SPI-shaped calls, the accessibility tree Chromium builds from an invisible mirror over a canvas, and what Wine 9 exports for UI Automation and MSAA.

## The problem

lib/ui draws every pixel itself (decision 2 of [[Project/GUI-plan]]). To the system a lib/ui window is one rectangle of pixels: an X11 window, a Win32 window without child controls, a `<canvas>`. A screen reader asks the *system's accessibility interface* what is in a window, and the system asks the toolkit; a toolkit that doesn't answer is invisible. Every self-drawing toolkit (Qt, GTK 4, Flutter, egui through AccessKit, Chromium itself) therefore implements each platform's interface on its own.

lib/ui already builds what such an interface serves: the **semantic tree** ([[Architecture/UI#events]], `Semantic` in [[lib/ui/events.my#L869-L892]]), each element's role, label, value, states, box and a text's selection, built once a frame and read by the test driver, by the automation server ([[Architecture/UI#the-automation-server]]) and by `tree()`. The plan said from the start that it would have a third reader ([[Project/GUI-plan/Testing-and-automation#accessibility-and-automation-are-one-tree]]). The questions:

1. What each platform requires, concretely, and what a screen reader needs at minimum.
2. What Myla lacks to provide it (no libc, no C FFI, one UI task).
3. How the semantic tree maps onto each platform, and what it is missing.
4. In what order to build it, at what cost.
5. How to test it without a screen reader.

## What exists

| Piece | Where | What it gives accessibility |
| --- | --- | --- |
| `Role` (23 roles) | [[lib/ui/view.my#L65-L67]] | Group, Text, Image, Shape, Button, Toggle, TextField, Slider, Separator, Stepper, Picker, Progress, Link, ScrollView, List, Row, Menu, MenuItem, Dialog, Tooltip, TextArea, Tab, TabList |
| `Node` (the layout's element) | [[lib/ui/layout.my#L74-L92]] | `eid` (the element's number, stable across frames, D353), `parent`, `rect`, `clip`, `role`, `label`, `value`, `id`, `disabled`, `hidden`, `focusable` |
| `Semantic` | [[lib/ui/events.my#L869-L892]] | role, tag, label, value, id, rect, depth, disabled, focused, pressed, hovered, a text's selection (byte offsets) and the text selected; a `priv node` index into the frame's nodes |
| `semantics_with` | [[lib/ui/events.my#L945-L983]] | the tree in drawing order: hidden subtrees left out, wrappers (`local`, a double click's, the edit menu's) folded into their child, what is inside a button, a toggle, a field, a slider, a link or a progress bar (its look) left out, so a button's name is its label |
| The automation server | [[lib/ui/automation.my]] | a task in the run's group that accepts a client, turns its lines into requests on a channel and wakes the window; the loop serves them between frames with the in-process driver's actions; the tree as JSON (`host.my`'s `node_json`, `node_of`) |
| std.net's Unix sockets | [[lib/std/net.my#L1165-L1220]] | `unix_connect`, abstract names (a path starting with NUL) included; Linux only |
| Windows calls | `win_call` in [[lib/std/platform/platform_windows.my#L2030-L2050]], `windows_dlls` in [[selfhost/codegen.my#L336-L366]] | std.platform calls any function of a listed DLL by its import slot, or **any address** (so through a COM vtable) with up to twelve word arguments, on the calling thread |
| The window procedure | `__win_wndproc` in [[selfhost/runtime_x86.my#L516-L541]] | an assembly routine of the runtime's on a thread of its own: it answers `WM_PAINT` from the record's picture under a lock and puts the other messages in a ring the UI task reads. **No Myla code runs on that thread**, and nothing calls Myla code from outside |
| The page's window | [[lib/std/window/page.my]], `tools/wasm/window_host.mjs` | std.window on a `<canvas>` through the `myla_window` imports; records `[kind][a][b][c]` from the host |

What the tree is not yet: a tree with identities. `Semantic` has no public element number (its `node` is an index into one frame's nodes), only a depth for structure, and several states are spelled into `value` as words (a toggle's `"on"`/`"off"`, a tab's `"selected"`). The full list is under [[#what-the-semantic-tree-is-missing]].

## What each platform requires

### Linux: AT-SPI2 over D-Bus

AT-SPI2 is the accessibility interface of every Linux desktop on X11 and Wayland alike; Orca is its screen reader. It is a set of D-Bus interfaces on a **separate bus**, the accessibility bus, which `at-spi-bus-launcher` starts per session.

**Finding the bus** (unverified in detail):

- `org.a11y.Bus.GetAddress` on the session bus (object `/org/a11y/bus`) gives the accessibility bus's address, usually `unix:path=/run/user/<uid>/at-spi/bus_0` (older versions an abstract socket).
- On X11 the same address is also in the root window's `AT_SPI_BUS` property, which the X11 backend can read with the protocol it already speaks; libatspi also honours an `AT_SPI_BUS_ADDRESS` environment variable (useful for tests).
- `org.a11y.Status` on the session bus has `IsEnabled` and `ScreenReaderEnabled` properties and a signal when they change; GTK connects regardless, Qt only when enabled.

**Talking D-Bus** without libdbus: a Unix stream socket; the line protocol `\0AUTH EXTERNAL <the uid in decimal, hex-encoded>\r\n`, `OK <guid>`, `BEGIN`; then binary messages: a 12-byte header (endianness, type, flags, version, body length, serial), an array of header fields (path, interface, member, destination, sender, signature, reply serial) and a body marshalled by its signature with natural alignment. A peer first calls `org.freedesktop.DBus.Hello` to get its unique name. This much is **verified here** ([[#1-a-d-bus-peer-in-plain-myla]]).

**Registering**: the application calls `org.a11y.atspi.Socket.Embed` on the registry (`org.a11y.atspi.Registry`, object `/org/a11y/atspi/accessible/root`), passing `(so)`: its unique name and its root's object path, and gets back the desktop's reference. From then on clients (Orca, Accerciser) find it as a child of the desktop.

**What the toolkit serves**, on one object path per element (by convention `/org/a11y/atspi/accessible/<id>`, the application's root at `.../root`), each implementing the interfaces that apply and saying which in `GetInterfaces`:

| Interface | For | Members a screen reader uses (unverified list) |
| --- | --- | --- |
| `org.a11y.atspi.Accessible` | every element | properties `Name`, `Description`, `Parent`, `ChildCount`, `Locale`; `GetChildAtIndex`, `GetChildren`, `GetIndexInParent`, `GetRole`, `GetRoleName`, `GetState` (two 32-bit words of state bits), `GetAttributes`, `GetRelationSet`, `GetApplication`, `GetInterfaces` |
| `org.a11y.atspi.Application` | the root | `ToolkitName`, `Version`, `AtspiVersion`, `Id` (set by the registry) |
| `org.a11y.atspi.Component` | every visible element | `GetExtents(coord_type)` in screen or window coordinates, `Contains`, `GetAccessibleAtPoint`, `GrabFocus`, `GetLayer`, `ScrollTo` |
| `org.a11y.atspi.Action` | buttons, toggles, links, menu items, rows | `NActions`, `GetName`, `GetKeyBinding`, `DoAction(i)` |
| `org.a11y.atspi.Value` | sliders, steppers, progress | `MinimumValue`, `MaximumValue`, `MinimumIncrement`, `CurrentValue` (settable), `Text` |
| `org.a11y.atspi.Text` | text, fields, editors | `CharacterCount`, `CaretOffset`, `GetText`, `GetStringAtOffset` (by character, word, sentence, line), `GetCharacterExtents`, `GetRangeExtents`, `GetNSelections`, `GetSelection`, `SetCaretOffset`, `SetSelection`, `GetAttributeRun`; offsets count **characters**, not bytes |
| `org.a11y.atspi.EditableText` | fields, editors | `SetTextContents`, `InsertText`, `DeleteText`, `CopyText`, `CutText`, `PasteText` |
| `org.a11y.atspi.Selection` | lists, tab lists, pickers | `NSelectedChildren`, `GetSelectedChild`, `SelectChild`, `DeselectChild`, `IsChildSelected` |
| `Table`, `TableCell`, `Hypertext`, `Hyperlink`, `Image`, `Document` | grids, rich text with links, images, a document | later |
| `org.freedesktop.DBus.Properties`, `Introspectable` | every object | `Get`, `GetAll`; introspection XML (Accerciser uses it) |

**Events** are D-Bus signals the application emits on the element's path: `org.a11y.atspi.Event.Object` with members `StateChanged` (e.g. `"focused"`, `"checked"`, `"expanded"`), `PropertyChange` (`"accessible-name"`, `"accessible-value"`), `ChildrenChanged` (`"add"`, `"remove"`), `TextChanged` (`"insert"`, `"delete"`), `TextCaretMoved`, `TextSelectionChanged`, `ActiveDescendantChanged`, `Announcement` (newer versions, for live regions); `org.a11y.atspi.Event.Window` with `Activate` and `Deactivate`. The signature is `(siiva{sv})`: a detail string, two integers, a value, properties (older versions sent `(so)` instead of the dictionary) (unverified).

**Orca's minimum** (from knowledge, unverified): a registered application whose root has a frame child (role `FRAME`, the window's title as its name); `Window:Activate` when the window gets focus; `Object:StateChanged:focused` on the element that takes the keyboard focus, with that element's role, name, states and (for a field) its `Text` interface. With that Orca speaks what Tab reaches. Its flat review and "where am I" add `GetChildren`/`GetExtents`; reading a field as the caret moves needs `Text` with `TextCaretMoved`; sliders need `Value`. Orca's own key handling on X11 comes from the registry (the toolkit may also forward keys through the registry's `DeviceEventController`, which GTK 3's bridge did; whether Orca still needs that from a toolkit is **unverified**).

**What Myla lacked** (built since: [[Language/Standard-library/Dbus]], `std.process.uid()`, `Window.origin()`): no D-Bus in std (nothing in `lib/`, `selfhost/` or `tools/` speaks it); no way to read the process's uid (the probe read `/proc/self/status`; a `getuid` system call in std.process is a small addition); window coordinates on the screen (std.window has no window position: X11's `TranslateCoordinates` gives it; on Wayland there are no screen coordinates and window-relative extents are what AT-SPI accepts there). Nothing in the language: the probe is plain Myla over `std.net`.

### Windows: UI Automation and MSAA

Two interfaces, both COM, both reached through the window's `WM_GETOBJECT` message:

- **MSAA** (`IAccessible`, oleacc.dll, since Windows 95): one object per window, children named by a child id (a `VARIANT`); `accName`, `accRole`, `accState`, `accValue`, `accLocation`, `accChild`, `accChildCount`, `accParent`, `accFocus`, `accHitTest`, `accNavigate`, `accDoDefaultAction`, `accDefaultAction`, `accSelect`, `put_accValue`; events by `NotifyWinEvent(EVENT_OBJECT_FOCUS, hwnd, OBJID_CLIENT, child)` from user32. A window answers `WM_GETOBJECT` with `OBJID_CLIENT` by `LresultFromObject(IID_IAccessible, wParam, object)`. 21 methods of its own over `IDispatch`'s 4 and `IUnknown`'s 3; the `IDispatch` ones may fail with `E_NOTIMPL`.
- **UI Automation** (`uiautomationcore.dll`, since Vista; what Narrator is built on): the window answers `WM_GETOBJECT` with `UiaRootObjectId` (-25) by `UiaReturnRawElementProvider(hwnd, wParam, lParam, root)`. Each element is a COM object implementing `IRawElementProviderSimple` (`ProviderOptions`, `GetPatternProvider`, `GetPropertyValue`, `HostRawElementProvider`) and `IRawElementProviderFragment` (`Navigate` to parent, siblings and children, `GetRuntimeId`, `BoundingRectangle` in screen pixels, `SetFocus`, `FragmentRoot`); the root also `IRawElementProviderFragmentRoot` (`ElementProviderFromPoint`, `GetFocus`). Behaviour comes as *control patterns*, more objects: `IInvokeProvider`, `IToggleProvider`, `IValueProvider`, `IRangeValueProvider`, `ISelectionProvider`/`ISelectionItemProvider`, `IExpandCollapseProvider`, `IScrollProvider`, and for text `ITextProvider` with `ITextRangeProvider` (16 methods: ranges moved by character, word, line, compared, their bounding rectangles, their attributes). Properties come back as `VARIANT`s (`BSTR`s from oleaut32's `SysAllocString`), runtime ids as `SAFEARRAY`s. Events: `UiaRaiseAutomationEvent`, `UiaRaiseAutomationPropertyChangedEvent`, `UiaRaiseStructureChangedEvent`, `UiaRaiseNotificationEvent` (for live announcements).

**What screen readers need at minimum** (from knowledge): NVDA works well from MSAA alone for buttons, check boxes, lists and focus (it was built on it), and uses UIA where the application provides it. Narrator is a UIA client; for an application with only `IAccessible`, UIA's MSAA proxy turns it into UIA elements with the patterns MSAA can express (Invoke from the default action, Value, Toggle from the checked state, Selection). For text, both need more than MSAA's `accValue`: a caret and words and lines are `ITextProvider`'s (NVDA reads a field's value and follows `EVENT_OBJECT_VALUECHANGE` without it; character-by-character review needs the text pattern). (Unverified: how complete the MSAA proxy is on current Windows, and how Narrator behaves on an MSAA-only window.)

**Threads, the hard part.** A COM call into the provider comes on a thread of the system's choosing: `WM_GETOBJECT` arrives on the window's thread (the runtime's `__win_window_thread`), and UIA calls providers on its own threads unless the provider asks for `ProviderOptions_UseComThreading` (unverified detail). Either way the caller **waits for the answer**. Myla code runs only as tasks on the runtime's workers; there is no way for a foreign thread to call a Myla function, and lib/ui's UI task may be busy painting. Two ways out:

1. **A callback FFI**: Myla functions exported with the Win64 calling convention, a runtime entry that attaches a foreign thread, runs the function and returns. A language and runtime feature on every target that has none of its pieces today, and even with it the function would have to wait for the UI task (a deadlock if the UI task is itself waiting on the window thread).
2. **A snapshot answered by the runtime**, as `WM_PAINT` is answered from the record's picture today: lib/ui writes the accessibility tree into memory of the window's record under the window's lock after each frame that changed it (std.platform's job, plain Myla); COM objects whose vtables are routines of the runtime (`selfhost/runtime_x86.my`) answer every query from it under the lock, on whatever thread asks; an action (`accDoDefaultAction`, `Invoke`, `SetValue`, `SetFocus`) is put in the ring as a record like a key press and the call returns at once (both interfaces allow an action to complete later). Queries never wait for Myla.

**Calling COM** from Myla is possible today: an object is a pointer to a vtable, and `win_call` calls an address. That is what a test client needs (`AccessibleObjectFromWindow` and `IAccessible`'s methods, or UIA's client). *Implementing* COM is what needs the runtime's routines.

**What Myla lacks**: routines in the runtime (vtables, reference counts, `QueryInterface` on a fixed set of IIDs, the snapshot's reader), `WM_GETOBJECT` in `__win_wndproc`, new DLLs and functions in `windows_dlls` (oleacc's `LresultFromObject`, ole32's `CoInitializeEx`, oleaut32's `SysAllocString` and `VariantInit`, user32's `NotifyWinEvent` and `ClientToScreen`, later uiautomationcore's `UiaReturnRawElementProvider` and `UiaRaise*`), a record kind for actions, and the snapshot's format beside the picture's. If std.platform names a runtime routine the seeds don't know, a `Stage:` commit first (D207), as the window's own routines had ([[MYLA-1106]]).

### The browser: a mirror of the canvas

A `<canvas>` has no accessibility tree: what is drawn on it doesn't exist for a screen reader. The established answer (Flutter's web semantics, Google Docs' canvas mode) is a **mirror**: elements in the page's DOM, one per semantic node, with ARIA roles, names and states, positioned over the canvas in their elements' boxes and made invisible (`opacity: 0`, not `display: none` or `visibility: hidden`, which remove them from the tree), the canvas itself `aria-hidden`. The browser turns the mirror into the platform's tree (AT-SPI, UIA, NSAccessibility), so one bridge serves every system.

What the host (`tools/wasm/window_host.mjs`) would do:

- **Keep the mirror from the tree**: a new import of `myla_window` (say `window_semantics(w, ptr, len)`) that the program calls after a frame whose tree changed, with the tree encoded (the automation protocol's JSON, or records); the host adds, removes and updates elements by element number, sets `role`, `aria-label`, `aria-checked`, `aria-expanded`, `aria-selected`, `aria-disabled`, `aria-valuenow`/`-valuemin`/`-valuemax`, positions.
- **Keep the keyboard focus on the mirror**: when lib/ui's focus moves, the host focuses the mirror's element (a screen reader follows DOM focus); keys are taken on the stage element that holds both, so they still reach the program as today's records.
- **Turn the screen reader's actions into records**: a click on a mirror element that wasn't a pointer press on the canvas (a screen reader's "activate") becomes a new record kind (an action on an element number), as does focusing an element from the screen reader's virtual cursor.
- **Fields as real inputs**: a `<input>` or `<textarea>` in the mirror for a text field or editor, kept in step with the field's text and selection, gives the screen reader's text navigation for free, and the browser's input methods with it (an open item of the plan).
- **Live regions**: an `aria-live` element whose text the program sets.

Cost: JavaScript and one import; nothing in the compiler. Chromium only for now, as the page's loop is (JSPI). Verified here: Chromium builds the tree from such a mirror ([[#2-chromiums-tree-of-a-mirror-over-a-canvas]]); unverified: how VoiceOver and NVDA treat a mirror whose elements are invisible but positioned (their virtual cursor should follow; Flutter's experience says it works), and whether `role="application"` on the mirror's root is wise (it turns off the screen reader's browse mode; probably not wanted).

### macOS (not a target yet)

NSAccessibility: the window's content view (an `NSView`) returns accessibility elements, objects of a subclass of `NSAccessibilityElement` that answer `accessibilityRole`, `accessibilityLabel`, `accessibilityValue`, `accessibilityFrame`, `accessibilityChildren`, `accessibilityPerformPress` and so on, called on the main thread; events by `NSAccessibilityPostNotification`. Reaching it means calling the Objective-C runtime (`objc_msgSend`) and *defining a class* whose methods are Myla code called by the system: the callback problem of Windows, without a message ring to hide it in, since AppKit calls these methods synchronously on the main thread. It waits for the macOS target ([[MYLA-164]]), which needs the same machinery for windows; nothing here is proposed for it beyond keeping the snapshot platform-neutral.

## Threads and lib/ui's one UI task

lib/ui has one UI task that owns the model and the element tree (D354); the automation server is a second task that hands requests to it through a channel and the window's waker, and the loop serves them between frames ([[Architecture/UI#the-automation-server]]). For accessibility that is right for **actions** (a press, a value set, a focus moved: they change the model and need a frame) and wrong for **queries**: a screen reader walking a window makes hundreds of calls (each element's role, name, states, extents, children), each of which the client waits for. Served by the UI loop, each would wait for a turn of the loop and a painted frame (the automation server's `tree` takes 0.3 ms, a `press` 3.8 ms).

So the proposal is the same on every platform: **the UI loop publishes a snapshot** of the accessibility tree after each frame whose tree changed (with a diff: what gained focus, what changed name, value or states, which children came and went), and **each platform's bridge answers queries from the latest snapshot** without asking the UI task:

```mermaid
flowchart LR
    L["UI task (ui_loop)<br/>semantic tree each frame"] -->|snapshot + diff| S[(latest snapshot)]
    S --> A["AT-SPI task<br/>(D-Bus, Linux)"]
    S --> W["runtime's COM objects<br/>(window thread, Windows)"]
    S --> P["page host's mirror DOM<br/>(browser)"]
    A -->|actions as requests| L
    W -->|actions as ring records| L
    P -->|actions as records| L
```

- On Linux the bridge is a task in the run's group, as the automation server's accepting task is: it reads the D-Bus socket, answers from the snapshot it was last sent (a channel of snapshots, or an actor holding the latest), emits the diff's signals, and posts actions to the loop. Native tasks run on parallel workers, so it answers while the UI task paints. It must never wait for a reply it needs while it isn't reading the socket (a screen reader calling the program while the program calls the registry is a classic AT-SPI deadlock); every call it makes is answered asynchronously. The alternative, answering D-Bus inside the window's event wait as GTK's main loop does, would need std.window's wait to watch a second descriptor and would stall queries while a frame is laid out; not recommended.
- On Windows the snapshot lives in the window's record and the runtime answers from it on its own thread (above).
- In the browser the host keeps the mirror; the browser answers the screen reader from the DOM.

The snapshot costs a copy of the tree per changed frame; a window like Genbeya Lite's probably has a few hundred elements (not counted here), so a few tens of kilobytes. It is built only while something listens (a client connected on Linux, a `WM_GETOBJECT` seen on Windows), except in the browser, where the mirror must exist before a screen reader looks.

## How the semantic tree maps

Each `Role` and its platform counterparts (role names as in the platform headers; numbers deliberately not given here, to be taken from `atspi-constants.h`, `UIAutomationClient.h` and `oleacc.h`):

| lib/ui `Role` | AT-SPI2 role | UIA control type, patterns | MSAA role | ARIA |
| --- | --- | --- | --- | --- |
| (the window) | `FRAME` under `APPLICATION` | `Window`, Window pattern | `ROLE_SYSTEM_CLIENT` / `WINDOW` | the mirror's root, `aria-label` = title |
| `Group` | `PANEL` (or `FILLER`, or flattened) | `Group` (or `Pane`), often omitted from the control view | `GROUPING` | `group` or none |
| `Text` | `LABEL` (`PARAGRAPH` for rich text; `HEADING` once levels exist) | `Text` | `STATICTEXT` | text node, `heading` with `aria-level` |
| `Image` | `IMAGE` | `Image` | `GRAPHIC` | `img` + `aria-label` |
| `Shape` | omitted (decoration) | omitted | omitted | `aria-hidden` |
| `Button` | `PUSH_BUTTON`, Action "click" | `Button`, Invoke | `PUSHBUTTON` | `button` |
| `Toggle` | `CHECK_BOX` (or `TOGGLE_BUTTON` for a switch), state `CHECKED` | `CheckBox`, Toggle | `CHECKBUTTON`, `STATE_SYSTEM_CHECKED` | `checkbox` / `switch`, `aria-checked` |
| `TextField` | `ENTRY` (`PASSWORD_TEXT` when secure), Text, EditableText | `Edit`, Value (+ Text) | `TEXT` | `<input>` (`type=password`) |
| `TextArea` | `TEXT` with `MULTI_LINE`, Text, EditableText | `Document` or `Edit`, Text | `TEXT` | `<textarea>` |
| `Slider` | `SLIDER`, Value | `Slider`, RangeValue | `SLIDER` | `slider` (or `<input type=range>`) |
| `Stepper` | `SPIN_BUTTON`, Value | `Spinner`, RangeValue | `SPINBUTTON` | `spinbutton` |
| `Picker` (segments) | `PANEL` of `RADIO_BUTTON`s, Selection | `List` of `RadioButton`/`ListItem`, Selection, SelectionItem | `GROUPING` of `RADIOBUTTON`s | `radiogroup` of `radio` |
| `Progress` | `PROGRESS_BAR`, Value | `ProgressBar`, RangeValue | `PROGRESSBAR` | `progressbar` |
| `Link` | `LINK`, Action "jump" | `Hyperlink`, Invoke | `LINK` | `link` |
| `ScrollView` | `SCROLL_PANE` | `Pane`, Scroll | `PANE` | a region, scrolled by the program |
| `List`, `Row` | `LIST`, `LIST_ITEM` (`TREE`, `TREE_ITEM` for a tree) | `List`, `ListItem`, Selection, SelectionItem, ScrollItem | `LIST`, `LISTITEM` | `list`/`listitem` or `listbox`/`option`, `tree`/`treeitem` |
| `Menu`, `MenuItem` | `POPUP_MENU`, `MENU_ITEM` | `Menu`, `MenuItem`, Invoke | `MENUPOPUP`, `MENUITEM` | `menu`, `menuitem` |
| `Dialog` | `DIALOG` (`ALERT` for an alert), state `MODAL` | `Window` with IsModal | `DIALOG` | `dialog`/`alertdialog`, `aria-modal` |
| `Tooltip` | `TOOL_TIP` | `ToolTip` | `TOOLTIP` | `tooltip` |
| `TabList`, `Tab` | `PAGE_TAB_LIST`, `PAGE_TAB`, Selection | `Tab`, `TabItem`, Selection, SelectionItem | `PAGETABLIST`, `PAGETAB` | `tablist`, `tab`, `aria-selected` |
| `Separator` | `SEPARATOR` | `Separator` | `SEPARATOR` | `separator` |

The rest of `Semantic`:

| `Semantic` | AT-SPI2 | UIA | MSAA | ARIA |
| --- | --- | --- | --- | --- |
| `label` | `Name` | `Name` | `accName` | `aria-label` |
| `value` | `Text` / `Value.Text` | Value's `Value`, RangeValue's `Value` | `accValue` | the input's value, `aria-valuenow`/`-valuetext` |
| `rect` (window points) | `GetExtents` (screen or window pixels) | `BoundingRectangle` (screen pixels) | `accLocation` (screen pixels) | the element's CSS box |
| `disabled` | not `ENABLED`, not `SENSITIVE` | `IsEnabled` | `STATE_SYSTEM_UNAVAILABLE` | `aria-disabled` |
| `focused` | `FOCUSED` + `StateChanged:focused` | `HasKeyboardFocus` + focus event | `STATE_SYSTEM_FOCUSED` + `EVENT_OBJECT_FOCUS` | DOM focus |
| `pressed` | `PRESSED` | (none for a button) | `STATE_SYSTEM_PRESSED` | `aria-pressed` only for toggle buttons |
| `hovered` | (`HOT`, rarely used) | none | `STATE_SYSTEM_HOTTRACKED` | none |
| `selection`, `selected` | `Text.GetSelection`, `CaretOffset` (characters) | `ITextProvider.GetSelection` (ranges) | none | the input's `selectionStart`/`End` (UTF-16 units) |
| `id` | `AccessibleId` | `AutomationId` | none | `id` |
| actions (implicit by role) | `Action.DoAction`, `Value.CurrentValue`, `EditableText`, `Component.GrabFocus` | Invoke, Toggle, `SetValue`, `SetFocus` | `accDoDefaultAction`, `put_accValue`, `accSelect` | click, input events |

### What the semantic tree is missing

Read from `Semantic`, `Node`, `semantics_with` and the controls on 2026-12-09. Each gap is a field or a modifier in lib/ui, none a language change.

> [!NOTE]
> **Status, 2026-12-10** (lane A1, [[MYLA-1580]] to [[MYLA-1583]]). Closed: 1 (identity: `Semantic.eid` and `parent`), 2 (states as states; `required`, `invalid` and `visited` stay out: no lib/ui feature sets them; a picker's segments aren't marked selected), 3 (`.accessibility_label`, `.accessibility_hint`, `.accessibility_hidden`; a field's label, else its placeholder), 4 (`range`), 8 (`.live`, `cx.announce`), 11 (the snapshot's diff), 12 (actions by name, done by `Runtime.perform`; custom actions later). Partly: 5 (the selection in characters, no character or line boxes yet), 6 (heading levels, a row's index and count, a tree's row's level, scroll into view; no grid or table structure), 9 (the window is the root, `parent` 0, its title in the snapshot; a dialog's layer `modal`). Open: 7 (relations, later as planned) and 10 (the window's place on the screen, [[MYLA-1590]]).

1. **Identity.** A bridge names elements across frames (AT-SPI object paths, UIA runtime ids, the mirror's elements, MSAA child ids): `Node.eid` is stable (D353) but `Semantic` doesn't carry it; its `priv node` is an index valid for one frame. Needed: a public `eid`, and the parent's (today only `depth`, from which the structure is rebuilt by order).
2. **States in words.** A toggle's state is its `value` `"on"`/`"off"` ([[lib/ui/layout.my#L686-L690]]), a tab's `"selected"` ([[lib/ui/containers.my#L584-L590]]). Needed as states: `checked` (and mixed), `selected` (rows, tabs, picker segments), `expanded`/`collapsed` (a tree's rows, a disclosure, a menu's trigger), `focusable` (on `Node`, not on `Semantic`), `editable` and `read_only`, `multi_line`, `secure`, `modal` (a dialog's layer), `busy` (an indeterminate progress), `required`, `invalid`, `visited`.
3. **Names for what has no text.** An `image` has no label at all; a `button_view` with an icon gets the text inside it or nothing; a text field's label is its placeholder ([[lib/ui/textfield.my#L450]]), so a field with a visible label beside it and a placeholder has the wrong name. Needed: `.accessibility_label(s)` (SwiftUI's name), `.accessibility_hint(s)` (a description), `.accessibility_hidden()` (decoration out of the tree, without hiding it from the eye), and a field's label distinct from its placeholder.
4. **Numbers as numbers.** A slider's, a stepper's and a progress bar's value is text; their minimum, maximum and step are in their specs, not in the tree. Needed: a range (`min`, `max`, `step`, `now`) on the element.
5. **Text in characters, with geometry.** Selections are byte offsets in the value; AT-SPI counts characters (code points), the DOM UTF-16 units, UIA works with ranges. Rich text's selection is `(-1, -1)` (its positions are in its document). Nothing gives a character's or the caret's box, lines, or text attributes (bold, a link's target), though `FieldState` keeps the text's layout and the editor its lines. Needed: a text interface on fields, editors and rich text that the bridges ask (by element) for characters' boxes and line boundaries, on the snapshot as far as the platforms query them.
6. **Structure.** No heading levels (Markdown's headings are `Text`); no grid or table (row and column numbers, headers); no position in a set (`3 of 120`), which a lazy list needs most: rows outside the built range aren't elements at all (D360), so a screen reader sees a list of 15 rows of 1,000. Needed: `level` on headings, `index` and `count` on rows of a list (the list knows its count), row and column on a grid's cells, and a way for a bridge to scroll a row into view (UIA's `ScrollItem`, AT-SPI's `ScrollTo`).
7. **Relations.** A label naming a field beside it, a menu's trigger and its menu, an error text describing a field. Needed later: `.accessibility_labelled_by(id)` and the like, by the `id`s tests already use.
8. **Announcements.** Nothing says "3 items left" when a status text changes. Needed: `.live(polite)` on a view (a change of its text is announced) and `cx.announce(text)` for a message that isn't on screen.
9. **The window.** No root element for the window with its title; a dialog's layer is a `Dialog` but nothing says the rest is inert.
10. **Where on the screen.** Boxes are in window points; UIA and MSAA want screen pixels, AT-SPI either. std.window knows the scale but not the window's position (X11 `TranslateCoordinates`, Win32 `ClientToScreen`).
11. **Changes.** The tree is rebuilt each frame and compared by nobody. The bridges need a diff by element number: focus moved, name, value or states changed, children added or removed, text inserted or deleted.
12. **Actions by name.** What an element can do is implied by its role and handler. Needed: a list per element (press, toggle, increment, decrement, expand, collapse, show menu, scroll into view, set value, set text, focus) and the runtime's way of doing each without a pointer, which `TestApp`'s methods mostly are already; custom actions (`.accessibility_action(name, action)`) later.

## The probes

Throwaway programs, kept in the session's scratch folder and not committed.

### 1. A D-Bus peer in plain Myla

A program of 271 lines with no change to std (`std.net`'s `unix_connect`, `std.bytes`, `std.fs`): connects to a bus's socket, authenticates with `AUTH EXTERNAL` (the uid read from `/proc/self/status`), sends `Hello` marshalled by hand, reads its unique name, then serves two AT-SPI-shaped calls on `/org/a11y/atspi/accessible/root` and answers anything else with `UnknownMethod`. A private session bus was started with the system's `dbus-daemon --session --address=unix:path=…`, and `dbus-send` called the program:

```text
$ dbus-send --print-reply --dest=:1.0 /org/a11y/atspi/accessible/root org.a11y.atspi.Accessible.GetRole
method return … sender=:1.0 -> destination=:1.1 serial=2 reply_serial=2
   uint32 75
$ dbus-send --print-reply --dest=:1.0 /org/a11y/atspi/accessible/root org.freedesktop.DBus.Properties.Get string:org.a11y.atspi.Accessible string:Name
   variant       string "Myla probe"
$ dbus-send --print-reply --dest=:1.0 /org/a11y/atspi/accessible/root org.a11y.atspi.Accessible.GetChildren
Error org.freedesktop.DBus.Error.UnknownMethod: no GetChildren here
```

The program's side: `auth: OK <guid>`, `unique name: :1.0`, the `NameAcquired` signal, and the three calls with their signatures and senders. **The same output natively on x86-64, built for aarch64 and run under qemu, and under `myla interp`.** The marshalling's core, as the probe wrote it:

```myla fragment
// a header field (yv): aligned to 8, its code, the variant's signature, the value
fun field_s(var self, code: int, t: str, v: str) {
    self.pad(8)
    self.byte(code)
    self.sig(t)
    if t == "g" { self.sig(v) } else { self.text(v) }
}
```

What it showed: the wire format and the authentication are a few hundred lines of ordinary Myla; alignment is relative to the message's start (the probe's writer keeps 16 placeholder bytes so its offsets are the message's); nothing in the language or the runtime is missing. What it didn't show: the accessibility bus and the registry. This container has `dbus-daemon`, `libatspi2.0` and `libatk-bridge2.0` but no `at-spi2-core` (no `at-spi-bus-launcher`, no `at-spi2-registryd`), no session bus running, and Python's `dbus` and `gi` bindings only for a Python the tests don't use; `org.a11y.Bus.GetAddress` answered `ServiceUnknown`. Registering with a registry, and Orca, are unverified.

### 2. Chromium's tree of a mirror over a canvas

A page with a canvas (drawn on, `aria-hidden`) and over it an invisible mirror (`opacity: 0`, elements absolutely positioned in their boxes): a field, a button with the focus, a list of two check boxes, an `aria-live` region whose text a timer sets. Headless Chrome for Testing 153 driven over the DevTools protocol from Node 22 (`Accessibility.getFullAXTree`):

```text
RootWebArea "mirror probe" focusable=true focused=true
  generic ""
    application "To-do list"
      textbox "New item" focusable=true
      button "Add" focusable=true focused=true
      list "Items"
        listitem ""
          checkbox "Buy milk" focusable=true checked=true
        listitem ""
          checkbox "Walk the dog" focusable=true checked=false
      generic "" live=polite
        StaticText "2 items left"
```

(`StaticText` and `InlineTextBox` children of named elements left out here.) What it showed: invisible elements stay in the tree with their roles, names, states and focus; the canvas is gone from it; a live region is marked; and CI can read the tree a mirror makes without a screen reader (CI's Playwright has the same protocol, `tests/burn/test_window_page.py` already drives Chromium). What it didn't show: what a screen reader says.

### 3. What Wine 9 offers on Windows' side

Wine 9.0 is installed here (CI's Windows tests run under it on Linux). Its `uiautomationcore.dll` exports 98 functions: the provider side (`UiaReturnRawElementProvider`, `UiaHostProviderFromHwnd`, `UiaRaiseAutomationEvent`, `UiaRaiseAutomationPropertyChangedEvent`, `UiaRaiseStructureChangedEvent`, `UiaRaiseNotificationEvent`, `UiaDisconnectProvider`, `UiaClientsAreListening`), the client's node API (`UiaNodeFromHandle`, `UiaNodeFromFocus`, `UiaGetPropertyValue`, `UiaNavigate`, `UiaFind`, `UiaGetPatternProvider`, `InvokePattern_Invoke`, `TogglePattern_Toggle`, `ValuePattern_SetValue`, the `TextRange_*` functions) and `UiaProviderFromIAccessible` (the MSAA proxy); its `oleacc.dll` exports 22, `AccessibleObjectFromWindow`, `LresultFromObject`, `ObjectFromLresult`, `AccessibleChildren` and `CreateStdAccessibleObject` among them (read from the DLLs' export tables). A test under Wine could therefore be a client of either interface. Unverified: whether Wine delivers `WM_GETOBJECT` and marshals the objects across processes as Windows does; no window was probed.

## The options

Each option ends with something that runs and is tested. A **round** is one sub-agent working a few hours, as this project's lanes are.

### C: the tree completed and audited, no platform

Close the gaps above that every bridge needs (identity, states, names for images and icons, ranges, levels, set positions, announcements, the window's root, actions by name, the diff) and build the plan's audit: `app.audit()` in the test driver, reporting controls without a name, images without a label, text whose contrast with what is under it is below 4.5:1 (3:1 for large text, WCAG 2.x AA), targets smaller than 24×24 points (WCAG 2.2's minimum), and focus order that disagrees with reading order. The display list has each text's colour and what is painted under it, so contrast is measurable without pixels.

- **Rounds**: 2 (one for the tree and its modifiers, one for the audit and the diff).
- **Prerequisites**: none.
- **Gives**: nothing a screen reader user notices yet; better tests at once; every later option starts from it.
- **Risks**: designing the tree without a platform to check it against; mitigated by mapping each addition to the three tables above.

### D: the browser's mirror

The host keeps an ARIA mirror from the snapshot (above), focus on the mirror, actions back as records, fields as real `<input>`s, a live region.

- **Rounds**: 2 (the mirror with roles, names, states, focus and actions, tested by Playwright's accessibility tree; then fields as inputs with their selection and the live region).
- **Prerequisites**: C's first round (identity, states, names); one import and one record kind in `myla_window` (std.platform on wasm32, `window_page.my`, the host and the suites' fake host `tools/wasm/canvas.mjs`).
- **Gives**: the website's live demos usable with any screen reader on any desktop system, through the browser's own bridge; input methods in fields as a side effect.
- **Risks**: keeping DOM focus and the canvas's keys in step; a mirror that lags a frame behind; only Chromium runs the page at all (JSPI).

### A: AT-SPI2 first

A std.dbus module (the wire format, `AUTH EXTERNAL`, a connection task that matches replies to calls and hands calls and signals to its owner), then a bridge in lib/ui: finding the bus, `Embed`, `Accessible`, `Application`, `Component`, `Action`, `Value`, `Selection`, focus and state events; then `Text` and `EditableText`.

- **Rounds**: 4 to 5 (std.dbus 1; the bridge's first part 2; text 1 to 2).
- **Prerequisites**: C's first round and the diff; `std.process.uid()` (one system call; the probe's workaround reads `/proc`); the window's position on the screen in std.window (X11 `TranslateCoordinates`), or extents in window coordinates only at first.
- **Gives**: Orca on X11 and on Wayland desktops (AT-SPI doesn't care which).
- **Risks**: AT-SPI's details that only a real Orca shows (which events it wants, in which order); the registry's deadlock pattern; the protocol's changes between versions (the event signature, the cache interface). No language risk: verified by probe.

### B: Windows first

Either **B1, MSAA from a snapshot**: `WM_GETOBJECT` in the window procedure, one `IAccessible` object in the runtime answering from the snapshot under the window's lock, child ids as element numbers, actions as ring records, `NotifyWinEvent` for focus, value, name and state changes. Or **B2, UI Automation providers**: a fragment object per element with its patterns, the text pattern for fields and editors.

- **Rounds**: B1 2 to 3; B2 4 to 6 more (the text pattern alone is a round or two).
- **Prerequisites**: C's first round and the diff; runtime routines in `selfhost/runtime_x86.my` (vtables, reference counting, `QueryInterface`, the snapshot's reader, `VARIANT`s and `BSTR`s), the DLLs in `windows_dlls`, the snapshot's layout in std.platform, possibly a `Stage:` commit (D207). Not a callback FFI.
- **Gives**: NVDA (B1 well, B2 fully), Narrator (B1 through UIA's MSAA proxy, B2 natively).
- **Risks**: the most assembly of any option (each COM method a routine; B2 has dozens of methods over a dozen interfaces); threading details of UIA that only real Windows shows; the work being tested mostly under Wine and on CI's Windows runner, never by the owner's screen reader unless the owner runs one.

### The options side by side

| | C: tree and audit | D: browser mirror | A: AT-SPI2 | B1: MSAA | B2: UIA |
| --- | --- | --- | --- | --- | --- |
| Rounds | 2 | 2 | 4 to 5 | 2 to 3 | 4 to 6 after B1 |
| Language or compiler change | none | none | none | runtime routines, DLL list, maybe a `Stage:` commit | as B1, more |
| Where the work is | lib/ui | `window_host.mjs`, std.window's page backend, lib/ui | std (a new `std.dbus`), lib/ui | `selfhost/runtime_x86.my`, std.platform, std.window | as B1 |
| Verified here | n/a | Chromium's tree from a mirror | a D-Bus peer serving calls, three targets | Wine's exports only | Wine's exports only |
| Screen readers served | none (tests) | every one, through a browser | Orca | NVDA, Narrator (proxy) | NVDA, Narrator |
| Tested in CI by | `ui.test` | Playwright's tree | a Myla D-Bus client on a private bus | Wine's oleacc, the Windows runner | the Windows runner's UIA client |
| Text navigation | n/a | native inputs | `Text` interface | value only | text pattern |
| Needed by the others | all | none | none | B2 reuses the snapshot | none |

## Recommendation

**C first, then D and A side by side, then B1; B2 and macOS later.** One accessibility snapshot of the semantic tree, published by the UI loop and answered from by each platform's bridge, so that no bridge ever waits for the UI task.

The reasons:

- C is needed by every bridge and is useful before any: the audit is the plan's "a control without a label fails a test before it fails a screen reader's user", and the gaps (images without names, states as words, no identities) would otherwise be found three times, once per platform.
- D is the cheapest bridge that reaches real users on every system (the browser has a bridge to each), needs only JavaScript and one import, can be tested in CI with what CI has, and brings fields' input methods with it.
- A needs no language or runtime work at all (the probe connected, authenticated and served calls on three targets), only a std module that is useful beyond accessibility (desktop notifications, the XDG portals' file dialogs and screenshots, a Wayland clipboard's companions). The owner has run lib/ui on X11 under WSL (whether WSLg runs an accessibility bus is unverified).
- B1 is the smallest Windows step that makes NVDA useful, and the snapshot design keeps it to routines of the runtime that read memory under a lock, as the window's painting already does; it avoids a callback FFI, which nothing else needs yet. B2 is decided again once B1 is used: if Narrator through the MSAA proxy is good enough for buttons, lists and fields, the text pattern is the only reason left.

### Order of work

1. **The tree for assistive technology** ([[MYLA-1580]], [[MYLA-1581]]): identities, states, ranges, levels, set positions, names for images and icons, the window's root, actions by name; the modifiers.
2. **The audit** ([[MYLA-1582]]), and **the snapshot and its diff** ([[MYLA-1583]]), published by the loop only while a bridge listens.
3. **In parallel**: the browser's mirror ([[MYLA-1588]], then [[MYLA-1589]]), and std.dbus ([[MYLA-1584]]) then the AT-SPI bridge ([[MYLA-1585]], then [[MYLA-1586]]), with its end-to-end test on a private bus ([[MYLA-1587]]) and the window's place on the screen ([[MYLA-1590]]).
4. **Windows, MSAA from the snapshot** ([[MYLA-1591]]).
5. **The owner's check with real screen readers** ([[MYLA-1592]]): Orca on X11, NVDA and Narrator on Windows, a screen reader with Chromium; what they find decides 6.
6. **UI Automation providers** ([[MYLA-1593]]), decided again after 5; macOS with its target ([[MYLA-164]]).

About 10 to 12 rounds of work to step 5: steps 1 and 2 two rounds, step 3 a lane of two (the mirror) beside a lane of four to five (D-Bus and AT-SPI, its test, the window's place), step 4 two to three; 8 to 10 rounds one after another with step 3's lanes in parallel.

### Risks

- **Nobody here can hear the result.** Every bridge is tested against the platform's tree, not a screen reader; what Orca, NVDA or VoiceOver actually say is the owner's check (step 5). Mitigation: test against the client libraries screen readers use (libatspi through `pyatspi` where CI can install it, Windows' own UIA client, Chromium's tree), and keep the check list on its task.
- **Lazy lists.** A screen reader can't see rows that aren't built; position in set and scroll into view help, but reading a long list continuously means the bridge asks for rows the list hasn't built. Accepted for now; the same limit as Flutter's and other virtualizing toolkits'.
- **Two copies of the truth in the browser.** The mirror and the canvas may disagree for a frame; the host updates the mirror in the same animation frame as the picture.
- **Cost when nobody listens.** The snapshot is built only while a bridge has a client, except the browser's mirror; measured before and after as the automation server's cost was.
- **Assembly on Windows.** B1 adds routines of the runtime that no Myla test reaches except through a client; Wine and CI's Windows runner are their tests.

## What can be tested in CI without a screen reader

| Layer | How | Where |
| --- | --- | --- |
| The tree, the audit, the snapshot and its diff | `ui.test` cases: `app.tree()` with the new states, `app.audit()`'s findings for a view with an unlabelled image and a pale text, the diff after a press | every runner, interpreted and native |
| AT-SPI2 | the program run with its bridge pointed at a private bus (`dbus-daemon --session --address=unix:path=…`, as the probe did; the bus's address in `AT_SPI_BUS_ADDRESS`), a Myla test using std.dbus as a client: walk the root's children, compare roles and names with `tree()`, `DoAction` a button and see the model change, catch `StateChanged:focused` after a Tab. With `at-spi2-core` installed (`apt`), the real registry on that bus checks `Embed`; with `python3-pyatspi`, libatspi itself reads the tree (the library Orca uses) | Linux x86-64 and aarch64 (qemu), headless |
| MSAA | a Myla test client: `AccessibleObjectFromWindow` and `IAccessible`'s methods through `win_call` (calling COM is possible today) | Wine (unverified that it marshals across processes), CI's native Windows runner |
| UIA | on the native Windows runner, Windows PowerShell's `UIAutomationClient` assembly (`System.Windows.Automation.AutomationElement.FromHandle`) walks the window with no compiled client, through the MSAA proxy for B1 (from knowledge); Wine's node API (`UiaNodeFromHandle`, `UiaGetPropertyValue`) as a smoke test | CI's Windows runner; Wine |
| The browser's mirror | Playwright (already in CI for the page's tests, `tests/burn/test_window_page.py`): `locator.ariaSnapshot()` or the DevTools protocol's `Accessibility.getFullAXTree` (probed here), compared with `tree()`; an activation through the mirror changes the model | Linux, Chromium |
| A screen reader | not in CI: Orca and NVDA can run unattended (Orca with a speech-dispatcher module that writes to a file, NVDA's system tests drive it from Robot Framework), but the setup is heavy; the owner's manual check per bridge instead, its findings on [[MYLA-1592]] | the owner |

## Proposed decisions

Accepted by the owner on 2026-12-10 and recorded in [[Project/Decisions]]. Steps 1 and 2 of the order were built the same day ([[MYLA-1580]] to [[MYLA-1583]], [[Architecture/UI#accessibility]]); the status of each gap is under [[#what-the-semantic-tree-is-missing]]. The owner has no screen reader to check with, so the manual check of D458 ([[MYLA-1592]]) waits for someone who has; the bridges are built and tested against each platform's tree meanwhile.

| # | Decision | Rationale |
| --- | --- | --- |
| D450 | lib/ui serves assistive technology from an **accessibility snapshot**: the semantic tree with element numbers, parents and the fields below, published by the UI loop after each frame whose tree changed, with a diff by element number; each platform's bridge answers queries from the latest snapshot and never waits for the UI task; actions come back to the loop as requests, as the automation server's do | A screen reader's queries are many and synchronous; served by the UI loop each would wait for a frame (the automation server's `tree` 0.3 ms, a `press` 3.8 ms), and on Windows and macOS the system calls on threads where no Myla code can run |
| D451 | The semantic tree is completed before any bridge: a public element number and parent, states as states (checked, selected, expanded, focusable, editable, multi-line, secure, modal, busy), a value range, heading levels, a row's index and count, the window as the root, actions by name; `.accessibility_label`, `.accessibility_hint`, `.accessibility_hidden`, `.live` and `cx.announce` | Every platform needs the same additions (the mapping tables); today states are words in `value`, images have no names, and the bridges couldn't name an element across frames |
| D452 | The order: the tree and the audit, then the browser's mirror and AT-SPI2 side by side, then MSAA on Windows; UI Automation providers decided again after the owner's check with screen readers; macOS with its target | Cheapest reach first (the mirror serves every system through the browser), no language work before runtime work (AT-SPI verified by probe), the smallest Windows step before the largest |
| D453 | Linux's bridge is AT-SPI2 spoken in Myla: a `std.dbus` module (the wire format, `AUTH EXTERNAL`, a connection task) over std.net's Unix sockets, and the bridge a task in the run's group, as the automation server is; no libdbus or libatspi | No libc (the toolchain's rule); the probe served AT-SPI-shaped calls in 271 lines of plain Myla natively, on aarch64 and interpreted; D-Bus is useful to std beyond accessibility |
| D454 | Windows' bridge implements COM in the runtime: objects whose methods are routines of `selfhost/runtime_x86.my` that answer from the snapshot kept in the window's record under its lock (as `WM_PAINT` is answered from the picture), actions put in the window's ring as records; MSAA's `IAccessible` first, UI Automation's providers later; no callback FFI for this | COM calls arrive on the window's thread or the system's, and wait; Myla code can't run there, and a callback FFI would still have to wait for the UI task. Calling COM (for tests) is possible today through `win_call` |
| D455 | The browser's bridge is a mirror: invisible ARIA elements over the canvas, kept by the page's host from the snapshot through one more `myla_window` import, focus kept on the mirror, a screen reader's actions sent back as records, text fields as real `<input>`s and `<textarea>`s, the canvas `aria-hidden` | A canvas has no accessibility tree; the browser bridges the DOM to every system's interface; Chromium builds the expected tree from such a mirror (probe); native inputs give text navigation and input methods |
| D456 | The snapshot is built only while a bridge has a client (an AT-SPI client's first call, a `WM_GETOBJECT`), except the browser's mirror, which is kept from the first frame; `MYLA_UI_ACCESSIBILITY=off` turns every bridge off | Nothing should cost a program that nobody reads with assistive technology; a screen reader in a browser looks before it calls anything |
| D457 | `app.audit()` in the test driver reports unnamed controls and images, text contrast below 4.5:1 (3:1 for large text), targets below 24 × 24 points and focus order against reading order, as findings a test asserts on | The plan's audit (level 4 of testing); WCAG 2.x AA's thresholds and 2.2's target size are the usual bar; the display list knows the colours, so no pixels are needed |
| D458 | Each bridge is tested in CI against the platform's tree, not a screen reader: AT-SPI2 by a Myla D-Bus client on a private bus (libatspi through `pyatspi` where installable), MSAA and UIA by the Windows runner's UIA client and Wine, the mirror by Playwright's accessibility tree; the owner checks each bridge once with a real screen reader and the findings go on its task | No screen reader can be heard in CI; the client libraries screen readers use are the next best witness |

## Tasks

Filed in `backlog` for the recommended path; none is started:

| Task | What | After |
| --- | --- | --- |
| [[MYLA-1580]] | ui: the semantic tree for assistive technology: identities, states, ranges, levels, set positions, the window's root, actions by name (D451) | |
| [[MYLA-1581]] | ui: `.accessibility_label`, `.accessibility_hint`, `.accessibility_hidden`, `.live` and `cx.announce` (D451) | |
| [[MYLA-1582]] | ui: `app.audit()`: names, contrast, target sizes, focus order (D457) | [[MYLA-1580]], [[MYLA-1581]] |
| [[MYLA-1583]] | ui: the accessibility snapshot and its diff, published by the loop while a bridge listens (D450, D456) | [[MYLA-1580]] |
| [[MYLA-1584]] | std: `std.dbus`, the wire format, `AUTH EXTERNAL` and a connection task; `std.process.uid()` (D453) | |
| [[MYLA-1585]] | ui: the AT-SPI2 bridge, part 1: the bus, `Embed`, `Accessible`, `Application`, `Component`, `Action`, `Value`, `Selection`, focus and state events (D453) | [[MYLA-1583]], [[MYLA-1584]] |
| [[MYLA-1586]] | ui: the AT-SPI2 bridge, part 2: `Text` and `EditableText` for fields, editors and rich text | [[MYLA-1585]] |
| [[MYLA-1587]] | tests: AT-SPI2 end to end on a private bus, with libatspi where it can be installed (D458) | [[MYLA-1585]] |
| [[MYLA-1588]] | wasm: the browser's mirror: ARIA elements from the snapshot, focus, actions as records, tested by Playwright (D455) | [[MYLA-1583]] |
| [[MYLA-1589]] | wasm: text fields and editors as real inputs in the mirror, a live region | [[MYLA-1588]] |
| [[MYLA-1590]] | std.window: the window's place on the screen (X11 `TranslateCoordinates`, Win32 `ClientToScreen`) | |
| [[MYLA-1591]] | Windows: MSAA's `IAccessible` in the runtime, answered from the snapshot (D454) | [[MYLA-1583]], [[MYLA-1590]] |
| [[MYLA-1592]] | The owner's check with screen readers: Orca, NVDA, Narrator, a browser's | [[MYLA-1585]], [[MYLA-1588]], [[MYLA-1591]] |
| [[MYLA-1593]] | Windows: UI Automation providers with the text pattern, decided again after the check (D452) | [[MYLA-1591]], [[MYLA-1592]] |

## Open questions for the owner

1. The order: C, then D and A side by side, then B1 (recommended), or Windows first because more screen reader users are on Windows?
2. Is a std.dbus module welcome in std (it would also serve notifications and the XDG portals), or should the D-Bus code stay inside lib/ui's bridge?
3. Windows: COM in the runtime's assembly from a snapshot (recommended), or a callback FFI as a language feature, which macOS will need anyway?
4. Should the bridges be on by default (recommended, built only while a client listens), or opt-in by an environment variable at first?
5. The modifier names: SwiftUI's `.accessibility_label`, `.accessibility_hint`, `.accessibility_hidden`, or shorter ones (`.spoken`, `.hint`, `.decorative`)?
6. Does the owner have a screen reader to check with (step 5), and on which systems?
