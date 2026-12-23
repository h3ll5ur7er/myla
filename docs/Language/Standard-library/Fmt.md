# std.fmt

Helpers for a type's own printed form. You need this module when you implement `Format` and want `{x:>10}` to work on your type. How to format ordinary values is on [[Language/Collections-and-strings#format-specs]].

```myla
import std.fmt as fmt

struct Money {
    cents: int,
}

impl Format for Money {
    fun format(self, spec: str) -> str {
        let text = f"{self.cents / 100}.{self.cents % 100:02}"
        return fmt.pad(text, spec)
    }
}

fun main() {
    let m = Money { cents: 1205 }
    print(f"[{m}] [{m:>8}] [{m:*^9}]")
}
// output:
// [12.05] [   12.05] [**12.05**]
```

`spec` is the text after the colon in the hole, `""` when there is none.

| Function | Gives |
| --- | --- |
| `pad(text: str, spec: str) -> str` | `text` with the fill, alignment and width of `spec`; on the left unless the spec says otherwise |
| `parse_spec(s: str) -> Result<Spec, str>` | the parts of a spec: `fill`, `align`, `plus`, `alt`, `zero`, `width`, `prec`, `kind`; or why it isn't one |
| `fmt_int(v: int64, bits: int32, signed: bool, spec: str) -> str` | a whole number of `bits` bits, formatted by a spec |
| `fmt_float(x: float64, text: str, spec: str) -> str` | a float, formatted by a spec; `text` is its plain form |
| `fmt_text(text: str, spec: str) -> str` | a text, formatted by a spec |
| `spec_error(s: str) -> str`, `spec_need(sp: Spec, class: int32) -> str`, `spec_misfit(s: str, class: int32, found: str) -> str` | why a spec isn't one or doesn't fit (class 0: integer, 1: float, 2: text), `""` when it is fine |

## Pitfalls

- **A spec that isn't valid** stops the program when `pad` reads it. If your type has its own specs (such as `"short"`), look at `spec` before you call `pad`.
- **A type without `Format`** can't be printed: `print() cannot print a value of type 'Money'`.

## See also

[[Language/Methods-and-traits#printing-your-own-type]], [[Language/Standard-library/Num]] for numbers in other bases.
