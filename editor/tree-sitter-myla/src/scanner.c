// scanner.c: the external scanner of the Myla tree-sitter grammar (MYLA-993).
// Written by hand (not generated): grammar/myla.ebnf's `@scanner NL CONT_NL`
// gives it the line-break tokens.
//
// A line break is a NL token (it ends a statement where the grammar allows
// one), unless the next line with code continues the statement (D315,
// MYLA-589): it starts with `.` and a name or a tuple's index, unless it is
// a match arm's pattern (`.Red => 1`), or with a binary operator that can't
// begin an expression: `+ * / % && || == != < <= << > >= >> & | ^ |>` or
// `as`; not `-`, `!`, `(`, `[`, `..`, nor a compound assignment (`+=`). Then
// it is a CONT_NL, which the grammar skips as an extra. Blank lines and
// comments may stand between the two lines. The rules are those of
// `next_line_continues`, `pattern_at` and `arrow_on_line` in
// selfhost/lexer.my; keep the two in step. The lexer also never continues
// after a line that ends in `{` or `;`; the scanner can't see that token,
// so a block's first line that starts with `.name` or an operator is read
// as continuing (the compiler rejects it either way).

#include "tree_sitter/parser.h"

#include <stdbool.h>
#include <stdint.h>

enum TokenType { NL, CONT_NL };

void *tree_sitter_myla_external_scanner_create(void) { return NULL; }
void tree_sitter_myla_external_scanner_destroy(void *payload) { (void)payload; }
unsigned tree_sitter_myla_external_scanner_serialize(void *payload, char *buffer) {
    (void)payload;
    (void)buffer;
    return 0;
}
void tree_sitter_myla_external_scanner_deserialize(void *payload, const char *buffer, unsigned length) {
    (void)payload;
    (void)buffer;
    (void)length;
}

static void next(TSLexer *lexer) { lexer->advance(lexer, false); }

static bool is_blank(int32_t c) { return c == ' ' || c == '\t'; }
static bool is_digit(int32_t c) { return c >= '0' && c <= '9'; }

