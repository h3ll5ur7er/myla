cancel = { $count } abbrechen

files_deleted = { $n ->
    [one] Eine Datei gelöscht
    [few] Ein paar Dateien gelöscht
   *[other] { $n } Dateien gelöscht
}

invited = { $gender ->
    [female] { $name } hat dich zu ihrer Party eingeladen
    [male] { $name } hat dich zu seiner Party eingeladen
}

due = Fällig { NUMBER($when) }

titel = Dateien
