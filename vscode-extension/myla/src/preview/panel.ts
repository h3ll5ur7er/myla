// The preview panel in VS Code: the webview, its session, the commands, the
// code lenses, the serializer that brings panels back after a window reload.
// The logic is in session.ts, lenses.ts and the page's logic.ts, which node
// tests; this is the glue.
import * as path from "node:path";
import * as vscode from "vscode";
import type { Toolchain, ToolMissing } from "../toolchain.ts";
import { listPreviews } from "./client.ts";
import { previewHtml } from "./html.ts";
import { localesFor } from "./locales.ts";
import { hasPreviewAttribute, lensesFromListing, scanPreviews, type PreviewLens } from "./lenses.ts";
import type { FromPage, ThemeChoice, ToolbarState, ToPage } from "./messages.ts";
import type { ThemeName } from "./protocol.ts";
import { PreviewSession, type SessionStatus } from "./session.ts";
import { defaultScale } from "./webview/logic.ts";

export const VIEW_TYPE = "myla.preview";

export interface PreviewDeps {
  output: vscode.OutputChannel;
  resolveCli: () => Toolchain | ToolMissing;
  /** The repository's `lib`, passed as `--stdlib` (the checkout's `ui`). */
  stdlib: () => string | undefined;
  /** `myla.preview.font`, expanded: `--font`. */
  font: () => string | undefined;
}

const RESTRICTED =
  "The preview builds and runs this workspace's code, which Restricted Mode doesn't allow. Trust the workspace to preview it.";

function config() {
  return vscode.workspace.getConfiguration("myla.preview");
}

/** "follow" is VS Code's own theme's kind. */
function themeOf(choice: ThemeChoice): ThemeName {
  if (choice !== "follow") return choice;
  const kind = vscode.window.activeColorTheme.kind;
  return kind === vscode.ColorThemeKind.Light || kind === vscode.ColorThemeKind.HighContrastLight ? "light" : "dark";
}

/** One panel: a file, its session, its page. */
class PreviewPanel {
  readonly panel: vscode.WebviewPanel;
  readonly file: string;
  private session: PreviewSession | undefined;
  private toolbar: ToolbarState;
  private status: SessionStatus = { kind: "idle", hasPicture: false };
  /** The pointer's shape, for a page made again. */
  private cursor = "default";
  private readonly deps: PreviewDeps;
  private readonly onDispose: () => void;

  constructor(panel: vscode.WebviewPanel, state: ToolbarState, deps: PreviewDeps, extensionUri: vscode.Uri, onDispose: () => void) {
    this.panel = panel;
    this.file = state.file;
    this.toolbar = state;
    this.deps = deps;
    this.onDispose = onDispose;
    const webview = panel.webview;
    webview.options = {
      enableScripts: true,
      localResourceRoots: [vscode.Uri.joinPath(extensionUri, "out"), vscode.Uri.joinPath(extensionUri, "media")],
    };
    panel.title = `Preview ${state.fileName}`;
    panel.iconPath = vscode.Uri.joinPath(extensionUri, "images", "icon.png");
    webview.html = previewHtml({
      cspSource: webview.cspSource,
      scriptUri: webview.asWebviewUri(vscode.Uri.joinPath(extensionUri, "out", "preview.js")).toString(),
      styleUri: webview.asWebviewUri(vscode.Uri.joinPath(extensionUri, "media", "preview.css")).toString(),
      title: panel.title,
    });
    webview.onDidReceiveMessage((m: FromPage) => this.onPage(m));
    panel.onDidDispose(() => {
      void this.session?.dispose();
      this.session = undefined;
      this.onDispose();
    });
  }

  private post(m: ToPage): void {
    void this.panel.webview.postMessage(m);
  }

  private postToolbar(): void {
    if (this.session) {
      this.toolbar.preview = this.session.preview ?? this.toolbar.preview;
      this.toolbar.ownSize = this.session.previewSize();
      if (this.session.previews.length) this.toolbar.previews = this.session.previews;
    }
    this.post({ type: "toolbar", toolbar: this.toolbar });
  }

  /** Starts the session (once the page said which display it is on). */
  private start(): void {
    if (this.session) return;
    if (!vscode.workspace.isTrusted) {
      this.status = { kind: "error", hasPicture: false, error: { message: RESTRICTED } };
      this.post({ type: "status", status: this.status });
      return;
    }
    this.session = new PreviewSession(
      {
        file: this.file,
        preview: this.toolbar.preview,
        theme: themeOf(this.toolbar.themeChoice),
        size: this.toolbar.size ?? undefined,
        scale: this.toolbar.scale,
        locale: this.toolbar.locale,
        readClipboard: async () => vscode.env.clipboard.readText(),
        resolveCli: this.deps.resolveCli,
        stdlib: this.deps.stdlib(),
        font: this.deps.font(),
      },
      {
        state: (s) => {
          this.status = s;
          this.post({ type: "status", status: s });
          // the check listed the previews: the toolbar can show them while it builds
          if (s.kind === "building") this.postToolbar();
        },
        frame: (frame) => this.post({ type: "frame", frame }),
        hello: (h) => {
          this.toolbar.previews = h.previews;
          this.postToolbar();
        },
        cursor: (cursor) => {
          this.cursor = cursor;
          this.post({ type: "cursor", cursor });
        },
        copied: (text) => void vscode.env.clipboard.writeText(text),
        log: (line) => this.deps.output.appendLine(line),
      },
    );
    this.session.start();
  }

