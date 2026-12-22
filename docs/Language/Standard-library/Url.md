# std.url

Take web addresses apart, put them together, and encode text so that it can stand in one.

```myla
import std.url as url

fun main() {
    let u = url.parse("https://example.com:8443/docs/a%20b?q=red+shoes&page=2#top").expect("an address")
    print(u.scheme)
    print(u.host.unwrap_or(""))
    print(u.port.unwrap_or(443))
    print(url.percent_decode(u.path).unwrap_or(""))
    for (name, value) in url.query_decode(u.query.unwrap_or("")).unwrap_or([]) {
        print(f"{name}: {value}")
    }
}
// output:
// https
// example.com
// 8443
// /docs/a b
// q: red shoes
// page: 2
```

[TOC]

## Encode and decode

An address may contain only a few characters. Others are written as `%` and two digits: a space is `%20`.

```myla
import std.url as url

fun main() {
    let query = url.query_encode([("name", "Ada Lovelace"), ("formula", "1&2")])
    print("https://example.com/search?" + query)
    print("https://example.com/files/" + url.percent_encode("my notes.txt"))
}
// output:
// https://example.com/search?name=Ada+Lovelace&formula=1%262
// https://example.com/files/my%20notes.txt
```

| Function | Gives |
| --- | --- |
| `query_encode(pairs: [(str, str)]) -> str` | the part behind the `?`, `name=value&…` |
| `query_decode(s: str) -> Result<[(str, str)], UrlError>` | the pairs in such a text; a name without `=` has the value `""` |
| `percent_encode(s: str, safe: str = "") -> str` | the text with everything encoded except letters, digits, `-`, `.`, `_`, `~` and the characters in `safe` |
| `percent_decode(s: str) -> Result<str, UrlError>` | the text with every `%XX` decoded |

To encode a whole path and keep its slashes: `percent_encode(path, "/")`.

## Take apart and put together

`parse(s: str) -> Result<Url, UrlError>` splits an address into the fields of a `Url`. `to_str()` puts them together again.

| Field | For `https://ada@example.com:8443/docs?q=1#top` |
| --- | --- |
| `scheme: str` | `https` |
| `user_info: Option<str>` | `Some("ada")` |
| `host: Option<str>` | `Some("example.com")` |
| `port: Option<int>` | `Some(8443)`; `None` when the address names none |
| `path: str` | `/docs` |
| `query: Option<str>` | `Some("q=1")` |
| `fragment: Option<str>` | `Some("top")` |

```myla
import std.url as url

fun main() {
    var u = url.parse("http://example.com/shop?page=1").expect("an address")
    u.scheme = "https"
    u.query = Some(url.query_encode([("page", "2")]))
    print(u.to_str())
}
// output:
// https://example.com/shop?page=2
```

- The parts stay encoded and in the letter case they were written in.
- Other kinds of addresses parse too: `mailto:ada@example.com` has a `path` and no `host`. A partial address such as `../page?x` has the scheme `""`.
- An IPv6 host stands in brackets in the address and without them in `host`.
- `Url`s can be compared and used as map keys. `HTTP://a/` and `http://a/` count as different.

## Follow a link

A link in a page is often only a part of an address. `resolve` completes it with the address of the page:

```myla
import std.url as url

fun main() {
    let page = "http://example.com/docs/guide.html"
    for link in ["images/a.png", "../index.html", "/about", "?print=1", "https://other.org/"] {
        print(url.resolve(page, link).unwrap_or("not an address"))
    }
}
// output:
// http://example.com/docs/images/a.png
// http://example.com/index.html
// http://example.com/about
// http://example.com/docs/guide.html?print=1
// https://other.org/
```

| Function | Gives |
| --- | --- |
| `resolve(base: str, reference: str) -> Result<str, UrlError>` | where the link `reference` on the page `base` leads |
| `resolve(r: Url) -> Url` on a `Url` | the same for parsed addresses |

## Errors

A `UrlError` holds the position of the problem, in bytes. Printing it (or `message()`) says it in words: `a byte not allowed there at byte 10`.

| Error | Cause |
| --- | --- |
| `BadChar(int)` | a character that must be encoded, such as a space |
| `BadPercent(int)` | a `%` without two digits behind it |
| `BadScheme(int)` | something other than a name before the first `:` |
| `BadHost(int)` | a wrong host in brackets |
| `BadPort(int)` | a port that isn't a number up to 65535, or starts with 0 |

## Pitfalls

- **Building a query by hand**, `"?q=" + text`, breaks on spaces and `&`. Use `query_encode`.
- **`parse` doesn't decode.** `path` may contain `%20`: call `percent_decode`.
- **`+` means a space only in a query**: `query_decode` knows, `percent_decode` doesn't.
- **`example.com/page` without `https://`** is read as a path, not as a host.

## See also

[[Language/Standard-library/Http]], [[Language/Standard-library/Encoding]].
