"""Convert the parser's syntax tree into the smaller tree shown in the UI."""

def build_ast(parser_tree):
    """Return an AST root with readable labels and child relationships."""
    def convert(node):
        if not isinstance(node, dict):
            return {"name": str(node), "children": []}

        # Keep simple values in the label; turn nested values into child nodes.
        details = []
        for key, value in node.items():
            if key not in {"line", "column", "kind"} and not isinstance(value, (dict, list)):
                details.append(f"{key}: {value}")
        label = node.get("kind", "Node")
        if details:
            label += " · " + ", ".join(details)
        children = []
        for key, value in node.items():
            if key not in {"line", "column", "kind"}:
                if isinstance(value, dict):
                    children.append(convert(value))
                elif isinstance(value, list):
                    children.extend(convert(item) for item in value if isinstance(item, dict))
        return {"name": label, "line": node.get("line", 1), "children": children}

    # The parser tree contains grammar details; this tree is shaped for display.
    return convert(parser_tree)
