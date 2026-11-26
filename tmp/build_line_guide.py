from pathlib import Path
import re

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT / "compiler"
OUTPUT = ROOT / "docs" / "SCOPE_Compiler_Line_by_Line_Guide.docx"
FILES = [
    "lexer.py", "parser.py", "semantic.py", "symbol_table.py",
    "static_analyzer.py", "error_reporter.py",
]

FILE_INTRO = {
    "lexer.py": "The lexer scans characters and groups them into tokens. It also reports invalid characters and unfinished comments or quoted text.",
    "parser.py": "The parser consumes tokens using recursive-descent grammar functions. It builds a syntax tree and reports grammar errors while attempting to continue after mistakes.",
    "semantic.py": "The semantic analyzer walks the syntax tree, checks names and basic types, tracks reads and writes, and reports likely initialization problems.",
    "symbol_table.py": "The symbol table stores declarations by scope. Lookup searches the current scope first and then the surrounding scopes.",
    "static_analyzer.py": "The static analyzer searches the syntax tree for a limited set of recognizable patterns. It never runs the submitted C source.",
    "error_reporter.py": "These helpers give all compiler findings the same fields and sort them by source location and severity.",
}

FUNCTION_NOTES = {
    "lexer.py": {
        "tokenize": "Main scanner. It returns a pair: token dictionaries and lexical issue dictionaries. The loop always advances through the source or stops on an unfinished block comment, preventing an infinite loop.",
        "advance": "Nested helper that updates the current line and column after text is consumed. Newlines reset the column to the position after the final newline.",
        "add": "Nested helper that appends a token with sequential numbering and the source location where it began.",
    },
    "parser.py": {
        "__init__": "Stores the token list and initializes a cursor and a list for syntax diagnostics.",
        "current": "Returns the token under the cursor, or None when the cursor is past the last token.",
        "value": "Returns the current token's text. The special <end> string makes end-of-input errors readable.",
        "take": "Consumes one token by returning it and incrementing the cursor.",
        "accept": "Consumes a token only when its text equals the requested value; otherwise leaves the cursor unchanged.",
        "expect": "Requires a particular token. If it is missing, records a syntax error and returns None.",
        "error": "Creates a syntax diagnostic at the supplied token or current token. At end of input, it falls back to the last token location.",
        "is_type": "Checks whether the next token is one of the parser's supported type words.",
        "parse": "Reads file-scope constructs until input ends. Preprocessor directives become nodes; type keywords begin declarations; other tokens trigger recovery.",
        "node": "Creates a consistent syntax-tree dictionary with kind and source position, then attaches construct-specific fields.",
        "parse_type": "Consumes a sequence of type words and joins them into a type string. Its fallback is int when no type was collected.",
        "external_declaration": "Reads a top-level function prototype, function definition, or variable declaration after parsing its type and name.",
        "parameters": "Reads a function parameter list, supporting empty or void lists and comma-separated typed parameters.",
        "declaration_statement": "Reads a local declaration's type, pointer stars, and first variable name, then delegates the rest of the declaration.",
        "declaration_tail": "Reads arrays, initializers, comma-separated declared names, and optionally the required semicolon.",
        "block": "Reads statements between braces. A cursor-progress guard consumes a token if an erroneous statement did not advance the parser.",
        "statement": "Dispatches based on the next token to the corresponding statement parser, or reads a generic expression statement.",
        "if_statement": "Reads the condition, then branch, and optional else branch and returns an IfStatement node.",
        "while_statement": "Reads the while condition and one body statement.",
        "for_statement": "Reads the three for-loop clauses, allowing omitted clauses, and then reads the body statement.",
        "expression": "Uses operator precedence to build a correctly grouped expression tree. Assignment operators recurse at the same precedence, making them right-associative.",
        "prefix": "Reads a unary expression, literal, identifier, or parenthesized expression, then attaches calls, indexes, or postfix increments/decrements.",
        "synchronize": "Skips tokens after a syntax error until a likely statement or top-level restart token is found.",
        "parse": "Module-level convenience function that constructs a Parser and returns its parse result.",
    },
    "semantic.py": {
        "__init__": "Creates fresh per-analysis state: a symbol table, issue list, and known built-in function names.",
        "analyze": "Registers function names, declares top-level variables, visits function definitions, reports unread declarations, and returns symbol rows plus issues.",
        "declare": "Adds one variable to the current scope, reports duplicate declarations, and checks an initializer when present.",
        "function": "Creates a function scope, declares its parameters as initialized, visits the body, then leaves the scope.",
        "statement": "Recursively visits statements. Blocks and for loops receive scopes; expressions and conditions are passed to expression analysis.",
        "expression": "Recursively checks an expression, resolves identifier names, updates read/write counts, and returns a simple inferred type string.",
        "check_assignment_type": "Compares the inferred value type with the declared variable type and reports selected conversion or mismatch warnings.",
        "analyze": "Module-level wrapper that creates a new SemanticAnalyzer for this input and runs it.",
    },
    "symbol_table.py": {
        "__init__": "Creates the always-present global scope, a list retaining all declarations, and a counter for unique scope IDs.",
        "current": "Property that returns the innermost active scope.",
        "enter_scope": "Creates a child scope whose parent is the current scope, pushes it onto the active-scope stack, and returns its ID.",
        "leave_scope": "Pops the innermost scope, while preventing removal of the global scope.",
        "declare": "Rejects duplicate names in the current scope; otherwise creates and stores a symbol record and returns it.",
        "lookup": "Searches active scopes from innermost to outermost and returns the nearest matching symbol.",
        "rows": "Copies retained symbol entries for display and calculates usage_count from reads plus writes.",
    },
    "static_analyzer.py": {
        "analyze": "Creates the findings list, defines tree visitors, runs both checks, and returns the findings.",
        "visit": "Recursively searches expression nodes for division by literal zero and a few redundant arithmetic operations.",
        "unreachable": "Checks each block in order and reports statements after return, break, or continue; then checks nested blocks.",
    },
    "error_reporter.py": {
        "make_issue": "Builds the common issue dictionary. Defaults make optional location and explanation fields safe to omit.",
        "sort_issues": "Sorts findings by line, column, then severity so they are shown in source order.",
        "sort_key": "Returns the three values used for sorting one issue.",
    },
}


