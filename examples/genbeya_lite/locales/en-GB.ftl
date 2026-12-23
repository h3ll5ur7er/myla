### Genbeya Lite's words (MYLA-1640): the reference catalog. `myla i18n gen`
### writes src/msg.my from the catalogs of this folder; `myla i18n check`
### and `myla test` check them.

-app = Genbeya Lite

## The sidebar

# The window's name when the board's settings name none.
app_name = { -app }
board = Board
wiki = Wiki
search = Search
epics = Epics
all_epics = All epics
# An epic's row for the tasks outside any epic.
no_epic = (no epic)
commands = Commands
reload = Reload
# The button that switches to the light look.
light = Light
# The button that switches to the dark look.
dark = Dark
# The menu of the languages the window speaks; each item is a language's
# own name, not translated.
language = Language

## The status line

reading_board = Reading the board…
# Variables:
#   $n (int) - the tasks read so far
#   $total (int) - the task files found
reading_tasks = Reading { $n } of { $total } tasks…
# Variables:
#   $tasks (int) - the board's tasks
#   $pages (int) - the wiki's pages
#   $findings (int) - the board check's findings
board_status = { $tasks ->
    [one] { $tasks } task
   *[other] { $tasks } tasks
}, { $pages ->
    [one] { $pages } page
   *[other] { $pages } pages
}, { $findings ->
    [one] { $findings } finding
   *[other] { $findings } findings
}

## The filter bar

filter_placeholder = Filter by id or title
labels = Labels
type = Type
priority = Priority
any_type = Any type
any_priority = Any priority
# Variables:
#   $n (int) - the tasks on the board
task_count = { $n ->
    [one] { $n } task
   *[other] { $n } tasks
}
# Variables:
#   $shown (int) - the tasks the filter shows
#   $total (int) - the tasks on the board
tasks_shown = { $shown } of { $total ->
    [one] { $total } task
   *[other] { $total } tasks
}
clear_all = Clear all
# The filter's chips, which the window's title lists too.
# Variables:
#   $epic (str) - the epic
chip_epic = epic: { $epic }
chip_no_epic = no epic
# Variables:
#   $label (str) - the label
chip_label = label: { $label }
# Variables:
#   $type (str) - the type
chip_type = type: { $type }
# Variables:
#   $priority (str) - the priority
chip_priority = priority: { $priority }
# Variables:
#   $text (str) - what an id or a title holds
chip_text = “{ $text }”

## The board's columns and cards

no_tasks = No tasks
open = Open
move_to = Move to
# Variables:
#   $id (str) - a task's id
copy_id = Copy { $id }
no_title = (no title)

## The task pane

select_card = Select a card to see its task here.
close = Close
# A tooltip: the key that closes the task.
escape = Escape
# Variables:
#   $n (int) - the findings not listed
more_findings = and { $n } more
# Variables:
#   $ticked (int) - the boxes ticked
#   $total (int) - the boxes
checklist = Checklist  { $ticked }/{ $total }
new_task = New task
status = Status
epic = Epic
file = File
# A field's value when it has none, and the choice that clears it.
none = none
title = Title
edit_title = Click to edit the title
# Variables:
#   $label (str) - a label of the task
remove_label = Remove the label { $label }
add_label = Add a label
# Variables:
#   $id (str) - a task's id
#   $to (str) - the state it would move to
move_task_question = Move { $id } to { $to }?
cancel = Cancel
move = Move

## The board check's findings

# Variables:
#   $n (int) - the findings
findings_title = The board check: { $n ->
    [one] { $n } finding
   *[other] { $n } findings
}
hide = Hide

# One finding, as scripts/check_tasks.py prints it: the file and its line,
# error or warning, what is wrong. The names of the front matter's fields
# (id, title, status, type, priority) and "## Evidence" are what stands in
# the files: they stay as they are in every language.

-error = error
-warning = warning

