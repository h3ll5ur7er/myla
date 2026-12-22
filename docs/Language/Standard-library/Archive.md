# std.archive

An archive packs many files into one. This module reads and writes `.tar`, and reads `.zip`.

```myla
import std.archive as archive

fun main() {
    let entries = [archive.dir("notes"), archive.file("notes/today.txt", "buy milk\n".bytes())]
    let packed = archive.tar_write(entries).expect("valid names")
    match archive.tar_read(packed) {
        Ok(found) => {
            for e in found { print(f"{e.name}: {e.data.len()} bytes") }
        }
        Err(e) => print(e)
    }
}
// output:
// notes: 0 bytes
// notes/today.txt: 9 bytes
```

[TOC]

## Unpack an archive

Read the bytes with `fs.read_bytes`, then:

| Function | Reads |
| --- | --- |
| `tar_read(b: [uint8]) -> Result<[Entry], ArchiveError>` | a `.tar` |
| `zip_read(b: [uint8], max_output: int = 2147483647) -> Result<[Entry], ArchiveError>` | a `.zip`; more than `max_output` bytes of content is an error |

Unpack a `.tar.gz` first with `compress.gunzip` ([[Language/Standard-library/Compress]]).

This writes the files of an archive into a folder:

```myla
import std.archive as archive
import std.fs as fs
import std.path as path
from std.archive import Entry, EntryKind, ArchiveError

fun unpack(entries: [Entry], folder: str) -> Result<int, ArchiveError> {
    var written = 0
    for e in entries {
        let target = archive.safe_path(folder, e.name)?
        if e.kind == EntryKind.File {
            fs.make_dir_all(path.parent(target).unwrap_or(".")).map_err((x) => ArchiveError.Io(x))?
            fs.write_bytes(target, e.data).map_err((x) => ArchiveError.Io(x))?
            written += 1
        }
    }
    return Ok(written)
}

fun main() {
    let good = [archive.file("notes/today.txt", "buy milk\n".bytes())]
    print(unpack(good, "out").unwrap_or(-1))
    print(fs.read_to_string("out/notes/today.txt").unwrap_or("").trim())
    let bad = [archive.file("../../etc/passwd", "gotcha".bytes())]
    if let Err(e) = unpack(bad, "out") { print(e) }
}
// output:
// 1
// buy milk
// entry name leaves the directory
```

**Never trust the names in an archive.** `../../etc/passwd` would write outside your folder. `safe_path` checks that:

| Function | Gives |
| --- | --- |
| `safe_path(dir: str, name: str) -> Result<str, ArchiveError>` | the path in the folder `dir`, or `UnsafeName` |
| `is_safe_name(name: str) -> bool` | whether a name stays inside: no `..`, no `/` or drive at the start |

A symbolic link in an archive can point outside too. Leave links out, as above, or check `e.link` with `is_safe_name`.

## Entries

An `Entry` is one file, folder or link in an archive. Make one with a function, then set other fields if you need them:

| Function | Makes |
| --- | --- |
| `file(name: str, data: [uint8]) -> Entry` | a file |
| `dir(name: str) -> Entry` | a folder |
| `symlink(name: str, target: str) -> Entry` | a symbolic link |

| Field | Is |
| --- | --- |
| `name: str` | the path in the archive, with `/` between its parts |
| `kind: EntryKind` | `File`, `Dir`, `Symlink`, `Hardlink`, or `Other(type)` for a device and the like |
| `data: [uint8]` | the content of a file |
| `link: str` | where a link leads |
| `mode: int32` | the permissions, such as `0o644` |
| `mtime: int64` | the last change, in seconds since 1970 |
| `uid`, `gid`, `uname`, `gname` | the owner, by number and by name; tar only |

## Write a tar

| Function | Does |
| --- | --- |
| `tar_write(entries: [Entry]) -> Result<[uint8], ArchiveError>` | the archive as bytes |
| `tar_writer<W: Write>(w: W) -> TarWriter<W>` | writes to a file or another stream, one entry at a time |