  private onPage(m: FromPage): void {
    switch (m.type) {
      case "ready": {
        // a new page: the first, or after the panel was hidden (no
        // retainContextWhenHidden): the toolbar, the status and a whole frame
        if (!this.toolbar.scale) {
          const setting = config().get<string>("defaultScale", "auto");
          this.toolbar.scale = setting === "auto" ? defaultScale(m.devicePixelRatio) : Number(setting) || 1;
        }
        this.postToolbar();
        this.post({ type: "status", status: this.status });
        this.post({ type: "cursor", cursor: this.cursor });
        if (this.session) this.session.refresh();
        else this.start();
        return;
      }
      case "input":
        this.session?.input(m.message);
        return;
      case "select":
        this.show(m.preview);
        return;
      case "theme":
        this.toolbar.themeChoice = m.choice;
        this.session?.setTheme(themeOf(m.choice));
        this.postToolbar();
        return;
      case "locale":
        this.toolbar.locale = m.locale;
        this.session?.setLocale(m.locale);
        this.postToolbar();
        return;
      case "size":
        this.toolbar.size = m.size;
        this.toolbar.scale = m.scale;
        this.session?.setSize(m.size ?? undefined, m.scale);
        this.postToolbar();
        return;
      case "reload":
        if (this.session) void this.session.rebuild();
        else this.start();
        return;
      case "open": {
        const file = path.isAbsolute(m.file) ? m.file : path.resolve(path.dirname(this.file), m.file);
        const line = Math.max(0, m.line - 1);
        void vscode.window.showTextDocument(vscode.Uri.file(file), {
          viewColumn: vscode.ViewColumn.One,
          selection: new vscode.Range(line, 0, line, 0),
        });
        return;
      }
    }
  }

  /** Shows a preview of the file by name. */
  show(name: string | undefined): void {
    if (!name || name === this.toolbar.preview) return;
    this.toolbar.preview = name;
    this.session?.select(name);
    this.postToolbar();
  }

  saved(): void {
    if (config().get<boolean>("rebuildOnSave", true)) this.session?.saved();
  }

  themeChanged(): void {
    if (this.toolbar.themeChoice === "follow") this.session?.setTheme(themeOf("follow"));
  }

  /** The workspace became trusted: start what Restricted Mode held back. */
  trusted(): void {
    this.status = { kind: "idle", hasPicture: false };
    this.start();
  }

  dispose(): Promise<void> {
    const done = this.session?.dispose() ?? Promise.resolve();
    this.session = undefined;
    this.panel.dispose();
    return done;
  }
}

/** The previews' places in open documents, for the code lenses. */
class LensProvider implements vscode.CodeLensProvider {
  private readonly changed = new vscode.EventEmitter<void>();
  readonly onDidChangeCodeLenses = this.changed.event;
  /** By document URI: the listing's lenses for a version of the document. */
  private readonly listed = new Map<string, { version: number; lenses: PreviewLens[] }>();
  private readonly timers = new Map<string, ReturnType<typeof setTimeout>>();
  private readonly deps: PreviewDeps;

  constructor(deps: PreviewDeps) {
    this.deps = deps;
  }

  provideCodeLenses(doc: vscode.TextDocument): vscode.CodeLens[] {
    const text = doc.getText();
    if (!hasPreviewAttribute(text)) return [];
    const listed = this.listed.get(doc.uri.toString());
    const lenses = listed && listed.version === doc.version ? listed.lenses : scanPreviews(text);
    return lenses.map(
      (l) =>
        new vscode.CodeLens(new vscode.Range(l.line, l.column, l.line, l.column), {
          title: "$(open-preview) Preview",
          tooltip: `Preview ${l.title}`,
          command: "myla.openPreviewToSide",
          arguments: [doc.uri, l.name],
        }),
    );
  }

  /** After an open or a save: ask `myla preview --list` (debounced), when the file has a #preview. */
  refresh(doc: vscode.TextDocument): void {
    if (doc.languageId !== "myla" || doc.uri.scheme !== "file" || !vscode.workspace.isTrusted) return;
    const key = doc.uri.toString();
    clearTimeout(this.timers.get(key));
    if (!hasPreviewAttribute(doc.getText())) {
      this.listed.delete(key);
      return;
    }
    this.timers.set(
      key,
      setTimeout(async () => {
        this.timers.delete(key);
        const cli = this.deps.resolveCli();
        if ("missing" in cli) return;
        const version = doc.version;
        const list = await listPreviews(cli, doc.uri.fsPath, { cwd: path.dirname(doc.uri.fsPath), stdlib: this.deps.stdlib() });
        if ("error" in list) {
          this.deps.output.appendLine(`myla preview --list ${doc.uri.fsPath}: ${list.error}`);
          return;
        }
        if (doc.isClosed || doc.version !== version) return;
        this.listed.set(key, { version, lenses: lensesFromListing(list, doc.lineCount) });
        this.changed.fire();
      }, 500),
    );
  }

