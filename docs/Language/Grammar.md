# Grammar

The exact syntax of Myla, as rules (EBNF). You need this page to write a tool that reads Myla, or to settle a doubt; to learn how to write something, see [[Language]].

**How to read a rule:** `name = … ;` says what a `name` is made of. `"x"` is that text, `A B` is A followed by B, `A | B` is one or the other, `( … )` groups, `?` means optional, `*` any number of times, `+` at least once, `/…/` is a set of characters. Names in capitals are single words or symbols (tokens). `(* … *)` is a comment.

**Lines:** `NL` is a line break, `SEP` a line break or `;`. Where a rule names neither, a line break isn't allowed. No `NL` counts inside `( )` and `[ ]`, after a line that ends with a binary operator (but `>`), `=`, `=>`, `->` or `,`, or before a line that starts with `.name` or a binary operator other than `-`; `CONT_NL` marks these last places ([[Language/Lexical-structure#statements-and-lines]]).

[TOC]

## Tokens

```ebnf
IDENT          = ident_start ident_char* ;   (* Unicode identifiers *)
INT            = ( digits | "0x" hexdigits | "0b" bindigits | "0o" octdigits ) int_suffix? ;
TUPLE_INDEX    = digits | "0x" hexdigits | "0b" bindigits | "0o" octdigits ;
FLOAT          = digits ( "." digits exponent? | exponent ) float_suffix? | digits float_suffix ;
CHAR           = "'" ( char_char | escape ) "'" ;
STRING         = '"' ( string_char | escape )* '"' ;
FSTRING_TEXT   = ( fstring_char | escape )+ ;
FORMAT_SPEC    = ":" spec_char* ;   (* a hole's format spec *)
COMMENT        = "//" line_char* | "/*" not_star* ( "*"+ not_star_slash not_star* )* "*"+ "/" ;
NL             = /\n/ ;

ident_start    = /[_\p{XID_Start}]/ ;
ident_char     = /\p{XID_Continue}/ ;
digit          = /[0-9]/ ;
hexdigit       = /[0-9a-fA-F]/ ;
digits         = digit ( "_"? digit )* ;
hexdigits      = hexdigit ( "_"? hexdigit )* ;
bindigits      = /[01]/ ( "_"? /[01]/ )* ;
octdigits      = /[0-7]/ ( "_"? /[0-7]/ )* ;
int_suffix     = ( "i" | "u" ) ( "8" | "16" | "32" | "64" ) ;
float_suffix   = "f32" | "f64" ;
exponent       = ( "e" | "E" ) ( "+" | "-" )? digits ;
escape         = "\" ( "n" | "t" | "r" | "0" | "\" | '"' | "'" | "u{" hexdigit+ "}" ) ;
               (* \u{…}: 1 to 6 hex digits naming a Unicode scalar value *)
char_char      = /[^'\\\n]/ ;
string_char    = /[^"\\\n]/ ;
fstring_char   = /[^"{}\\\n]/ ;
spec_char      = /[^"{}\\\n]/ ;
line_char      = /[^\n]/ ;
not_star       = /[^*]/ ;
not_star_slash = /[^*\/]/ ;
```

The lexer also checks what this grammar can't say: an integer literal fits 64 bits, a `\u{…}` escape names a Unicode scalar value, and f-string holes aren't empty.

## Declarations

