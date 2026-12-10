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
# Variables:
#   $why (str) - why the file wasn't written
not_saved = Not saved: { $why }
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

## Questions

# Variables:
#   $to (str) - the state the cards would move to
move_question = Move to { $to }?
unsaved_question = The file has changes that aren't saved. Save them before you leave?
discard = Discard

## What happened

# Variables:
#   $n (int) - the moves undone
moves_undone = { $n ->
    [one] Move undone
   *[other] { $n } moves undone
}
# Variables:
#   $files (str) - the files, joined
unreadable = No longer readable: { $files }

## The commands (the menu and the palette)

go_board = Go to the board
go_wiki = Go to the wiki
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
# A move the rules refuse.
# Variables:
#   $id (str) - the task's id
#   $to (str) - the state
#   $why (str) - the rule's reason
move_command_refused = Move { $id } to { $to } ({ $why })
save_file = Save the file
revert_file = Revert the file's unsaved changes
edit_source = Edit the source
show_rendered = Show it rendered
# Variables:
#   $mode (str) - how the file is shown: Rendered, Source, Both
show_file_as = Show the file: { $mode }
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
