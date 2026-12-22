import { ChangeDetectionStrategy, Component, OnDestroy, resource, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

// A demo as scripts/prepare.mjs lists it (public/demos/demos.json).
interface Demo {
  name: string;
  file: string;
  title: string;
  about: string;
  wasm: string;
  bytes: number;
  source: string;
}

type State = 'idle' | 'loading' | 'running' | 'ended' | 'failed';

// What tools/wasm/window_host.mjs gives (loaded from public/demos at run
// time, not bundled).
interface WindowHost {
  canRunWindows(): boolean;
  runWindowProgram(canvas: HTMLCanvasElement, source: Promise<Response>, options: object):
    Promise<{ host: { close(): void; frames: number; mirror?: { root: HTMLElement } | null }; exit: Promise<number> }>;
}

// Live UI demos (MYLA-1146): programs with a window, built for wasm32-wasi,
// each run on a canvas when the visitor starts it (not on load: a demo costs
// a few megabytes and its CPU), its source beside it.
@Component({
  selector: 'app-demos',
  imports: [RouterLink],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="container demos">
      <h1>UI demos</h1>
      <p class="lead">
        Programs written with Myla's UI library, compiled to WebAssembly and running here, in your browser, on a canvas:
        the same code that opens a window on Linux or Windows. Start one, then click, type and tab through it.
        A screen reader reads it through invisible elements the page keeps over the canvas, one for each of its
        controls, from the program's accessibility tree.
        The tutorial's lesson <a routerLink="/tutorial/building-a-user-interface">Building a user interface</a> explains how they are made.
      </p>
      @if (!supported) {
        <p class="note" role="status">This browser can't run the demos yet: they need WebAssembly's JavaScript Promise
          Integration (JSPI), which Chromium-based browsers have.</p>
      }
      @for (d of demos.value() ?? []; track d.name) {
        <section class="demo" [attr.data-demo]="d.name">
          <div class="live">
            <h2>{{ d.title }}</h2>
            <p>{{ d.about }}</p>
            <div class="stage" [class.on]="state(d.name) !== 'idle'">
              <canvas [attr.aria-label]="d.title + ', running'"></canvas>
              @if (state(d.name) === 'idle') {
                <button class="btn primary start" type="button" [disabled]="!supported" (click)="start(d, $event)">
                  Start the demo <span class="size">({{ megabytes(d.bytes) }} MB)</span>
                </button>
              }
            </div>
            <p class="status" aria-live="polite">{{ status(d.name) }}</p>
          </div>
          <details class="source" open>
            <summary>{{ d.file }}</summary>
            <pre><code>{{ d.source }}</code></pre>
          </details>
        </section>
      }
    </div>
  `,
  styles: `
    .demos { padding: 40px 0 64px; }
    .lead { max-width: var(--prose-w); color: var(--text-muted); }
    .note { padding: 12px 16px; border: 1px solid var(--border); border-radius: 10px; max-width: var(--prose-w); }
    .demo { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 32px; margin: 48px 0; align-items: start; }
    @media (max-width: 900px) { .demo { grid-template-columns: minmax(0, 1fr); } }
    h2 { margin: 0 0 4px; }
    .live p { color: var(--text-muted); margin: 0 0 16px; }
    .stage { position: relative; display: inline-block; min-width: 240px; min-height: 180px; border: 1px solid var(--border);
             border-radius: 10px; overflow: hidden; line-height: 0; background: var(--surface, transparent); }
    .stage canvas { display: block; }
    .stage:not(.on) canvas { display: none; }
    .start { position: absolute; inset: 0; margin: auto; width: max-content; height: max-content; line-height: 1.4; }
    .size { opacity: 0.75; font-size: 0.85em; }
    .status { font-size: 0.85rem; color: var(--text-faint); min-height: 1.4em; margin-top: 8px; }
    .source pre { max-height: 560px; overflow: auto; font-size: 0.8rem; margin: 0; padding: 12px 16px; border-radius: 10px;
                  background: var(--code-bg, rgba(127, 127, 127, 0.08)); }
    .source summary { cursor: pointer; font-family: var(--font-mono); font-size: 0.85rem; margin-bottom: 8px; }
  `,
})
export class DemosPage implements OnDestroy {
  readonly demos = resource({
    loader: async (): Promise<Demo[]> => {
      const r = await fetch(new URL('demos/demos.json', document.baseURI).href);
      return r.ok ? r.json() : [];
    },
  });
  readonly supported = typeof WebAssembly !== 'undefined' && typeof (WebAssembly as any).Suspending === 'function' &&
    typeof (WebAssembly as any).promising === 'function';
  private readonly states = signal<Record<string, State>>({});
  private readonly notes = signal<Record<string, string>>({});
  private readonly running: { close(): void }[] = [];

  state(name: string): State {
    return this.states()[name] ?? 'idle';
  }

  status(name: string): string {
    return this.notes()[name] ?? '';
  }

  megabytes(n: number): string {
    return (n / 1e6).toFixed(1);
  }

  private set(name: string, s: State, note: string): void {
    this.states.update((m) => ({ ...m, [name]: s }));
    this.notes.update((m) => ({ ...m, [name]: note }));
  }

  async start(d: Demo, e: Event): Promise<void> {
    const section = (e.target as HTMLElement).closest('section') as HTMLElement;
    const canvas = section.querySelector('canvas') as HTMLCanvasElement;
    this.set(d.name, 'loading', 'Loading…');
    const t0 = performance.now();
    try {
      const url = new URL('demos/window_host.mjs', document.baseURI).href;
      const host: WindowHost = await import(/* @vite-ignore */ url);
      let output = '';
      const run = await host.runWindowProgram(canvas, fetch(new URL(`demos/${d.wasm}`, document.baseURI).href),
        { args: ['show'], title: false, stdout: (s: string) => (output += s), stderr: (s: string) => (output += s) });
      this.running.push(run.host);
      const firstFrame = () => {
        if (run.host.frames > 0) {
          const ms = Math.round(performance.now() - t0);
          canvas.dataset['firstFrameMs'] = String(ms);
          this.set(d.name, 'running', `Running: its first frame after ${ms} ms.`);
        } else if (this.state(d.name) === 'loading') {
          requestAnimationFrame(firstFrame);
        }
      };
      requestAnimationFrame(firstFrame);
      run.exit.then((code) => this.set(d.name, 'ended', `Ended (exit code ${code}). ${output.trim()}`));
      // the keyboard to the running demo: its accessibility mirror, which
      // takes the keys for it (tools/wasm/mirror.mjs)
      (run.host.mirror?.root ?? canvas).focus({ preventScroll: true });
    } catch (err) {
      this.set(d.name, 'failed', `It couldn't start: ${err}`);
    }
  }

  ngOnDestroy(): void {
    for (const h of this.running) h.close();
  }
}
