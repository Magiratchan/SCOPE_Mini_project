from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Preformatted, HRFlowable
out=Path(r'.\scope-c-static-analyzer\docs\SCOPE_Compiler_Design_Viva_Study_Notes.pdf')
out.parent.mkdir(parents=True,exist_ok=True)
NAVY=colors.HexColor('#132238'); TEAL=colors.HexColor('#1c9c91'); LIGHT=colors.HexColor('#f3f6f9'); PALE=colors.HexColor('#eaf3f5'); MUTED=colors.HexColor('#526173')
s=getSampleStyleSheet()
s.add(ParagraphStyle(name='CoverTitle',parent=s['Title'],fontName='Helvetica-Bold',fontSize=26,leading=32,textColor=colors.white,alignment=TA_CENTER))
s.add(ParagraphStyle(name='CoverSub',parent=s['Normal'],fontName='Helvetica',fontSize=12,leading=19,textColor=colors.HexColor('#dce8ef'),alignment=TA_CENTER))
s.add(ParagraphStyle(name='H1x',parent=s['Heading1'],fontName='Helvetica-Bold',fontSize=17,leading=21,textColor=NAVY,spaceAfter=9))
s.add(ParagraphStyle(name='H2x',parent=s['Heading2'],fontName='Helvetica-Bold',fontSize=12,leading=15,textColor=TEAL,spaceBefore=7,spaceAfter=4))
s.add(ParagraphStyle(name='Bodyx',parent=s['BodyText'],fontName='Helvetica',fontSize=9.5,leading=13.5,textColor=colors.HexColor('#202b38'),spaceAfter=6))
s.add(ParagraphStyle(name='Cellx',parent=s['BodyText'],fontName='Helvetica',fontSize=8.2,leading=10.7,textColor=colors.HexColor('#202b38'),spaceAfter=0))
s.add(ParagraphStyle(name='CellHeadx',parent=s['BodyText'],fontName='Helvetica-Bold',fontSize=8.3,leading=10.5,textColor=colors.white,spaceAfter=0))
s.add(ParagraphStyle(name='Codex',fontName='Courier',fontSize=7.6,leading=9.8,textColor=colors.HexColor('#172637'),backColor=LIGHT,borderColor=colors.HexColor('#d1dae3'),borderWidth=.5,borderPadding=7,spaceBefore=3,spaceAfter=8))
s.add(ParagraphStyle(name='Callout',parent=s['BodyText'],fontName='Helvetica-Bold',fontSize=9.8,leading=14.3,textColor=NAVY,backColor=PALE,borderColor=TEAL,borderWidth=1,borderPadding=8,spaceBefore=4,spaceAfter=8))
s.add(ParagraphStyle(name='Quote',parent=s['BodyText'],fontName='Helvetica-Oblique',fontSize=9.3,leading=13.7,textColor=NAVY,leftIndent=10,borderColor=TEAL,borderWidth=2,borderPadding=6,spaceBefore=4,spaceAfter=8))
def P(text,style='Bodyx'): return Paragraph(text,s[style])
def B(text): return Paragraph('&bull;&nbsp; '+text,s['Bodyx'])
def C(text): return Preformatted(text,s['Codex'],maxLineLength=100)
def T(rows,widths):
 data=[[Paragraph(str(v),s['CellHeadx' if i==0 else 'Cellx']) for v in row] for i,row in enumerate(rows)]
 tab=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
 tab.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.HexColor('#c9d4df')),('BACKGROUND',(0,0),(-1,0),NAVY),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,LIGHT]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]));return tab
def deco(c,doc):
 w,h=A4;c.saveState()
 if doc.page==1:
  c.setFillColor(NAVY);c.rect(0,0,w,h,fill=1,stroke=0);c.setFillColor(TEAL);c.rect(0,h-18*mm,w,3*mm,fill=1,stroke=0);c.restoreState();return
 c.setStrokeColor(colors.HexColor('#d8e1e8'));c.line(18*mm,h-16*mm,w-18*mm,h-16*mm);c.line(18*mm,14*mm,w-18*mm,14*mm)
 c.setFont('Helvetica-Bold',8);c.setFillColor(NAVY);c.drawString(19*mm,h-12*mm,'SCOPE | C STATIC CODE ANALYZER')
 c.setFont('Helvetica',8);c.setFillColor(MUTED);c.drawRightString(w-19*mm,h-12*mm,'Viva study notes')
 c.drawString(19*mm,9*mm,'Compiler Design Laboratory');c.drawRightString(w-19*mm,9*mm,str(doc.page));c.restoreState()
