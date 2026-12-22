# std.archive

An archive packs many files into one. This module reads and writes `.tar`, and reads `.zip`. A `.tar.gz` is a tar inside gzip: unpack it with [[Language/Standard-library/Compress]] first.

```myla
import std.archive as archive
import std.compress as compress
import std.encoding as encoding
import std.bytes as bytes
import std.io as io

fun main() {
    var notes = archive.file("notes/today.txt", bytes.from_str("buy milk\n"))
    notes.mtime = 1700000000
    let entries = [archive.dir("notes"), notes, archive.symlink("latest", "notes/today.txt")]
    let tar = archive.tar_write(entries).unwrap_or([])
    print(f"{tar.len()} bytes of tar")

    // gzipped, then read back as a stream, as a .tar.gz is read
    var r = archive.tar_reader(compress.gzip_reader(io.from_bytes(compress.gzip(tar))))
    while let Some(got) = r.next() {
        match got {
            Ok(e) => print(f"{e.name}: {e.data.len()} bytes, mode {e.mode:o}")
            Err(e) => print(f"error: {e}")
        }
    }

    // a zip archive Python's zipfile wrote, with a.txt stored in it
    let z = encoding.hex_decode("504b03041400000000000000215286a61036050000000500000005000000612e74787468656c6c6f504b010214031400000000000000215286a610360500000005000000050000000000000000000000a48100000000612e747874504b0506000000000100010033000000280000000000").unwrap_or([])
    match archive.zip_read(z) {
        Ok(files) => {
            for f in files { print(f"{f.name}: {bytes.to_str(f.data)}") }
        }
        Err(e) => print(f"error: {e}")
    }

    // where an entry may be extracted
    for name in ["notes/today.txt", "../../etc/passwd", "C:\\boot.ini"] {
        let p = archive.safe_path("out", name)
        match p {
            Ok(path) => print(f"{name} -> {path}")
            Err(e) => print(f"{name}: {e}")
        }
    }
}
// output:
// 3072 bytes of tar
// notes: 0 bytes, mode 755
// notes/today.txt: 9 bytes, mode 644
// latest: 0 bytes, mode 777
// a.txt: hello
// notes/today.txt -> out/notes/today.txt
// ../../etc/passwd: entry name leaves the directory
// C:\boot.ini: entry name leaves the directory
```

## Entries

An `Entry` is one member of an archive, tar's or zip's. Its fields are public: make one with `file`, `dir` or `symlink`, then set the others.

| Field | What it is |
| --- | --- |
| `name: str` | The path inside the archive, its parts split by `/` whatever the system, without a `/` at its end for a directory |
| `kind: EntryKind` | `File`, `Dir`, `Symlink`, `Hardlink`, or `Other(flag)`: another tar type by its typeflag, a device (`3`, `4`), a FIFO (`6`), GNU's sparse files (`S`) |
| `mode: int32` | The permission bits, `0o644` |
| `mtime: int64` | The modification time, seconds since 1970 (UTC) |
| `uid`, `gid: int64`; `uname`, `gname: str` | The owner (tar; 0 and empty in zip). An `int64`, as a tar id may be 2^31 or more (`4294967294`, `nobody` on some systems) |
| `link: str` | A link's target |
| `data: [uint8]` | A file's bytes (empty for the other kinds) |

| Function | Result |
| --- | --- |
| `file(name: str, data: [uint8]) -> Entry` | A file, mode `0o644`, time 0, owner 0 |
| `dir(name: str) -> Entry` | A directory, mode `0o755` |
| `symlink(name: str, target: str) -> Entry` | A symbolic link, mode `0o777` |

`Entry` and `EntryKind` are `Eq` (derived).

## tar

| Item | What it is |
| --- | --- |
| `tar_read(b: [uint8]) -> Result<[Entry], ArchiveError>` | Every entry of the archive `b` |
| `tar_reader<R: Read>(r: R) -> TarReader<R>` | The entries of the archive the stream `r` reads, one at a time: `Iterator<Result<Entry, ArchiveError>>`, an error once, then the end. A `.tar.gz` is `tar_reader(compress.gzip_reader(f))` |
| `tar_write(entries: [Entry]) -> Result<[uint8], ArchiveError>` | The archive of `entries`, in their order |
| `tar_writer<W: Write>(w: W) -> TarWriter<W>` | A writer of an archive to the stream `w`: `t.add(e) -> Result<(), ArchiveError>` writes an entry, `t.finish() -> Result<W, ArchiveError>` the end of the archive, and gives back `w`, flushed. A `.tar.gz` is `tar_writer(compress.gzip_writer(f, 9))`, then `finish` both |

Writing is POSIX's ustar, as `tar --format=pax` and Python's `tarfile` write it. A directory's name gets its `/`. The archive ends with two zero blocks; it isn't padded to tar's records of 10240 bytes, which no reader needs. A name that is empty or holds a NUL byte, or a link that holds one, is `BadName`.

