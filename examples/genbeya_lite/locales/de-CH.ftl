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
chip_epic = Epic: { $epic }
chip_no_epic = kein Epic
chip_label = Label: { $label }
chip_type = Typ: { $type }
chip_priority = Priorität: { $priority }
chip_text = «{ $text }»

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

-error = Fehler
-warning = Warnung

check_no_front_matter = { $where }: { -error }: kein Front Matter
check_no_field = { $where }: { -error }: «{ $field }» fehlt
check_bad_id = { $where }: { -error }: Die ID «{ $id }» hat nicht die Form { $prefix }-<Nummer>
check_file_name = { $where }: { -error }: Die ID «{ $id }» passt nicht zum Dateinamen
check_bad_value = { $where }: { -error }: { $field } «{ $value }» gibt es nicht; möglich sind { $allowed }
check_shared_id = { -error }: Mehrere Dateien haben die ID { $id }: { $files }
check_evidence_heading = { $where }: { -warning }: Unter «## { $word }» stehen Nachweise; die Überschrift heisst «## Evidence»
check_no_task = { $where }: { -error }: [[{ $target }]] verweist auf keine Aufgabe
check_no_such_file = { $where }: { -warning }: [[{ $target }]] verweist auf eine Datei, die es nicht (mehr) gibt
check_nothing = { $where }: { -error }: [[{ $target }]] verweist auf keine Aufgabe, Seite oder Datei
check_unticked = { $where }: { -warning }: erledigt mit { $n ->
    [one] { $n } offenen Punkt
   *[other] { $n } offenen Punkten
}
check_no_evidence = { $where }: { -warning }: { $status } ohne Überschrift «## Evidence»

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
hit_task = Aufgabe
hit_page = Seite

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
save_error = { $what ->
    [changed] die Datei wurde auf dem Datenträger geändert, seit sie gelesen wurde
    [exists] eine Datei mit diesem Namen gibt es schon
   *[other] { $detail }
}
not_saved = Nicht gespeichert: { save_error }
not_made = { $file }: { save_error }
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
title_needed = Ein Titel ist nötig
title_slash = Ein Titel darf kein «/» enthalten

## Questions

move_question = Nach { $to } verschieben?
unsaved_question = Die Datei hat ungespeicherte Änderungen. Möchten Sie sie speichern, bevor Sie sie verlassen?
discard = Verwerfen

## The rules of the workflow

refusal = { $why ->
    [unknown] «{ $to }» ist kein Status dieses Boards
    [already] { $id } ist schon in { $to }
    [elsewhere] keine Aufgabe dieses Boards
   *[evidence] { $to } verlangt eine Überschrift «## Evidence»: Was belegt die Arbeit?
}
open_boxes = { $n ->
    [one] { $n } Punkt ist nicht abgehakt: { $id } trotzdem nach { $to } verschieben?
   *[other] { $n } Punkte sind nicht abgehakt: { $id } trotzdem nach { $to } verschieben?
}
tasks_open_boxes = { $n } Aufgaben haben offene Punkte: trotzdem nach { $to } verschieben?

## What happened

stays = { $id } bleibt in { $was }: { refusal }
several_stay = { $n } bleiben: { $reasons }
moved_but = { $n } nach { $to } verschoben; { $rest }

moves_undone = { $n ->
    [one] Verschiebung rückgängig gemacht
   *[other] { $n } Verschiebungen rückgängig gemacht
}
unreadable = Nicht mehr lesbar: { $files }
no_front_matter = Die Datei hat kein Front Matter
a_task_needs_a_title = Eine Aufgabe braucht einen Titel

link_file = { $file } ist eine Datei: Dateien öffnet erst eine spätere Version
link_heading = Eine Überschrift dieser Seite: Die Darstellung kann noch nicht dorthin blättern
link_nothing = [[{ $target }]] verweist auf keine Aufgabe, Seite oder Datei
link_outside = { $target } liegt ausserhalb des Repositorys: Die App kann keinen Browser öffnen

## The commands (the menu and the palette)

go_board = Zum Board
go_wiki = Zum Wiki
go_filter = Zum Filter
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
move_command_refused = { $id } nach { $to } verschieben ({ refusal })
save_file = Datei speichern
revert_file = Ungespeicherte Änderungen der Datei verwerfen
edit_source = Quelltext bearbeiten
show_rendered = Dargestellt anzeigen
show_file_as = Datei anzeigen: { $mode ->
    [source] { mode_source }
    [both] { mode_both }
   *[rendered] { mode_rendered }
}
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
