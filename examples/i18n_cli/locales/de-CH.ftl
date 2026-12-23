# Swiss German.

cancel = Abbrechen

files_deleted = { $n ->
    [0] Keine Dateien gelöscht
    [one] Eine Datei gelöscht
   *[other] { $n } Dateien gelöscht
}

invited = { $gender ->
    [female] { $name } hat dich zu ihrer Party eingeladen
    [male] { $name } hat dich zu seiner Party eingeladen
   *[other] { $name } hat dich zur Party eingeladen
}

-app = Dateien

report = Bericht der { -app } vom { DATETIME($when, dateStyle: "long", timeStyle: "short") }: { NUMBER($size, maximumFractionDigits: 1) } MB, { $place }. Platz

language = Deutsch ({ $tag })

colour_scheme = Farbschema
