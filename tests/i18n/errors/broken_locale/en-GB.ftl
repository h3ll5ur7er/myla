# The button that closes a dialog.
cancel = Cancel

# Variables:
#   $n (int) - how many files were deleted
files_deleted = { $n ->
    [0] No files deleted
    [one] One file deleted
   *[other] { $n } files deleted
}

# Variables:
#   $name (str) - who invited the reader
#   $gender (str) - "female", "male" or anything else
invited = { $gender ->
    [female] { $name } invited you to her party
    [male] { $name } invited you to his party
   *[other] { $name } invited you to their party
}

# Variables:
#   $when (DateTime) - when
due = Due { DATETIME($when, dateStyle: "short") }

title = Files
