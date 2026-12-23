### Genbeya Lite in italiano. A chi legge si dà del tu, come nella maggior
### parte dei programmi; «» sono le virgolette. it-CH.ftl ha ciò che la
### Svizzera scrive diversamente.

-app = Genbeya Lite

## The sidebar

app_name = { -app }
board = Bacheca
wiki = Wiki
search = Ricerca
epics = Epic
all_epics = Tutte le epic
no_epic = (senza epic)
commands = Comandi
reload = Ricarica
light = Chiaro
dark = Scuro
language = Lingua

## The status line

reading_board = Lettura della bacheca…
reading_tasks = Lettura delle attività: { $n } di { $total }…
board_status = { $tasks ->
    [one] { $tasks } attività
    [many] { $tasks } di attività
   *[other] { $tasks } attività
}, { $pages ->
    [one] { $pages } pagina
    [many] { $pages } di pagine
   *[other] { $pages } pagine
}, { $findings ->
    [one] { $findings } segnalazione
    [many] { $findings } di segnalazioni
   *[other] { $findings } segnalazioni
}

## The filter bar

filter_placeholder = Filtra per ID o titolo
labels = Etichette
type = Tipo
priority = Priorità
any_type = Tutti i tipi
any_priority = Tutte le priorità
task_count = { $n ->
    [one] { $n } attività
    [many] { $n } di attività
   *[other] { $n } attività
}
tasks_shown = { $shown } di { $total ->
    [one] { $total } attività
    [many] { $total } di attività
   *[other] { $total } attività
}
clear_all = Cancella tutto
chip_epic = epic: { $epic }
chip_no_epic = senza epic
chip_label = etichetta: { $label }
chip_type = tipo: { $type }
chip_priority = priorità: { $priority }
chip_text = «{ $text }»

## The board's columns and cards

no_tasks = Nessuna attività
open = Apri
move_to = Sposta in
copy_id = Copia { $id }
no_title = (senza titolo)

## The task pane

select_card = Seleziona una scheda per vedere qui la sua attività.
close = Chiudi
escape = Esc
more_findings = { $n ->
    [one] e { $n } altra
    [many] e { $n } di altre
   *[other] e altre { $n }
}
checklist = Lista di controllo  { $ticked }/{ $total }
new_task = Nuova attività
status = Stato
epic = Epic
file = File
none = nessuno
title = Titolo
edit_title = Fai clic per modificare il titolo
remove_label = Rimuovi l’etichetta { $label }
add_label = Aggiungi un’etichetta
move_task_question = Spostare { $id } in { $to }?
cancel = Annulla
move = Sposta

## The board check's findings

findings_title = Controllo della bacheca: { $n ->
    [one] { $n } segnalazione
    [many] { $n } di segnalazioni
   *[other] { $n } segnalazioni
}
hide = Nascondi

-error = errore
-warning = avviso

check_no_front_matter = { $where }: { -error }: manca il front matter
check_no_field = { $where }: { -error }: manca «{ $field }»
check_bad_id = { $where }: { -error }: l’ID «{ $id }» non ha la forma { $prefix }-<numero>
check_file_name = { $where }: { -error }: l’ID «{ $id }» non corrisponde al nome del file
check_bad_value = { $where }: { -error }: { $field } «{ $value }» non esiste; valori possibili: { $allowed }
check_shared_id = { -error }: più file hanno l’ID { $id }: { $files }
check_evidence_heading = { $where }: { -warning }: ci sono prove sotto «## { $word }»; il titolo della sezione è «## Evidence»
check_no_task = { $where }: { -error }: [[{ $target }]] non indica nessuna attività
check_no_such_file = { $where }: { -warning }: [[{ $target }]] indica un file che non esiste (più)
check_nothing = { $where }: { -error }: [[{ $target }]] non indica nessuna attività, pagina o file
check_unticked = { $where }: { -warning }: conclusa con { $n ->
    [one] { $n } voce non spuntata
    [many] { $n } di voci non spuntate
   *[other] { $n } voci non spuntate
}
check_no_evidence = { $where }: { -warning }: { $status } senza la sezione «## Evidence»

## The wiki

pick_page = Scegli una pagina.
new_page = Nuova pagina

## The search

search_prompt = Digita un testo da cercare nelle attività e nel wiki
search_placeholder = Cerca nelle attività e nelle pagine
found = { $tasks ->
    [one] { $tasks } attività
    [many] { $tasks } di attività
   *[other] { $tasks } attività
}, { $pages ->
    [one] { $pages } pagina
    [many] { $pages } di pagine
   *[other] { $pages } pagine
}
searching = Ricerca in corso… finora { found }
hit_line = riga { $line }: { $snippet }
hit_title = nell’ID o nel titolo
hit_task = attività
hit_page = pagina

