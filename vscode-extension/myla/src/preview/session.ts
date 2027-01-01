// One preview panel's processes: check, build and start, swap at the first
// frame, errors over the last picture, the end. Needs node but not VS Code.
//
//   idle ─► checking ─► building ─► starting ─► showing
//              │            │           │          │ (save: back to checking,
//              ▼            ▼           ▼          ▼  the old process showing)
//            error ◄────────┴───────────┴──────────┘
//   any ─► stopped (dispose)
//
// The picture never goes blank: while a new process checks, builds and
// starts, the old one keeps running and showing; at the new one's first
// frame the old one gets `quit` (and is killed if it lingers). An error (the
// check's diagnostics, a failed build, a runtime `error`, a crash) is shown
// over the last picture, dimmed.
import * as path from "node:path";
import { parseDiagnostics } from "../build.ts";
import type { Toolchain, ToolMissing } from "../toolchain.ts";
import { PreviewClient, previewCommand, runToEnd, spawnProcess, type Exit, type Spawn } from "./client.ts";
import type { PreviewError, SessionStatus, Size, StateKind } from "./messages.ts";
import { cssCursor, parsePreviewList, PROTOCOL_VERSION, type PreviewInfo, type FrameMessage, type FromProcess, type HelloMessage, type InputMessage, type ThemeName } from "./protocol.ts";

export type { PreviewError, SessionStatus, Size, StateKind } from "./messages.ts";

export interface SessionListener {
  state?(s: SessionStatus): void;
  /** The shown process's hello: the file's previews, the one showing. */
  hello?(h: HelloMessage["hello"]): void;
  frame?(f: FrameMessage["frame"]): void;
  tree?(t: unknown): void;
  /** The pointer's shape over the picture, as CSS names it. */
  cursor?(css: string): void;
  /** The program shown copied `text`. */
  copied?(text: string): void;
  /** A line for the output channel. */
  log?(line: string): void;
}


export interface SessionOptions {
  file: string;
  /** The preview to serve (`--only`); the process's first otherwise. */
  preview?: string;
  theme: ThemeName;
  /** In points; undefined: the preview's own. */
  size?: Size;
  scale: number;
  /** The locale its texts are in; "" or undefined: their own. */
  locale?: string;
  /** The text a paste in the program takes; without it, the program has a clipboard of its own. */
  readClipboard?(): Promise<string>;
  resolveCli(): Toolchain | ToolMissing;
  /** `--font` for the preview (`myla.preview.font`). */
  font?: string;
  /** `--stdlib` for the check and the preview. */
  stdlib?: string;
  spawn?: Spawn;
  /** Saves closer together than this rebuild once. */
  debounceMs?: number;
  /** How long a process has to end after `quit` before it is killed. */
  quitGraceMs?: number;
}

/** A size when neither the panel nor the preview names one. */
export const DEFAULT_SIZE: Size = { width: 400, height: 300 };

interface Running {
  client: PreviewClient;
  gen: number;
  hello?: HelloMessage["hello"];
  shown: boolean;
  /** A size was sent as it started. */
  sized?: boolean;
  error?: PreviewError;
  /** Ended on purpose: its exit is no error. */
  ending: boolean;
}

/** The place `--> file:line:col` in a process's output (a panic's). */
function placeIn(text: string, cwd: string): { file: string; line: number } | undefined {
  const m = /-->\s*(.+?):(\d+)(?::\d+)?\s*$/m.exec(text);
  if (!m) return undefined;
  return { file: path.isAbsolute(m[1]) ? m[1] : path.resolve(cwd, m[1]), line: Number(m[2]) };
}

/** The last lines of a process's standard error, for a message. */
function lastLines(text: string, n = 12): string {
  return text.trimEnd().split(/\r?\n/).slice(-n).join("\n");
}

