# Italian.

cancel = Annulla

files_deleted = { $n ->
    [0] Nessun file eliminato
    [one] Un file eliminato
    [many] { $n } di file eliminati
   *[other] { $n } file eliminati
}

invited = { $name } ti ha invitato alla sua festa

-app = file

report = Rapporto dei { -app } del { DATETIME($when, dateStyle: "long", timeStyle: "short") }: { NUMBER($size, maximumFractionDigits: 1) } MB, { $place }º posto

language = Italiano ({ $tag })

colour_scheme = Combinazione di colori