Reading takes what GNU tar and Python write: ustar and its prefix, pax headers (`x`, and the global `g`, whose records hold for every entry after it), GNU's long names and links (`L`, `K`: `tar --format=gnu`, GNU tar's default) and its base-256 numbers, and the old v7 headers (a file whose name ends with `/` is a directory). A header's checksum is checked, unsigned or signed as old tars summed it, and its number fields (mode, owner, size, time) must be numbers, octal or base 256, in every header, a pax header's and a long name's too, as Python's `tarfile` and GNU tar have them. A pax `size` is the data's length; `mtime` keeps the whole seconds; `size`, `uid` and `gid` are integers. A number that doesn't fit an `int64`, in a header or a pax record (`mtime=99999999999999999999999999`), is `BadHeader`, as GNU tar refuses it (Python's `tarfile` reads a pax time as a float, and a pax number that isn't one as 0). Only files and the types tar doesn't know have data, as in Python's `tarfile`. A pax header or a long name must have an entry after it, and a pax record a key (`7 =abc` is `BadHeader`). An entry of 2^31 bytes or more, up to ustar's 8 GiB - 1, is `TooLarge`: its data would be a list, which holds fewer bytes (it was `BadHeader`). The archive ends at a zero block or at the end of the input after a whole entry, whose padding may be missing.

## zip

| Item | What it is |
| --- | --- |
| `zip_read(b: [uint8], max_output: int = 0x7FFFFFFF) -> Result<[Entry], ArchiveError>` | Every entry of the archive `b` with its data; a symbolic link's target is its `link`. Entries whose sizes add up to more than `max_output` bytes are `TooLarge`, before any data is read, and each is decompressed as `zip_data` does, so the entries take no more memory than `max_output`: a caller that reads an archive it was sent passes the most it will take, as for `compress.gunzip`. A `max_output` below 0 is a runtime error |
| `zip_list(b: [uint8]) -> Result<[ZipFile], ArchiveError>` | The central directory: each entry's `name`, `kind`, `mode`, `mtime`, `method` (0 stored, 8 deflate), `flags`, `crc`, `size`, `csize` (compressed) and `offset` (of its local header), without reading its data |
| `zip_data(b: [uint8], f: ZipFile, max_output: int = 0x7FFFFFFF) -> Result<[uint8], ArchiveError>` | The data of one entry, decompressed, its length and CRC-32 checked. An entry whose `size` is more than `max_output` is `TooLarge`, before its data is read; a deflate entry is decompressed up to its `size` and no further (more data is `LengthMismatch`), so no entry takes more memory than its directory says. A `max_output` below 0 is a runtime error |

A zip archive is read from its end: the end of the central directory (after a comment of up to 65535 bytes), then the directory, then each entry's local header and data. Bytes before the archive, as a self-extracting program has, are allowed: the offsets move with them. A deflate entry must be one whole DEFLATE stream (Python's `zipfile` takes one that stops short of its end, if the CRC is right). An entry made on Unix has its mode and kind (a directory, a symbolic link) from the high bits of its external attributes; another one is a directory if its name ends with `/`. The time is an extended-timestamp field's (0x5455, which `zip` writes) if there is one, else the MS-DOS time, which is local time, taken as UTC. A name is its bytes, UTF-8 or not. ZIP64 archives, encrypted entries and methods other than stored and deflate are errors; writing zip isn't there yet. A number of the directory that points outside the archive, whatever its size, is an error (`BadHeader`, `Truncated`), never an overflow.

## Extracting

Extracting is the caller's work, through std.path and std.fs, because only the caller knows where and how. Names come from the archive, so a name may try to leave the directory: `../../etc/passwd`, `/etc/passwd`, or on Windows `C:\boot.ini` and `..\x`.

| Function | Result |
| --- | --- |
| `is_safe_name(name: str) -> bool` | Whether `name` stays under a directory it is joined to: it isn't empty and holds no NUL byte, doesn't start at a root (`/`, `\`) or with a drive (`C:`), and no part of it is `..`; both `/` and `\` split it into parts, as Windows reads a path |
| `safe_path(dir: str, name: str) -> Result<str, ArchiveError>` | `path.join(dir, name)` if the name is safe, else `UnsafeName` |

A symbolic link can still point outside: check its `link` with `is_safe_name` too, or don't make links.

## Errors

`ArchiveError` is a bare enum, with `message()`, `Format` and `Eq` (two errors are equal when their messages are).

| Variant | Meaning |
| --- | --- |
| `Truncated` | The archive ends inside a header or an entry's data |
| `BadHeader` | A tar header whose checksum is wrong or whose numbers aren't numbers, a pax record that isn't one, a number past `int64`; a zip record without its signature, or whose lengths point outside the archive |
| `BadName` | An entry to write whose name is empty or holds a NUL byte, or whose link holds one |
| `NotZip` | No end of a central directory |
| `Zip64` | A ZIP64 archive (more than 65535 entries, or past 4 GiB) |
| `Encrypted` | An encrypted zip entry |
| `Unsupported(method)` | A zip entry compressed by another method than stored and deflate |
| `ChecksumMismatch` | A zip entry's CRC-32 isn't its data's |
| `LengthMismatch` | A zip entry's data isn't as long as its directory says |
| `Compress(CompressError)` | A zip entry's DEFLATE data that doesn't decompress |
| `TooLarge` | `zip_data`: an entry longer than its `max_output`; `zip_read`: entries together longer than its `max_output`; tar: an entry of 2^31 bytes or more, which a list can't hold |
| `UnsafeName` | `safe_path`: a name that would leave the directory |
| `Io(IoError)` | The stream failed |

## Pitfalls

- **Names in an archive can't be trusted.** `../../etc/passwd` would write outside your folder. Use `safe_name` ([Extracting](#extracting)) before you write a file.
- **A small archive can unpack to a huge size.** Set a limit with `max_output`.
- **zip can only be read**, not written.
- **Folders have entries of their own** in many archives, and in others not: create the parent folder of each file.

## See also

[[Language/Standard-library/Compress]], [[Language/Standard-library/Fs]].
