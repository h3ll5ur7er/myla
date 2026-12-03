// The preview panel in the bundle (out/extension.js, src/preview/panel.ts)
// against a stand-in `vscode` and the fake CLI (test/fixtures/fake-myla):
// Open Preview makes a webview with the page, the page's `ready` starts the
// process, frames reach the page, a page made again gets a whole frame, the
// panel's close and the extension's deactivation leave no process, and
// Restricted Mode doesn't start one. Skipped until `npm run build`.
import { test } from "node:test";
import assert from "node:assert/strict";
import * as fs from "node:fs";
import * as os from "node:os";
import * as path from "node:path";
import Module, { createRequire } from "node:module";

const EXTENSION = path.resolve(import.meta.dirname, "..", "..");
const BUNDLE = path.join(EXTENSION, "out", "extension.js");
const FAKE_MYLA = path.join(EXTENSION, "test", "fixtures", "fake-myla");
const FILE = path.join(EXTENSION, "test", "fixtures", "previews.my");

class Uri {
  readonly scheme: string;
  readonly fsPath: string;
  constructor(scheme: string, fsPath: string) {
    this.scheme = scheme;
    this.fsPath = fsPath;
  }
  static file(p: string): Uri {
    return new Uri("file", p);
  }
  static joinPath(base: Uri, ...parts: string[]): Uri {
    return new Uri(base.scheme, path.join(base.fsPath, ...parts));
  }
  toString(): string {
    return `${this.scheme}://${this.fsPath}`;
  }
}

interface FakePanel {
  title: string;
  posted: { type: string; [k: string]: unknown }[];
  html: string;
  receive(m: unknown): void;
  dispose(): void;
  disposed: boolean;
}

function fakeVscode(state: { trusted: boolean; panels: FakePanel[]; warnings: string[]; handlers: Map<string, (...a: unknown[]) => unknown> }): unknown {
  const disposable = { dispose() {} };
  const anything = (): unknown =>
    new Proxy(function () {}, {
      get: (_t, prop) => (prop === "then" ? undefined : anything()),
      apply: () => anything(),
      construct: () => anything() as object,
    });
  const api = {
    Uri,
    ViewColumn: { One: 1, Beside: -2 },
    ColorThemeKind: { Light: 1, Dark: 2, HighContrast: 3, HighContrastLight: 4 },
    LanguageStatusSeverity: { Information: 0, Warning: 1, Error: 2 },
    Range: class {},
    CodeLens: class {},
    EventEmitter: class {
      event = () => disposable;
      fire() {}
      dispose() {}
    },
    window: {
      createOutputChannel: () => ({ appendLine() {}, append() {}, show() {}, dispose() {} }),
      showWarningMessage: async (m: string) => void state.warnings.push(m),
      showErrorMessage: async (m: string) => void state.warnings.push(m),
      activeTextEditor: undefined,
      activeColorTheme: { kind: 2 },
      onDidChangeActiveColorTheme: () => disposable,
      registerWebviewPanelSerializer: () => disposable,
      createWebviewPanel: (_type: string, title: string) => {
        let receive: (m: unknown) => void = () => undefined;
        const onDispose: (() => void)[] = [];
        const panel: FakePanel = {
          title,
          posted: [],
          html: "",
          receive: (m) => receive(m),
          disposed: false,
          dispose: () => {
            if (panel.disposed) return;
            panel.disposed = true;
            onDispose.forEach((f) => f());
          },
        };
        const webview = {
          options: {},
          cspSource: "vscode-webview://fake",
          asWebviewUri: (u: Uri) => u,
          postMessage: async (m: { type: string }) => void panel.posted.push(m),
          onDidReceiveMessage: (f: (m: unknown) => void) => ((receive = f), disposable),
          set html(h: string) {
            panel.html = h;
          },
        };
        state.panels.push(panel);
        return {
          webview,
          get title() {
            return panel.title;
          },
          set title(t: string) {
            panel.title = t;
          },
          iconPath: undefined,
          reveal() {},
          onDidDispose: (f: () => void) => (onDispose.push(f), disposable),
          dispose: () => panel.dispose(),
        };
      },
    },
    languages: { createLanguageStatusItem: () => ({ dispose() {} }), registerCodeLensProvider: () => disposable },
    commands: {
      registerCommand: (id: string, f: (...a: unknown[]) => unknown) => {
        state.handlers.set(id, f);
        return disposable;
      },
      executeCommand: async () => undefined,
    },
    workspace: {
      workspaceFolders: [],
      get isTrusted() {
        return state.trusted;
      },
      getConfiguration: (section?: string) => ({
        get: (k: string, d: unknown) => (section === "myla" && k === "cliPath" ? FAKE_MYLA : d),
      }),
      onDidChangeConfiguration: () => disposable,
      onDidOpenTextDocument: () => disposable,
      onDidCloseTextDocument: () => disposable,
      onDidSaveTextDocument: () => disposable,
      onDidGrantWorkspaceTrust: () => disposable,
      createFileSystemWatcher: () => disposable,
      registerTextDocumentContentProvider: () => disposable,
      textDocuments: [],
    },
    tasks: { registerTaskProvider: () => disposable },
    debug: { registerDebugConfigurationProvider: () => disposable, registerDebugAdapterDescriptorFactory: () => disposable },
    DebugConfigurationProviderTriggerKind: { Initial: 1, Dynamic: 2 },
  };
  return new Proxy(api, { get: (t, prop) => (prop in t ? t[prop as keyof typeof t] : anything()) });
}

