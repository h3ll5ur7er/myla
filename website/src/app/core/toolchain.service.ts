import { Injectable, signal } from '@angular/core';

// The Myla toolchain in the browser (MYLA-633, D208): play.wasm, the
// self-hosted checker and interpreter built for wasm32-wasi (MYLA-158),
// compiled once on first use and shared with Web Workers. Checks go to one
// worker that lives on; each run or test gets a worker of its own, which a
// stop or the time limit terminates, so a program that never ends stops.

export interface Diagnostic {
  severity: 'error' | 'warning';
  kind: string;
  message: string;
  path: string;
  line: number;
  col: number;
  endLine: number;
  endCol: number;
  notes: { label: string; message: string; line: number; col: number }[];
}

export interface CheckResult {
  ok: boolean;
  diagnostics: Diagnostic[];
}

export interface RunResult {
  stdout: string;
  stderr: string;
  exitCode: number;
  ms: number;
  timedOut?: boolean;
  stopped?: boolean;
}

export interface RunHandle {
  result: Promise<RunResult>;
  stop(): void;
}

export type ToolchainStatus = 'idle' | 'loading' | 'ready' | 'failed';

type Op = 'check' | 'run' | 'test';

interface Pending {
  resolve(v: unknown): void;
  reject(e: Error): void;
}

export const DEFAULT_TIMEOUT_MS = 10_000;

export interface RunOptions {
  stdin?: string;
  timeoutMs?: number;
  // what the program has printed so far, while it runs
  onOutput?: (o: { stdout: string; stderr: string }) => void;
}

// What a worker answers: a result or an error, or, while a run goes on, a
// piece of its output.
interface Reply {
  id: number;
  result?: unknown;
  error?: string;
  stream?: 1 | 2;
  bytes?: Uint8Array;
}

@Injectable({ providedIn: 'root' })
export class ToolchainService {
  readonly status = signal<ToolchainStatus>('idle');
  private module: Promise<WebAssembly.Module> | null = null;
  private checker: Worker | null = null;
  private pending = new Map<number, Pending>();
  private nextId = 1;

  // play.wasm compiled, once.
  load(): Promise<WebAssembly.Module> {
    if (!this.module) {
      this.status.set('loading');
      const url = new URL('play/play.wasm', document.baseURI).href;
      this.module = (async () => {
        const res = await fetch(url);
        if (!res.ok) throw new Error(`play.wasm: ${res.status}`);
        try {
          return await WebAssembly.compileStreaming(res.clone());
        } catch {
          // a server without the wasm content type
          return await WebAssembly.compile(await res.arrayBuffer());
        }
      })();
      this.module.then(
        () => this.status.set('ready'),
        () => {
          this.status.set('failed');
          this.module = null;
        },
      );
    }
    return this.module;
  }

  private async spawn(): Promise<Worker> {
    const module = await this.load();
    const w = new Worker(new URL('play/worker.mjs', document.baseURI), { type: 'module' });
    w.postMessage({ type: 'init', module });
    return w;
  }

  // The diagnostics of `source` (the errors as `myla check` reports them,
  // then the warnings).
  async check(source: string): Promise<CheckResult> {
    if (!this.checker) {
      const w = await this.spawn();
      if (!this.checker) {
        this.checker = w;
        w.onmessage = (e: MessageEvent<Reply>) => this.settle(e.data);
        w.onerror = () => this.resetChecker(new Error('the checker stopped'));
      } else {
        w.terminate();
      }
    }
    const id = this.nextId++;
    return new Promise<CheckResult>((resolve, reject) => {
      this.pending.set(id, { resolve: resolve as (v: unknown) => void, reject });
      this.checker!.postMessage({ id, op: 'check', source });
    });
  }

  private settle(r: Reply): void {
    const p = this.pending.get(r.id);
    if (!p) return;
    this.pending.delete(r.id);
    if (r.error !== undefined) p.reject(new Error(r.error));
    else p.resolve(r.result);
  }

  private resetChecker(e: Error): void {
    this.checker?.terminate();
    this.checker = null;
    for (const p of this.pending.values()) p.reject(e);
    this.pending.clear();
  }

  run(source: string, opts: RunOptions = {}): RunHandle {
    return this.exec('run', source, opts);
  }