doc=SimpleDocTemplate(str(out),pagesize=A4,leftMargin=19*mm,rightMargin=19*mm,topMargin=21*mm,bottomMargin=20*mm,title='SCOPE Compiler Design Viva Study Notes',author='SCOPE Project Notes')
story=[]
# Cover
story += [Spacer(1,42*mm),P('SCOPE','CoverTitle'),P('C Static Code Analyzer','CoverSub'),Spacer(1,10*mm),HRFlowable(width='35%',thickness=2,color=TEAL,hAlign='CENTER'),Spacer(1,12*mm),P('COMPILER DESIGN LABORATORY','CoverSub'),Spacer(1,8*mm),P('Viva Study Notes','CoverTitle'),Spacer(1,8*mm),P('Project walkthrough: Python, Flask, compiler techniques, source files, libraries, and oral-exam preparation.','CoverSub'),Spacer(1,45*mm),P('A beginner-friendly guide based on the project source','CoverSub'),PageBreak()]
# 1
story += [P('1. Start with the big picture','H1x'),P('SCOPE is a local web application that reads C source code as text and reports selected issues before execution. It demonstrates compiler front-end stages: scanning characters into tokens, checking token sequences with a parser, creating a syntax tree, checking names and selected types, and reporting source patterns.','Bodyx'),P('The project is educational. It does not generate machine code and never executes uploaded C programs. It supports a documented subset of C so that each analysis phase can be explained during a laboratory viva.','Bodyx'),P('A 45-second project explanation','H2x'),P('“My project is SCOPE, a Flask-based static analyzer for a subset of C. The browser sends raw source text to a Python backend. The lexer creates tokens with source locations. A recursive-descent parser checks supported grammar rules and builds a tree. Semantic analysis uses nested symbol-table scopes to check declarations and selected type and initialization rules. A static analyzer checks a few patterns such as literal division by zero. Results return as JSON and are displayed in the browser. The program is inspected only; it is not executed.”','Quote'),P('Problem and objective','H2x'),P('A plain editor accepts text but does not teach compiler phases or trace why an input is invalid. SCOPE provides visible outputs for tokens, syntax, AST, symbols, diagnostics, and summary counts. Its learning objective is to connect compiler-design concepts with a small working implementation.','Bodyx'),P('“Static” means the source is examined without running the C program. Findings come from characters, tokens, syntax nodes, symbols, or rules coded in Python. The analyzer cannot predict every possible execution outcome.','Callout'),PageBreak()]
# 2
story += [P('2. Architecture and data flow','H1x'),P('The browser owns editing and presentation. Flask serves the page and receives analysis requests. The Python compiler package performs the analysis. There is no database or external analysis API.','Bodyx'),T([
 ['Step','What happens','Main file'],
 ['1. Enter source','Type C, select a sample, or upload a .c/.h file. The editor keeps plain text.','templates/index.html, static/js/script.js'],
 ['2. Send request','JavaScript sends POST /analyze with JSON containing the source string.','static/js/script.js'],
 ['3. Validate','Flask checks the request shape and size limit.','app.py'],
 ['4. Analyze','Lexer, parser, semantic, and static modules process the code.','compiler/'],
 ['5. Build result','Tokens, syntax status, AST, symbols, issues, and counts are combined.','compiler/__init__.py'],
 ['6. Display','JavaScript builds result tables, issue cards, and the AST view.','static/js/script.js']
],[24*mm,88*mm,49*mm]),P('Pipeline in one line','H2x'),C('C source -> lexer -> tokens -> parser -> syntax tree -> semantic/static checks -> JSON -> browser'),P('Each phase depends on the previous representation. The parser needs tokens; semantic and static checks need parsed structure. The coordinator therefore runs phases in a fixed order.','Bodyx'),P('Source-code safety','H2x'),P('The textarea value is the source of truth. Uploads are read with the browser File API as text. JavaScript sends that value as the JSON code field. The display layer creates DOM text elements separately; syntax presentation never becomes the stored source.','Bodyx'),PageBreak()]
# 3 backend
story += [P('3. How the Flask backend works','H1x'),P('Flask is a small Python web framework. The Flask object in app.py registers the routes, reads browser requests, renders the main template, and returns JSON. Flask serves templates from templates/ and static assets from static/.','Bodyx'),T([
 ['Route','Method','Purpose','Result'],
 ['/','GET','Serve the SCOPE interface.','HTML template'],
 ['/health','GET','Check that the local service is ready.','JSON status'],
 ['/analyze','POST','Validate source and run analysis.','JSON findings or JSON error']
],[23*mm,19*mm,69*mm,50*mm]),P('POST /analyze, step by step','H2x'),B('Read the request body as JSON. Silent parsing lets the route handle malformed JSON as a normal validation error.'),B('Require a JSON object with a string property named code. Otherwise return HTTP 400.'),B('Reject input above the configured limit. Flask limits request size; the route also checks source-string length.'),B('Call analyze_source(source), then jsonify() converts Python dictionaries and lists into JSON.'),B('A 413 error handler returns a consistent message for oversized requests.'),C('''@app.post("/analyze")
def analyze():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not isinstance(payload.get("code"), str):
        return jsonify({"error": "Send JSON containing a string field named 'code'."}), 400
    if len(payload["code"]) > 1_000_000:
        return jsonify({"error": "Source exceeds the 1 MB analysis limit."}), 413
    return jsonify(analyze_source(payload["code"]))'''),P('Local server','H2x'),P('When run directly, app.py listens on 127.0.0.1:5000 with debug mode off. Keep the terminal open during the demo; Ctrl+C stops the server.','Bodyx'),PageBreak()]