  forget(doc: vscode.TextDocument): void {
    this.listed.delete(doc.uri.toString());
    clearTimeout(this.timers.get(doc.uri.toString()));
  }

  dispose(): void {
    for (const t of this.timers.values()) clearTimeout(t);
    this.changed.dispose();
  }
}

/** Registers the preview: commands, panels, lenses, the serializer. Returns what ends every panel. */
export function registerPreview(context: vscode.ExtensionContext, deps: PreviewDeps): () => Promise<void> {
  const panels = new Map<string, PreviewPanel>();

  const initialState = (file: string, preview?: string): ToolbarState => ({
    file,
    fileName: path.basename(file),
    previews: [],
    preview,
    themeChoice: config().get<ThemeChoice>("theme", "follow"),
    locale: "",
    locales: localesFor(file, deps.stdlib()),
    scale: 0, // the page's display decides, at "ready"
    size: null,
    ownSize: { width: 400, height: 300 },
  });

  const adopt = (panel: vscode.WebviewPanel, state: ToolbarState): PreviewPanel => {
    const p = new PreviewPanel(panel, state, deps, context.extensionUri, () => {
      if (panels.get(state.file) === p) panels.delete(state.file);
    });
    panels.set(state.file, p);
    return p;
  };

  const open = async (toSide: boolean, uri?: vscode.Uri, name?: string) => {
    const target = uri instanceof vscode.Uri ? uri : vscode.window.activeTextEditor?.document.uri;
    if (!target || !target.fsPath.endsWith(".my") || target.scheme !== "file") {
      void vscode.window.showWarningMessage("Open a saved Myla (.my) file to preview it.");
      return;
    }
    if (!vscode.workspace.isTrusted) {
      const choice = await vscode.window.showWarningMessage(RESTRICTED, "Manage Workspace Trust");
      if (choice) void vscode.commands.executeCommand("workbench.trust.manage");
      return;
    }
    const doc = vscode.workspace.textDocuments.find((d) => d.uri.toString() === target.toString());
    if (doc?.isDirty) await doc.save();
    const column = toSide ? vscode.ViewColumn.Beside : (vscode.window.activeTextEditor?.viewColumn ?? vscode.ViewColumn.One);
    const existing = panels.get(target.fsPath);
    if (existing) {
      existing.panel.reveal(column, toSide);
      existing.show(name);
      return;
    }
    const panel = vscode.window.createWebviewPanel(VIEW_TYPE, `Preview ${path.basename(target.fsPath)}`, { viewColumn: column, preserveFocus: toSide }, {
      enableScripts: true,
      localResourceRoots: [vscode.Uri.joinPath(context.extensionUri, "out"), vscode.Uri.joinPath(context.extensionUri, "media")],
    });
    adopt(panel, initialState(target.fsPath, name));
  };

  const lenses = new LensProvider(deps);
  for (const doc of vscode.workspace.textDocuments) lenses.refresh(doc);

  context.subscriptions.push(
    vscode.commands.registerCommand("myla.openPreview", (uri?: vscode.Uri, name?: string) => open(false, uri, name)),
    vscode.commands.registerCommand("myla.openPreviewToSide", (uri?: vscode.Uri, name?: string) => open(true, uri, name)),
    vscode.window.registerWebviewPanelSerializer(VIEW_TYPE, {
      async deserializeWebviewPanel(panel: vscode.WebviewPanel, state: ToolbarState | undefined) {
        if (!state?.file) {
          panel.dispose();
          return;
        }
        adopt(panel, { ...initialState(state.file, state.preview), themeChoice: state.themeChoice, locale: state.locale ?? "", scale: state.scale, size: state.size });
      },
    }),
    vscode.languages.registerCodeLensProvider({ language: "myla", scheme: "file" }, lenses),
    lenses,
    vscode.workspace.onDidOpenTextDocument((doc) => lenses.refresh(doc)),
    vscode.workspace.onDidCloseTextDocument((doc) => lenses.forget(doc)),
    vscode.workspace.onDidSaveTextDocument((doc) => {
      lenses.refresh(doc);
      panels.get(doc.uri.fsPath)?.saved();
    }),
    vscode.window.onDidChangeActiveColorTheme(() => panels.forEach((p) => p.themeChanged())),
    vscode.workspace.onDidGrantWorkspaceTrust(() => {
      panels.forEach((p) => p.trusted());
      vscode.workspace.textDocuments.forEach((d) => lenses.refresh(d));
    }),
  );

  return async () => {
    await Promise.all([...panels.values()].map((p) => p.dispose()));
    panels.clear();
  };
}