// Identifiers are Unicode (D72); any non-ASCII character counts here, which
// is enough to tell a name from an operator or a bracket.
static bool is_ident_start(int32_t c) {
    return c == '_' || (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || c >= 0x80;
}
static bool is_ident_continue(int32_t c) { return is_ident_start(c) || is_digit(c); }

// Past a string or character literal whose quote is the lookahead, to the
// closing quote on the same line.
static void skip_quoted(TSLexer *lexer) {
    int32_t quote = lexer->lookahead;
    next(lexer);
    while (!lexer->eof(lexer) && lexer->lookahead != quote && lexer->lookahead != '\n') {
        if (lexer->lookahead == '\\') next(lexer);
        if (!lexer->eof(lexer)) next(lexer);
    }
    if (!lexer->eof(lexer)) next(lexer);
}

// Whether the rest of the line has a `=>` outside brackets before a `,` or
// `;` outside them (lexer.my's arrow_on_line).
static bool arrow_on_line(TSLexer *lexer) {
    int depth = 0;
    while (!lexer->eof(lexer)) {
        int32_t c = lexer->lookahead;
        if (c == '\n' && depth == 0) return false;
        if (c == '(' || c == '[' || c == '{') {
            depth++;
        } else if (c == ')' || c == ']' || c == '}') {
            depth--;
            if (depth < 0) return false;
        } else if ((c == ',' || c == ';') && depth == 0) {
            return false;
        } else if (c == '=') {
            next(lexer);
            if (lexer->lookahead == '>' && depth == 0) return true;
            continue;
        } else if (c == '/') {
            next(lexer);
            if (lexer->lookahead == '/') {
                while (!lexer->eof(lexer) && lexer->lookahead != '\n') next(lexer);
            }
            continue;
        } else if (c == '"' || c == '\'') {
            skip_quoted(lexer);
            continue;
        }
        next(lexer);
    }
    return false;
}

// Whether the name that is the lookahead, after a line's leading `.`, begins
// a match arm's pattern: the name, a payload in parentheses, then `=>`, or a
// `|` or `if` with a `=>` later on the line (lexer.my's pattern_at).
static bool pattern_at(TSLexer *lexer) {
    while (is_ident_continue(lexer->lookahead)) next(lexer);
    while (is_blank(lexer->lookahead)) next(lexer);
    if (lexer->lookahead == '(') {
        int depth = 0;
        while (!lexer->eof(lexer)) {
            int32_t c = lexer->lookahead;
            if (c == '(' || c == '[' || c == '{') {
                depth++;
            } else if (c == ')' || c == ']' || c == '}') {
                depth--;
                if (depth == 0) break;
            } else if (c == '"' || c == '\'') {
                skip_quoted(lexer);
                continue;
            }
            next(lexer);
        }
        if (lexer->eof(lexer)) return false;
        next(lexer);
        while (is_blank(lexer->lookahead)) next(lexer);
    }
    if (lexer->eof(lexer)) return false;
    int32_t c = lexer->lookahead;
    next(lexer);
    int32_t d = lexer->lookahead;
    if (c == '=') return d == '>';
    if (c == '|') return d != '|' && d != '>' && d != '=' && arrow_on_line(lexer);
    if (c == 'i' && d == 'f') {
        next(lexer);
        return !is_ident_continue(lexer->lookahead) && arrow_on_line(lexer);
    }
    return false;
}

// Whether the next line with code continues the statement before it; the
// lookahead is just past the line break (lexer.my's next_line_continues).
static bool next_line_continues(TSLexer *lexer) {
    for (;;) {
        int32_t c = lexer->lookahead;
        if (lexer->eof(lexer)) return false;
        if (c == ' ' || c == '\t' || c == '\r' || c == '\n') {
            next(lexer);
            continue;
        }
        if (c != '/') break;
        next(lexer);
        if (lexer->lookahead == '/') {
            while (!lexer->eof(lexer) && lexer->lookahead != '\n') next(lexer);
        } else if (lexer->lookahead == '*') {
            next(lexer);
            for (;;) {
                if (lexer->eof(lexer)) return false;
                int32_t e = lexer->lookahead;
                next(lexer);
                if (e == '*' && lexer->lookahead == '/') {
                    next(lexer);
                    break;
                }
            }
        } else {
            return lexer->lookahead != '=';    // `/`, not `/=`
        }
    }
    int32_t c = lexer->lookahead;
    next(lexer);
    int32_t d = lexer->lookahead;
    switch (c) {
    case '.':
        if (d == '.') return false;
        while (is_blank(lexer->lookahead)) next(lexer);
        if (is_digit(lexer->lookahead)) return true;
        return is_ident_start(lexer->lookahead) && !pattern_at(lexer);
    case '+': case '*': case '%': case '^': case '&': case '|':
        return d != '=';                       // not `+=` …; `&&` `||` `|>` go on
    case '=': case '!':
        return d == '=';                       // `==` `!=`, not `=` `=>` `!x`
    case '<': case '>':
        if (d != c) return true;               // `<` `<=` `>` `>=`
        next(lexer);
        return lexer->lookahead != '=';        // `<<` `>>`, not `<<=` `>>=`
    case 'a':
        if (d != 's') return false;
        next(lexer);
        return !is_ident_continue(lexer->lookahead);   // `as`, not `ast`
    default:
        return false;
    }
}

bool tree_sitter_myla_external_scanner_scan(void *payload, TSLexer *lexer, const bool *valid_symbols) {
    (void)payload;
    if (!valid_symbols[NL] && !valid_symbols[CONT_NL]) return false;
    while (lexer->lookahead == ' ' || lexer->lookahead == '\t' || lexer->lookahead == '\r') {
        lexer->advance(lexer, true);
    }
    if (lexer->lookahead != '\n') return false;
    next(lexer);
    lexer->mark_end(lexer);
    if (valid_symbols[CONT_NL] && next_line_continues(lexer)) {
        lexer->result_symbol = CONT_NL;
        return true;
    }
    if (!valid_symbols[NL]) return false;
    lexer->result_symbol = NL;
    return true;
}