# 4 libraries
story += [P('4. Libraries and browser APIs','H1x'),P('The Python dependency list is small. Compiler behavior is mostly implemented with the standard library and built-in data structures.','Bodyx'),T([
 ['Library/API','Kind','Why it is used'],
 ['Flask','External Python package','Routes, request handling, template rendering, JSON responses, and a local development server. The only non-standard runtime dependency in requirements.txt.'],
 ['re','Python standard library','Recognizes simple identifier and numeric-token patterns in lexer.py.'],
 ['unittest','Python standard library','Organizes regression checks in tests/test_analyzer.py without another test framework.'],
 ['dict/list/set/string','Python built-ins','Store tokens, AST nodes, symbol records, scopes, operator sets, and diagnostics.'],
 ['DOM API','Browser built-in','Creates and updates page elements and tables.'],
 ['fetch and JSON','Browser/web standards','Sends source to POST /analyze and reads the response.'],
 ['File and Blob APIs','Browser built-ins','Read uploaded source as text and download editor contents.']
],[35*mm,40*mm,86*mm]),P('What is not used','H2x'),P('The runtime does not use React, a database, a parser generator, an AI service, or a C compiler. The browser uses plain HTML, CSS, and JavaScript. Browser APIs are not Python packages.','Callout'),P('Installation','H2x'),P('requirements.txt declares Flask in the 3.x range. Python already includes re and unittest. A virtual environment isolates Flask from other Python projects.','Bodyx'),PageBreak()]
# 5 compiler techniques
story += [P('5. Compiler techniques used','H1x'),T([
 ['Technique','Meaning in this project','Input -> output'],
 ['Lexical analysis','Recognize source spellings and classify tokens with locations.','Characters -> tokens'],
 ['Syntax analysis','Check token order against a small grammar using recursive descent.','Tokens -> syntax tree/issues'],
 ['Precedence parsing','Group operators by priority and associativity.','Expression tokens -> expression nodes'],
 ['AST construction','Convert parser dictionaries into a readable display tree.','Parser tree -> UI AST'],
 ['Semantic analysis','Check declaration, scope, usage, initialization, and selected types.','Tree + symbol table -> findings'],
 ['Static analysis','Inspect selected patterns without executing the program.','Tree -> pattern findings'],
 ['Error reporting','Standardize severity, message, explanation, and location.','Findings -> ordered list']
],[34*mm,79*mm,48*mm]),P('Compiler vs analyzer','H2x'),P('A full compiler may continue to intermediate representation and machine code. SCOPE focuses on educational front-end analysis and diagnostics. It does not generate an executable and is not a complete C compiler.','Bodyx'),P('Key distinction','H2x'),P('Syntax asks whether the token sequence follows grammar. Semantics asks whether the names and selected operations make sense in context.','Quote'),PageBreak()]
# 6 lexer
story += [P('6. compiler/lexer.py - lexical analysis','H1x'),P('The lexer scans source left to right. It tracks an index, line, and column. Each token records its spelling, category, token number, and the source position where it begins.','Bodyx'),P('Token example','H2x'),C('{"number": 1, "value": "int", "type": "KEYWORD", "line": 1, "column": 1}'),P('Main scanner decisions','H2x'),B('Whitespace is skipped while location counters are updated.'),B('Line comments end at newline; block comments end at */. An unclosed block comment is a lexical error.'),B('A # line becomes one PREPROCESSOR token. Macros and included headers are not expanded.'),B('Quoted text is scanned with escape handling. Double quotes produce STRING; character constants produce CONSTANT.'),B('Identifiers begin with a letter or underscore, then membership in KEYWORDS distinguishes keyword from identifier.'),B('NUMBER is a regular expression for common integer/decimal forms with selected exponents and suffixes.'),B('Multi-character operators are checked before single-character operators, so == is a single token.'),B('Unknown characters and unterminated quotes produce lexical diagnostics.'),P('Why locations matter','H2x'),P('Line and column let later diagnostics point the user to the relevant source. A regex recognizes small token patterns; it is not used to parse nested C grammar.','Bodyx'),PageBreak()]
# 7 parser
story += [P('7. compiler/parser.py - syntax analysis','H1x'),P('Parser keeps a token list and an integer cursor. current(), value(), take(), accept(), and expect() control token movement. expect() reports a syntax issue if a required token is missing.','Bodyx'),P('Recursive descent','H2x'),P('Parser methods reflect grammar choices. statement() dispatches to blocks, declarations, if, while, for, return, break/continue, or expression statements. Nested constructs call the statement parser again, which handles nested blocks naturally.','Bodyx'),P('Supported subset','H2x'),B('Declarations, assignments, function definitions/prototypes, parameters, and calls.'),B('Blocks, if/else, while, for, return, break, and continue.'),B('Arithmetic, comparisons, logical and unary expressions, indexing, and selected pointer forms.'),P('Precedence climbing','H2x'),P('PRECEDENCE assigns a priority to each operator. The parser reads a prefix expression, then consumes eligible operators. A normal binary operator parses its right side at a tighter priority, giving left associativity. Assignment operators use the same priority for the right side, giving right associativity.','Bodyx'),C('''PRECEDENCE = {"=": 1, "||": 2, "&&": 3,
              "==": 4, "<": 5, "+": 6, "*": 7}
right_minimum = precedence if assignment else precedence + 1'''),P('Recovery','H2x'),P('synchronize() skips toward a semicolon, closing brace, or plausible top-level type so parsing can continue after some errors. This is a teaching aid and cannot recover from every malformed program.','Bodyx'),PageBreak()]
# 8 AST
story += [P('8. compiler/ast_builder.py - display tree','H1x'),P('Parser nodes are dictionaries with a kind, line, column, and construct-specific fields. ast_builder.py converts them into uniform display nodes with a readable name and children list. This makes the frontend tree renderer simpler.','Bodyx'),P('Example input','H2x'),C('''int main(void) {
    int n = 2 + 3;
    return n;
}'''),P('Simplified AST','H2x'),C('''Program
  FunctionDefinition: name=main, return_type=int
    Block
      DeclarationStatement
        VariableDeclaration: name=n, data_type=int
          BinaryExpression: operator=+
            Literal: 2
            Literal: 3
      ReturnStatement
        Identifier: n'''),P('Why build an AST?','H2x'),P('The tree shows relationships, not just characters. The declaration owns an initializer, the plus node has left and right children, and the function owns a body. Semantic and static passes can inspect nodes without re-reading the original source. The display AST is simplified; do not claim it is a complete standard C AST.','Bodyx'),PageBreak()]
