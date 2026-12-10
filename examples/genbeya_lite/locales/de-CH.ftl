### Genbeya Lite auf Deutsch, wie man es in der Schweiz schreibt: kein ß,
### «» als Anführungszeichen, die Leserin und der Leser mit «Sie».

-app = Genbeya Lite

## The sidebar

app_name = { -app }
board = Board
wiki = Wiki
search = Suche
epics = Epics
all_epics = Alle Epics
no_epic = (kein Epic)
commands = Befehle
reload = Neu laden
light = Hell
dark = Dunkel
language = Sprache

## The status line

reading_board = Das Board wird gelesen…
reading_tasks = { $n } von { $total } Aufgaben werden gelesen…
board_status = { $tasks ->
    [one] { $tasks } Aufgabe
   *[other] { $tasks } Aufgaben
}, { $pages ->
    [one] { $pages } Seite
   *[other] { $pages } Seiten
}, { $findings ->
    [one] { $findings } Befund
   *[other] { $findings } Befunde
}

## The filter bar

filter_placeholder = Nach ID oder Titel filtern
labels = Labels
type = Typ
priority = Priorität
any_type = Alle Typen
any_priority = Alle Prioritäten
task_count = { $n ->
    [one] { $n } Aufgabe
   *[other] { $n } Aufgaben
}
tasks_shown = { $shown } von { $total ->
    [one] { $total } Aufgabe
   *[other] { $total } Aufgaben
}
clear_all = Alle entfernen

## The board's columns and cards

no_tasks = Keine Aufgaben
open = Öffnen
move_to = Verschieben nach
copy_id = { $id } kopieren
no_title = (kein Titel)

## The task pane

select_card = Wählen Sie eine Karte, um ihre Aufgabe hier zu sehen.
close = Schliessen
escape = Esc
more_findings = und { $n } weitere
checklist = Checkliste  { $ticked }/{ $total }
new_task = Neue Aufgabe
status = Status
epic = Epic
file = Datei
none = keine
title = Titel
edit_title = Klicken, um den Titel zu bearbeiten
remove_label = Label { $label } entfernen
add_label = Label hinzufügen
move_task_question = { $id } nach { $to } verschieben?
cancel = Abbrechen
move = Verschieben

## The board check's findings

findings_title = Board-Prüfung: { $n ->
    [one] { $n } Befund
   *[other] { $n } Befunde
}
hide = Ausblenden

## The wiki

pick_page = Wählen Sie eine Seite.
new_page = Neue Seite

## The search

search_prompt = Tippen Sie, um Aufgaben und Wiki zu durchsuchen
search_placeholder = Aufgaben und Seiten durchsuchen
found = { $tasks ->
    [one] { $tasks } Aufgabe
   *[other] { $tasks } Aufgaben
}, { $pages ->
    [one] { $pages } Seite
   *[other] { $pages } Seiten
}
searching = Suche läuft… bisher { found }
hit_line = Zeile { $line }: { $snippet }
hit_title = in ID oder Titel

## The editor of a task's or a page's file

mode_rendered = Dargestellt
mode_source = Quelltext
mode_both = Beides
show = Anzeige
mode_tip = Ctrl+E: zum Quelltext und zurück
unsaved = Ungespeicherte Änderungen
unsaved_tip = Ungespeicherte Änderungen: Ctrl+S speichert
revert = Zurücksetzen
save = Speichern
saving = Wird gespeichert…
saved = Gespeichert
not_saved = Nicht gespeichert: { $why }
reloaded = Die Datei wurde auf dem Datenträger geändert: neu geladen
save_or_revert_first = Speichern oder verwerfen Sie zuerst den Quelltext
reverted = Auf die Datei auf dem Datenträger zurückgesetzt
theirs_loaded = Die andere Fassung ist geladen: Ihre Änderungen sind verworfen
mine_kept = Ihre Änderungen bleiben: Speichern überschreibt die andere Fassung
file_text = Text der Datei
conflict = Die Datei wurde auf dem Datenträger geändert, seit Sie sie bearbeiten: Welcher Text soll bleiben?
compare = Vergleichen
reload_theirs = Andere Fassung laden
keep_mine = Meine behalten
yours = Ihre Fassung
on_disk = Auf dem Datenträger

## The new file's dialog

create = Erstellen

## Questions

move_question = Nach { $to } verschieben?
unsaved_question = Die Datei hat ungespeicherte Änderungen. Möchten Sie sie speichern, bevor Sie sie verlassen?
discard = Verwerfen

## What happened

moves_undone = { $n ->
    [one] Verschiebung rückgängig gemacht
   *[other] { $n } Verschiebungen rückgängig gemacht
}
unreadable = Nicht mehr lesbar: { $files }

## The commands (the menu and the palette)

go_board = Zum Board
go_wiki = Zum Wiki
search_all = Aufgaben und Seiten durchsuchen
show_commands = Alle Befehle anzeigen
back = Zurück
forward = Vorwärts
use_light = Helles Erscheinungsbild
use_dark = Dunkles Erscheinungsbild
reload_board = Board neu laden
clear_filter = Filter zurücksetzen
show_findings = Befunde der Board-Prüfung ein- oder ausblenden
undo_move = Letzte Verschiebung rückgängig machen
close_task = Aufgabe schliessen
move_command = { $id } nach { $to } verschieben
move_command_asks = { $id } nach { $to } verschieben…
move_command_refused = { $id } nach { $to } verschieben ({ $why })
save_file = Datei speichern
revert_file = Ungespeicherte Änderungen der Datei verwerfen
edit_source = Quelltext bearbeiten
show_rendered = Dargestellt anzeigen
show_file_as = Datei anzeigen: { $mode }
new_task_command = Neue Aufgabe…
new_page_command = Neue Seite…
open_task = { $id } öffnen: { $title }

speak = Sprache: { $name }

## The window's title

window_title = { $name } — { $place }
window_title_filtered = { $name } — { $place } — gefiltert: { $filter }
place_board_task = Board, { $task }
place_wiki = Wiki, { $page }
place_search = Suche «{ $query }»
