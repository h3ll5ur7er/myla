#a comment without its space
ok = Fine

no_default = { $n ->
    [one] one
    [other] more
}

two_defaults = { $n ->
   *[one] one
   *[other] more
}

unclosed = Text { $n

stray = a } b

function = { UPPER($n) }

term_args = { -brand(case: "genitive") }

escape = { "\x41" }

option = { NUMBER($n, maximumFractionDigits: 42) }

nested = { { "x" } }

    indented = not an entry

empty =

after_errors = Still read