export class PreviewSession {
  private readonly opts: SessionOptions;
  private readonly listener: SessionListener;
  private readonly spawn: Spawn;
  private readonly cwd: string;
  private gen = 0;
  private current: Running | undefined;
  private pending: Running | undefined;
  private check: { cancel(): void; pid?: number; done: Promise<unknown> } | undefined;
  private debounce: ReturnType<typeof setTimeout> | undefined;
  private ending: Promise<unknown>[] = [];
  /** The last `--list`'s previews. */
  private listed: PreviewInfo[] | undefined;
  private statusValue: SessionStatus = { kind: "idle", hasPicture: false };

  constructor(opts: SessionOptions, listener: SessionListener) {
    this.opts = { ...opts };
    this.listener = listener;
    this.spawn = opts.spawn ?? spawnProcess;
    this.cwd = path.dirname(opts.file);
  }

  get status(): SessionStatus {
    return this.statusValue;
  }

  get file(): string {
    return this.opts.file;
  }

  get preview(): string | undefined {
    return this.opts.preview;
  }

  get theme(): ThemeName {
    return this.opts.theme;
  }

  get scale(): number {
    return this.opts.scale;
  }

  get size(): Size | undefined {
    return this.opts.size;
  }

  /** The hello of the process showing. */
  get hello(): HelloMessage["hello"] | undefined {
    return this.current?.hello;
  }

  /** The pids of the processes still running (the tests check none is left). */
  pids(): number[] {
    const processes = [this.current, this.pending]
      .filter((r): r is Running => !!r && !r.client.exited)
      .map((r) => r.client.pid);
    return [...processes, this.check?.pid].filter((p): p is number => p !== undefined);
  }

  private set(kind: StateKind, error?: PreviewError): void {
    this.statusValue = { kind, hasPicture: this.statusValue.hasPicture, ...(error ? { error } : {}) };
    this.listener.state?.(this.statusValue);
  }

  /** Checks, builds and starts now. */
  start(): void {
    void this.rebuild();
  }

  /** A save: rebuilds once saves have stopped for `debounceMs`. */
  saved(): void {
    if (this.statusValue.kind === "stopped") return;
    if (this.debounce) clearTimeout(this.debounce);
    this.debounce = setTimeout(() => {
      this.debounce = undefined;
      void this.rebuild();
    }, this.opts.debounceMs ?? 300);
  }

  /** Shows another preview of the file: a new process with `--only name`. */
  select(name: string): void {
    this.opts.preview = name;
    void this.rebuild();
  }

  /** Checks, builds and starts a new process; the old one shows until the new one's first frame. */
  async rebuild(): Promise<void> {
    if (this.statusValue.kind === "stopped") return;
    const gen = ++this.gen;
    this.check?.cancel();
    this.check = undefined;
    if (this.pending) this.endProcess(this.pending);
    this.pending = undefined;
    const cli = this.opts.resolveCli();
    if ("missing" in cli) {
      this.set("error", { message: cli.missing });
      return;
    }
    // the check: `myla preview --list` parses and checks the file, builds
    // nothing, prints `myla check`'s errors, and gives the previews' sizes,
    // so the first frame is painted at the right size and scale
    this.set("checking");
    const run = runToEnd(previewCommand(cli, this.opts.file, { list: true }, { stdlib: this.opts.stdlib }), this.cwd, this.spawn);
    this.check = run;
    const ran = await run.done;
    if (gen !== this.gen) return;
    this.check = undefined;
    if (ran.spawnError) {
      this.set("error", { message: `${cli.command}: ${ran.spawnError}` });
      return;
    }
    if (ran.code !== 0) {
      this.set("error", this.compileError(`${ran.stdout}${ran.stderr}`, "The check failed"));
      return;
    }
    const listed = parsePreviewList(ran.stdout);
    if (!("invalid" in listed)) this.listed = listed;
    this.set("building");
    this.startProcess(cli, gen);
  }

