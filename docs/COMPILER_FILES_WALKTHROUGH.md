# SCOPE Compiler Files: Detailed Walkthrough

This note explains the Python files in `compiler/` in beginner-friendly terms. It follows one source program through the analyzer, then explains the purpose of each file and its important functions.

## 1. Big picture: how one analysis works

The compiler package implements a small, educational compiler pipeline. It does not compile machine code and does not run the submitted C program. It reads the source as text, checks it, and prepares information for the interface.

```text
C source text
    ↓
lexer.tokenize       characters → token list
    ↓
parser.parse         tokens → syntax tree + syntax issues
    ↓
semantic.analyze     syntax tree → symbol rows + semantic issues
    ↓
static_analyzer      syntax tree → static issues
    ↓
error_reporter       combines/sorts issues
    ↓
ast_builder          converts tree to a display-friendly shape
    ↓
JSON result for the Flask route and browser
```

The main handoff function is `analyze_source(source)` in `compiler/__init__.py`. Each stage receives the output of an earlier stage. The token list, syntax tree, and diagnostic lists are Python dictionaries and lists, so the information can be passed between files without a database.

## 2. `compiler/__init__.py` — runs the compiler pipeline

This file is the package's public entry point. The Flask application imports `analyze_source` from here rather than calling every compiler phase itself.

### Imports

- `lexer`, `parser`, `semantic`, `static_analyzer`, and `ast_builder` are the project's own compiler modules.
- `sort_issues` comes from `error_reporter.py` and is used to put findings into a predictable order.

### `analyze_source(source)`

1. Calls `lexer.tokenize(source)`. It receives `tokens` and `lexical_issues`.
2. Calls `parser.parse(tokens)`. It receives a `syntax_tree` and `syntax_issues`.
3. Calls `semantic.analyze(syntax_tree)`. It receives symbol table rows and semantic findings.
4. Calls `static_analyzer.analyze(syntax_tree)` for selected source-pattern checks.
5. Joins all four issue lists and sorts them by source line, column, then severity.
6. Counts errors, warnings, and information messages for the dashboard summary.
7. Converts the parser tree with `ast_builder.build_ast` for display.
8. Returns a dictionary containing `tokens`, `syntax`, `symbols`, `ast`, `issues`, and `summary`.

The response has a stable shape. The frontend can use the same result fields regardless of which individual checks found issues. `syntax.passed` is based on whether the parser produced syntax issues; semantic or static warnings do not by themselves change that value.

## 3. `compiler/lexer.py` — lexical analysis

The lexer is also called a scanner. It reads the source one character at a time and groups characters into tokens, the small meaningful units used by the parser.

### Important definitions

- `KEYWORDS` contains reserved words, such as `int`, `return`, and `while`.
- `TYPES` lists type words. It documents type names, although the parser has its own `TYPE_WORDS` set for grammar decisions.
- `OPERATORS` lists multi-character operators. These are checked before single-character operators so that `==` is not split into two `=` tokens.
- `DELIMITERS` lists punctuation such as semicolons, commas, parentheses, and braces.
- `NUMBER` is a regular expression for integer and floating-point number forms, optionally including an exponent or suffix.
- `re` is Python's standard regular-expression library. It recognizes identifiers and numeric constants.

### `tokenize(source)`

The function returns two lists: `(tokens, issues)`. It maintains three values while scanning: the source index `i`, the current `line`, and the current `column`.

Its inner helper `advance(text)` updates the line and column after a piece of source has been consumed. `add(value, token_type, start_line, start_column)` appends a token dictionary. A token includes a sequential number, its original text, category, line, and column.

The main loop checks the next character in this order:

1. Whitespace: update location and skip it.
2. `//` comment: skip through the end of the line.
3. `/* ... */` comment: skip through its closing marker; report an unterminated comment.
4. `#` directive: save that line as a `PREPROCESSOR` token.
5. Quoted text: scan strings and character constants, respecting escaped quotes; report a missing closing quote.
6. Identifier or keyword: match a letter/underscore followed by word characters, then check `KEYWORDS`.
7. Number: match a number using `NUMBER`.
8. Multi-character operator, then single-character operator.
9. Delimiter.
10. Anything else: report an invalid-character lexical error and continue.

Continuing after an invalid character lets the analyzer report more than one issue in a source file. The lexer does not perform grammar checks; for example, it can recognize `+` as an operator, while the parser decides whether `+` is valid at that location.

## 4. `compiler/parser.py` — syntax analysis and parse tree

The parser checks whether the token sequence follows the grammar supported by this project. It uses recursive descent: each method handles a language construct and calls other methods when that construct contains smaller constructs.

### Grammar tables

- `TYPE_WORDS` identifies tokens that can begin a type declaration.
- `ASSIGNMENTS` identifies assignment operators.
- `PRECEDENCE` assigns a priority to operators. Multiplication and division have higher precedence than addition; parentheses are handled as grouped expressions.

### Parser position helpers