```ebnf
program = SEP* ( declaration ( SEP+ declaration )* SEP* )? ;
SEP          = NL | ";" ;
CONT_NL      = NL+ ;   (* line breaks before a line that continues: it starts
                          with "." and a name or with a binary operator other
                          than "-" *)

declaration  = attribute* ( "pub"? item_decl | impl_decl ) | import_decl | "pub" pub_import ;
item_decl    = struct_decl | enum_decl | fun_decl | trait_decl | typealias_decl | const_decl | view_decl ;

attribute    = "#" IDENT ( "(" attr_args? ")" )? ( "[" expr_list? "]" )? NL* ;
attr_args    = NL+ | NL* attr_arg NL* ( "," NL* attr_arg NL* )* ( "," NL* )? ;
attr_arg     = IDENT ":" expression | expression ;
expr_list    = NL+ | NL* expression NL* ( "," NL* expression NL* )* ( "," NL* )? ;

struct_decl  = ( "struct" | "actor" ) IDENT type_params? "{" NL* ( field ( "," NL* field )* ","? NL* )? "}" ;
field        = "priv"? IDENT ":" type ;                (* priv: its package's only *)

enum_decl    = "enum" IDENT type_params? "{" NL* ( variant ","? NL* )* "}" ;
variant      = IDENT ( "(" type ( "," type )* ","? ")" )? ;

fun_decl     = "async"? "fun" IDENT generics? "(" NL* ( param NL* ( "," NL* param NL* )* ( "," NL* )? )? ")" ( "->" NL* type )? block ;
param        = IDENT ":" type ( "=" NL* expression )? ;   (* a default *)
generics     = "<" generic ( "," generic )* ","? ">" ;
generic      = IDENT ( ":" trait_bound ( "+" trait_bound )* )? ;
trait_bound  = IDENT ( "." IDENT )* type_args? ;   (* I: Iterator<T>, a generic trait with its arguments; m.Trait, a module's *)
type_params  = "<" IDENT ( "," IDENT )* ","? ">" ;

impl_decl    = "impl" generics? ( type | named_type "for" type ) "{" SEP* ( method SEP* )* "}" ;
method       = attribute* "priv"? method_head block ;
method_head  = "async"? "fun" IDENT generics? "(" NL* method_params? ")" ( "->" NL* type )? ;
method_params = ( receiver | param ) NL* ( "," NL* param NL* )* ( "," NL* )? ;
              (* without a receiver: a trait's function, called on a type *)
receiver     = "self" | "var" "self" ;

trait_decl   = "trait" IDENT type_params? "{" SEP* ( method_head SEP* )* "}" ;

view_decl    = "view" IDENT "(" NL* ( param NL* ( "," NL* param NL* )* ( "," NL* )? )? ")"
               "{" SEP* ( view_member SEP+ )* view_body SEP* ( fun_decl SEP* )* "}" ;
               (* a view's own state as slots: one body, helpers beside it *)
view_member  = "state" IDENT ( ":" type )? "=" NL* expression | "key" expression | fun_decl ;
view_body    = "body" block ;
               (* a state's type is its first value's unless written; key *)

typealias_decl = "typealias" IDENT "=" NL* type ;
const_decl   = "const" IDENT ":" type "=" NL* expression ;

import_decl  = "import" import_path ( "as" IDENT )? | from_import ;
pub_import   = "import" import_path "as" IDENT | from_import ;
from_import  = "from" import_path "import" import_item ( "," NL* import_item )* ","? ;
import_path  = ( "." | ".." )* path_segment ( "." path_segment )* ;
path_segment = IDENT | prim_type ;   (* a type's keyword names a module too, std.str *)
import_item  = IDENT ( "as" IDENT )? ;
```

## Types

```ebnf
type          = prim_type | named_type | "[" type "]" | "[" type ":" type "]"
              | "(" ")" | tuple_type | function_type | object_type ;   (* "()": the unit type *)
named_type    = IDENT ( "." IDENT )* type_args? ;   (* m.T: a module's type *)
type_args     = "<" type ( "," type )* ","? ">" ;
prim_type     = "bool" | "str" | "int8" | "int16" | "int32" | "int64"
              | "uint8" | "uint16" | "uint32" | "uint64" ;
tuple_type    = "(" type "," ( type ( "," type )* ","? )? ")" ;
function_type = "async"? "(" ( type ( "," type )* ","? )? ")" "->" NL* type ;
object_type   = "any" trait_bound ( "+" trait_bound )* ;   (* a value of any type with these traits *)
```

## Statements

