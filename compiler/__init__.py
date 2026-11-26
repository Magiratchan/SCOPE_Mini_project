"""Compiler pipeline for the supported C subset."""

from . import ast_builder, lexer, parser, semantic, static_analyzer
from .error_reporter import sort_issues


def analyze_source(source):
    # Each phase consumes the result created by the previous phase.
    tokens, lexical_issues = lexer.tokenize(source)
    syntax_tree, syntax_issues = parser.parse(tokens)
    symbols, semantic_issues = semantic.analyze(syntax_tree)
    static_issues = static_analyzer.analyze(syntax_tree)

    # Keep every diagnostic in one list and put them in source order.
    issues = sort_issues(lexical_issues + syntax_issues + semantic_issues + static_issues)
    counts = {"errors": 0, "warnings": 0, "information": 0}
    for issue in issues:
        if issue["severity"] == "ERROR":
            counts["errors"] += 1
        elif issue["severity"] == "WARNING":
            counts["warnings"] += 1
        elif issue["severity"] == "INFORMATION":
            counts["information"] += 1

    summary = {
        "lines": len(source.splitlines()),
        "tokens": len(tokens),
        "errors": counts["errors"],
        "warnings": counts["warnings"],
        "information": counts["information"],
    }

    return {
        "tokens": tokens,
        "syntax": {"passed": not syntax_issues, "issues": syntax_issues},
        "symbols": symbols,
        "ast": ast_builder.build_ast(syntax_tree),
        "issues": issues,
        "summary": summary,
    }
