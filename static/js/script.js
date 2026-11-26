"use strict";

const sourceBox = document.getElementById("source-code");
let latestResult = null;

const samples = {
  valid: `#include <stdio.h>

int main(void) {
    int count = 4;
    int total = count + 3;
    printf("total: %d\\n", total);
    return 0;
}
`,
  syntax: `int main(void) {
    int count = 4
    return count;
}
`,
  semantic: `int main(void) {
    int total = missing + 2;
    return total;
}
`,
  unused: `int main(void) {
    int answer = 42;
    return 0;
}
`
};

function el(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function goTo(viewName) {
  document.querySelectorAll(".view").forEach((view) => {
    view.classList.toggle("active", view.dataset.page === viewName);
  });
  document.querySelectorAll(".nav-link").forEach((button) => {
    button.classList.toggle("active", button.dataset.view === viewName);
  });
  window.scrollTo({ top: 0, behavior: "smooth" });
}

document.getElementById("navigation").addEventListener("click", (event) => {
  const button = event.target.closest("[data-view]");
  if (button) goTo(button.dataset.view);
});
document.querySelectorAll("[data-go]").forEach((button) => {
  button.addEventListener("click", () => goTo(button.dataset.go));
});

function clearAnalysis() {
  latestResult = null;
  ["metric-lines", "metric-tokens", "metric-errors", "metric-warnings"].forEach((id) => {
    document.getElementById(id).textContent = "—";
  });
  document.getElementById("dashboard-status").textContent = "Ready for your first analysis";
  document.getElementById("editor-status").textContent = "Editor cleared. Enter C source or load a sample.";
  document.getElementById("token-rows").replaceChildren(emptyRow(5, "Run analysis to see tokens."));
  document.getElementById("symbol-rows").replaceChildren(emptyRow(6, "Run analysis to see symbols."));
  document.getElementById("token-total").textContent = "0 tokens";
  document.getElementById("symbol-total").textContent = "0 symbols";
  document.getElementById("syntax-summary").textContent = "Run analysis to check syntax.";
  document.getElementById("semantic-summary").textContent = "Run analysis to see semantic results.";
  document.getElementById("static-summary").textContent = "Run analysis to check for static issues.";
  document.getElementById("ast-tree").textContent = "The AST appears here after parsing.";
  ["syntax-issues", "semantic-issues", "static-issues", "report-issues"].forEach((id) => {
    const target = document.getElementById(id);
    target.replaceChildren(el("div", "empty", "Run analysis to see findings."));
  });
}

function emptyRow(columns, message) {
  const row = document.createElement("tr");
  const cell = el("td", "empty", message);
  cell.colSpan = columns;
  row.append(cell);
  return row;
}

document.getElementById("sample-select").addEventListener("change", (event) => {
  const code = samples[event.target.value];
  if (code !== undefined) {
    sourceBox.value = code;
    document.getElementById("file-name").textContent = `${event.target.value}.c`;
    clearAnalysis();
    document.getElementById("editor-status").textContent = "Sample loaded as raw C source.";
    updateCursor();
    goTo("editor");
  }
  event.target.value = "";
});

document.getElementById("file-input").addEventListener("change", async (event) => {
  const file = event.target.files[0];
  if (!file) return;
  const extension = file.name.toLowerCase().split(".").pop();
  if (!["c", "h"].includes(extension)) {
    document.getElementById("editor-status").textContent = "Choose a .c or .h source file.";
    event.target.value = "";
    return;
  }
  if (file.size > 1024 * 1024) {
    document.getElementById("editor-status").textContent = "Files must be smaller than 1 MB.";
    event.target.value = "";
    return;
  }
  try {
    // Keep the exact file text in the textarea; no HTML conversion or highlighting.
    sourceBox.value = await file.text();
    document.getElementById("file-name").textContent = file.name;
    clearAnalysis();
    document.getElementById("editor-status").textContent = `Loaded ${file.name} as plain source text.`;
    updateCursor();
    goTo("editor");
  } catch (_error) {
    document.getElementById("editor-status").textContent = "Could not read that file.";
  } finally {
    event.target.value = "";
  }
});

document.getElementById("clear-button").addEventListener("click", () => {
  sourceBox.value = "";
  document.getElementById("file-name").textContent = "main.c";
  clearAnalysis();
  updateCursor();
});

document.getElementById("download-button").addEventListener("click", () => {
  const blob = new Blob([sourceBox.value], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  const name = document.getElementById("file-name").textContent.replace(/[^\w.-]/g, "_");
  anchor.href = url;
  anchor.download = name.toLowerCase().endsWith(".h") ? name : name.replace(/\.c$/i, "") + ".c";
  anchor.click();
  URL.revokeObjectURL(url);
});

function addTableRow(tbody, values) {
  const row = document.createElement("tr");
  values.forEach((value) => row.append(el("td", "", String(value))));
  tbody.append(row);
}

function showIssues(target, issues) {
  target.replaceChildren();
  if (!issues.length) {
    target.append(el("div", "empty", "No findings in this category."));
    return;
  }
  issues.forEach((issue) => {
    const row = el("div", "issue");
    row.append(el("span", `severity ${issue.severity}`, issue.severity));
    const copy = el("div", "issue-copy");
    copy.append(el("div", "issue-title", `${issue.category}: ${issue.message}`));
    copy.append(el("div", "issue-detail", issue.explanation || issue.message));
    if (issue.suggestion) copy.append(el("div", "issue-detail", `Suggestion: ${issue.suggestion}`));
    row.append(copy, el("span", "issue-loc", `Line ${issue.line}, col ${issue.column}`));
    target.append(row);
  });
}

function renderTree(node, parent) {
  const item = el("li");
  item.append(el("span", "ast-node", node.name));
  if (node.children && node.children.length) {
    const list = document.createElement("ul");
    node.children.forEach((child) => renderTree(child, list));
    item.append(list);
  }
  parent.append(item);
}

function renderResult(data) {
  latestResult = data;
  const summary = data.summary;
  document.getElementById("metric-lines").textContent = summary.lines;
  document.getElementById("metric-tokens").textContent = summary.tokens;
  document.getElementById("metric-errors").textContent = summary.errors;
  document.getElementById("metric-warnings").textContent = summary.warnings;
  document.getElementById("dashboard-status").textContent = summary.errors
    ? `Analysis complete · ${summary.errors} error${summary.errors === 1 ? "" : "s"}`
    : "Analysis complete · no errors found";
  document.getElementById("token-total").textContent = `${data.tokens.length} tokens`;
  const tokenRows = document.getElementById("token-rows");
  tokenRows.replaceChildren();
  if (data.tokens.length) data.tokens.forEach((token) => addTableRow(tokenRows,
    [token.number, token.value, token.type, token.line, token.column]));
  else tokenRows.append(emptyRow(5, "No tokens were found."));

  const symbolRows = document.getElementById("symbol-rows");
  symbolRows.replaceChildren();
  document.getElementById("symbol-total").textContent = `${data.symbols.length} symbols`;
  if (data.symbols.length) data.symbols.forEach((symbol) => addTableRow(symbolRows,
    [symbol.name, symbol.type, symbol.scope, symbol.line, symbol.initialized ? "Yes" : "No", symbol.usage_count]));
  else symbolRows.append(emptyRow(6, "No symbols were declared."));

  document.getElementById("syntax-summary").textContent = data.syntax.passed
    ? "Syntax check passed for the supported grammar."
    : `Syntax check found ${data.syntax.issues.length} issue(s).`;
  showIssues(document.getElementById("syntax-issues"), data.syntax.issues);
  const semanticIssues = data.issues.filter((issue) => issue.category === "Semantic");
  document.getElementById("semantic-summary").textContent = semanticIssues.length
    ? `Semantic checks found ${semanticIssues.length} issue(s).`
    : "No semantic issues were detected.";
  showIssues(document.getElementById("semantic-issues"), semanticIssues);
  const staticIssues = data.issues.filter((issue) => issue.category === "Static Analysis");
  document.getElementById("static-summary").textContent = staticIssues.length
    ? `${staticIssues.length} static observation(s) found.`
    : "No selected static patterns were detected.";
  showIssues(document.getElementById("static-issues"), staticIssues);
  const selectedSeverity = document.getElementById("severity-filter").value;
  showIssues(document.getElementById("report-issues"), selectedSeverity === "ALL"
    ? data.issues : data.issues.filter((issue) => issue.severity === selectedSeverity));
  const tree = document.getElementById("ast-tree");
  tree.replaceChildren();
  const list = document.createElement("ul");
  renderTree(data.ast, list);
  tree.append(list);
  document.getElementById("editor-status").textContent =
    `${summary.tokens} tokens · ${summary.errors} errors · ${summary.warnings} warnings · source was not executed.`;
}

document.getElementById("analyze-button").addEventListener("click", async () => {
  const button = document.getElementById("analyze-button");
  const status = document.getElementById("editor-status");
  if (!sourceBox.value.trim()) {
    status.textContent = "Enter or upload C source code before analysis.";
    return;
  }
  button.disabled = true;
  button.textContent = "Analyzing…";
  status.textContent = "Running lexer, parser, semantic checks, and static checks…";
  try {
    const response = await fetch("/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code: sourceBox.value })
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Analysis request failed.");
    renderResult(result);
    goTo("report");
  } catch (error) {
    status.textContent = error.message;
  } finally {
    button.disabled = false;
    button.textContent = "▶ Analyze code";
  }
});

document.getElementById("severity-filter").addEventListener("change", (event) => {
  if (!latestResult) return;
  const selected = event.target.value;
  const filtered = selected === "ALL" ? latestResult.issues
    : latestResult.issues.filter((issue) => issue.severity === selected);
  showIssues(document.getElementById("report-issues"), filtered);
});

function updateCursor() {
  const before = sourceBox.value.slice(0, sourceBox.selectionStart).split("\n");
  document.getElementById("cursor-status").textContent = `Ln ${before.length}, Col ${before[before.length - 1].length + 1}`;
}
sourceBox.addEventListener("input", updateCursor);
sourceBox.addEventListener("input", () => {
  if (latestResult) document.getElementById("editor-status").textContent = "Source edited. Run analysis again to refresh the results.";
});
sourceBox.addEventListener("click", updateCursor);
sourceBox.addEventListener("keyup", updateCursor);
sourceBox.addEventListener("keydown", (event) => {
  if (event.key === "Tab") {
    event.preventDefault();
    sourceBox.setRangeText("    ", sourceBox.selectionStart, sourceBox.selectionEnd, "end");
    updateCursor();
  }
  if (event.ctrlKey && event.key === "Enter") document.getElementById("analyze-button").click();
});