const alive = (pid: number) => {
  try {
    process.kill(pid, 0);
    return true;
  } catch {
    return false;
  }
};

async function until(what: string, pred: () => boolean, ms = 8000): Promise<void> {
  const t0 = Date.now();
  while (!pred()) {
    if (Date.now() - t0 > ms) throw new Error(`timed out waiting for ${what}`);
    await new Promise((r) => setTimeout(r, 20));
  }
}

test("the preview panel: open, frames, a page made again, close; deactivate; Restricted Mode", { skip: (!fs.existsSync(BUNDLE) && "run npm run build first") || (process.platform === "win32" && "the fake CLI is a shell script") }, async () => {
  const log = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "myla-preview-panel-")), "log");
  process.env.FAKE_PREVIEW_LOG = log;
  const pids = () => (fs.existsSync(log) ? [...fs.readFileSync(log, "utf8").matchAll(/^pid (\d+)$/gm)].map((m) => Number(m[1])) : []);
  const state = { trusted: true, panels: [] as FakePanel[], warnings: [] as string[], handlers: new Map<string, (...a: unknown[]) => unknown>() };
  const vscode = fakeVscode(state);
  const loader = Module as unknown as { _load: (...a: unknown[]) => unknown };
  const original = loader._load;
  loader._load = function (request: unknown, ...rest: unknown[]) {
    return request === "vscode" ? vscode : original.call(this, request, ...rest);
  };
  try {
    const ext = createRequire(import.meta.url)(BUNDLE);
    await ext.activate({ subscriptions: [], extensionUri: Uri.file(EXTENSION), storageUri: undefined, globalStorageUri: Uri.file(os.tmpdir()) });
    const open = state.handlers.get("myla.openPreviewToSide")!;

    // Restricted Mode: the standard message, no panel, no process
    state.trusted = false;
    await open(Uri.file(FILE));
    assert.equal(state.panels.length, 0);
    assert.match(state.warnings.at(-1)!, /Restricted Mode/);
    state.trusted = true;

    await open(Uri.file(FILE), "settings_dark");
    assert.equal(state.panels.length, 1);
    const panel = state.panels[0];
    assert.equal(panel.title, "Preview previews.my");
    assert.match(panel.html, /Content-Security-Policy/);
    assert.match(panel.html, /out\/preview\.js/);
    // the page is ready on a display of devicePixelRatio 2: scale 2 by default
    panel.receive({ type: "ready", devicePixelRatio: 2 });
    const frames = () => panel.posted.filter((m) => m.type === "frame").map((m) => m.frame as { width: number; height: number; scale: number; w: number });
    await until("a frame at scale 2", () => frames().some((f) => f.scale === 2));
    const toolbar = panel.posted.filter((m) => m.type === "toolbar").at(-1)!.toolbar as { scale: number; preview: string; previews: unknown[]; themeChoice: string };
    assert.equal(toolbar.scale, 2);
    assert.equal(toolbar.preview, "settings_dark");
    assert.equal(toolbar.previews.length, 2);
    assert.equal(toolbar.themeChoice, "follow");
    assert.ok(panel.posted.some((m) => m.type === "status" && (m.status as { kind: string }).kind === "showing"));
    assert.deepEqual([frames().at(-1)!.width, frames().at(-1)!.height], [760, 1040]);
    // VS Code's theme is dark (kind 2): the process was told so
    assert.match(fs.readFileSync(log, "utf8"), /\{"theme":"dark"\}/);
    // the panel hidden and shown again: a new page, and a whole frame for it
    const before = frames().length;
    panel.receive({ type: "ready", devicePixelRatio: 2 });
    await until("a whole frame", () => frames().length > before && frames().at(-1)!.w === 760);
    // input reaches the process
    panel.receive({ type: "input", message: { pointer: "down", x: 20, y: 20, button: "left", mods: "" } });
    await until("the click's frame", () => frames().at(-1)!.w === 32);

    const [pid] = pids();
    assert.ok(alive(pid));
    panel.dispose();
    await until("the process ends with the panel", () => !alive(pid), 3000);

    // another panel, ended by the extension's deactivation
    await open(Uri.file(FILE));
    state.panels[1].receive({ type: "ready", devicePixelRatio: 1 });
    await until("a second process", () => pids().length === 2 && state.panels[1].posted.some((m) => m.type === "frame"));
    const second = pids()[1];
    await ext.deactivate();
    assert.ok(!alive(second), "deactivate waited for the process to end");
  } finally {
    loader._load = original;
    for (const pid of pids()) if (alive(pid)) process.kill(pid, "SIGKILL");
    delete process.env.FAKE_PREVIEW_LOG;
  }
});
