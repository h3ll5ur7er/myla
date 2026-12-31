// The window from outside: Chromium's DevTools protocol, for what an
// extension can't see of VS Code (its own webview's page, the workbench's
// widgets) and for a person's mouse and keyboard.
import * as fs from "node:fs";
import * as path from "node:path";
import { until } from "./tests.ts";

interface Target {
  id: string;
  type: string;
  url: string;
  title: string;
  webSocketDebuggerUrl: string;
}

// Node's own, which @types/node of the extension's Node (20) doesn't have
interface Socket {
  send(data: string): void;
  close(): void;
  addEventListener(type: string, f: (e: { data: string }) => void): void;
}
declare const WebSocket: new (url: string) => Socket;

/** One target's connection. */
export class Page {
  private next = 0;
  private readonly waiting = new Map<number, { resolve: (v: unknown) => void; reject: (e: Error) => void }>();
  private readonly socket: Socket;

  private constructor(socket: Socket) {
    this.socket = socket;
    socket.addEventListener("message", (e) => {
      const m = JSON.parse(e.data) as { id?: number; result?: unknown; error?: { message: string } };
      const w = m.id === undefined ? undefined : this.waiting.get(m.id);
      if (!w) return;
      this.waiting.delete(m.id!);
      if (m.error) w.reject(new Error(m.error.message));
      else w.resolve(m.result);
    });
    socket.addEventListener("close", () => {
      for (const w of this.waiting.values()) w.reject(new Error("the page is gone"));
      this.waiting.clear();
    });
  }

  static async connect(url: string): Promise<Page> {
    const socket = new WebSocket(url);
    await new Promise<void>((resolve, reject) => {
      socket.addEventListener("open", () => resolve());
      socket.addEventListener("error", () => reject(new Error(`no connection to ${url}`)));
    });
    return new Page(socket);
  }

  call<T>(method: string, params: object = {}): Promise<T> {
    const id = ++this.next;
    return new Promise<T>((resolve, reject) => {
      this.waiting.set(id, { resolve: resolve as (v: unknown) => void, reject });
      this.socket.send(JSON.stringify({ id, method, params }));
    });
  }

  /** The value of the JavaScript expression `expression` in the page (a promise's, awaited). */
  async eval<T>(expression: string): Promise<T> {
    const r = await this.call<{ result: { value: T }; exceptionDetails?: { text: string; exception?: { description?: string } } }>("Runtime.evaluate", {
      expression,
      returnByValue: true,
      awaitPromise: true,
    });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text);
    return r.result.value;
  }

  /** A key pressed and released, as `KeyboardEvent.key` and `.code` name it. */
  async press(key: string, code: string, keyCode: number, ctrl = false): Promise<void> {
    const k = { key, code, windowsVirtualKeyCode: keyCode, modifiers: ctrl ? 2 : 0 };
    const types = !ctrl && key.length === 1;
    await this.call("Input.dispatchKeyEvent", { type: types ? "keyDown" : "rawKeyDown", ...k, ...(types ? { text: key } : {}) });
    await this.call("Input.dispatchKeyEvent", { type: "keyUp", ...k });
  }

  close(): void {
    this.socket.close();
  }

  /** VS Code's window: the workbench's page. */
  static async ofWindow(profile: string): Promise<Page> {
    const window = await until("VS Code's window", async () => (await targets(profile).catch(() => [])).find((t) => t.type === "page"), 60_000);
    return Page.connect(window.webSocketDebuggerUrl);
  }
}

/** The window's targets; Chromium wrote its port to the profile. */
export async function targets(profile: string): Promise<Target[]> {
  const port = fs.readFileSync(path.join(profile, "DevToolsActivePort"), "utf8").split("\n")[0];
  return (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()) as Target[];
}