`Parser.__init__` stores the token list, starts `position` at zero, and creates an empty issue list.

- `current()` returns the token at the current position, or `None` at the end.
- `value()` returns the current token's text, or the marker `<end>`.
- `take()` returns the current token and moves the position forward.
- `accept(value)` consumes a token only if its text matches.
- `expect(value, message)` consumes a required token, or records an error if it is missing.
- `error(...)` creates a syntax issue using the current token's source location.
- `is_type()` checks whether the next token begins a supported type.

These helpers make the grammar methods easier to read: a method can say “expect a closing parenthesis” instead of manually moving the token index.

### Program and declaration methods

- `parse()` reads file-level content until there are no tokens. It accepts preprocessor lines and declarations beginning with a type. It returns a `Program` node and all syntax issues.
- `node(kind, token, **values)` creates a standard tree node. Nodes contain a `kind`, `line`, and `column`, plus fields specific to that node.
- `parse_type()` consumes one or more type words and returns them as a string.
- `external_declaration()` reads a declaration at file scope. If a name is followed by `(`, it treats it as a function prototype or definition; otherwise it reads a variable declaration.
- `parameters()` reads a function's comma-separated parameter list. A `void` parameter list is treated as having no named parameters.
- `declaration_statement()` reads a local variable declaration.
- `declaration_tail()` reads optional array notation, an optional initializer, and any additional comma-separated names. It also checks for the ending semicolon when requested.

The parser stores each declared variable as a `VariableDeclaration` node. A group of such declarations is wrapped in a `DeclarationStatement` node.

### Statement methods

- `block()` reads `{ ... }` and stores its statements in a `Block` node. It reports a missing closing brace.
- `statement()` looks at the next token and dispatches to the right method: block, declaration, `if`, `while`, `for`, `return`, `break`, `continue`, empty statement, or expression statement.
- `if_statement()` reads an `if` condition, its statement, and an optional `else` statement.
- `while_statement()` reads the condition and loop body.
- `for_statement()` reads the initializer, condition, update, and body. Each of the three clauses may be empty where the grammar allows it.

### Expression methods

- `expression(minimum=1)` reads operators according to `PRECEDENCE`. It calls itself for the right side of an operator. Assignment operators are right-associative; other listed binary operators are left-associative.
- `prefix()` reads the beginning of an expression: a unary operator, literal, identifier, or parenthesized expression. It then reads any following function-call arguments, array index, or postfix `++`/`--`.

The nodes this creates include `Literal`, `Identifier`, `UnaryExpression`, `BinaryExpression`, `AssignmentExpression`, `CallExpression`, `IndexExpression`, and `PostfixExpression`.

### Error recovery

`synchronize()` skips tokens after an error until it finds a likely restart point, such as a semicolon, closing brace, or (at file scope) a type keyword. This allows the parser to continue and report additional syntax problems instead of stopping at the first one.

The module-level `parse(tokens)` function is a small wrapper: it creates a `Parser` and returns its `parse()` result.

## 5. `compiler/symbol_table.py` — declarations and scopes

The symbol table records names declared in the program. It uses ordinary Python dictionaries rather than a database or a special compiler library.

### Stored information

`SymbolTable.__init__` creates a global scope and an `entries` list. Each scope has an ID, a parent ID, and a `symbols` dictionary. `entries` keeps every declaration so local declarations are still available for the final results after a block closes. `next_scope` gives new scopes unique IDs.

- `current` returns the active (innermost) scope.
- `enter_scope(label)` creates a child scope and makes it active.
- `leave_scope()` returns to the parent scope, while keeping the global scope intact.
- `declare(...)` adds a symbol to the active scope. If that name is already declared in that same scope, it returns `None`, which lets semantic analysis report a duplicate declaration.
- `lookup(name)` searches from the active scope outward. This models local variables being able to use names from enclosing scopes.
- `rows()` returns copies of all declarations for the interface. It calculates `usage_count` from reads and writes for display.

Each symbol records its name, type, scope, declaration line, initialization state, reads, writes, usage count, and kind (for example, variable or parameter).

## 6. `compiler/semantic.py` — meaning of names and values

Syntax analysis answers “does this follow the grammar?” Semantic analysis asks basic meaning questions, such as “was this variable declared?” and “does the assigned value have a compatible type?”

### `SemanticAnalyzer.__init__`

Creates a symbol table, an issue list, and a set of recognized built-in functions. The `NUMERIC` set is used for simple numeric compatibility checks.

### `analyze(tree)`

First registers function names so a function can be called even if its definition appears later. It then processes top-level variable declarations and function bodies. Finally, it reports declared variables that have no reads. It returns `(symbol_rows, semantic_issues)`.

### Declaration and function handling

- `declare(node)` tries to add the declaration to the active scope. A duplicate name creates an error. If an initializer exists, the initializer expression is analyzed and checked against the declared type.
- `function(node)` opens a function scope, declares parameters there as initialized, visits the function body, and closes the scope.
- `statement(node)` walks statement nodes. For a block it opens a nested scope, visits the statements, then closes it. It also visits declaration initializers, conditions, return values, loop clauses, and expression statements.