```ebnf
block       = "{" SEP* ( statement ( SEP+ statement )* SEP* )? "}" ;
statement   = var_decl | let_else | async_let | if_stmt | while_stmt | for_stmt | return_stmt | become_stmt
            | "break" | "continue" | defer_stmt | assignment | expression ;

var_decl    = ( "let" | "var" ) ( IDENT | bind_tuple ) ( ":" type )? "=" NL* expression ;
async_let   = "async" "let" IDENT ( ":" type )? "=" NL* expression ;   (* a child task *)
let_else    = "let" variant_pattern ( "|" base_pattern )* "=" expression "else" block ;   (* a pattern that can fail; the else block leaves *)
bind_tuple  = "(" bind_elem "," ( bind_elem ( "," bind_elem )* ","? )? ")" ;
bind_elem   = IDENT | "(" ")" | bind_tuple ;                  (* the name "_" discards *)

if_stmt     = "if" ( cond | let_cond ) block ( NL* "else" ( if_stmt | block ) )? ;
let_cond    = "let" pattern "=" cond ;   (* if let, while let *)
while_stmt  = "while" ( cond | let_cond ) block ;
for_stmt    = "for" ( IDENT | bind_tuple ) "in" cond ( ".." cond )? block ;   (* a tuple binds its parts *)
cond        = expression ;                          (* without struct literals *)
return_stmt = "return" ( expression ( "," NL* expression )* )? ;   (* a, b is a tuple *)
become_stmt = "become" expression ;                (* a call *)
defer_stmt  = "defer" block ;                      (* runs as its block ends *)

assignment  = place ( "=" | compound_op ) NL* expression ;
compound_op = "+=" | "-=" | "*=" | "/=" | "%=" | "&=" | "|=" | "^=" | "<<=" | ">>=" ;   (* place = place op expression *)
place       = ( IDENT | "self" | "(" place ")" )
              ( CONT_NL? "." IDENT | "[" index_part "]" )* ;
```

## Expressions

```ebnf
expression  = pipe ;
pipe        = logic_or ( CONT_NL? "|>" NL* logic_or )* ;
logic_or    = logic_and ( CONT_NL? "||" NL* logic_and )* ;
logic_and   = equality ( CONT_NL? "&&" NL* equality )* ;
equality    = comparison ( CONT_NL? ( "==" | "!=" ) NL* comparison )* ;
comparison  = bit_or ( CONT_NL? ( ( "<" | "<=" | ">=" ) NL* | ">" ) bit_or )* ;
bit_or      = bit_xor ( CONT_NL? "|" NL* bit_xor )* ;
bit_xor     = bit_and ( CONT_NL? "^" NL* bit_and )* ;
bit_and     = shift ( CONT_NL? "&" NL* shift )* ;
shift       = term ( CONT_NL? ( "<<" NL* | ">>" ) term )* ;   (* two touching "<" or ">" *)
term        = factor ( ( CONT_NL? "+" | "-" ) NL* factor )* ;
factor      = cast ( CONT_NL? ( "*" | "/" | "%" ) NL* cast )* ;
cast        = unary ( CONT_NL? "as" type )* ;
unary       = ( "-" | "!" | "~" ) unary | "await" unary
            | postfix | lambda ;
              (* the parser also lets a suffix follow a lambda whose body
                 can't take it, as in (x) => x as T [0]; write ((x) => …)[0] *)
postfix     = primary ( "(" call_args? ")" trailing_block? | "[" NL* index_part NL* "]"
                      | CONT_NL? "." member | "?" )* ;
member      = IDENT | TUPLE_INDEX | generic_call | block_call ;   (* x.on_tap { … }: a method with only a trailing block *)
call_args   = NL+ | NL* call_arg NL* ( "," NL* call_arg NL* )* ( "," NL* )? ;
call_arg    = "_" | IDENT ":" expression | expression ;
              (* "_" alone: a partial-application hole; name: value, a named
                 argument *)
index_part  = bound | bound? ":" bound? ( ":" expression? )? ;
bound       = "^" expression | expression ;   (* "^n": the n-th from the end *)

primary     = INT | FLOAT | CHAR | STRING | fstring | "true" | "false"
            | "self" | IDENT | block_call | generic_call | struct_literal | "(" NL* expression NL* ")"
            | "(" NL* ")" | tuple | list | map | match_expr | if_expr
            | prim_type "." member
            | "." IDENT | "$" IDENT ( "." IDENT )* ;
              (* "()": the unit value; int64.zero(): a type's function;
                 .Name: a variant of the enum the context expects,
                 never at the start of a line; $f, $form.title: a binding to a
                 view's state field; "action" block, a block_call by its
                 shape, is an action block *)
generic_call = IDENT type_args "(" call_args? ")" trailing_block? ;
block_call = IDENT trailing_block ;
trailing_block = block ;
              (* a call's last argument, on its line: a lambda's body
                 where the last parameter has a function type; after a name
                 alone, "{ }" and "{ name:" start a struct literal instead *)
              (* f<T>(…), m.f<T>(…), x.method<T>(…): after a name, the
                 parser tries "<" as type arguments, kept when they close and
                 "(" follows, else "<" compares; in a list, map or tuple
                 literal's element a comma ends them, and an f-string's hole
                 is parsed on its own *)
fstring     = 'f"' ( FSTRING_TEXT | "{{" | "}}"
                   | "{" expression FORMAT_SPEC? "}" )* '"' ;
              (* lowered by the lexer to: format(STRING, expression, …) *)
if_expr     = "if" ( cond | let_cond ) block NL* "else" ( if_expr | block ) ;   (* an if used as a value *)
struct_literal = IDENT "{" NL* ( field_init ( "," NL* field_init )* ","? NL* )? "}" ;
field_init  = IDENT ":" expression ;
tuple       = "(" NL* expression NL* "," NL* ( expression NL* ( "," NL* expression NL* )* ( "," NL* )? )? ")" ;
lambda      = "async"? "(" NL* ( lambda_param NL* ( "," NL* lambda_param NL* )* ( "," NL* )? )? ")" "=>" NL* ( block | expression ) ;
lambda_param = IDENT ( ":" type )? ;
list        = "[" NL* ( list_element NL* ( "," NL* list_element NL* )* ( "," NL* )? )? "]" ;
list_element = expression | list_if | list_for ;   (* if and for as elements *)
list_if     = "if" cond element_block ( NL* "else" "if" cond element_block )* ;   (* with a final else it is an if_expr *)
list_for    = "for" ( IDENT | bind_tuple ) "in" cond ( ".." cond )? element_block ;
element_block = "{" SEP* ( statement SEP+ )* ( expression | list_if ) SEP* "}" ;   (* its value is the element *)
map         = "[" NL* ":" "]"
            | "[" NL* map_entry NL* ( "," NL* map_entry NL* )* ( "," NL* )? "]" ;
map_entry   = expression ":" expression ;

match_expr  = "match" cond "{" NL* ( block_arm ARM_SEP? | expr_arm ARM_SEP )*
              ( block_arm ARM_SEP? | expr_arm ARM_SEP? ) "}" ;
ARM_SEP     = "," NL* | NL+ ;
block_arm   = pattern ( "if" guard )? "=>" NL* block ;
expr_arm    = pattern ( "if" guard )? "=>" NL* expression ;
guard       = expression ;                          (* without struct literals *)
```