# Variables:
#   $where (str) - the file, or the file and the line
check_no_front_matter = { $where }: { -error }: no front matter
# Variables:
#   $where (str) - the file
#   $field (str) - the field left out
check_no_field = { $where }: { -error }: no { $field }
# Variables:
#   $where (str) - the file
#   $id (str) - the id in it
#   $prefix (str) - what the board's ids start with
check_bad_id = { $where }: { -error }: id '{ $id }' is not { $prefix }-<number>
# Variables:
#   $where (str) - the file
#   $id (str) - the id in it
check_file_name = { $where }: { -error }: id '{ $id }' does not match the file name
# Variables:
#   $where (str) - the file
#   $field (str) - the field: status, type or priority
#   $value (str) - its value
#   $allowed (str) - the values the board has, joined
check_bad_value = { $where }: { -error }: { $field } '{ $value }' is not one of { $allowed }
# Variables:
#   $id (str) - the id
#   $files (str) - the files, joined
check_shared_id = { -error }: { $id } is the id of more than one file: { $files }
# Evidence under another heading.
# Variables:
#   $where (str) - the file and the line
#   $word (str) - the heading: Outcome or Results
check_evidence_heading = { $where }: { -warning }: '## { $word }' holds evidence: the heading is '## Evidence'
# Variables:
#   $where (str) - the file and the line
#   $target (str) - the reference
check_no_task = { $where }: { -error }: [[{ $target }]] names no task
# Variables:
#   $where (str) - the file and the line
#   $target (str) - the reference
check_no_such_file = { $where }: { -warning }: [[{ $target }]] names a file that doesn't exist (any more)
# Variables:
#   $where (str) - the file and the line
#   $target (str) - the reference
check_nothing = { $where }: { -error }: [[{ $target }]] names no task, page or file
# Variables:
#   $where (str) - the file
#   $n (int) - the boxes not ticked
check_unticked = { $where }: { -warning }: done with { $n ->
    [one] { $n } unticked item
   *[other] { $n } unticked items
}
# Variables:
#   $where (str) - the file
#   $status (str) - the task's state
check_no_evidence = { $where }: { -warning }: { $status } without an '## Evidence' heading

## The wiki

pick_page = Pick a page.
new_page = New page

## The search

search_prompt = Type to search the tasks and the wiki
search_placeholder = Search tasks and pages
# Variables:
#   $tasks (int) - the tasks found
#   $pages (int) - the pages found
found = { $tasks ->
    [one] { $tasks } task
   *[other] { $tasks } tasks
}, { $pages ->
    [one] { $pages } page
   *[other] { $pages } pages
}
# Variables:
#   $tasks (int) - the tasks found so far
#   $pages (int) - the pages found so far
searching = Searching… { found } so far
# Variables:
#   $line (int) - the line of the hit
#   $snippet (str) - the line's text
hit_line = line { $line }: { $snippet }
hit_title = in its id or title
# What a hit is, on its chip.
hit_task = task
hit_page = page

## The editor of a task's or a page's file

mode_rendered = Rendered
mode_source = Source
mode_both = Both
# The picker of how the file is shown, to assistive technology.
show = Show
mode_tip = ctrl+e: the source and back
unsaved = Unsaved changes
unsaved_tip = Unsaved changes: ctrl+s saves
revert = Revert
save = Save
saving = Saving…
saved = Saved
# Why a file couldn't be written.
# Variables:
#   $what (str) - "changed", "exists", or anything else: what the system says
#   $detail (str) - the system's words, in English
save_error = { $what ->
    [changed] the file changed on disk since it was read
    [exists] a file of that name is there already
   *[other] { $detail }
}
# Variables:
#   $what (str) - save_error's
#   $detail (str) - save_error's
not_saved = Not saved: { save_error }
# A new file that couldn't be made.
# Variables:
#   $file (str) - its path
#   $what (str) - save_error's
#   $detail (str) - save_error's
not_made = { $file }: { save_error }
reloaded = The file changed on disk: reloaded
save_or_revert_first = Save or revert the source first
reverted = Reverted to the file on disk
theirs_loaded = Their text is loaded: your changes are gone
mine_kept = Your changes are kept: saving writes over theirs
file_text = The file's text
conflict = The file changed on disk since you began editing: whose text is kept?
compare = Compare
reload_theirs = Reload theirs
keep_mine = Keep mine
yours = Yours
on_disk = On disk

## The new file's dialog

create = Create
title_needed = A title is needed
title_slash = a title can't hold '/'

## Questions

# Variables:
#   $to (str) - the state the cards would move to
move_question = Move to { $to }?
unsaved_question = The file has changes that aren't saved. Save them before you leave?
discard = Discard

## The rules of the workflow

