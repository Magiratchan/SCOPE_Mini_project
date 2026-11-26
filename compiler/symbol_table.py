"""Store declared names in nested dictionaries for semantic analysis.

The active scope is the last item in ``scopes``. Lookup checks that scope
first, then each parent scope.
"""


class SymbolTable:
    def __init__(self):
        # The last item is the active scope. The global scope is always present.
        self.scopes = [{"id": "global", "parent": None, "symbols": {}}]
        # Keep all declarations for the final table, even after local scopes close.
        self.entries = []
        self.next_scope = 1

    @property
    def current(self):
        return self.scopes[-1]

    def enter_scope(self, label="block"):
        # A new scope can see its parent, but its declarations stay local.
        scope_id = f"{label}-{self.next_scope}"
        self.next_scope += 1
        self.scopes.append({"id": scope_id, "parent": self.current["id"], "symbols": {}})
        return scope_id

    def leave_scope(self):
        if len(self.scopes) > 1:
            self.scopes.pop()

    def declare(self, name, data_type, line, initialized=False, kind="variable"):
        scope = self.current
        if name in scope["symbols"]:
            return None

        writes = 0
        if initialized:
            writes = 1
        symbol = {
            "name": name, "type": data_type, "scope": scope["id"], "line": line,
            "initialized": initialized, "usage_count": 0, "reads": 0, "writes": writes,
            "kind": kind,
        }
        scope["symbols"][name] = symbol
        self.entries.append(symbol)
        return symbol

    def lookup(self, name):
        # Search from the innermost scope outward to find the nearest declaration.
        for scope in reversed(self.scopes):
            if name in scope["symbols"]:
                return scope["symbols"][name]
        return None

    def rows(self):
        # Return copies so display-only fields do not change stored symbols.
        result = []
        for symbol in self.entries:
            row = dict(symbol)
            row["usage_count"] = row["reads"] + row["writes"]
            result.append(row)
        return result
