### Genbeya Lite en français. La lectrice et le lecteur sont vouvoyés, les
### boutons à l'infinitif. L'espace devant « : », « ? » et dans les guillemets
### est insécable (U+00A0). fr-CH.ftl a ce que la Suisse écrit autrement.

-app = Genbeya Lite

## The sidebar

app_name = { -app }
board = Tableau
wiki = Wiki
search = Recherche
epics = Epics
all_epics = Toutes
no_epic = (sans epic)
commands = Commandes
reload = Recharger
light = Clair
dark = Sombre
language = Langue

## The status line

reading_board = Lecture du tableau…
reading_tasks = Lecture des tâches : { $n } sur { $total }…
board_status = { $tasks ->
    [one] { $tasks } tâche
    [many] { $tasks } de tâches
   *[other] { $tasks } tâches
}, { $pages ->
    [one] { $pages } page
    [many] { $pages } de pages
   *[other] { $pages } pages
}, { $findings ->
    [one] { $findings } anomalie
    [many] { $findings } d’anomalies
   *[other] { $findings } anomalies
}

## The filter bar

filter_placeholder = Filtrer par ID ou titre
labels = Étiquettes
type = Type
priority = Priorité
any_type = Tous les types
any_priority = Toutes les priorités
task_count = { $n ->
    [one] { $n } tâche
    [many] { $n } de tâches
   *[other] { $n } tâches
}
tasks_shown = { $shown } sur { $total ->
    [one] { $total } tâche
    [many] { $total } de tâches
   *[other] { $total } tâches
}
clear_all = Tout effacer
chip_epic = epic : { $epic }
chip_no_epic = sans epic
chip_label = étiquette : { $label }
chip_type = type : { $type }
chip_priority = priorité : { $priority }
chip_text = « { $text } »

## The board's columns and cards

no_tasks = Aucune tâche
open = Ouvrir
move_to = Déplacer vers
copy_id = Copier { $id }
no_title = (sans titre)

## The task pane

select_card = Sélectionnez une carte pour voir sa tâche ici.
close = Fermer
escape = Échap
more_findings = { $n ->
    [one] et { $n } autre
    [many] et { $n } d’autres
   *[other] et { $n } autres
}
checklist = Liste de contrôle  { $ticked }/{ $total }
new_task = Nouvelle tâche
status = Statut
epic = Epic
file = Fichier
none = aucun
title = Titre
edit_title = Cliquez pour modifier le titre
remove_label = Retirer l’étiquette { $label }
add_label = Ajouter une étiquette
move_task_question = Déplacer { $id } vers { $to } ?
cancel = Annuler
move = Déplacer

## The board check's findings

findings_title = Vérification du tableau : { $n ->
    [one] { $n } anomalie
    [many] { $n } d’anomalies
   *[other] { $n } anomalies
}
hide = Masquer

-error = erreur
-warning = avertissement

check_no_front_matter = { $where } : { -error } : pas de front matter
check_no_field = { $where } : { -error } : « { $field } » manque
check_bad_id = { $where } : { -error } : l’ID « { $id } » n’est pas de la forme { $prefix }-<numéro>
check_file_name = { $where } : { -error } : l’ID « { $id } » ne correspond pas au nom du fichier
check_bad_value = { $where } : { -error } : { $field } « { $value } » n’existe pas ; valeurs possibles : { $allowed }
check_shared_id = { -error } : plusieurs fichiers ont l’ID { $id } : { $files }
check_evidence_heading = { $where } : { -warning } : des preuves sont sous « ## { $word } » ; le titre de section est « ## Evidence »
check_no_task = { $where } : { -error } : [[{ $target }]] ne désigne aucune tâche
check_no_such_file = { $where } : { -warning } : [[{ $target }]] désigne un fichier qui n’existe pas (ou plus)
check_nothing = { $where } : { -error } : [[{ $target }]] ne désigne ni tâche, ni page, ni fichier
check_unticked = { $where } : { -warning } : terminée avec { $n ->
    [one] { $n } point non coché
    [many] { $n } de points non cochés
   *[other] { $n } points non cochés
}
check_no_evidence = { $where } : { -warning } : { $status } sans section « ## Evidence »

## The wiki

pick_page = Choisissez une page.
new_page = Nouvelle page

## The search

search_prompt = Saisissez un texte à chercher dans les tâches et le wiki
search_placeholder = Rechercher dans les tâches et les pages
found = { $tasks ->
    [one] { $tasks } tâche
    [many] { $tasks } de tâches
   *[other] { $tasks } tâches
}, { $pages ->
    [one] { $pages } page
    [many] { $pages } de pages
   *[other] { $pages } pages
}
searching = Recherche en cours… { found } pour l’instant
hit_line = ligne { $line } : { $snippet }
hit_title = dans l’ID ou le titre
hit_task = tâche
hit_page = page

