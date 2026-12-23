### The reference catalog: every message of the program, with its arguments'
### types in the comments. The other locales translate what they need.

# The button that closes a dialog and changes nothing.
cancel = Cancel

# Shown after files were deleted.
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

-app = Files

# A line of the report: a date, a size and a rank.
# Variables:
#   $when (DateTime) - when the report was made
#   $size (float) - the files' size in MB
#   $place (int) - the report's rank
report = { -app } report of { DATETIME($when, dateStyle: "long", timeStyle: "short") }: { NUMBER($size, maximumFractionDigits: 1) } MB, { NUMBER($place, type: "ordinal") ->
        [one] { $place }st
        [two] { $place }nd
        [few] { $place }rd
       *[other] { $place }th
    } place

# Which language the program speaks.
# Variables:
#   $tag (str) - the locale's tag
language = English ({ $tag })

# A setting's name, spelt as the locale spells it.
colour_scheme = Colour scheme