## Patterns

```ebnf
pattern       = base_pattern ( "|" base_pattern )* ;
base_pattern  = INT | CHAR | STRING | "true" | "false" | "-" INT
              | "_" | IDENT | variant_pattern | "(" ")" | tuple_pattern | struct_pattern ;
variant_pattern = IDENT "." IDENT payload? | "." IDENT payload? | IDENT payload ;
payload       = "(" ( pattern ( "," pattern )* ","? )? ")" ;
tuple_pattern = "(" pattern "," ( pattern ( "," pattern )* ","? )? ")" ;
struct_pattern = IDENT "{" NL* ( field_pattern ( "," NL* field_pattern )* ","? NL* )? "}" ;
field_pattern = IDENT ( ":" pattern )? ;
```

## Ambiguities and how they are resolved

- **`{` after a condition** starts the body, never a struct literal: in the heads of `if`, `while`, `for` and `match`, and in guards. Put the literal in parentheses.
- **`( … )`** followed by `=>` is a lambda; `(e)` is grouping; `(e,)` and `(a, b)` are tuples. In a type, `( … ) ->` begins a function type.
- **`<` after a name** opens type arguments when they close with `>` directly before a `(`: `mk<int>()` is a call, `a < b` a comparison. So `f(a < b, c > (d))` is read as one generic call; write `f(a < b, c > d)`. In a list, map or tuple literal and in an f-string's hole, a comma ends the type arguments: `[a < b, c > (d)]` holds two comparisons.
- **`<` after `as`** belongs to the type: write `(x as int) < 5`.
- **`>>`** is a shift in an expression and closes two type arguments in a type.
- **`.name` at the start of a line** continues the line before it, except where it begins a match arm (`.Red => …`).
- **`|`** is "bitwise or" in an expression and separates alternatives in a pattern.
- **A lambda's body** reaches as far as it can: `(x) => x + 1 |> f` is a lambda whose body is `x + 1 |> f`.

### Limits

Expressions, types, blocks and patterns can be nested 256 levels deep (`expression nested too deeply`). One expression can chain about 2,000 operators, calls or `else if` branches; split a longer one with a `let`.

## See also

[[Language/Lexical-structure]], [[Language/Expressions-and-operators#precedence]], [[Language/Statements]].