def shade(cell, color):
    props = cell._tc.get_or_add_tcPr()
    element = OxmlElement("w:shd")
    element.set(qn("w:fill"), color)
    props.append(element)


def explain(line, filename, current_function):
    stripped = line.strip()
    if not stripped:
        return "Blank source line. It separates nearby statements for readability and has no runtime effect."
    if stripped.startswith(("\"\"\"", "'''")):
        return "Module or function docstring: plain-text documentation attached to this Python module or function."
    if stripped.startswith("#"):
        return "Comment: an explanation for readers; Python does not execute this line."
    if stripped.startswith("from ") or stripped.startswith("import "):
        return "Import statement: makes the named Python module, class, or function available to this file."
    if stripped.startswith("class "):
        name = stripped.split()[1].split("(")[0].rstrip(":")
        return f"Defines the {name} class, which groups related compiler state and operations."
    if stripped.startswith("def "):
        name = re.match(r"def\s+([A-Za-z_][A-Za-z_0-9]*)", stripped).group(1)
        return FUNCTION_NOTES.get(filename, {}).get(name, "Defines a function. Its parameters are the inputs and its indented body describes its work.")
    if stripped.startswith("@"):
        return "Decorator: modifies or registers the function that follows."
    if stripped in {"else:", "try:", "finally:"} or stripped.startswith("elif ") or stripped.startswith("except"):
        return "Branch marker: the following indented block handles this alternate condition or exception path."
    if stripped.startswith("if "):
        return "Conditional check: the indented statements run only when this expression is true."
    if stripped.startswith("while "):
        return "Loop condition: repeats the indented statements while this expression stays true."
    if stripped.startswith("for "):
        return "Loop: visits each item from the iterable and assigns it to the loop variable."
    if stripped.startswith("return"):
        return "Return statement: sends this value to the caller and ends the current function."
    if stripped.startswith("continue"):
        return "Continue statement: skips to the next iteration of the current loop."
    if stripped.startswith("break"):
        return "Break statement: exits the current loop."
    if stripped.startswith("pass"):
        return "Pass statement: placeholder that intentionally performs no operation."
    if stripped.startswith("raise "):
        return "Raises an exception to signal that this operation cannot continue normally."
    if stripped.startswith("assert "):
        return "Assertion: checks an assumption and raises an error if it is false."
    if stripped.startswith("with "):
        return "Context manager: performs setup for the indented block and reliably handles cleanup afterward."
    if stripped.startswith("yield"):
        return "Yield statement: returns a value from a generator while preserving its state for later."
    if stripped.startswith("nonlocal "):
        return "Nonlocal declaration: allows this nested function to update a variable from its enclosing function."
    if stripped.startswith("global "):
        return "Global declaration: states that this function refers to a module-level variable."
    if stripped.startswith("self.") and "=" in stripped:
        return "Stores or updates an attribute on this analyzer object. The attribute carries state between method calls."
    if ".append(" in stripped:
        return "Adds a new item to a list. In this compiler, this commonly records a token, syntax node, symbol, or diagnostic."
    if ".get(" in stripped:
        return "Reads a dictionary field safely; the optional default is used when the field is absent."
    if "make_issue(" in stripped:
        return "Creates a structured diagnostic with category, severity, message, location, explanation, and suggestion."
    if "self.take()" in stripped or stripped.startswith("self.position +="):
        return "Consumes input or advances the parser cursor so the next check examines the following token."
    if "self.accept(" in stripped or "self.expect(" in stripped:
        return "Checks for grammar punctuation or a keyword. accept consumes only if present; expect also records an error if absent."
    if "self.expression(" in stripped:
        return "Recursively analyzes or parses a subexpression; recursion lets nested expressions use the same rules."
    if "self.statement(" in stripped:
        return "Recursively processes a nested statement, such as a branch or loop body."
    if "self.table." in stripped:
        return "Uses the symbol table to declare a name, find a name, or enter/leave a scope."
    if "make_issue" in stripped:
        return "Builds a diagnostic dictionary so the frontend can display this finding consistently."
    if "return {" in stripped or stripped == "}":
        return "Starts or closes a dictionary value. The named keys hold structured compiler result data."
    if "return [" in stripped or stripped == "]":
        return "Starts or closes a list value that holds an ordered collection of compiler results."
    if "lambda " in stripped:
        return "Creates a short unnamed function, usually to transform or sort each item."
    if " = " in stripped:
        lhs, rhs = stripped.split(" = ", 1)
        rhs = rhs.rstrip(",")
        return f"Assignment: evaluates the expression on the right and stores its result in `{lhs}`. The surrounding function explanation describes how that value is used."
    if stripped.endswith(":"):
        return "Starts an indented Python block; its body contains the statements controlled by this line."
    if stripped.endswith(")") or stripped.endswith("),"):
        return "Function or method call: passes the listed arguments to another operation. The surrounding function explanation describes why."
    return "Python statement or expression used by the surrounding function. Read it together with the function purpose above; values and conditions are explained in the surrounding walkthrough."


