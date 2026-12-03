// The preview process's side of the extension: its lines, its messages, its
// end. Needs node but not VS Code, so node runs its tests directly.
import { spawn as nodeSpawn } from "node:child_process";
import { encode, parseMessage, parsePreviewList, type FromProcess, type Invalid, type PreviewInfo, type ToProcess } from "./protocol.ts";
import type { Toolchain } from "../toolchain.ts";

/**
 * Splits a byte stream into lines without their ends (`\n`, `\r\n`). Chunks
 * are kept as they come and joined once a line is whole, so a megabyte frame
 * that arrives in 64 KiB pieces costs one join, not a quadratic string.
 */
export class LineSplitter {
  private pending: Buffer[] = [];
  private readonly onLine: (line: string) => void;

  constructor(onLine: (line: string) => void) {
    this.onLine = onLine;
  }

  push(chunk: Buffer | string): void {
    let data = typeof chunk === "string" ? Buffer.from(chunk, "utf8") : chunk;
    let at = data.indexOf(10);
    while (at >= 0) {
      const head = data.subarray(0, at);
      const whole = this.pending.length ? Buffer.concat([...this.pending, head]) : head;
      this.pending = [];
      const end = whole.length > 0 && whole[whole.length - 1] === 13 ? whole.length - 1 : whole.length;
      this.onLine(whole.toString("utf8", 0, end));
      data = data.subarray(at + 1);
      at = data.indexOf(10);
    }
    if (data.length) this.pending.push(data);
  }

  /** What is left after the stream ended: a last line without its end. */
  end(): void {
    if (!this.pending.length) return;
    const rest = Buffer.concat(this.pending).toString("utf8");
    this.pending = [];
    if (rest.trim()) this.onLine(rest);
  }
}

/** What a child process gives the client: node's `ChildProcess` and the tests' fakes alike. */
export interface ChildLike {
  pid?: number;
  stdin: NodeJS.WritableStream | null;
  stdout: NodeJS.ReadableStream | null;
  stderr: NodeJS.ReadableStream | null;
  exitCode: number | null;
  signalCode: NodeJS.Signals | null;
  kill(signal?: NodeJS.Signals): boolean;
  once(event: "exit", listener: (code: number | null, signal: NodeJS.Signals | null) => void): unknown;
  once(event: "error", listener: (err: Error) => void): unknown;
  on(event: "exit", listener: (code: number | null, signal: NodeJS.Signals | null) => void): unknown;
  on(event: "error", listener: (err: Error) => void): unknown;
}

export interface Exit {
  code: number | null;
  signal: NodeJS.Signals | null;
  /** The process could not be started (the command doesn't exist). */
  spawnError?: string;
}

export interface ClientEvents {
  message?(m: FromProcess): void;
  invalid?(i: Invalid): void;
  exit?(e: Exit): void;
}

/** The most of the process's standard error that is kept for the error display. */
const STDERR_KEPT = 64 * 1024;

/**
 * The protocol over a child's standard streams: messages in, lines out,
 * standard error collected, the exit reported once (after the last message).
 */
export class PreviewClient {
  readonly child: ChildLike;
  private stderrText = "";
  private exitInfo: Exit | undefined;
  private readonly exitWaiters: ((e: Exit) => void)[] = [];
  private readonly events: ClientEvents;

  constructor(child: ChildLike, events: ClientEvents) {
    this.child = child;
    this.events = events;
    const lines = new LineSplitter((line) => {
      if (!line.trim()) return;
      const m = parseMessage(line);
      if ("invalid" in m) this.events.invalid?.(m);
      else this.events.message?.(m);
    });
    child.stdout?.on("data", (d: Buffer | string) => lines.push(d));
    child.stderr?.on("data", (d: Buffer | string) => {
      this.stderrText += d.toString();
      if (this.stderrText.length > STDERR_KEPT) this.stderrText = this.stderrText.slice(-STDERR_KEPT);
    });
    // a write after the process ended is no error worth more than the exit
    child.stdin?.on("error", () => undefined);
    let stdoutDone = !child.stdout;
    let exited: Exit | undefined;
    const finish = () => {
      if (!exited || !stdoutDone || this.exitInfo) return;
      lines.end();
      this.exitInfo = exited;
      this.events.exit?.(exited);
      for (const w of this.exitWaiters.splice(0)) w(exited);
    };
    child.stdout?.on("end", () => {
      stdoutDone = true;
      finish();
    });
    child.stdout?.on("close", () => {
      stdoutDone = true;
      finish();
    });
    child.once("exit", (code, signal) => {
      exited = { code, signal };
      // the pipe may close a moment later; don't wait for it forever
      setTimeout(() => {
        stdoutDone = true;
        finish();
      }, 200).unref?.();
      finish();
    });
    child.once("error", (err) => {
      exited = { code: null, signal: null, spawnError: err.message };
      stdoutDone = true;
      finish();
    });
  }

  get pid(): number | undefined {
    return this.child.pid;
  }

  get stderr(): string {
    return this.stderrText;
  }

  get exited(): Exit | undefined {
    return this.exitInfo;
  }

