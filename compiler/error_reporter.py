"""Create diagnostics in one format and sort them by source location."""


def make_issue(category, severity, message, line, column=1, explanation="", suggestion=""):
    return {
        "category": category,
        "severity": severity,
        "message": message,
        "description": message,
        "line": line,
        "column": column,
        "explanation": explanation or message,
        "suggestion": suggestion,
    }


def sort_issues(issues):
    """Put diagnostics in source order, then show errors before warnings."""
    order = {"ERROR": 0, "WARNING": 1, "INFORMATION": 2}

    def sort_key(issue):
        line = issue["line"]
        column = issue["column"]
        severity_order = order.get(issue["severity"], 3)
        return line, column, severity_order

    return sorted(issues, key=sort_key)
