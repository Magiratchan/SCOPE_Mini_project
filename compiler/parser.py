"""Check token order and build a tree for the supported C grammar.

Each parse method handles one grammar rule. For example, ``if_statement``
reads an if condition and its body, while ``expression`` handles operators.
"""

from .error_reporter import make_issue

TYPE_WORDS = {"int", "float", "double", "char", "void", "long", "short", "signed", "unsigned"}
ASSIGNMENTS = {"=", "+=", "-=", "*=", "/=", "%="}
PRECEDENCE = {
    "=": 1, "+=": 1, "-=": 1, "*=": 1, "/=": 1, "%=": 1,
    "||": 2, "&&": 3, "==": 4, "!=": 4,
    "<": 5, ">": 5, "<=": 5, ">=": 5,
    "+": 6, "-": 6, "*": 7, "/": 7, "%": 7,
}


class Parser:
    # The parser keeps a cursor (position) into the token list.
    def __init__(self, tokens):
        self.tokens = tokens
        self.position = 0
        self.issues = []

    def current(self):
        if self.position < len(self.tokens):
            return self.tokens[self.position]
        return None

    def value(self):
        token = self.current()
        if token:
            return token["value"]
        return "<end>"

    def take(self):
        token = self.current()
        if token:
            self.position += 1
        return token

    def accept(self, value):
        if self.value() == value:
            return self.take()
        return None

    def expect(self, value, message=None):
        token = self.accept(value)
        if token:
            return token
        self.error(message or f"Expected '{value}' before '{self.value()}'", self.current())
        return None

    def error(self, message, token=None):
        if token is None:
            token = self.current()
        if token is None and self.tokens:
            token = self.tokens[-1]
        line = 1
        column = 1
        if token:
            line = token["line"]
            column = token["column"]
        self.issues.append(make_issue("Syntax", "ERROR", message, line, column,
                                      "The token sequence does not match a grammar rule supported by this analyzer.",
                                      "Check the statement structure and required punctuation."))

    def is_type(self):
        return self.value() in TYPE_WORDS

    def parse(self):
        """Read top-level declarations and return the program syntax tree."""
        nodes = []
        while self.current():
            before = self.position
            if self.current()["type"] == "PREPROCESSOR":
                token = self.take()
                nodes.append(self.node("Preprocessor", token, directive=token["value"]))
            elif self.is_type():
                nodes.append(self.external_declaration())
            else:
                self.error(f"Unexpected token '{self.value()}' at file scope")
                self.synchronize(top_level=True)
            if before == self.position:
                self.take()
        line = 1
        if self.tokens:
            line = self.tokens[0]["line"]
        return {"kind": "Program", "line": line, "children": nodes}, self.issues

    @staticmethod
    def node(kind, token=None, **values):
        line = 1
        column = 1
        if token:
            line = token["line"]
            column = token["column"]
        result = {"kind": kind, "line": line, "column": column}
        result.update(values)
        return result

    def parse_type(self):
        parts = []
        while self.value() in TYPE_WORDS:
            parts.append(self.take()["value"])
        if parts:
            return " ".join(parts)
        return "int"

    def external_declaration(self):
        """Read a function or a variable declaration outside a function."""
        start = self.current()
        data_type = self.parse_type()
        pointer_count = 0
        while self.accept("*"):
            pointer_count += 1
        name_token = self.current()
        if not name_token or name_token["type"] != "IDENTIFIER":
            self.error("Expected a name after the type", name_token)
            self.synchronize(top_level=True)
            return self.node("InvalidDeclaration", start)
        name = self.take()["value"]
        if self.accept("("):
            parameters = self.parameters()
            self.expect(")", "Expected ')' after function parameters")
            if self.accept(";"):
                return self.node("FunctionPrototype", start, name=name, return_type=data_type,
                                 parameters=parameters)
            body = self.block()
            return self.node("FunctionDefinition", start, name=name, return_type=data_type,
                             parameters=parameters, body=body)
        declaration = self.declaration_tail(start, data_type, name, pointer_count, top_level=True)
        return declaration

    def parameters(self):
        params = []
        if self.value() == ")":
            return params
        if self.value() == "void":
            self.take()
            return params
        while self.current():
            start = self.current()
            if not self.is_type():
                self.error("Expected a parameter type")
                break
            data_type = self.parse_type()
            pointers = 0
            while self.accept("*"):
                pointers += 1
            name = self.current()
            if not name or name["type"] != "IDENTIFIER":
                self.error("Expected a parameter name", name)
                break
            self.take()
            params.append(self.node("Parameter", start, name=name["value"],
                                    data_type=data_type + "*" * pointers))
            if not self.accept(","):
                break
        return params

    def declaration_statement(self, consume_semicolon=True):
        start = self.current()
        data_type = self.parse_type()
        pointers = 0
        while self.accept("*"):
            pointers += 1
        name = self.current()
        if not name or name["type"] != "IDENTIFIER":
            self.error("Expected a variable name after the type", name)
            self.synchronize()
            return self.node("InvalidDeclaration", start)
        self.take()
        return self.declaration_tail(start, data_type, name["value"], pointers,
                                     consume_semicolon=consume_semicolon)

    def declaration_tail(self, start, data_type, first_name, pointers=0,
                         consume_semicolon=True, top_level=False):
        """Read the optional initializer and any following comma-separated names."""
        declarations = []
        name, pointer_count = first_name, pointers
        while True:
            initializer = None
            if self.accept("["):
                size = self.expression()
                self.expect("]", "Expected ']' after array size")
                pointer_count += 1
                if size:
                    initializer = size
            if self.accept("="):
                initializer = self.expression()
            declarations.append(self.node("VariableDeclaration", start, name=name,
                                          data_type=data_type + "*" * pointer_count,
                                          initializer=initializer, top_level=top_level))
            if not self.accept(","):
                break
            pointer_count = 0
            while self.accept("*"):
                pointer_count += 1
            next_name = self.current()
            if not next_name or next_name["type"] != "IDENTIFIER":
                self.error("Expected a variable name after ','", next_name)
                break
            name = self.take()["value"]
        if consume_semicolon:
            self.expect(";", "Missing semicolon after declaration")
        return self.node("DeclarationStatement", start, declarations=declarations)

    def block(self):
        start = self.expect("{", "Expected '{' to begin a block")
        statements = []
        while self.current() and self.value() != "}":
            before = self.position
            statements.append(self.statement())
            if before == self.position:
                self.take()
        self.expect("}", "Unmatched '{': expected '}' before end of block")
        return self.node("Block", start, statements=statements)

    def statement(self):
        """Choose the statement rule that matches the next token."""
        if self.value() == "{":
            return self.block()
        if self.is_type():
            return self.declaration_statement()
        if self.value() == "if":
            return self.if_statement()
        if self.value() == "while":
            return self.while_statement()
        if self.value() == "for":
            return self.for_statement()
        if self.value() == "return":
            start = self.take()
            value = None
            if self.value() != ";":
                value = self.expression()
            self.expect(";", "Missing semicolon after return")
            return self.node("ReturnStatement", start, value=value)
        if self.value() in {"break", "continue"}:
            start = self.take()
            self.expect(";", f"Missing semicolon after {start['value']}")
            return self.node("JumpStatement", start, jump=start["value"])
        token = self.accept(";")
        if token:
            return self.node("EmptyStatement", token)
        start = self.current()
        expr = self.expression()
        self.expect(";", "Missing semicolon after expression")
        return self.node("ExpressionStatement", start, expression=expr)

    def if_statement(self):
        start = self.take()
        self.expect("(", "Expected '(' after if")
        condition = self.expression()
        self.expect(")", "Expected ')' after if condition")
        then_branch = self.statement()
        else_branch = None
        if self.accept("else"):
            else_branch = self.statement()
        return self.node("IfStatement", start, condition=condition, then_branch=then_branch,
                         else_branch=else_branch)

    def while_statement(self):
        start = self.take()
        self.expect("(", "Expected '(' after while")
        condition = self.expression()
        self.expect(")", "Expected ')' after while condition")
        return self.node("WhileStatement", start, condition=condition, body=self.statement())

    def for_statement(self):
        start = self.take()
        self.expect("(", "Expected '(' after for")
        if self.is_type():
            initializer = self.declaration_statement(consume_semicolon=True)
        elif self.value() != ";":
            initializer = self.node("ExpressionStatement", self.current(), expression=self.expression())
            self.expect(";", "Expected ';' after for initializer")
        else:
            self.take()
            initializer = None
        condition = None
        if self.value() != ";":
            condition = self.expression()
        self.expect(";", "Expected ';' after for condition")
        update = None
        if self.value() != ")":
            update = self.expression()
        self.expect(")", "Expected ')' after for clauses")
        return self.node("ForStatement", start, initializer=initializer, condition=condition,
                         update=update, body=self.statement())

    def expression(self, minimum=1):
        """Read an expression, using PRECEDENCE to group operators correctly."""
        left = self.prefix()
        while self.current() and self.value() in PRECEDENCE and PRECEDENCE[self.value()] >= minimum:
            operator = self.take()
            precedence = PRECEDENCE[operator["value"]]
            # Assignments are right-associative; other supported operators are left-associative.
            if operator["value"] in ASSIGNMENTS:
                right_minimum = precedence
            else:
                right_minimum = precedence + 1
            right = self.expression(right_minimum)
            if operator["value"] in ASSIGNMENTS:
                kind = "AssignmentExpression"
            else:
                kind = "BinaryExpression"
            left = self.node(kind, operator, operator=operator["value"], left=left, right=right)
        return left

    def prefix(self):
        """Read a value, parenthesized expression, function call, or unary operator."""
        if self.value() in {"!", "-", "+", "++", "--", "*", "&"}:
            operator = self.take()
            return self.node("UnaryExpression", operator, operator=operator["value"],
                             operand=self.prefix())
        token = self.current()
        if not token:
            self.error("Expected an expression")
            return self.node("InvalidExpression")
        if token["type"] in {"CONSTANT", "STRING"}:
            self.take()
            left = self.node("Literal", token, value=token["value"], literal_type=token["type"])
        elif token["type"] == "IDENTIFIER":
            self.take()
            left = self.node("Identifier", token, name=token["value"])
        elif self.accept("("):
            left = self.expression()
            self.expect(")", "Unmatched '(': expected ')' after expression")
        else:
            self.error(f"Unexpected token '{token['value']}' in expression", token)
            self.take()
            return self.node("InvalidExpression", token)

        while self.current():
            if self.accept("("):
                arguments = []
                if self.value() != ")":
                    while True:
                        arguments.append(self.expression())
                        if not self.accept(","):
                            break
                self.expect(")", "Unmatched '(': expected ')' after function arguments")
                left = self.node("CallExpression", token, function=left, arguments=arguments)
            elif self.accept("["):
                index = self.expression()
                self.expect("]", "Unmatched '[': expected ']' after index")
                left = self.node("IndexExpression", token, array=left, index=index)
            elif self.value() in {"++", "--"}:
                operator = self.take()
                left = self.node("PostfixExpression", operator, operator=operator["value"], operand=left)
            else:
                break
        return left

    def synchronize(self, top_level=False):
        while self.current():
            if self.accept(";"):
                return
            if self.value() == "}":
                return
            if top_level and self.is_type():
                return
            self.take()


def parse(tokens):
    return Parser(tokens).parse()
