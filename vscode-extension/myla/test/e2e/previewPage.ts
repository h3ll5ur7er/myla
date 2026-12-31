// The preview panel's page in the window: a webview is a frame of a process
// of its own, with the page's own document in a frame inside it.
import { Page, targets } from "./cdp.ts";
import { until } from "./tests.ts";

/** A canvas's pixels (RGBA), to compare. */
export class Picture {
  readonly width: number;
  readonly height: number;
  private readonly px: Buffer;

  constructor(width: number, height: number, px: Buffer) {
    this.width = width;
    this.height = height;
    this.px = px;
  }

  same(o: Picture): boolean {
    return this.width === o.width && this.height === o.height && this.px.equals(o.px);
  }

  /** The rows from `y0` to before `y1`. */
  part(y0: number, y1: number): Picture {
    const row = this.width * 4;
    return new Picture(this.width, y1 - y0, this.px.subarray(y0 * row, y1 * row));
  }

  get colours(): number {
    const seen = new Set<number>();
    for (let i = 0; i < this.px.length; i += 4) seen.add(this.px.readUInt32LE(i));
    return seen.size;
  }
}

export class PreviewPage {
  private readonly frame: Page;
  private readonly window: Page;

  private constructor(frame: Page, window: Page) {
    this.frame = frame;
    this.window = window;
  }

  private static open: { url: string; page: Page } | undefined;

  /** The page of the panel in the window `window`, if one is shown. */
  static async find(profile: string, window: Page): Promise<PreviewPage | undefined> {
    for (const t of await targets(profile)) {
      if (t.type !== "iframe" || !t.url.startsWith("vscode-webview://")) continue;
      if (this.open?.url !== t.webSocketDebuggerUrl) {
        this.open?.page.close();
        this.open = { url: t.webSocketDebuggerUrl, page: await Page.connect(t.webSocketDebuggerUrl) };
      }
      const p = new PreviewPage(this.open.page, window);
      if (await p.eval<boolean>(`!!document.getElementById("canvas")`).catch(() => false)) return p;
    }
    return undefined;
  }

  /** The page, once it shows a picture of a process that runs (a build may come first). */
  static showing(profile: string, window: Page): Promise<PreviewPage> {
    return until("the preview's picture", async () => {
      const p = await this.find(profile, window);
      return p && (await p.state().catch(() => "")) === "showing" && (await p.frames()) > 0 ? p : undefined;
    }, 120_000);
  }

  /**
   * The value of `expression` in the page's own document: its `document` and
   * `window` are the page's (the page's policy allows no `eval` in it).
   */
  eval<T>(expression: string): Promise<T> {
    return this.frame.eval<T>(`with (document.getElementById("active-frame").contentWindow) { ${expression} }`);
  }

  state(): Promise<string> {
    return this.eval(`document.body.dataset.state ?? ""`);
  }

  async frames(): Promise<number> {
    return Number(await this.eval(`document.body.dataset.frames ?? "0"`));
  }

  async picture(): Promise<Picture> {
    const p = await this.eval<{ width: number; height: number; px: string }>(`(() => {
      const c = document.getElementById("canvas");
      const d = c.getContext("2d").getImageData(0, 0, c.width, c.height).data;
      let s = "";
      for (let i = 0; i < d.length; i += 8192) s += String.fromCharCode(...d.subarray(i, i + 8192));
      return { width: c.width, height: c.height, px: btoa(s) };
    })()`);
    return new Picture(p.width, p.height, Buffer.from(p.px, "base64"));
  }

  /** The window's place of the preview's point `x`, `y`. */
  private async place(x: number, y: number): Promise<{ x: number; y: number }> {
    const inner = await this.eval<{ x: number; y: number }>(`(() => { const r = document.getElementById("canvas").getBoundingClientRect(); return { x: r.x, y: r.y }; })()`);
    const outer = await this.window.eval<{ x: number; y: number }>(`(() => {
      const f = [...document.querySelectorAll("iframe.webview")].find((e) => e.checkVisibility() && e.getBoundingClientRect().width > 0);
      const r = f.getBoundingClientRect();
      return { x: r.x, y: r.y };
    })()`);
    return { x: outer.x + inner.x + x, y: outer.y + inner.y + y };
  }

  /** The mouse over the preview's point `x`, `y`. */
  async hover(x: number, y: number): Promise<void> {
    await this.window.call("Input.dispatchMouseEvent", { type: "mouseMoved", ...(await this.place(x, y)) });
  }

  async click(x: number, y: number): Promise<void> {
    const at = await this.place(x, y);
    await this.window.call("Input.dispatchMouseEvent", { type: "mouseMoved", ...at });
    for (const type of ["mousePressed", "mouseReleased"]) {
      await this.window.call("Input.dispatchMouseEvent", { type, ...at, button: "left", buttons: type === "mousePressed" ? 1 : 0, clickCount: 1 });
    }
  }

  /** Picks `value` in the toolbar's select `id`. */
  async pick(id: string, value: string): Promise<void> {
    await this.eval(`(() => {
      const s = document.getElementById(${JSON.stringify(id)});
      s.value = ${JSON.stringify(value)};
      s.dispatchEvent(new window.Event("change"));
    })()`);
  }

  /** Looks at the picture and the state at every animation frame from now on. */
  async record(): Promise<void> {
    await this.eval(`(() => {
      const r = (window.e2e = { samples: 0, blank: 0, states: [] });
      const look = () => {
        const c = document.getElementById("canvas");
        const d = c.width && c.height ? c.getContext("2d").getImageData(0, 0, c.width, c.height).data : [];
        r.samples++;
        if (!d.some((v, i) => i % 4 !== 3 && v !== d[i % 4])) r.blank++;
        const s = document.body.dataset.state;
        if (r.states.at(-1) !== s) r.states.push(s);
        requestAnimationFrame(look);
      };
      look();
    })()`);
  }

  recorded(): Promise<{ samples: number; blank: number; states: string[] }> {
    return this.eval("window.e2e");
  }
}