# Why a task can't go to a state. "## Evidence" is a heading in the task's
# file: it stays as it is in every language.
# Variables:
#   $why (str) - "unknown", "already", "elsewhere" or "evidence"
#   $id (str) - the task's id
#   $to (str) - the state
refusal = { $why ->
    [unknown] '{ $to }' is not a state of this board
    [already] { $id } is in { $to } already
    [elsewhere] not a task of this board
   *[evidence] { $to } needs an '## Evidence' heading: say what proves the work
}
# The question before a task moves to the last state.
# Variables:
#   $n (int) - the boxes not ticked
#   $id (str) - the task's id
#   $to (str) - the state
open_boxes = { $n ->
    [one] { $n } box is not ticked: move { $id } to { $to } anyway?
   *[other] { $n } boxes are not ticked: move { $id } to { $to } anyway?
}
# The same for several tasks at once.
# Variables:
#   $n (int) - the tasks with boxes not ticked, two or more
#   $to (str) - the state
tasks_open_boxes = { $n } tasks have boxes not ticked: move them to { $to } anyway?

## What happened

# A task that didn't move, and why (refusal).
# Variables:
#   $id (str) - the task's id
#   $was (str) - the state it stays in
#   $why (str) - refusal's
#   $to (str) - the state it was to go to
stays = { $id } stays in { $was }: { refusal }
# Several that didn't move.
# Variables:
#   $n (int) - how many
#   $reasons (str) - each one's text, joined by semicolons
several_stay = { $n } stay: { $reasons }
# Some moved, some didn't.
# Variables:
#   $n (int) - how many moved
#   $to (str) - the state they moved to
#   $rest (str) - the text about those that stay
moved_but = { $n } moved to { $to }; { $rest }

# Variables:
#   $n (int) - the moves undone
moves_undone = { $n ->
    [one] Move undone
   *[other] { $n } moves undone
}
# Variables:
#   $files (str) - the files, joined
unreadable = No longer readable: { $files }
no_front_matter = no front matter
a_task_needs_a_title = a task needs a title

# Where a link or a reference leads to nothing the window can show.
# Variables:
#   $file (str) - a file of the repository
link_file = { $file } is a file: files open in a later version
link_heading = a heading of this page: the rendering can't scroll to it yet
# Variables:
#   $target (str) - the reference as written, without its brackets
link_nothing = [[{ $target }]] names no task, page or file
# Variables:
#   $target (str) - a web address
link_outside = { $target } is outside the repository: the app can't open a browser

## The commands (the menu and the palette)

go_board = Go to the board
go_wiki = Go to the wiki
go_filter = Go to the filter
search_all = Search tasks and pages
show_commands = Show all commands
back = Back
forward = Forward
use_light = Use the light look
use_dark = Use the dark look
reload_board = Reload the board
clear_filter = Clear the filter
show_findings = Show or hide the board check's findings
undo_move = Undo the last move
close_task = Close the task
# Variables:
#   $id (str) - the task's id
#   $to (str) - the state
move_command = Move { $id } to { $to }
# A move that asks first.
# Variables:
#   $id (str) - the task's id
#   $to (str) - the state
move_command_asks = Move { $id } to { $to }…
# A move the rules refuse, and why (refusal).
# Variables:
#   $id (str) - the task's id
#   $to (str) - the state
#   $why (str) - refusal's
move_command_refused = Move { $id } to { $to } ({ refusal })
save_file = Save the file
revert_file = Revert the file's unsaved changes
edit_source = Edit the source
show_rendered = Show it rendered
# Variables:
#   $mode (str) - how the file is shown: "rendered", "source" or "both"
show_file_as = Show the file: { $mode ->
    [source] { mode_source }
    [both] { mode_both }
   *[rendered] { mode_rendered }
}
new_task_command = New task…
new_page_command = New page…
# Variables:
#   $id (str) - the task's id
#   $title (str) - its title
open_task = Open { $id }: { $title }

# A command: the window speaks a language from now on.
# Variables:
#   $name (str) - the language's name in its own words
speak = Language: { $name }

## The window's title

# Variables:
#   $name (str) - the board's name
#   $place (str) - where the window is
window_title = { $name } — { $place }
# Variables:
#   $name (str) - the board's name
#   $place (str) - where the window is
#   $filter (str) - the filter's words
window_title_filtered = { $name } — { $place } — filtered: { $filter }
# Variables:
#   $task (str) - the open task's id
place_board_task = Board, { $task }
# Variables:
#   $page (str) - the page's path
place_wiki = Wiki, { $page }
# Variables:
#   $query (str) - what was searched for
place_search = Search “{ $query }”