## The editor of a task's or a page's file

mode_rendered = Aperçu
mode_source = Source
mode_both = Les deux
show = Affichage
mode_tip = Ctrl+E : vers la source et retour
unsaved = Modifications non enregistrées
unsaved_tip = Modifications non enregistrées : Ctrl+S enregistre
revert = Rétablir
save = Enregistrer
saving = Enregistrement…
saved = Enregistré
save_error = { $what ->
    [changed] le fichier a changé sur le disque depuis sa lecture
    [exists] un fichier de ce nom existe déjà
   *[other] { $detail }
}
not_saved = Non enregistré : { save_error }
not_made = { $file } : { save_error }
reloaded = Le fichier a changé sur le disque : il a été rechargé
save_or_revert_first = Enregistrez ou rétablissez d’abord la source
reverted = Version du disque rétablie
theirs_loaded = L’autre version est chargée : vos modifications sont perdues
mine_kept = Vos modifications sont gardées : enregistrer remplacera l’autre version
file_text = Texte du fichier
conflict = Le fichier a changé sur le disque pendant que vous le modifiiez : quel texte garder ?
compare = Comparer
reload_theirs = Charger l’autre version
keep_mine = Garder la mienne
yours = Votre version
on_disk = Sur le disque

## The new file's dialog

create = Créer
title_needed = Il faut un titre
title_slash = Un titre ne peut pas contenir « / »

## Questions

move_question = Déplacer vers { $to } ?
unsaved_question = Le fichier a des modifications non enregistrées. Voulez-vous les enregistrer avant de le quitter ?
discard = Ne pas enregistrer

## The rules of the workflow

refusal = { $why ->
    [unknown] « { $to } » n’est pas un statut de ce tableau
    [already] { $id } est déjà dans { $to }
    [elsewhere] pas une tâche de ce tableau
   *[evidence] { $to } exige une section « ## Evidence » : dites ce qui prouve le travail
}
open_boxes = { $n ->
    [one] { $n } case n’est pas cochée : déplacer quand même { $id } vers { $to } ?
    [many] { $n } de cases ne sont pas cochées : déplacer quand même { $id } vers { $to } ?
   *[other] { $n } cases ne sont pas cochées : déplacer quand même { $id } vers { $to } ?
}
tasks_open_boxes = { $n } tâches ont des cases non cochées : les déplacer quand même vers { $to } ?

## What happened

stays = { $id } reste dans { $was } : { refusal }
several_stay = { $n } restent en place : { $reasons }
moved_but = { $n ->
    [one] { $n } déplacée
    [many] { $n } déplacées
   *[other] { $n } déplacées
} vers { $to } ; { $rest }
moves_undone = { $n ->
    [one] Déplacement annulé
    [many] { $n } de déplacements annulés
   *[other] { $n } déplacements annulés
}
unreadable = Plus lisible : { $files }
no_front_matter = Le fichier n’a pas de front matter
a_task_needs_a_title = Une tâche doit avoir un titre

link_file = { $file } est un fichier : une version ultérieure ouvrira les fichiers
link_heading = Un titre de cette page : l’aperçu ne sait pas encore y aller
link_nothing = [[{ $target }]] ne désigne ni tâche, ni page, ni fichier
link_outside = { $target } est hors du dépôt : l’application ne peut pas ouvrir de navigateur

## The commands (the menu and the palette)

go_board = Aller au tableau
go_wiki = Aller au wiki
go_filter = Aller au filtre
search_all = Rechercher dans les tâches et les pages
show_commands = Afficher toutes les commandes
back = Précédent
forward = Suivant
use_light = Passer au thème clair
use_dark = Passer au thème sombre
reload_board = Recharger le tableau
clear_filter = Effacer le filtre
show_findings = Afficher ou masquer les anomalies du tableau
undo_move = Annuler le dernier déplacement
close_task = Fermer la tâche
move_command = Déplacer { $id } vers { $to }
move_command_asks = Déplacer { $id } vers { $to }…
move_command_refused = Déplacer { $id } vers { $to } ({ refusal })
save_file = Enregistrer le fichier
revert_file = Abandonner les modifications non enregistrées du fichier
edit_source = Modifier la source
show_rendered = Afficher l’aperçu
show_file_as = Afficher le fichier : { $mode ->
    [source] { mode_source }
    [both] { mode_both }
   *[rendered] { mode_rendered }
}
new_task_command = Nouvelle tâche…
new_page_command = Nouvelle page…
open_task = Ouvrir { $id } : { $title }

speak = Langue : { $name }

## The window's title

window_title = { $name } — { $place }
window_title_filtered = { $name } — { $place } — filtre : { $filter }
place_board_task = Tableau, { $task }
place_wiki = Wiki, { $page }
place_search = Recherche « { $query } »