## The editor of a task's or a page's file

mode_rendered = Anteprima
mode_source = Sorgente
mode_both = Entrambi
show = Visualizzazione
mode_tip = Ctrl+E: al sorgente e ritorno
unsaved = Modifiche non salvate
unsaved_tip = Modifiche non salvate: Ctrl+S salva
revert = Ripristina
save = Salva
saving = Salvataggio…
saved = Salvato
save_error = { $what ->
    [changed] il file è cambiato sul disco da quando è stato letto
    [exists] esiste già un file con questo nome
   *[other] { $detail }
}
not_saved = Non salvato: { save_error }
not_made = { $file }: { save_error }
reloaded = Il file è cambiato sul disco: è stato ricaricato
save_or_revert_first = Prima salva o ripristina il sorgente
reverted = Ripristinata la versione sul disco
theirs_loaded = L’altra versione è caricata: le tue modifiche sono perse
mine_kept = Le tue modifiche restano: salvando sostituirai l’altra versione
file_text = Testo del file
conflict = Il file è cambiato sul disco mentre lo modificavi: quale testo vuoi tenere?
compare = Confronta
reload_theirs = Carica l’altra versione
keep_mine = Tieni la mia
yours = La tua versione
on_disk = Sul disco

## The new file's dialog

create = Crea
title_needed = Serve un titolo
title_slash = Un titolo non può contenere «/»

## Questions

move_question = Spostare in { $to }?
unsaved_question = Il file ha modifiche non salvate. Vuoi salvarle prima di lasciarlo?
discard = Non salvare

## The rules of the workflow

refusal = { $why ->
    [unknown] «{ $to }» non è uno stato di questa bacheca
    [already] { $id } è già in { $to }
    [elsewhere] non è un’attività di questa bacheca
   *[evidence] { $to } richiede una sezione «## Evidence»: scrivi che cosa prova il lavoro
}
open_boxes = { $n ->
    [one] { $n } casella non è spuntata: spostare comunque { $id } in { $to }?
    [many] { $n } di caselle non sono spuntate: spostare comunque { $id } in { $to }?
   *[other] { $n } caselle non sono spuntate: spostare comunque { $id } in { $to }?
}
tasks_open_boxes = { $n } attività hanno caselle non spuntate: spostarle comunque in { $to }?

## What happened

stays = { $id } resta in { $was }: { refusal }
several_stay = { $n } restano dove sono: { $reasons }
moved_but = { $n ->
    [one] { $n } spostata
    [many] { $n } spostate
   *[other] { $n } spostate
} in { $to }; { $rest }
moves_undone = { $n ->
    [one] Spostamento annullato
    [many] { $n } di spostamenti annullati
   *[other] { $n } spostamenti annullati
}
unreadable = Non più leggibile: { $files }
no_front_matter = Il file non ha il front matter
a_task_needs_a_title = Un’attività deve avere un titolo

link_file = { $file } è un file: i file si apriranno in una versione futura
link_heading = Un titolo di questa pagina: l’anteprima non sa ancora raggiungerlo
link_nothing = [[{ $target }]] non indica nessuna attività, pagina o file
link_outside = { $target } è fuori dal repository: l’app non può aprire un browser

## The commands (the menu and the palette)

go_board = Vai alla bacheca
go_wiki = Vai al wiki
go_filter = Vai al filtro
search_all = Cerca nelle attività e nelle pagine
show_commands = Mostra tutti i comandi
back = Indietro
forward = Avanti
use_light = Usa il tema chiaro
use_dark = Usa il tema scuro
reload_board = Ricarica la bacheca
clear_filter = Cancella il filtro
show_findings = Mostra o nascondi le segnalazioni della bacheca
undo_move = Annulla l’ultimo spostamento
close_task = Chiudi l’attività
move_command = Sposta { $id } in { $to }
move_command_asks = Sposta { $id } in { $to }…
move_command_refused = Sposta { $id } in { $to } ({ refusal })
save_file = Salva il file
revert_file = Annulla le modifiche non salvate del file
edit_source = Modifica il sorgente
show_rendered = Mostra l’anteprima
show_file_as = Mostra il file: { $mode ->
    [source] { mode_source }
    [both] { mode_both }
   *[rendered] { mode_rendered }
}
new_task_command = Nuova attività…
new_page_command = Nuova pagina…
open_task = Apri { $id }: { $title }

speak = Lingua: { $name }

## The window's title

window_title = { $name } — { $place }
window_title_filtered = { $name } — { $place } — filtro: { $filter }
place_board_task = Bacheca, { $task }
place_wiki = Wiki, { $page }
place_search = Ricerca «{ $query }»
