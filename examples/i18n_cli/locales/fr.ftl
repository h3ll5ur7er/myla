# French. The space before « : » is a no-break one.

cancel = Annuler

files_deleted = { $n ->
    [0] Aucun fichier supprimé
    [one] Un fichier supprimé
    [many] { $n } de fichiers supprimés
   *[other] { $n } fichiers supprimés
}

# « sa fête » says nothing about who invites: no select on the gender.
invited = { $name } t’a invité à sa fête

-app = fichiers

report = Rapport des { -app } du { DATETIME($when, dateStyle: "long", timeStyle: "short") } : { NUMBER($size, maximumFractionDigits: 1) } Mo, { NUMBER($place, type: "ordinal") ->
        [one] { $place }re
       *[other] { $place }e
    } place

language = Français ({ $tag })

colour_scheme = Jeu de couleurs