### `expression(node, read=True)`

This recursive method visits an expression and returns a simple inferred type such as `int`, `double`, `char`, `char*`, or `unknown`.

- A literal gets a type based on its token text: strings are `char*`, character literals are `char`, decimal/exponent numbers are `double`, and other numeric literals are `int`.
- An identifier is looked up in the active scopes. If it is missing, the analyzer reports an undeclared-name error. If found, a read increments its read counter; reading a symbol not marked initialized produces a warning.
- An assignment analyzes its right side, verifies that the left side names a declared variable, checks type compatibility, and marks the variable initialized. Compound assignments also read the previous value.
- Binary expressions visit both operands and return a simple resulting type. This is intentionally basic, not full C type inference.
- Increment and decrement expressions update the symbol's initialization and write information.
- A function call checks that an identifier used as the function name is a known function, then analyzes every argument.

### `check_assignment_type(symbol, actual, line)`

Allows matching types and basic numeric-to-numeric assignments. It warns when a floating-point value may lose its fraction in an `int`. Other incompatible assignments receive a type mismatch warning. Unknown types are ignored to avoid producing follow-up warnings when an earlier error already prevents a reliable conclusion.

The module-level `analyze(tree)` function creates a fresh analyzer for each request and returns its result. This prevents symbol information from leaking between separate analyses.

## 7. `compiler/static_analyzer.py` — source-pattern checks

This module looks for a limited set of patterns in the syntax tree. It does not execute the source and does not attempt to prove every possible runtime behavior.

`analyze(tree)` builds a list of issues and defines two recursive visitors:

- `visit(node)` checks binary expressions. It reports division when the right side is the literal zero. It also reports information for a few redundant operations, such as adding zero or multiplying by one. It then visits child dictionaries and lists so nested expressions are checked too.
- `unreachable(node)` looks inside each block. After a `return`, `break`, or `continue`, later statements in the same block are reported as unreachable. It recursively checks nested blocks as well.

The function returns the findings. These are called conservative checks because they only report patterns the implemented tree traversal recognizes.

## 8. `compiler/ast_builder.py` — tree for the interface

The parser's tree contains details needed for semantic analysis. The interface needs a simpler tree with a display label and child nodes.

`build_ast(parser_tree)` defines a recursive helper `convert(node)`:

1. For a dictionary node, it makes a label from the node kind and simple values such as a variable name or operator.
2. It skips source-location fields (`line` and `column`) in the label, but preserves the line in the display node.
3. Nested dictionaries become child nodes; lists of dictionaries become multiple child nodes.
4. It returns a small object with `name`, `line`, and `children`.

This conversion does not change the parser tree used by semantic and static analysis. It only prepares a second representation for display.

## 9. `compiler/error_reporter.py` — consistent findings

- `make_issue(...)` builds every issue with the same fields: category, severity, message, description, line, column, explanation, and suggestion. This consistency means the frontend can display issues from different compiler phases in the same layout.
- `sort_issues(issues)` orders issues by line and column, then places errors before warnings and information at the same location.

The Flask route serializes these dictionaries as JSON. Python's Flask JSON support sends that data to the browser without the compiler modules needing to know anything about HTML.

## 10. Libraries and language features used

- **Python standard library `re`:** used in the lexer to match identifier and number patterns. It does not require a separate installation.
- **Python lists:** store tokens, AST children, symbol entries, and diagnostics in order.
- **Python dictionaries:** represent tokens, syntax nodes, symbols, and JSON response data as named fields.
- **Python sets and tuples:** represent groups of keywords, types, delimiters, and operators for quick membership checks.
- **Python functions and recursion:** recursive descent parsing, tree traversal, and nested expression analysis.
- **Flask:** used by `app.py` for HTTP routes and JSON responses; Flask is the web framework, not a compiler library.

The compiler modules do not use a parser generator, a C compiler, an AI service, or a package that executes user code.

## 11. Important limitations to explain in a viva

This is a teaching analyzer for a documented subset of C. It is not a complete C compiler. The parser supports the grammar represented by its methods; advanced C constructs and full C type/conversion rules are outside its scope. Semantic checks are approximate, and static checks look for selected syntax-tree patterns. Therefore, the application should describe findings as checks the project implements, not as proof that any program is completely correct or incorrect.

## 12. A short viva explanation

“When a user submits C text, the lexer scans characters and produces tokens with line and column locations. The recursive-descent parser consumes those tokens according to grammar rules and creates a syntax tree. Semantic analysis walks that tree and uses a nested-scope symbol table to check declared names, basic initialization, and simple type compatibility. Static analysis searches the same tree for a few recognizable issues. Finally, the project combines and sorts diagnostics, creates a display version of the AST, and returns all results as JSON. The application analyzes source text only; it does not execute the C program.”
