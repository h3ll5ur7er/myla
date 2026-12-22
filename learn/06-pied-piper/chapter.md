title: Pied Piper: Missing Values and Errors
emoji: 📈
tagline: Option, Result and the question mark. Nothing blows up at the demo.

Things go wrong: a search finds nothing, an input makes no sense. In Myla a function says so in its type, and whoever calls it has to look.

- `Option<int>` is `Some(3)` or `None`: a value that may be missing.
- `Result<int, str>` is `Ok(3)` or `Err("why not")`: a value, or a reason.
- `match` takes them apart: `match r { Ok(v) => …, Err(e) => … }`.
- `opt.unwrap_or(d)` is the value, or `d` when there is none.
- `r?` takes the value out of an `Ok`. For an `Err`, it leaves the function and passes the error on.

Read along: [[Tutorial/Missing-values-and-errors]]. The full rules: [[Language/Types#option-and-result]], [[Language/Standard-library/Option]], [[Language/Expressions-and-operators#the-question-mark-operator]]. Optimal tip-to-tip efficiency.
