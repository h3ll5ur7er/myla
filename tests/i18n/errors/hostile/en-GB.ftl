# Placeables nested past the limit.
deep = { $n -> *[other] { $n -> *[other] { $n -> *[other] { $n -> *[other] { $n -> *[other] { $n -> *[other] { $n -> *[other] { $n -> *[other] { $n -> *[other] { $n -> *[other] { $n -> *[other] { $n -> *[other] { $n -> *[other] x } } } } } } } } } } } } }

# A tree of references: each line doubles the text (bounded when shown).
m0 = ab
m1 = { m0 }{ m0 }
m2 = { m1 }{ m1 }
m3 = { m2 }{ m2 }
m4 = { m3 }{ m3 }
m5 = { m4 }{ m4 }
m6 = { m5 }{ m5 }
m7 = { m6 }{ m6 }
m8 = { m7 }{ m7 }
m9 = { m8 }{ m8 }

ok = Fine