  // The #test cases, as `myla test` runs them.
  test(source: string, opts: Omit<RunOptions, 'stdin'> = {}): RunHandle {
    return this.exec('test', source, opts);
  }

  private exec(op: Op, source: string, opts: RunOptions): RunHandle {
    let worker: Worker | null = null;
    let finish: ((r: RunResult) => void) | null = null;
    let done = false;
    const t0 = performance.now();
    // what the program printed so far, as the worker streams it: a Stop or
    // the time limit keeps it (MYLA-799)
    const printed = new Printed(opts.onOutput);
    const cut = (how: 'timedOut' | 'stopped') => ({ ...printed.text(), exitCode: -1, ms: performance.now() - t0, [how]: true });
    const end = (r: RunResult) => {
      if (done) return;
      done = true;
      worker?.terminate();
      printed.close();
      finish?.(r);
    };
    const result = new Promise<RunResult>((resolve, reject) => {
      finish = resolve;
      this.spawn().then(
        (w) => {
          if (done) {
            w.terminate();
            return;
          }
          worker = w;
          const timer = setTimeout(() => end(cut('timedOut')), opts.timeoutMs ?? DEFAULT_TIMEOUT_MS);
          w.onmessage = (e: MessageEvent<Reply>) => {
            if (e.data.stream !== undefined) {
              printed.add(e.data.stream, e.data.bytes!);
              return;
            }
            clearTimeout(timer);
            if (e.data.error !== undefined) {
              done = true;
              w.terminate();
              printed.close();
              reject(new Error(e.data.error));
            } else {
              end({ ...(e.data.result as Omit<RunResult, 'ms'>), ms: performance.now() - t0 });
            }
          };
          w.onerror = (e) => {
            clearTimeout(timer);
            done = true;
            w.terminate();
            printed.close();
            reject(new Error(e.message || 'the program could not start'));
          };
          w.postMessage({ id: 1, op, source, stdin: opts.stdin ?? '' });
        },
        (e) => {
          done = true;
          reject(e);
        },
      );
    });
    return {
      result,
      stop: () => end(cut('stopped')),
    };
  }
}

// The output a running program has printed, from the worker's stream: the
// text of each stream, and a report of it to `onOutput` at most every 100 ms
// while the program runs.
export class Printed {
  private readonly chunks: [Uint8Array[], Uint8Array[]] = [[], []];
  private timer: ReturnType<typeof setTimeout> | null = null;

  constructor(private readonly onOutput?: (o: { stdout: string; stderr: string }) => void) {}

  add(stream: 1 | 2, bytes: Uint8Array): void {
    this.chunks[stream - 1].push(bytes);
    if (this.onOutput && this.timer === null) {
      this.timer = setTimeout(() => {
        this.timer = null;
        this.onOutput!(this.text());
      }, 100);
    }
  }

  text(): { stdout: string; stderr: string } {
    return { stdout: decode(this.chunks[0]), stderr: decode(this.chunks[1]) };
  }

  // no more reports: the program has ended
  close(): void {
    if (this.timer !== null) clearTimeout(this.timer);
    this.timer = null;
  }
}

function decode(chunks: Uint8Array[]): string {
  const all = new Uint8Array(chunks.reduce((n, c) => n + c.length, 0));
  let at = 0;
  for (const c of chunks) {
    all.set(c, at);
    at += c.length;
  }
  return new TextDecoder().decode(all);
}

// What a stack overflow means here (MYLA-799): the interpreter runs on a Web
// Worker's stack, which holds about 200 nested Myla calls (`myla interp` holds
// about 2,400, a native build far more); null for any other output.
export function stackNote(stderr: string): string | null {
  return /runtime error: stack overflow/.test(stderr)
    ? 'In the browser a program recurses only about 200 calls deep: the interpreter runs on a Web Worker’s small stack. On your machine myla interp goes about ten times deeper, and myla run, which builds the program, deeper still.'
    : null;
}

// The counts of a `myla test` summary line, `5/6 passed.`; null without one.
export function testSummary(stdout: string): { passed: number; total: number } | null {
  const m = /(\d+)\/(\d+) passed\./.exec(stdout);
  return m ? { passed: +m[1], total: +m[2] } : null;
}
