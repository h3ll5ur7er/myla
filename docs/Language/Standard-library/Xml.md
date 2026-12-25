# std.data.xml

Read and write XML, the format of many documents, feeds and office files. An XML text is a tree: an *element* such as `<book>` can have *attributes* and contain text and more elements.

```myla
import std.data.xml as xml

fun main() {
    let text = "<library><book id=\"1\">Dune</book><book id=\"2\">Solaris</book></library>"
    match xml.parse(text) {
        Ok(library) => {
            for book in library.find_all("book") {
                print(f"{book.attr("id").unwrap_or("?")}: {book.text()}")
            }
        }
        Err(e) => print(e)
    }
    if let Err(e) = xml.parse("<a><b></a>") { print(e) }
}
// output:
// 1: Dune
// 2: Solaris
// 1:7: an end tag that doesn't match the open element
```

[TOC]

## Read a document

| Function | Gives |
| --- | --- |
| `parse(text: str) -> Result<Element, XmlError>` | the outermost element |
| `parse_document(text: str) -> Result<Document, XmlError>` | everything, with what stands before and after that element |
| `parse_stream<R: Read>(r: R) -> Result<Document, XmlError>` | the same from an open file or another stream |

What you can ask an `Element`:

| Method or field | Gives |
| --- | --- |
| `name: str` | its name |
| `attr(name: str) -> Option<str>` | the value of an attribute |
| `text() -> str` | all text inside, that of inner elements too |
| `find(name: str) -> Option<Element>`, `find_all(name: str) -> [Element]` | the first child with this name; all of them |
| `elements() -> [Element]` | all child elements |
| `attrs: [(str, str)]`, `children: [Node]` | all attributes; everything inside, in order |

`find` looks at the direct children only. To go deeper, call it again:

```myla
import std.data.xml as xml

fun main() {
    let feed = xml.parse("<feed><entry><title>News</title></entry></feed>").expect("valid XML")
    if let Some(entry) = feed.find("entry") {
        if let Some(title) = entry.find("title") { print(title.text()) }
    }
}
// output:
// News
```

A `Node`, a piece of the content, is `Element(e)`, `Text(s)`, `Comment(s)`, or `Pi(target, data)` for an instruction such as `<?xml-stylesheet …?>`.

A `Document` has `root: Element`, `declaration` (an `Option<Declaration>` with `version`, `encoding` and `standalone`), `doctype`, and the nodes before and after the root in `prolog` and `epilog`.

## Write

Build elements with `element(name, attributes, children)` and turn them into text. Special characters are escaped for you:

```myla
import std.data.xml as xml
from std.data.xml import Node

fun main() {
    let to = xml.element("to", [], [Node.Text("Ada & Alan")])
    let note = xml.element("note", [("id", "7")], [Node.Element(to), Node.Comment(" draft ")])
    print(xml.to_string(note))
    print(xml.pretty(note))
}
// output:
// <note id="7"><to>Ada &amp; Alan</to><!-- draft --></note>
// <note id="7">
//   <to>Ada &amp; Alan</to>
//   <!-- draft -->
// </note>
```

| Function | Gives |
| --- | --- |
| `element(name: str, attrs: [(str, str)], children: [Node]) -> Element` | an element |
| `to_string(e: Element) -> str` | its text on one line |
| `pretty(e: Element, indent: int = 2) -> str` | its text with line breaks; elements that contain text stay on one line |
| `escape_text(s: str) -> str`, `escape_attr(s: str) -> str` | a text ready to stand between tags; in an attribute's quotes |

The writer adds no `<?xml …?>` line; put it in front if you need it. Names and comments are written as they are, so a `--` in a comment gives a text that can't be read again.

## Large documents, piece by piece

A reader gives one *event* after another, without building a tree. Use it for documents that are too large for the memory:

```myla
import std.data.xml as xml
from std.data.xml import Event

fun main() {
    for event in xml.reader("<list><item>one</item><item>two</item></list>") {
        match event {
            Ok(Event.Start(name, attributes)) => print(f"<{name}>")
            Ok(Event.Text(text)) => print(text)
            Ok(_) => {}
            Err(e) => print(e)
        }
    }
}
// output:
// <list>
// <item>
// one
// <item>
// two
```

| Function or method | Does |
| --- | --- |
| `reader(text: str) -> XmlReader` | reads from a text |
| `stream_reader<R: Read>(r: R) -> XmlStreamReader<R>` | reads from a stream, such as a file |
| `next()` | what the `for` loop calls |
| `read_event() -> Result<Event, XmlError>` | the next event without a loop; `Eof` at the end |
| `io_error() -> Option<IoError>` | for a stream: what went wrong, after the error `Io` |

| Event | Is |
| --- | --- |
| `Start(name, attributes)`, `End(name)` | a tag; `<a/>` gives both |
| `Text(s)`, `CData(s)` | text; text from a `<![CDATA[…]]>` part. Long text from a stream may come in several events |
| `Comment(s)`, `Pi(target, data)` | a comment, an instruction |
| `Declaration(d)`, `Doctype(s)` | the `<?xml …?>` line, the `<!DOCTYPE …>` |
| `Eof` | the end |

(`XmlReader` also has `text` and `doctype`, steps of `read_event` that you don't need.)

## What is read

- XML 1.0 in UTF-8. A declaration may also name US-ASCII or ISO-8859-1; other encodings are an error.
- Line breaks become `\n`, and a line break or tab inside an attribute becomes a space.
- `&lt;`, `&gt;`, `&amp;`, `&quot;`, `&apos;` and numbers such as `&#8364;` are replaced. A DOCTYPE is skipped, so names defined there are unknown.
- A name with a prefix, `svg:rect`, is one name. The module doesn't look up what the prefix stands for.

## Errors

An `XmlError` has a `kind`, a `line` and a `col`, both counted from 1. Printing it shows them; `message()` gives only the words.

| Kind (`XmlErrorKind`) | Cause |
| --- | --- |
| `MismatchedTag` | an end tag that doesn't fit |
| `UnexpectedEnd` | the text stops too early, often a missing end tag |
| `Expected(str)`, `InvalidName` | something else should stand here: a quote, a `>`, a name |
| `UndefinedEntity`, `InvalidReference` | an unknown name such as `&nbsp;`; a `&` that should be `&amp;` |
| `LtInAttribute`, `InvalidComment`, `CDataEndInText` | a `<` in an attribute, `--` in a comment, `]]>` in text |
| `DuplicateAttribute` | an attribute twice |
| `NoRoot`, `MultipleRoots`, `TextOutsideRoot`, `MisplacedMarkup` | no outermost element, more than one, or something beside it |
| `MisplacedDeclaration`, `InvalidDeclaration`, `UnsupportedEncoding` | a problem with the `<?xml …?>` line |
| `InvalidChar` | a character XML forbids, or text that isn't UTF-8 |
| `Io` | the stream failed |

## Pitfalls

- **Spaces and line breaks between elements** are text nodes in `children`. Use `elements()`, or skip those that are blank.
- **HTML isn't XML**: `<br>` without an end is an error.
- **Build text with the writer**, not by joining strings: it turns `<` and `&` into `&lt;` and `&amp;`.
- **`&nbsp;` and other named entities** of HTML are unknown. Write `&#160;`.

## See also

[[Language/Standard-library/Json]], [[Language/Standard-library/Yaml]].
