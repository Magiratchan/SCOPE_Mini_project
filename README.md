# SCOPE — C Static Code Analyzer

SCOPE is a small Compiler Design laboratory project. It reads C source as text and reports selected lexical, syntax, semantic, and static-analysis findings. It does **not** compile or execute uploaded programs.

## Objectives

- Demonstrate how a lexer turns source into tokens.
- Use a simple recursive-descent parser to check a documented C subset.
- Build a basic abstract syntax tree (AST).
- Track variables in nested dictionary-based scopes.
- Report selected name, initialization, type, and source-pattern issues.
- Present results in a local Flask web application.

## Technologies

- Python 3.10 or newer
- Flask
- HTML5, CSS3, and vanilla JavaScript
- Python regular expressions and dictionaries

## Compiler techniques

1. **Lexical analysis:** `compiler/lexer.py` reads source characters and emits token dictionaries with type, value, line, and column. It skips comments and reports invalid characters and unclosed literals/comments.
2. **Syntax analysis:** `compiler/parser.py` uses recursive-descent routines for declarations and statements. A precedence-climbing expression routine handles arithmetic, comparisons, logical operators, and assignments.
3. **AST:** `compiler/ast_builder.py` converts parser nodes into a display tree.
4. **Semantic analysis:** `compiler/semantic.py` checks declarations, duplicate names, scope lookup, reads before initialization, unused names, and basic type mismatches.
5. **Symbol table:** `compiler/symbol_table.py` stores names in nested Python dictionaries and returns rows for the interface.
6. **Static analysis:** `compiler/static_analyzer.py` checks literal division by zero, a few redundant expressions, and statements after return/break/continue.
7. **Diagnostics:** `compiler/error_reporter.py` keeps severity, category, location, explanation, and suggested correction consistent.

## Supported C subset and limitations

Supported constructs include basic scalar declarations, assignments, arithmetic and relational expressions, function definitions/prototypes and calls, blocks, `if`/`else`, `while`, `for`, `return`, `break`, and `continue`. The lexer recognizes preprocessor lines but does not expand macros. This is not a complete C compiler. Complex pointer/array rules, structs/unions, full typedef handling, all conversions, and the full C standard library are not implemented. Static warnings are limited to patterns the code can identify conservatively.

## Folder structure

```text
scope-c-static-analyzer/
├── app.py
├── requirements.txt
├── README.md
├── compiler/
│   ├── lexer.py
│   ├── parser.py
│   ├── ast_builder.py
│   ├── semantic.py
│   ├── symbol_table.py
│   ├── static_analyzer.py
│   ├── error_reporter.py
│   └── __init__.py
├── templates/index.html
├── static/css/style.css
├── static/js/script.js
├── samples/
└── tests/test_analyzer.py
```

## Windows 11 installation and execution

Open PowerShell in this project directory and run:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

If you use Command Prompt instead of PowerShell, activate with `venv\Scripts\activate.bat`.

Open **http://127.0.0.1:5000** in your browser. Keep the terminal open while using SCOPE. To stop the server, press `Ctrl+C` in that terminal. If port 5000 is already in use, close the other local server before starting this app.

## Tests

With the virtual environment active, run:

```powershell
python -m unittest discover -s tests -v
```

The tests cover a valid program, missing semicolon, undeclared and duplicate variables, uninitialized reads, type mismatches, unmatched braces, unused variables, invalid expressions, multiple findings, token locations/special characters, AST creation, and Flask routes when Flask is installed.

## Sample inputs and expected results

- `samples/valid.c` — no syntax or semantic errors; tokens and symbols are displayed.
- `samples/syntax_error.c` — missing-semicolon diagnostic.
- `samples/semantic_error.c` — undeclared-name diagnostic.
- `samples/unused_variable.c` — unused-variable warning.

The UI also provides these examples from its **Load sample** menu. Upload `.c` or `.h` files up to 1 MB; the browser reads them as plain text and sends that text to Flask. Special characters are kept in the textarea as source characters. Download saves the editor contents as a `.c` file.

## Beginner guide to the Python files

- `app.py`: starts Flask, serves the interface, validates JSON input, and calls the analysis pipeline.
- `compiler/lexer.py`: scans one character at a time and creates the token list.
- `compiler/parser.py`: checks the token order against small grammar rules and creates parser dictionaries.
- `compiler/ast_builder.py`: makes the parser dictionaries easier to display as a tree.
- `compiler/semantic.py`: walks the tree and checks names, initialization, scopes, and basic type compatibility.
- `compiler/symbol_table.py`: stores symbols and nested scopes with Python dictionaries.
- `compiler/static_analyzer.py`: looks for a small list of source patterns without running the code.
- `compiler/error_reporter.py`: creates and sorts consistent diagnostics.
- `compiler/__init__.py`: connects each compiler phase and builds the response summary.

## Future enhancements

The project could add a fuller C grammar, better type conversion rules, function parameter checking, array/pointer semantics, test coverage for more grammar cases, and exportable analysis reports.