  private compileError(output: string, fallback: string): PreviewError {
    const errors = parseDiagnostics(output, this.cwd).filter((d) => d.severity === "error");
    const first = errors[0];
    if (!first) return { message: lastLines(output, 3) || fallback, detail: output };
    const more = errors.length > 1 ? ` (and ${errors.length - 1} more)` : "";
    return { message: `${first.message}${more}`, file: first.file, line: first.line, detail: output };
  }

  private startProcess(cli: Toolchain, gen: number): void {
    const command = previewCommand(cli, this.opts.file, { only: this.opts.preview }, { stdlib: this.opts.stdlib, font: this.opts.font });
    this.listener.log?.(`${command.command} ${command.args.join(" ")}`);
    const child = this.spawn(command.command, command.args, { cwd: this.cwd });
    const r: Running = { gen, shown: false, ending: false, client: undefined as unknown as PreviewClient };
    r.client = new PreviewClient(child, {
      message: (m) => this.onMessage(r, m),
      invalid: (i) => this.listener.log?.(`preview: ${i.invalid}: ${i.line}`),
      exit: (e) => this.onExit(r, e),
    });
    this.pending = r;
    // read before the first frame, so it is painted with them
    r.client.send({ theme: this.opts.theme });
    if (this.opts.locale) r.client.send({ locale: this.opts.locale });
    if (this.opts.readClipboard) r.client.send({ bridge: "clipboard" });
    const size = this.opts.size ?? this.ownSize() ?? (this.listed ? DEFAULT_SIZE : undefined);
    if (size) r.client.send({ resize: { ...size, scale: this.opts.scale } });
    r.sized = !!size;
  }

  /** The previews of the file: the last listing's, else a hello's. */
  get previews(): PreviewInfo[] {
    return this.listed ?? this.current?.hello?.previews ?? this.pending?.hello?.previews ?? [];
  }

  /** The size `#preview(width:, height:)` names, if it does. */
  private ownSize(previews: PreviewInfo[] = this.previews): Size | undefined {
    const name = this.opts.preview ?? previews[0]?.name;
    const p = previews.find((q) => q.name === name);
    return p && p.width > 0 && p.height > 0 ? { width: p.width, height: p.height } : undefined;
  }

  /** The preview's own size (`#preview(width:, height:)`), else the default. */
  previewSize(): Size {
    return this.ownSize() ?? DEFAULT_SIZE;
  }

  /** The size the panel shows: its own, the preview's, else the default. */
  effectiveSize(): Size {
    return this.opts.size ?? this.previewSize();
  }

  private onMessage(r: Running, m: FromProcess): void {
    if ("hello" in m) {
      r.hello = m.hello;
      if (m.hello.protocol !== PROTOCOL_VERSION) {
        r.error = { message: `The preview process speaks protocol ${m.hello.protocol}; this extension speaks ${PROTOCOL_VERSION}. Update the extension or the myla CLI.` };
        if (r === this.pending && r.gen === this.gen) this.set("error", r.error);
        this.endProcess(r);
        return;
      }
      if (!this.opts.preview) this.opts.preview = m.hello.showing;
      // no listing gave the size when it started: the preview's own (or
      // the default) at the panel's scale now
      if (!r.sized) r.client.send({ resize: { ...(this.ownSize(m.hello.previews) ?? DEFAULT_SIZE), scale: this.opts.scale } });
      if (r === this.pending && r.gen === this.gen) this.set("starting");
      return;
    }
    if ("frame" in m) {
      if (r === this.pending && !r.shown) this.swap(r);
      if (r === this.current) {
        this.statusValue.hasPicture = true;
        this.listener.frame?.(m.frame);
      }
      return;
    }
    if ("error" in m) {
      const file = m.error.file && !path.isAbsolute(m.error.file) ? path.resolve(this.cwd, m.error.file) : m.error.file;
      r.error = { message: m.error.message, ...(file ? { file } : {}), ...(m.error.line ? { line: m.error.line } : {}) };
      if ((r === this.current && !this.pending) || (r === this.pending && r.gen === this.gen)) this.set("error", r.error);
      return;
    }
    if (r !== this.current) return;
    if ("cursor" in m) this.listener.cursor?.(cssCursor(m.cursor));
    else if ("clipboard" in m) this.listener.copied?.(m.clipboard);
    else if ("paste" in m) void this.answerPaste(r);
    else this.listener.tree?.(m.tree);
  }

