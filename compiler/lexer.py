"""Turn raw C text into tokens for the supported language subset.

The scanner reads one character at a time, records each token's location,
and reports characters or comments that it cannot understand.
"""

import re

from .error_reporter import make_issue

KEYWORDS = {
    "int", "float", "double", "char", "void", "if", "else", "while", "for",
    "do", "return", "break", "continue", "switch", "case", "default",
    "const", "long", "short", "signed", "unsigned", "struct", "typedef",
}
TYPES = {"int", "float", "double", "char", "void", "long", "short", "signed", "unsigned"}
OPERATORS = ("++", "--", "==", "!=", "<=", ">=", "&&", "||", "+=", "-=", "*=", "/=", "%=")
DELIMITERS = set("; ,(){}[]")
NUMBER = re.compile(r"(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?[fFlL]?")


def tokenize(source):
    """Return (tokens, issues); this function never executes the source."""
    tokens, issues = [], []
    i, line, column = 0, 1, 1

    def advance(text):
        nonlocal line, column
        newlines = text.count("\n")
        if newlines:
            line += newlines
            column = len(text.rsplit("\n", 1)[-1]) + 1
        else:
            column += len(text)

    def add(value, token_type, start_line, start_column):
        tokens.append({"number": len(tokens) + 1, "value": value, "type": token_type,
                       "line": start_line, "column": start_column})

    while i < len(source):
        char = source[i]
        if char.isspace():
            advance(char)
            i += 1
            continue

        start_line, start_column = line, column
        if source.startswith("//", i):
            end = source.find("\n", i)
            if end == -1:
                text = source[i:]
            else:
                text = source[i:end]
            advance(text)
            i += len(text)
            continue
        if source.startswith("/*", i):
            end = source.find("*/", i + 2)
            if end == -1:
                issues.append(make_issue("Lexical", "ERROR", "Unterminated block comment", line, column,
                                         "A block comment must end with */.", "Add */ to close the comment."))
                break
            text = source[i:end + 2]
            advance(text)
            i += len(text)
            continue
        if char == "#":
            end = source.find("\n", i)
            if end == -1:
                text = source[i:]
            else:
                text = source[i:end]
            add(text.strip(), "PREPROCESSOR", start_line, start_column)
            advance(text)
            i += len(text)
            continue
        if char in "\"'":
            quote, j = char, i + 1
            escaped = False
            while j < len(source):
                current = source[j]
                if current == "\n" and not escaped:
                    break
                if current == quote and not escaped:
                    j += 1
                    break
                if current == "\\" and not escaped:
                    escaped = True
                else:
                    escaped = False
                j += 1
            text = source[i:j]
            if len(text) < 2 or text[-1] != quote:
                issues.append(make_issue("Lexical", "ERROR", "Unterminated string or character constant",
                                         start_line, start_column, "The opening quote has no matching closing quote.",
                                         "Close the string with the same quote character."))
            else:
                if quote == '"':
                    token_type = "STRING"
                else:
                    token_type = "CONSTANT"
                add(text, token_type, start_line, start_column)
            advance(text)
            i = j
            continue
        if char.isalpha() or char == "_":
            match = re.match(r"[A-Za-z_]\w*", source[i:])
            text = match.group(0)
            if text in KEYWORDS:
                token_type = "KEYWORD"
            else:
                token_type = "IDENTIFIER"
            add(text, token_type, start_line, start_column)
            advance(text)
            i += len(text)
            continue
        if char.isdigit() or (char == "." and i + 1 < len(source) and source[i + 1].isdigit()):
            match = NUMBER.match(source, i)
            text = match.group(0)
            add(text, "CONSTANT", start_line, start_column)
            advance(text)
            i += len(text)
            continue
        # Try longer operators first; for example, recognize == before =.
        operator = None
        for item in OPERATORS:
            if source.startswith(item, i):
                operator = item
                break
        if operator:
            add(operator, "OPERATOR", start_line, start_column)
            advance(operator)
            i += len(operator)
            continue
        if char in "+-*/%=<>!&|^~":
            add(char, "OPERATOR", start_line, start_column)
            advance(char)
            i += 1
            continue
        if char in DELIMITERS:
            if char != " ":
                add(char, "DELIMITER", start_line, start_column)
            advance(char)
            i += 1
            continue
        issues.append(make_issue("Lexical", "ERROR", f"Invalid character {char!r}", line, column,
                                 "This character is not recognized by the supported C subset.",
                                 "Remove it or replace it with a supported C token."))
        advance(char)
        i += 1

    return tokens, issues