For a `.tar.gz`, compress the result: `compress.gzip(bytes)`. zip archives can't be written.

## Large archives, entry by entry

A reader or writer on a stream keeps only one entry in memory. This is how a `.tar.gz` is written and read without unpacking it first:

```myla
import std.archive as archive
import std.compress as compress
import std.fs as fs
from std.archive import ArchiveError
from std.fs import IoError

fun pack(path: str) -> Result<(), ArchiveError> {
    let out = fs.create(path).map_err((e) => ArchiveError.Io(e))?
    var tar = archive.tar_writer(compress.gzip_writer(out))
    for i in 1..4 {
        tar.add(archive.file(f"part{i}.txt", "text".repeat(i).bytes()))?
    }
    let gz = tar.finish()?
    var file = gz.finish().map_err((e) => ArchiveError.Io(e))?
    return file.close().map_err((e) => ArchiveError.Io(e))
}

fun main() {
    print(pack("parts.tar.gz").is_ok())
    let file = fs.open("parts.tar.gz").expect("open")
    for entry in archive.tar_reader(compress.gzip_reader(file)) {
        match entry {
            Ok(e) => print(f"{e.name} {e.data.len()}")
            Err(e) => print(e)
        }
    }
}
// output:
// true
// part1.txt 4
// part2.txt 8
// part3.txt 12
```

| Function or method | Does |
| --- | --- |
| `tar_reader<R: Read>(r: R) -> TarReader<R>` | reads a tar from a stream |
| `next()` | what the `for` loop calls: the next entry; after an error, no more |
| `add(e: Entry) -> Result<(), ArchiveError>` | on a `TarWriter`: writes an entry |
| `finish() -> Result<W, ArchiveError>` | writes the end and gives your stream back |

(`TarWriter.out` and `TarReader.data` are steps of these, which you don't need.)

### One file from a zip

A zip has a table of contents. Look there first and unpack only what you want:

| Function | Gives |
| --- | --- |
| `zip_list(b: [uint8]) -> Result<[ZipFile], ArchiveError>` | the table of contents |
| `zip_data(b: [uint8], f: ZipFile, max_output: int = 2147483647) -> Result<[uint8], ArchiveError>` | the content of one file |

A `ZipFile` has `name`, `kind`, `mode`, `mtime`, `size` (unpacked) and `csize` (packed), and the technical fields `method`, `flags`, `crc` and `offset`.

## Limits

- Tar: all common forms are read, with long names too. A file of 2 GiB or more is `TooLarge`.
- Zip: files that are stored or deflated, which is nearly all. Encrypted archives and those of the ZIP64 kind (over 4 GiB or 65,535 files) are errors.

## Errors

An `ArchiveError` can be printed and compared; `message()` says it in words.

| Error | Cause |
| --- | --- |
| `NotZip`, `BadHeader` | it isn't an archive of this kind, or it is damaged |
| `Truncated`, `ChecksumMismatch`, `LengthMismatch`, `Compress(CompressError)` | the archive is incomplete or damaged |
| `TooLarge` | more content than the limit |
| `UnsafeName` | from `safe_path`: the name leads outside |
| `BadName` | from writing: an empty name, or one with a zero byte |
| `Encrypted`, `Zip64`, `Unsupported(int32)` | a kind of zip that can't be read; the number is the compression method |
| `Io(IoError)` | reading or writing the stream failed |

## Pitfalls

- **Names in an archive can't be trusted.** Use `safe_path` before you write a file.
- **A small archive can unpack to a huge size.** Set a limit with `max_output`.
- **Folders have entries of their own** in some archives and not in others. Create the parent folder of each file, as above.
- **A `.tar.gz` isn't a tar**: `tar_read` gives `BadHeader`. Unpack the gzip first.

## See also

[[Language/Standard-library/Compress]], [[Language/Standard-library/Fs]].