  /** The program waits for the text: it is always answered, "" when there is none to read. */
  private async answerPaste(r: Running): Promise<void> {
    const text = await this.opts.readClipboard?.().catch(() => "");
    r.client.send({ clipboard: text ?? "" });
  }

  /** The new process's first frame: it shows, the old one ends. */
  private swap(r: Running): void {
    const old = this.current;
    this.current = r;
    this.pending = undefined;
    r.shown = true;
    this.statusValue.hasPicture = true;
    if (r.hello) this.listener.hello?.(r.hello);
    this.listener.cursor?.("default"); // the new program's, until it says another
    if (old) this.endProcess(old);
    this.set("showing");
  }

  private onExit(r: Running, e: Exit): void {
    if (r.ending) return;
    const output = r.client.stderr;
    let error: PreviewError;
    if (r.error) error = r.error;
    else if (e.spawnError) error = { message: `myla preview: ${e.spawnError}` };
    else if (!r.hello) error = this.compileError(output, `myla preview ended (${e.signal ?? e.code}) before it started`);
    else {
      const how = e.signal ? `was killed (${e.signal})` : `ended with ${e.code}`;
      const tail = lastLines(output);
      const place = placeIn(output, this.cwd);
      error = { message: `The preview ${how}${tail ? `: ${tail.split("\n")[0]}` : ""}`, ...(place ?? {}), ...(tail ? { detail: tail } : {}) };
    }
    if (r === this.pending) {
      this.pending = undefined;
      if (r.gen === this.gen) this.set("error", error);
    } else if (r === this.current) {
      this.current = undefined;
      // a crash while a new one builds is that one's business
      if (!this.pending) this.set("error", error);
    }
  }

  private endProcess(r: Running): void {
    r.ending = true;
    const done = r.client.end(this.opts.quitGraceMs ?? 1000);
    this.ending.push(done);
    void done.then(() => {
      this.ending = this.ending.filter((p) => p !== done);
    });
  }

  /** Forwards the canvas's input to the process showing. */
  input(m: InputMessage): void {
    if (this.current && this.statusValue.kind !== "error") this.current.client.send(m);
  }

  setTheme(theme: ThemeName): void {
    this.opts.theme = theme;
    this.current?.client.send({ theme });
    this.pending?.client.send({ theme });
  }

  setLocale(locale: string): void {
    this.opts.locale = locale;
    this.current?.client.send({ locale });
    this.pending?.client.send({ locale });
  }

  /** A size in points (undefined: the preview's own) and a scale. */
  setSize(size: Size | undefined, scale: number): void {
    this.opts.size = size;
    this.opts.scale = scale;
    for (const r of [this.current, this.pending]) r?.client.send({ resize: { ...this.effectiveSize(), scale } });
  }

  /** Asks the process showing for a whole frame (the panel's page was made again). */
  refresh(): void {
    this.current?.client.send({ redraw: true });
  }

  requestTree(): void {
    this.current?.client.send({ tree: true });
  }

  /** Ends everything: the check, the processes, the debounce. Resolves when every process has exited. */
  async dispose(): Promise<void> {
    if (this.debounce) clearTimeout(this.debounce);
    this.debounce = undefined;
    this.gen++;
    if (this.check) {
      this.check.cancel();
      this.ending.push(this.check.done);
    }
    this.check = undefined;
    for (const r of [this.pending, this.current]) if (r) this.endProcess(r);
    this.pending = undefined;
    this.current = undefined;
    this.set("stopped");
    await Promise.all(this.ending);
  }
}
