title: The Straw Hat Crew: Your Own Types
emoji: 🏴‍☠️
tagline: Structs, methods, enums and match. Assemble your crew.

A pirate has a name and a bounty. Values that belong together become one value: a **struct**. A choice between several kinds is an **enum**.

- `struct Pirate { name: str, bounty: int64 }` describes a type; `Pirate { name: "Zoro", bounty: 0 }` makes a value; `p.name` reads a field.
- Methods stand in `impl Pirate { … }` and are called with a dot: `p.poster()`. Their first parameter is `self`; one that changes the value takes `var self`.
- `enum Fruit { Gomu, Mera }` has two possible values, its variants. A variant can carry data: `Armament(int)`.
- `match` finds out which variant a value is, takes the data out, and must cover every one.
- `impl Format for Pirate` teaches `print` how to show a pirate.

Read along: [[Tutorial/Structs-and-methods]], [[Tutorial/Enums-and-match]]. The full rules: [[Language/Structs-enums-and-match]], [[Language/Methods-and-traits]]. I'm gonna be King of the Pirates!
