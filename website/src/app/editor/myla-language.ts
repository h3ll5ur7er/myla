import { HighlightStyle, LanguageSupport, StreamLanguage, syntaxHighlighting } from '@codemirror/language';
import { tags as t } from '@lezer/highlight';
import { MylaState, token } from './myla-tokens';

export { BUILTINS, CONSTANTS, KEYWORDS, TYPES, token } from './myla-tokens';
export type { MylaState } from './myla-tokens';

// Myla's syntax for CodeMirror (MYLA-633, D208): the tokens of
// myla-tokens.ts as a stream language, and their colours.

export const mylaStream = StreamLanguage.define<MylaState>({
  name: 'myla',
  startState: () => ({ stack: [], comment: false }),
  copyState: (s) => ({ stack: s.stack.map((f) => ({ ...f })), comment: s.comment }),
  token,
  languageData: { commentTokens: { line: '//', block: { open: '/*', close: '*/' } }, closeBrackets: { brackets: ['(', '[', '{', '"', "'"] } },
  tokenTable: {
    keyword: t.keyword,
    self: t.self,
    atom: t.bool,
    typeName: t.typeName,
    function: t.function(t.variableName),
    standard: t.standard(t.function(t.variableName)),
    variableName: t.variableName,
    string: t.string,
    'string.special': t.character,
    number: t.number,
    comment: t.comment,
    meta: t.meta,
    operator: t.operator,
    punctuation: t.punctuation,
  },
});

export const mylaHighlight = HighlightStyle.define([
  { tag: [t.keyword, t.self], color: 'var(--tok-keyword)', fontWeight: '500' },
  { tag: t.typeName, color: 'var(--tok-type)' },
  { tag: [t.function(t.variableName), t.standard(t.function(t.variableName))], color: 'var(--tok-function)' },
  { tag: [t.string, t.character], color: 'var(--tok-string)' },
  { tag: t.number, color: 'var(--tok-number)' },
  { tag: t.bool, color: 'var(--tok-constant)' },
  { tag: t.comment, color: 'var(--tok-comment)', fontStyle: 'italic' },
  { tag: t.meta, color: 'var(--tok-attribute)' },
  { tag: t.operator, color: 'var(--tok-operator)' },
  { tag: t.punctuation, color: 'var(--text-muted)' },
]);

export function myla(): LanguageSupport {
  return new LanguageSupport(mylaStream, [syntaxHighlighting(mylaHighlight)]);
}
