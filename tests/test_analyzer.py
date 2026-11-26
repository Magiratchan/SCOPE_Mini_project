"""Regression tests for the ten requested compiler-analysis examples."""

import unittest

from compiler import analyze_source


def messages(result):
    return [issue["message"].lower() for issue in result["issues"]]


class AnalyzerTests(unittest.TestCase):
    def test_01_valid_program(self):
        result = analyze_source('#include <stdio.h>\nint main(void) { int n = 4; printf("%d", n); return 0; }')
        self.assertTrue(result["syntax"]["passed"])
        self.assertEqual(result["summary"]["errors"], 0)

    def test_02_missing_semicolon(self):
        result = analyze_source("int main(void) { int n = 4 return n; }")
        self.assertTrue(any("semicolon" in text for text in messages(result)))

    def test_03_undeclared_variable(self):
        result = analyze_source("int main(void) { return missing; }")
        self.assertTrue(any("undeclared" in text for text in messages(result)))

    def test_04_duplicate_declaration(self):
        result = analyze_source("int main(void) { int n = 1; int n = 2; return n; }")
        self.assertTrue(any("duplicate declaration" in text for text in messages(result)))

    def test_05_uninitialized_variable(self):
        result = analyze_source("int main(void) { int n; return n; }")
        self.assertTrue(any("before initialization" in text for text in messages(result)))

    def test_06_type_mismatch(self):
        result = analyze_source('int main(void) { int n = "text"; return n; }')
        self.assertTrue(any("type mismatch" in text for text in messages(result)))

    def test_07_unmatched_brace(self):
        result = analyze_source("int main(void) { return 0;")
        self.assertTrue(any("unmatched '{'" in text for text in messages(result)))

    def test_08_unused_variable(self):
        result = analyze_source("int main(void) { int answer = 42; return 0; }")
        self.assertTrue(any("never read" in text for text in messages(result)))

    def test_09_invalid_expression(self):
        result = analyze_source("int main(void) { int n = 2 + ; return n; }")
        self.assertTrue(any("expression" in text for text in messages(result)))

    def test_10_multiple_errors(self):
        result = analyze_source("int main(void) { int n; unknown = n / 0; return n; }")
        self.assertGreaterEqual(result["summary"]["errors"], 1)
        self.assertGreaterEqual(result["summary"]["warnings"], 1)

    def test_token_locations_and_special_characters(self):
        tokens, _issues = __import__("compiler.lexer", fromlist=["tokenize"]).tokenize(
            '#include <stdio.h>\nint x = 10; char c = \'a\'; char *s = "<&>";')
        self.assertEqual(tokens[0]["type"], "PREPROCESSOR")
        self.assertTrue(any(token["value"] == "10" and token["line"] == 2 for token in tokens))
        self.assertTrue(any(token["type"] == "STRING" and token["value"] == '"<&>"' for token in tokens))

    def test_loop_and_ast_creation(self):
        result = analyze_source("int main(void) { int i = 0; while (i < 3) { i = i + 1; } return i; }")
        self.assertEqual(result["ast"]["name"], "Program")
        self.assertTrue(result["ast"]["children"])

    def test_scope_does_not_leak_out_of_block(self):
        result = analyze_source("int main(void) { { int local = 1; } return local; }")
        self.assertTrue(any("undeclared identifier 'local'" in text for text in messages(result)))

    def test_function_parameters_and_calls(self):
        result = analyze_source("int add(int x, int y) { return x + y; } int main(void) { return add(2, 3); }")
        self.assertFalse(any("undeclared" in text for text in messages(result)))

    def test_empty_source_returns_empty_result(self):
        result = analyze_source("")
        self.assertEqual(result["summary"]["tokens"], 0)
        self.assertEqual(result["summary"]["errors"], 0)

    def test_if_else_and_for_loop(self):
        result = analyze_source(
            "int main(void) { int i = 0; for (i = 0; i < 3; i++) "
            "{ if (i == 1) { continue; } } return i; }"
        )
        self.assertTrue(result["syntax"]["passed"])

    def test_unmatched_parenthesis(self):
        result = analyze_source("int main(void { return 0; }")
        self.assertTrue(any("expected ')'" in text for text in messages(result)))


try:
    from app import app
except ModuleNotFoundError:
    app = None


@unittest.skipIf(app is None, "Install Flask to run endpoint checks")
class FlaskEndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_home_and_health(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/health").get_json()["status"], "ok")

    def test_analyze_endpoint_returns_json(self):
        response = self.client.post("/analyze", json={"code": "int main(void) { return 0; }"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("tokens", response.get_json())


if __name__ == "__main__":
    unittest.main()
