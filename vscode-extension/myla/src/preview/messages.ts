// What the preview panel (panel.ts, in the extension) and its page
// (webview/main.ts, in the webview) say to each other with postMessage.
// Types only: both sides import it, neither runs it.
import type { FrameMessage, InputMessage, PreviewInfo } from "./protocol.ts";

export type StateKind = "idle" | "checking" | "building" | "starting" | "showing" | "error" | "stopped";

/** What went wrong, with a place to go to when there is one. */
export interface PreviewError {
  message: string;
  file?: string;
  line?: number;
  /** More text: the compiler's whole output, the process's standard error. */
  detail?: string;
}

export interface SessionStatus {
  kind: StateKind;
  error?: PreviewError;
  /** A picture has been shown (it stays, dimmed under an error). */
  hasPicture: boolean;
}

export interface Size {
  width: number;
  height: number;
}

/** The theme picker: VS Code's (the default), or one of the two. */
export type ThemeChoice = "follow" | "light" | "dark";

/** What the toolbar shows and what a window reload restores (the page keeps it with `setState`). */
export interface ToolbarState {
  file: string;
  fileName: string;
  previews: PreviewInfo[];
  preview?: string;
  themeChoice: ThemeChoice;
  /** The locale picked, "": the texts' own language. */
  locale: string;
  /** The locales to pick from. */
  locales: string[];
  scale: number;
  /** The size picked, in points; null: the preview's own. */
  size: Size | null;
  /** The size shown when `size` is null. */
  ownSize: Size;
}

export type ToPage =
  | { type: "toolbar"; toolbar: ToolbarState }
  | { type: "status"; status: SessionStatus }
  | { type: "frame"; frame: FrameMessage["frame"] }
  /** The pointer's shape over the picture, as CSS names it. */
  | { type: "cursor"; cursor: string };

export type FromPage =
  | { type: "ready"; devicePixelRatio: number }
  | { type: "input"; message: InputMessage }
  | { type: "select"; preview: string }
  | { type: "theme"; choice: ThemeChoice }
  | { type: "locale"; locale: string }
  | { type: "size"; size: Size | null; scale: number }
  | { type: "reload" }
  | { type: "open"; file: string; line: number };