  /** Sends a message; false once the process can't take it. */
  send(message: ToProcess): boolean {
    const stdin = this.child.stdin as (NodeJS.WritableStream & { writable?: boolean; destroyed?: boolean }) | null;
    if (this.exitInfo || !stdin || stdin.writable === false || stdin.destroyed) return false;
    stdin.write(encode(message));
    return true;
  }

  /** Resolves when the process has ended. */
  whenExited(): Promise<Exit> {
    return this.exitInfo ? Promise.resolve(this.exitInfo) : new Promise((resolve) => this.exitWaiters.push(resolve));
  }

  /**
   * Ends the process: `quit`, then its standard input closed, then, if it is
   * still there after `graceMs`, `kill()` (SIGTERM; TerminateProcess on
   * Windows, so no `taskkill`), and SIGKILL after as long again.
   */
  async end(graceMs = 1000): Promise<Exit> {
    if (this.exitInfo) return this.exitInfo;
    this.send({ quit: true });
    try {
      this.child.stdin?.end();
    } catch {
      // closed already
    }
    const done = this.whenExited();
    // unref'd: the child's own handle keeps node alive while it runs
    const timer = (ms: number) => new Promise<"late">((r) => setTimeout(() => r("late"), ms).unref?.());
    if ((await Promise.race([done, timer(graceMs)])) !== "late") return done;
    this.child.kill();
    if ((await Promise.race([done, timer(graceMs)])) !== "late") return done;
    this.child.kill("SIGKILL");
    return done;
  }
}

/** Starts a process the client speaks to: node's `spawn` with pipes, or a test's. */
export type Spawn = (command: string, args: string[], options: { cwd?: string; env?: NodeJS.ProcessEnv }) => ChildLike;

export const spawnProcess: Spawn = (command, args, options) =>
  nodeSpawn(command, args, { cwd: options.cwd, env: options.env, stdio: ["pipe", "pipe", "pipe"], windowsHide: true });

/** The command lines of the preview, from the CLI `chooseCli` found. */
export interface PreviewCommandOptions {
  /** `--stdlib <dir>`: the repository's `lib`, so `import ui` reads the checkout's library. */
  stdlib?: string;
  /** `--font <file>` (`myla.preview.font`): the font the preview draws text with; the system's default family otherwise. */
  font?: string;
}

/** `myla preview <file> [--only name [--font file]|--list] [--stdlib dir]`. */
export function previewCommand(cli: Toolchain, file: string, mode: { list: true } | { only?: string }, opts: PreviewCommandOptions = {}): Toolchain {
  const args = [...cli.args, "preview", file];
  if ("list" in mode) args.push("--list");
  else {
    if (mode.only) args.push("--only", mode.only);
    if (opts.font) args.push("--font", opts.font);
  }
  if (opts.stdlib) args.push("--stdlib", opts.stdlib);
  return { command: cli.command, args };
}

/** `myla check <file> [--stdlib dir]`. */
export function checkCommand(cli: Toolchain, file: string, opts: PreviewCommandOptions = {}): Toolchain {
  return { command: cli.command, args: [...cli.args, "check", file, ...(opts.stdlib ? ["--stdlib", opts.stdlib] : [])] };
}

/** What a short command printed and how it ended. */
export interface Ran {
  code: number | null;
  stdout: string;
  stderr: string;
  spawnError?: string;
}

/** Runs a short command to its end (killed after `timeoutMs`). */
export function runToEnd(
  command: Toolchain,
  cwd: string | undefined,
  spawn: Spawn = spawnProcess,
  timeoutMs = 60_000,
): { done: Promise<Ran>; cancel(): void; pid?: number } {
  const child = spawn(command.command, command.args, { cwd });
  let stdout = "";
  let stderr = "";
  child.stdin?.end();
  child.stdout?.on("data", (d: Buffer | string) => (stdout += d.toString()));
  child.stderr?.on("data", (d: Buffer | string) => (stderr += d.toString()));
  const timer = setTimeout(() => child.kill(), timeoutMs);
  const done = new Promise<Ran>((resolve) => {
    child.once("error", (err) => {
      clearTimeout(timer);
      resolve({ code: null, stdout, stderr, spawnError: err.message });
    });
    child.once("exit", (code) => {
      clearTimeout(timer);
      // let the pipes drain
      setImmediate(() => resolve({ code, stdout, stderr }));
    });
  });
  return { done, cancel: () => child.kill(), pid: child.pid };
}

/** The `#preview` functions of a file, by `myla preview file.my --list`, or why not. */
export async function listPreviews(
  cli: Toolchain,
  file: string,
  opts: PreviewCommandOptions & { cwd?: string; spawn?: Spawn; timeoutMs?: number } = {},
): Promise<PreviewInfo[] | { error: string }> {
  const ran = await runToEnd(previewCommand(cli, file, { list: true }, opts), opts.cwd, opts.spawn, opts.timeoutMs ?? 30_000).done;
  if (ran.spawnError) return { error: `${cli.command}: ${ran.spawnError}` };
  if (ran.code !== 0) return { error: (ran.stderr || ran.stdout).trim() || `myla preview --list ended with ${ran.code}` };
  const list = parsePreviewList(ran.stdout);
  return "invalid" in list ? { error: `myla preview --list: ${list.invalid}` } : list;
}
