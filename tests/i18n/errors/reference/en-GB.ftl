# A name no Myla function can have.
files-deleted = Files deleted

# A Myla keyword.
match = Match

# The same message twice.
title = Files
title = Folders

# A declared type that isn't one, and a declared variable never used.
# Variables:
#   $n (bool) - a flag
#   $m (int) - unused
flag = { $n }

# A variable used as a number and as a date.
mixed = { $x ->
    [one] { DATETIME($x) }
   *[other] many
}

# References: to nothing, in a cycle, to a term that isn't there.
a = { b } and { nowhere }
b = { a }
branded = { -brand } inside

# A term that uses a variable.
-app = App { $who }
uses_app = { -app }

# An attribute whose function a message already has.
search = Search
    .label = Search here
search_label = Another
