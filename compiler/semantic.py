"""Check declared names, scopes, initialization, and basic value types.

This phase reads the syntax tree produced by the parser and records names in
the symbol table. It does not execute the C program.
"""

from .error_reporter import make_issue
from .symbol_table import SymbolTable

BUILT_INS = {"printf", "scanf", "puts", "gets", "strlen", "malloc", "free"}
NUMERIC = {"int", "float", "double", "long", "short", "signed", "unsigned"}


class SemanticAnalyzer:
    def __init__(self):
        self.table = SymbolTable()
        self.issues = []
        self.functions = set(BUILT_INS)

    def analyze(self, tree):
        """Visit the program and return (symbol rows, semantic issues)."""
        # Register functions first so calls can appear before their definitions.
        for node in tree.get("children", []):
            if node["kind"] in {"FunctionDefinition", "FunctionPrototype"}:
                self.functions.add(node["name"])
        # Then check declarations and visit each function body.
        for node in tree.get("children", []):
            if node["kind"] == "VariableDeclaration":
                self.declare(node)
            elif node["kind"] == "DeclarationStatement":
                for declaration in node["declarations"]:
                    self.declare(declaration)
            elif node["kind"] == "FunctionDefinition":
                self.function(node)
        # A variable with no reads may be unnecessary or forgotten by the programmer.
        for symbol in self.table.entries:
            if symbol["reads"] == 0 and symbol["kind"] != "function":
                self.issues.append(make_issue("Semantic", "WARNING", f"'{symbol['name']}' is declared but never read",
                                              symbol["line"], explanation="The variable receives no reads in this program.",
                                              suggestion="Remove it or use it if it is needed."))
        return self.table.rows(), self.issues

    def declare(self, node):
        name = node["name"]
        symbol = self.table.declare(name, node["data_type"], node["line"],
                                    initialized=node.get("initializer") is not None)
        if symbol is None:
            self.issues.append(make_issue("Semantic", "ERROR", f"Duplicate declaration of '{name}'",
                                          node["line"], explanation="A name can be declared only once in the same scope.",
                                          suggestion="Rename the variable or remove the duplicate declaration."))
            return self.table.lookup(name)
        initializer = node.get("initializer")
        if initializer is not None:
            actual = self.expression(initializer)
            self.check_assignment_type(symbol, actual, node["line"])
        return symbol

    def function(self, node):
        # Parameters belong to a function scope; its body creates a child block scope.
        self.table.enter_scope(f"function-{node['name']}")
        for parameter in node["parameters"]:
            symbol = self.table.declare(parameter["name"], parameter["data_type"], parameter["line"],
                                        initialized=True, kind="parameter")
            if symbol is None:
                self.issues.append(make_issue("Semantic", "ERROR",
                                              f"Duplicate parameter '{parameter['name']}'", parameter["line"]))
        self.statement(node["body"])
        self.table.leave_scope()

    def statement(self, node):
        """Visit statements and enter or leave scopes as blocks are visited."""
        if not node:
            return
        kind = node["kind"]
        if kind == "Block":
            # A nested block can declare names that disappear when it ends.
            self.table.enter_scope()
            for child in node["statements"]:
                self.statement(child)
            self.table.leave_scope()
        elif kind == "DeclarationStatement":
            for declaration in node["declarations"]:
                self.declare(declaration)
        elif kind == "ExpressionStatement":
            self.expression(node.get("expression"))
        elif kind == "ReturnStatement":
            self.expression(node.get("value"))
        elif kind == "IfStatement":
            self.expression(node.get("condition"))
            self.statement(node.get("then_branch"))
            self.statement(node.get("else_branch"))
        elif kind == "WhileStatement":
            self.expression(node.get("condition"))
            self.statement(node.get("body"))
        elif kind == "ForStatement":
            self.table.enter_scope("for")
            self.statement(node.get("initializer"))
            self.expression(node.get("condition"))
            self.expression(node.get("update"))
            self.statement(node.get("body"))
            self.table.leave_scope()

    def expression(self, node, read=True):
        """Check names used by an expression and return its basic inferred type."""
        if not node:
            return "unknown"
        kind = node["kind"]
        if kind == "Literal":
            value = node["value"]
            if node["literal_type"] == "STRING":
                return "char*"
            if value.startswith("'"):
                return "char"
            if "." in value or "e" in value.lower():
                return "double"
            return "int"
        if kind == "Identifier":
            # Identifier expressions must resolve to a declaration in an active scope.
            symbol = self.table.lookup(node["name"])
            if symbol is None:
                self.issues.append(make_issue("Semantic", "ERROR", f"Undeclared identifier '{node['name']}'",
                                              node["line"], node.get("column", 1),
                                              "The name is used before a variable with that name is declared.",
                                              "Declare the variable in this scope before using it."))
                return "unknown"
            if read:
                symbol["reads"] += 1
                if not symbol["initialized"]:
                    self.issues.append(make_issue("Semantic", "WARNING",
                                                  f"'{node['name']}' may be used before initialization",
                                                  node["line"], node.get("column", 1),
                                                  "The variable has no value assigned on this path before this read.",
                                                  "Assign a value before reading the variable."))
            return symbol["type"].rstrip("*")
        if kind == "AssignmentExpression":
            # An assignment updates an existing symbol; it does not declare one.
            target = node["left"]
            actual = self.expression(node["right"])
            if target["kind"] == "Identifier":
                symbol = self.table.lookup(target["name"])
                if symbol is None:
                    self.issues.append(make_issue("Semantic", "ERROR",
                                                  f"Assignment to undeclared identifier '{target['name']}'",
                                                  target["line"], target.get("column", 1),
                                                  "An assignment does not declare a new variable.",
                                                  "Declare the variable before assigning to it."))
                else:
                    if node["operator"] != "=":
                        self.expression(target)
                    self.check_assignment_type(symbol, actual, node["line"])
                    symbol["initialized"] = True
                    symbol["writes"] += 1
                    return symbol["type"].rstrip("*")
            else:
                self.expression(target)
            return actual
        if kind in {"BinaryExpression", "UnaryExpression", "PostfixExpression", "IndexExpression"}:
            if kind == "BinaryExpression":
                left = self.expression(node["left"])
                right = self.expression(node["right"])
                if "double" in {left, right} or "float" in {left, right}:
                    return "double"
                return left
            if kind == "IndexExpression":
                self.expression(node["index"])
                return self.expression(node["array"])
            if kind in {"UnaryExpression", "PostfixExpression"} and node.get("operator") in {"++", "--"}:
                operand = node.get("operand", {})
                result = self.expression(operand)
                if operand.get("kind") == "Identifier":
                    symbol = self.table.lookup(operand["name"])
                    if symbol:
                        symbol["initialized"] = True
                        symbol["writes"] += 1
                return result
            return self.expression(node.get("operand"))
        if kind == "CallExpression":
            function = node["function"]
            if function["kind"] == "Identifier":
                if function["name"] not in self.functions:
                    self.issues.append(make_issue("Semantic", "ERROR", f"Call to undeclared function '{function['name']}'",
                                                  function["line"], function.get("column", 1),
                                                  "No function declaration or definition with this name is known.",
                                                  "Declare or define the function before calling it."))
            else:
                self.expression(function)
            for argument in node["arguments"]:
                self.expression(argument)
            return "int"
        return "unknown"

    def check_assignment_type(self, symbol, actual, line):
        expected = symbol["type"].rstrip("*")
        if actual == "unknown" or expected == "unknown":
            return
        if expected == actual or (expected in NUMERIC and actual in NUMERIC):
            if expected == "int" and actual in {"float", "double"}:
                self.issues.append(make_issue("Semantic", "WARNING",
                                              f"Possible type conversion from {actual} to int for '{symbol['name']}'",
                                              line, explanation="A fractional value may lose its fractional part when stored in an int.",
                                              suggestion="Use a floating-point variable or explicitly convert the value."))
            return
        self.issues.append(make_issue("Semantic", "WARNING",
                                      f"Type mismatch: '{symbol['name']}' is {expected}, value is {actual}", line,
                                      explanation="The assigned value does not match the declared variable type.",
                                      suggestion="Use compatible types or add an explicit conversion."))


def analyze(tree):
    return SemanticAnalyzer().analyze(tree)
