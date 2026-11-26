"""Look for a few recognizable source patterns without running the program.

Checks are intentionally limited to patterns this analyzer can identify
reliably, such as division by literal zero and code after return.
"""

from .error_reporter import make_issue


def analyze(tree):
    issues = []

    def visit(node):
        # Inspect expression nodes for a few recognizable patterns.
        if not isinstance(node, dict):
            return
        if node.get("kind") == "BinaryExpression":
            operator = node.get("operator")
            right = node.get("right", {})
            if (operator == "/" and right.get("kind") == "Literal"
                    and right.get("value", "").rstrip("fFlL") in {"0", "0.0", ".0"}):
                issues.append(make_issue("Static Analysis", "WARNING", "Possible division by zero",
                                          right.get("line", node.get("line", 1)),
                                          explanation="The divisor is the literal zero, so this expression cannot produce a valid result.",
                                          suggestion="Check the divisor before dividing or use a non-zero value."))
            is_zero_add_or_subtract = (
                operator in {"+", "-"}
                and right.get("kind") == "Literal"
                and right.get("value") in {"0", "0.0"}
            )
            is_one_multiply_or_divide = (
                operator in {"*", "/"}
                and right.get("kind") == "Literal"
                and right.get("value") in {"1", "1.0"}
            )
            if is_zero_add_or_subtract or is_one_multiply_or_divide:
                value = right.get("value")
                issues.append(make_issue("Static Analysis", "INFORMATION", f"Redundant expression '{operator}{value}'",
                                          node.get("line", 1), explanation="This operation leaves the left value unchanged.",
                                          suggestion="You may use the left expression directly."))
        for value in node.values():
            if isinstance(value, dict):
                visit(value)
            elif isinstance(value, list):
                for child in value:
                    visit(child)

    def unreachable(node):
        # Once control leaves a block, later statements in that block cannot run.
        if not isinstance(node, dict):
            return
        if node.get("kind") == "Block":
            stopped = False
            for statement in node.get("statements", []):
                if stopped:
                    issues.append(make_issue("Static Analysis", "WARNING", "Unreachable statement",
                                              statement.get("line", 1),
                                              explanation="A return, break, or continue above always transfers control away.",
                                              suggestion="Remove the statement or move it before the control-transfer statement."))
                if statement.get("kind") == "ReturnStatement" or (
                    statement.get("kind") == "JumpStatement" and statement.get("jump") in {"break", "continue"}
                ):
                    stopped = True
        for value in node.values():
            if isinstance(value, dict):
                unreachable(value)
            elif isinstance(value, list):
                for child in value:
                    unreachable(child)

    visit(tree)
    unreachable(tree)
    return issues