def set_cell_margins(cell, top=45, start=65, bottom=45, end=65):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    margins = OxmlElement("w:tcMar")
    for name, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = OxmlElement(f"w:{name}")
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
        margins.append(node)
    tc_pr.append(margins)


doc = Document()
section = doc.sections[0]
section.top_margin = Inches(0.55)
section.bottom_margin = Inches(0.55)
section.left_margin = Inches(0.55)
section.right_margin = Inches(0.55)

normal = doc.styles["Normal"]
normal.font.name = "Aptos"
normal.font.size = Pt(9)
normal.font.color.rgb = RGBColor(35, 48, 66)
normal.paragraph_format.space_after = Pt(3)
for style_name, size, color in (("Title", 25, "14324A"), ("Heading 1", 18, "14324A"), ("Heading 2", 12, "087E8B")):
    style = doc.styles[style_name]
    style.font.name = "Aptos Display"
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor.from_string(color)

title = doc.add_paragraph(style="Title")
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
title.add_run("SCOPE Compiler Files\nLine by Line Explanation")
subtitle = doc.add_paragraph()
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = subtitle.add_run("A beginner's guide to the Python compiler modules")
r.italic = True
r.font.color.rgb = RGBColor(88, 108, 130)

doc.add_heading("How to use this guide", level=1)
doc.add_paragraph(
    "Each section first describes the file and its functions, then lists every nonblank source-code line with its original line number and an explanation. "
    "The source text is copied directly from the project, so line numbers refer to the original file. Blank lines are omitted from the tables because they only provide spacing. "
    "The line notes explain the local Python syntax; read them with the function overview for the complete compiler-design purpose."
)
doc.add_paragraph(
    "The analyzer is an educational implementation for a supported subset of C. It does not execute submitted code, and its checks do not cover every C language rule."
)
doc.add_heading("Compiler pipeline", level=1)
doc.add_paragraph(
    "Source text → lexer tokens → parser syntax tree → semantic checks and symbol table → static checks → sorted diagnostics and display AST → JSON returned to the web page."
)