# 9 semantics
story += [P('9. compiler/semantic.py - semantic analysis','H1x'),P('Semantic analysis runs after parsing. It asks whether names and selected operations make sense in context. It uses SymbolTable to find declarations visible in the current scope.','Bodyx'),P('Main checks','H2x'),B('Duplicate declaration in the same scope -> ERROR.'),B('Use of an identifier with no visible declaration -> undeclared-name ERROR.'),B('Read before a recognized initialization -> possible-use-before-initialization WARNING.'),B('Variable or parameter with no reads -> unused-name WARNING.'),B('Selected assignments compare a simple inferred value type with the declared type. Storing float/double in int may produce a conversion warning.'),B('Function calls are checked against function names known from definitions/prototypes and a small built-in list.'),P('Function names are registered before function bodies are visited. A call can therefore refer to a later definition. Parameters are placed in a function scope; the function body opens a nested block scope.','Bodyx'),P('Type-system limits','H2x'),P('The analyzer infers basic types such as int, double, char, and char*. It does not implement all C conversions, pointer compatibility, const rules, or full function signature checking. Its findings are selected teaching checks.','Callout'),PageBreak()]
# 10 symbol table
story += [P('10. compiler/symbol_table.py - scopes and symbols','H1x'),P('SymbolTable stores a list of active scope dictionaries. Each scope has an id, a parent id, and its own symbols dictionary. enter_scope() pushes a scope; leave_scope() pops it; lookup() searches innermost to outermost.','Bodyx'),T([
 ['Field','Purpose'],
 ['name','Identifier spelling.'],['type','Declared basic type; selected pointer stars are kept.'],
 ['scope','Scope id where the name is declared.'],['line','Declaration source line.'],
 ['initialized','Whether an initializer or recognized assignment supplied a value.'],
 ['reads / writes','Counts supporting unused and usage summaries.'],
 ['usage_count','Output value calculated as reads plus writes.']
],[42*mm,119*mm]),P('Why keep entries separately?','H2x'),P('Active scopes are popped as analysis leaves a block. The entries list preserves every declaration for the final symbol-table view. lookup() uses reversed(scopes), so an inner declaration is found before an outer declaration with the same spelling.','Bodyx'),C('''global scope
  function-main
    block
      local variable n'''),PageBreak()]