for filename in FILES:
    path = COMPILER / filename
    lines = path.read_text(encoding="utf-8").splitlines()
    doc.add_page_break()
    doc.add_heading(filename, level=1)
    doc.add_paragraph(FILE_INTRO[filename])
    notes = FUNCTION_NOTES.get(filename, {})
    for name, note in notes.items():
        doc.add_heading(name + "()", level=2)
        doc.add_paragraph(note)
    doc.add_heading("Line-by-line explanation", level=2)
    table = doc.add_table(rows=1, cols=3)
    table.autofit = False
    table.columns[0].width = Inches(0.48)
    table.columns[1].width = Inches(3.05)
    table.columns[2].width = Inches(3.65)
    headers = table.rows[0].cells
    for cell, label in zip(headers, ("Line", "Source code", "Explanation")):
        cell.text = label
        shade(cell, "14324A")
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for run in cell.paragraphs[0].runs:
            run.font.bold = True
            run.font.size = Pt(8)
            run.font.color.rgb = RGBColor(255, 255, 255)
        set_cell_margins(cell)
    for number, source_line in enumerate(lines, start=1):
        if not source_line.strip():
            continue
        cells = table.add_row().cells
        cells[0].text = str(number)
        cells[1].text = source_line
        cells[2].text = explain(source_line, filename, None)
        for cell in cells:
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            set_cell_margins(cell)
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(0)
                paragraph.paragraph_format.line_spacing = 0.95
                for run in paragraph.runs:
                    run.font.size = Pt(7.3 if cell != cells[2] else 7.6)
                    if cell == cells[1]:
                        run.font.name = "Consolas"
                        run.font.color.rgb = RGBColor(27, 62, 91)
        if number % 2 == 0:
            for cell in cells:
                shade(cell, "F2F6F9")

doc.add_page_break()
doc.add_heading("How to explain the project in a viva", level=1)
doc.add_paragraph(
    "When the user submits C source code, the lexer scans the characters and produces tokens with line and column locations. "
    "The recursive-descent parser checks whether those tokens follow the grammar supported by the project and builds a syntax tree. "
    "Semantic analysis walks that tree and uses a nested-scope symbol table to check names, initialization, and simple type compatibility. "
    "Static analysis searches for a few recognizable patterns such as division by literal zero. The analyzer combines the findings, converts the tree for display, and returns structured results to the frontend. "
    "The program analyzes source text only; it never executes the submitted C program."
)
doc.add_heading("Libraries used", level=1)
doc.add_paragraph(
    "The compiler modules use Python's standard library, especially `re` in the lexer, along with built-in lists, dictionaries, sets, tuples, and functions. "
    "Flask is used by the web application to serve pages and JSON endpoints; it is not used to implement the lexer or parser."
)

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(OUTPUT)
print(OUTPUT)