# 11 static analysis and diagnostics
story += [P('11. Static rules and diagnostics','H1x'),P('static_analyzer.py walks syntax-tree nodes and checks only patterns it can recognize. It does not evaluate or execute the C program.','Bodyx'),T([
 ['Pattern','Rule','Severity'],
 ['Possible division by zero','Division with a literal zero on the right.','WARNING'],
 ['Redundant expression','Right side is 0 for +/-, or 1 for */ .','INFORMATION'],
 ['Unreachable statement','A statement follows return, break, or continue in a block.','WARNING']
],[40*mm,91*mm,30*mm]),P('“No findings” means no implemented rule matched. It does not guarantee correctness, safety, or absence of runtime errors. The analyzer does not prove values for all branches.','Callout'),P('compiler/error_reporter.py','H2x'),P('make_issue() creates one standard record with category, severity, message, description, line, column, explanation, and suggestion. sort_issues() orders records by source line, column, then severity. The frontend can therefore display issues from different phases consistently.','Bodyx'),P('compiler/__init__.py','H2x'),P('This module coordinates all phases: tokenize, parse, semantic analysis, static analysis, AST conversion, issue sorting, and summary counts. It returns tokens, syntax result, symbols, AST, issues, and summary. app.py imports analyze_source from this package entry point.','Bodyx'),PageBreak()]
# 12 compiler folder summary and whole project
story += [P('12. Every file in compiler/','H1x'),T([
 ['File','What it does'],
 ['__init__.py','Coordinates phases and creates the result object and counts.'],
 ['lexer.py','Scans characters into located tokens and lexical issues.'],
 ['parser.py','Checks grammar using recursive descent and creates parser nodes.'],
 ['ast_builder.py','Creates the display-friendly AST tree.'],
 ['semantic.py','Checks names, scope, initialization, usage, and simple type compatibility.'],
 ['symbol_table.py','Stores declarations in nested scopes and resolves identifier names.'],
 ['static_analyzer.py','Finds selected tree/source patterns without running code.'],
 ['error_reporter.py','Standardizes diagnostics and sorts them.']
],[38*mm,123*mm]),P('Actual project layout','H2x'),C('''scope-c-static-analyzer/
|-- app.py, requirements.txt, README.md
|-- compiler/                 Python compiler phases
|-- templates/index.html      Page structure
|-- static/css/style.css      Visual design
|-- static/js/script.js       Editor, API, result rendering
|-- samples/                  Example C source files
|-- tests/test_analyzer.py    unittest checks
|-- docs/                     User/viva documentation
`-- reports/                  Project reports'''),P('Other important files','H2x'),B('templates/index.html defines the editor controls and result containers.'),B('static/css/style.css controls layout, colors, cards, tables, and responsive styling.'),B('static/js/script.js loads samples, reads uploads, sends fetch requests, and renders JSON.'),B('README.md explains installation, supported subset, folder structure, and limitations.'),B('requirements.txt declares Flask. Sample C files provide demonstration inputs; test_analyzer.py contains regression cases.'),PageBreak()]
# 13 worked example
story += [P('13. Trace a small program through SCOPE','H1x'),C('''int main(void) {
    int count = 4;
    int total = count + 3;
    return total;
}'''),P('Lexer','H2x'),P('Creates KEYWORD tokens for int and return, IDENTIFIER tokens for main/count/total, CONSTANT tokens for 4 and 3, and operator/delimiter tokens with locations.','Bodyx'),P('Parser','H2x'),P('Creates a FunctionDefinition with a body. The body contains declaration nodes and a return node. count + 3 is represented by a BinaryExpression with identifier and literal children.','Bodyx'),P('Semantic analysis','H2x'),P('Declares count as initialized, reads count in the total initializer, declares total, and reads total in the return expression. The symbol table retains both declarations and their scope information.','Bodyx'),P('Static analysis and response','H2x'),P('Checks the tree for supported patterns such as literal division by zero and redundant arithmetic. The coordinator returns tokens, syntax result, symbols, AST, issues, and counts. JavaScript displays those fields in the page.','Bodyx'),P('If return total were changed to return missing, semantic lookup would not find a visible declaration and would report an undeclared identifier with a source location.','Callout'),PageBreak()]
# 14 limitations and viva
story += [P('14. Supported subset and honest limits','H1x'),T([
 ['Area','Explain accurately'],
 ['Preprocessor','Recognizes # lines as tokens; does not expand macros or resolve included headers.'],
 ['Pointers / arrays','Some syntax forms are represented, but full pointer and array semantics are not implemented.'],
 ['Types','Only basic type inference and selected compatibility warnings; not all C conversion rules.'],
 ['Functions','Basic definitions, prototypes, parameters, and calls; no complete signature compatibility check.'],
 ['Control flow','Common if/else, while, for, return, break, continue forms within the grammar.'],
 ['Static rules','Only explicit patterns are checked. No runtime, symbolic execution, or full data-flow proof.']
],[38*mm,123*mm]),P('Strong viva wording','H2x'),P('“SCOPE is an educational analyzer for a documented C subset, not a complete C compiler. Its strength is that the stages are visible and implemented in project code. Its limitation is that advanced C grammar, full type behavior, and preprocessing are outside its scope.”','Quote'),P('Viva questions','H2x'),P('<b>What is a token?</b> A classified source unit with a spelling and source location.<br/><b>What is recursive descent?</b> A top-down parser whose routines represent grammar decisions and call each other for nested constructs.<br/><b>What is the symbol table?</b> A scoped record of declarations used to resolve identifier references.<br/><b>Why no execution?</b> The goal is static inspection; uploaded programs are treated as source text.','Bodyx'),PageBreak()]
# 15 viva
story += [P('15. Viva questions and answers','H1x'),P('<b>What does Flask do?</b> It handles HTTP routes, template rendering, request data, and JSON responses.','Bodyx'),P('<b>Why use regular expressions?</b> They make simple lexical shapes such as identifiers and numbers concise; nested C grammar is handled by parser methods.','Bodyx'),P('<b>Why store line and column?</b> To point users to the token or issue location in the source.','Bodyx'),P('<b>What is precedence climbing?</b> A compact expression-parsing method that uses operator priority and associativity to build the correct nested expression tree.','Bodyx'),P('<b>Why use dictionaries?</b> They are simple built-in records for tokens, AST nodes, symbols, scopes, and issues.','Bodyx'),P('<b>What does an empty issue list prove?</b> Only that the implemented checks did not report an issue; it does not prove the code is bug-free.','Bodyx'),P('<b>How would you add a language feature?</b> Extend lexing if new tokens are needed, add parser rules and AST nodes, add semantic/static handling if required, write regression cases, and update the documented subset.','Bodyx'),P('<b>What are the external Python libraries?</b> Flask is the required external runtime package. re and unittest come with Python. Browser DOM, fetch, File, and Blob APIs are built into the browser.','Bodyx'),P('A two-minute presentation','H2x'),P('“Good morning. My project is SCOPE, a C Static Code Analyzer for Compiler Design Laboratory. A user types or uploads C source in the browser. Flask validates the request and calls the Python analyzer. The lexer scans characters into tokens with locations. A recursive-descent parser checks a documented grammar and creates syntax nodes. Semantic analysis uses a nested symbol table to check declarations, scope, initialization, and selected types. Static checks look for a few patterns without running the program. The result is returned as JSON and displayed as tokens, symbols, an AST, and diagnostics. The project demonstrates real compiler techniques but supports only a subset of C; it does not generate machine code or execute user programs.”','Quote'),P('Final revision checklist','H2x'),B('Know the pipeline and the purpose of each compiler file.'),B('Name Flask as the external Python dependency; re and unittest are standard library.'),B('Explain one example from source to token, AST, symbol, and diagnostic.'),B('Be precise about the supported subset and limitations.'),P('These notes follow the current source files and README. If the code changes, the implementation and documentation are the final authority.','Bodyx')]
story += [PageBreak(),P('16. Run and demonstrate SCOPE','H1x'),P('Windows PowerShell setup','H2x'),C('''cd "C:\\Users\\magiratchan\\Documents\\ChatGPT\\compiler mini project\\scope-c-static-analyzer"
python -m venv venv
.\\venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python app.py'''),P('Open http://127.0.0.1:5000 in the browser. Keep the PowerShell window open while using the application. Press Ctrl+C in that window to stop Flask. In Command Prompt, activate with venv\\Scripts\\activate.bat instead.','Bodyx'),P('A simple demo sequence','H2x'),B('Open the editor and load the valid sample. Point out that the textarea contains raw C source.'),B('Click Analyze. Show the token table and explain token type plus line/column.'),B('Open the syntax and AST views. Explain that the grammar is a supported subset.'),B('Open the symbol table and semantic findings. Point out scope, initialization, and usage.'),B('Load the syntax-error or semantic-error sample and compare its diagnostics.'),B('Explain that static checks inspect patterns and the C program is never run.'),P('If port 5000 is already in use, stop the other local server or configure one server to use another port. The browser must open the same port that Flask reports in the terminal.','Callout'),P('What to remember','H2x'),P('A confident explanation follows the data: source text enters through Flask, becomes tokens, is parsed into structure, is checked against symbol information and static rules, then returns to the browser as JSON. Explain one file at each stage and state the language limits honestly.','Bodyx')]
doc.build(story,onFirstPage=deco,onLaterPages=deco)
print(out.resolve(),out.stat().st_size)
