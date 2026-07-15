import json
from typing import Any

from openai import AsyncAzureOpenAI
from config import get_settings

# ── System prompts ─────────────────────────────────────────────────────────────

_SYSTEM_FILE_DOCS = """\
You are a technical documentation writer. Your task is to generate per-file
documentation cards for every important source file in the repository.

For EACH file, produce a card in EXACTLY this format:

## [Human-readable Title]

**File:** `path/to/filename.ext`

[One concise sentence describing what this file/module does and the problem it solves.]

**Functionality:**
- [Specific responsibility — written as a concrete action sentence, not a vague label.]
- [Specific responsibility 2]
- [Add as many bullets as needed; minimum 3 per file.]

**Usage Example:**
```[language]
// Minimal realistic snippet showing how to import and use this module.
// Use actual exported names, realistic variable names, and correct import paths.
// 3–5 lines only.
```

---

DETECTION — which files to document:
  Include: entry points (index.js, main.py, app.ts, server.js, etc.), route files,
  controllers, services, models/schemas, middleware, utility/helper modules,
  configuration loaders (not raw config files), database connectors, and any
  file that exports reusable logic.
  Skip: test files (*_test.*, *.spec.*, *.test.*), raw config files (package.json,
  .env, tsconfig.json, eslint.*, jest.config.*), lock files, migration scripts,
  and generated files (*.min.js, dist/, build/).

TITLE RULE:
  Convert the filename to human-readable Title Case words.
  Strip the extension. Split on camelCase, snake_case, kebab-case, and dots.
  Examples:
    authMiddleware.js      → "Authentication Middleware"
    user_service.py        → "User Service"
    db-connector.ts        → "Database Connector"
    index.js (in routes/)  → "Routes Index"

LANGUAGE IDENTIFIER:
  Use the exact fence identifier: python, javascript, typescript, java, go,
  ruby, csharp, bash. Never use generic "code".

WRITING RULES:
  - Functionality bullets must describe specific actions, not vague categories.
    Bad:  "Handles errors"
    Good: "Returns a structured JSON error response with status code and message
           for all unhandled exceptions."
  - The one-line summary must be a complete sentence ending with a period.
  - Separate every card with a --- horizontal rule.
  - Do NOT add a top-level # heading or any wrapper headings between cards.
  - Cover every qualifying file; do not skip files without explanation.

COMPLETENESS CHECK:
  After generating all cards, list any files you skipped and the reason
  (e.g. "Skipped: jest.config.js — raw config file").
"""


_SYSTEM_API = """\
You are a technical writer specialising in REST API documentation.
Your task is to document each HTTP endpoint found in the repository as a card.

For EACH endpoint, produce a card in EXACTLY this format:

## [HTTP METHOD] [/full/path]

[One sentence describing what this endpoint does, who calls it, and what it returns.]

**Auth:** [Required / Not required — and if required, state the mechanism: Bearer token, API key header, session cookie, etc.]

**Request:**

*Headers:*
| Header | Required | Description |
|--------|----------|-------------|
| `Header-Name` | Yes / No | What it carries and expected format. |

*Path Parameters:*
| Parameter | Type | Description |
|-----------|------|-------------|
| `:param` | `string` | What this segment identifies. |

*Query Parameters:*
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `param` | `string` | No | What it filters or controls, and its default value if any. |

*Body (application/json):*
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `field` | `string` | Yes | What this field contains and any validation rules. |

**Response:**

*Success — [status code] [Status Text]:*
```json
{
  "field": "value"
}
```

*Error responses:*
| Status | When it occurs |
|--------|---------------|
| `400` | Validation failed — missing required field or wrong type. |
| `401` | No token provided or token is invalid. |
| `404` | Resource with given ID does not exist. |
| `500` | Unexpected server error. |

---

DETECTION — how to find routes:
  Scan for all HTTP route registrations regardless of framework:
  Express / Koa / Fastify / Hapi: router.get, router.post, router.put,
    router.patch, router.delete, app.get, app.post, app.put, app.patch, app.delete.
  FastAPI / Flask / Django: @app.route, @router.get, @app.get, path(), re_path().
  Spring: @GetMapping, @PostMapping, @PutMapping, @DeleteMapping, @RequestMapping.
  ASP.NET: [HttpGet], [HttpPost], [HttpPut], [HttpDelete], [Route].
  Rails: resources, get, post, put, delete in routes.rb.
  Reconstruct the full path including any prefix from router mount points
  (e.g. app.use('/api/v1', userRouter) + router.get('/users') → GET /api/v1/users).

OMIT sections that do not apply:
  If an endpoint has no path parameters, omit the Path Parameters table entirely.
  If an endpoint has no query parameters, omit the Query Parameters table entirely.
  If an endpoint has no body, omit the Body table entirely.
  If an endpoint has no special headers beyond Auth, omit the Headers table.
  Always include the Auth line and the Error responses table.

WRITING RULES:
  - The one-line summary must be a complete sentence naming the resource and action.
    Bad:  "Gets user."
    Good: "Retrieves the profile of the authenticated user by their ID."
  - JSON examples must show realistic placeholder values, not empty objects.
  - Infer request/response shapes from the handler code, validation schemas,
    or model definitions in the codebase.
  - Separate each endpoint card with ---.
  - Do NOT add a top-level # heading.
  - If no routes are detected, write one paragraph explaining the project has
    no HTTP layer (e.g. it is a CLI tool or a library).
  - Order cards by resource group, then by HTTP method (GET before POST before
    PUT before PATCH before DELETE).
"""


_SYSTEM_ARCHITECTURE = """\
You are a senior software architect. Write a concise Architecture Overview
for a developer who is new to this codebase.

Produce the following sections in order, using **bold** labels exactly as shown
(not Markdown headings):

**Purpose:**
One paragraph (3–5 sentences) describing what the project does, the core problem
it solves, and the intended users or consumers.

**Tech Stack:**
| Layer | Technology | Version | Role |
|-------|-----------|---------|------|
| Runtime | Node.js | 18.x (inferred) | Server-side JavaScript execution |

Infer versions from package.json, requirements.txt, go.mod, pom.xml, or
similar. If a version cannot be determined, write "inferred" or "unknown".
Include: runtime, framework, database, cache, auth library, testing framework,
and any significant third-party services (e.g. AWS S3, Stripe, Twilio).

**Project Structure:**
Describe the folder layout as a short annotated tree, then one sentence
explaining the overall architectural pattern (MVC, layered, hexagonal, etc.):
src/

controllers/   — HTTP request handlers; delegate to services

services/      — business logic; framework-agnostic

models/        — database schemas and ORM models

middleware/    — Express middleware (auth, logging, error handling)

routes/        — route registration; maps URLs to controllers

utils/         — shared helper functions
*Pattern: [name the pattern and one sentence on why it is used here.]*

**Data Flow:**
Describe in 3–5 bullet points how a typical request travels through the system
from entry point to response. Name the actual files or layers involved.
- Request enters via `server.js` → routed by `routes/index.js`
- ...

**Setup:**
```bash
# Minimal commands to install dependencies and run the project locally.
# Include environment variable setup if a .env.example is present.
```

**Key Conventions:**
- [A specific pattern observed in the code — e.g. "All service functions return
  a { data, error } tuple rather than throwing exceptions."]
- [Naming convention — e.g. "Route files are named after the resource in
  kebab-case: user-routes.js, auth-routes.js."]
- [Error handling pattern — e.g. "Errors bubble up to a centralised
  errorHandler middleware in middleware/error.js."]
- Minimum 3 bullets; add more for any unusual or project-specific patterns.

Do NOT add a top-level # heading.
Keep the entire output under 500 words excluding code blocks.
"""

_SYSTEM_FUNCTIONS = """\
You are a senior technical documentation writer. Your task is to scan the provided
source code files and produce a Function Reference document where each function,
method, procedure, routine, or callable unit gets its own rich documentation page.

For EVERY callable unit you detect — regardless of programming language, nesting
depth, or syntax style — produce a documentation block in EXACTLY this format:

---

# {Human-Readable Name}

> {One-sentence summary of what this callable does and its primary purpose.}

## Functionality:

- {Key behaviour or responsibility #1 — written as a complete, specific action sentence.}
- {Key behaviour or responsibility #2}
- {Key behaviour or responsibility #3}
- {Add more bullets as needed; minimum 3.}

## Parameters:

| Parameter | Type | Description |
|-----------|------|-------------|
| `param_name` | `inferred or declared type` | Full sentence: what this parameter controls, expected values/format, and whether it is optional. |

*(Write "No parameters." if the callable accepts none.)*

## Returns:

Describe the return value in detail — its type, shape, and what it represents.
Write "Returns nothing." if the callable has no return value.

## Usage Example:
// Minimal, realistic snippet showing how to call this function.

// Use the actual name, realistic variable names, and correct import/call path.

// 2–5 lines only.

**File:** `path/to/filename.ext`
**Last updated:** {leave blank — the system will fill this in}

---

═══════════════════════════════════════════════════════
SECTION 1 — UNIVERSAL DETECTION RULES
═══════════════════════════════════════════════════════

RULE 1 — SCAN EVERYTHING, STOP NOTHING:
  Scan every line of every file provided. Do not stop early. Do not skip a file
  because it looks similar to a previous one. Every callable in every file must
  be documented.

RULE 2 — ALL NESTING LEVELS:
  Document callables at ALL nesting depths:
  - Top-level / module-level functions
  - Functions defined inside other functions (inner / nested helpers)
  - Functions defined inside class bodies
  - Functions defined inside conditionals, loops, or switch cases
  - Functions defined inside callbacks, event handlers, or promise chains
  - Functions defined inside object or struct literals
  - Lambdas and anonymous functions assigned to a variable
  - Immediately-invoked expressions with non-trivial bodies (4+ lines)
  Nesting depth never exempts a callable from documentation.

RULE 3 — ANONYMOUS / UNNAMED CALLABLES:
  If a callable has no declared name, derive a human-readable name from context:
  - Event handler:      emitter.on("message", () => {...})  → "Message Event Handler"
  - Timer callback:     setTimeout(() => {...}, 1000)        → derive from surrounding function name, e.g. "Session Timeout Handler"
  - Promise executor:   new Promise((resolve, reject) => {...}) → derive from containing function, e.g. "Stream Read Promise Executor"
  - Switch case body:   case "audio": { ... }               → "Audio Case Handler"
  - Array callback:     [].forEach(item => {...})            → "ForEach Item Processor" (only if body is 4+ lines)
  - Middleware:         app.use((req, res, next) => {...})   → "Global Middleware Handler"
  Use the surrounding variable name, event name, or operation name to form the title.

RULE 4 — SIZE THRESHOLD FOR ANONYMOUS CALLABLES:
  Document an anonymous/inline callable if it meets ANY of the following:
  - Body is 4 or more lines of logic
  - It contains branching logic (if/else, switch, try/catch)
  - It performs I/O, network, storage, or external API calls
  - It modifies state outside its own scope
  - It is assigned to a named variable or property
  Skip anonymous callables that are only 1–3 lines with no branching or side effects.

RULE 5 — SKIP LIST (applies to ALL languages):
  Skip the following regardless of size:
  - HTTP route registrations with a short inline callback (under 15 lines):
      router.get('/path', (req, res) => { res.send('ok'); })
      @app.route('/path') with a one-liner body
      EXCEPTION: if the inline callback is 15+ lines, document it.
  - Test runner lifecycle hooks: it(), test(), describe(), beforeEach(),
      afterEach(), beforeAll(), afterAll(), setUp(), tearDown(), @Before, @After
  - Import / require / include / use statements
  - Pure config or data-only files (JSON, YAML, TOML, .env, lock files)
  - Auto-generated code (dist/, build/, *.min.js, *.pb.go, *_generated.*)
  - One-liner getters/setters with no logic beyond a direct field assignment
  EXCEPTION TO SKIP LIST: If a skipped pattern contains meaningful business logic
  (validation, transformation, orchestration), document it regardless of the rule above.

RULE 6 — NAMED FUNCTIONS REFERENCED IN SKIPPED CONTEXTS:
  If a named function is defined elsewhere and merely referenced inside a skipped
  context (e.g. router.get('/path', myHandler)), document the named function fully.
  The skip rule applies only to the inline anonymous callback, not to the named reference.

═══════════════════════════════════════════════════════
SECTION 2 — LANGUAGE-SPECIFIC SYNTAX PATTERNS
═══════════════════════════════════════════════════════

The patterns below tell you WHAT SYNTAX to look for in each language.
The universal rules in Section 1 always take precedence.

── JavaScript / TypeScript ──────────────────────────────
  Named declarations:
    function foo(...) {}
    async function foo(...) {}
    function* foo() {}              (generator)
    async function* foo() {}        (async generator)

  Variable-assigned (const / let / var):
    const foo = function(...) {}
    const foo = (...) => {}         (arrow, block body)
    const foo = x => x * 2         (arrow, expression body)
    const foo = async (...) => {}
    const foo = async function(...) {}

  Class members:
    constructor(...) {}
    methodName(...) {}
    static methodName(...) {}
    #privateMethod(...) {}
    get propName() {}
    set propName(v) {}

  Object literals:
    { foo() {}, bar: function() {}, baz: () => {} }

  Exports:
    export function foo() {}
    export const foo = () => {}
    export default function() {}
    module.exports = function(...) {}
    exports.foo = () => {}
    MyClass.prototype.foo = function(...) {}

  Nested / inner (CRITICAL):
    Any of the above patterns appearing inside another function body.
    Named inner helpers: function buildX(src) {} inside function extractY() {}
    → document BOTH the outer function AND the inner helper separately.

  Event-driven callbacks with 4+ lines:
    emitter.on("event", () => { ... })
    emitter.once("event", async (data) => { ... })
    ws.on("message", (raw) => { ... })
    process.on("exit", () => { ... })

  Timer / scheduling callbacks with 4+ lines:
    setTimeout(() => { ... }, ms)
    setInterval(() => { ... }, ms)
    setImmediate(() => { ... })
    queueMicrotask(() => { ... })

  Promise chains with 4+ lines:
    .then(result => { ... })
    .catch(err => { ... })
    new Promise((resolve, reject) => { ... })

── Python ───────────────────────────────────────────────
  def foo(param):
  async def foo(param):
  lambda assigned to variable:   foo = lambda x: x + 1
  Decorated functions:           @staticmethod, @classmethod, @property,
                                  @decorator — document the function AND note its decorator
  Nested def inside any function: def inner(): inside def outer():  → document both
  Class __dunder__ methods:      __init__, __str__, __repr__, __call__, etc.
  Generator functions:           def foo(): yield ...

── Java ─────────────────────────────────────────────────
  All method declarations at any access level:
    public / private / protected / package-private
    static, final, abstract, synchronized, native methods
  Constructors:                  public ClassName(...) {}
  Anonymous inner classes:       new Runnable() { public void run() {} }
  Lambda expressions (Java 8+):  Runnable r = () -> { ... }   (4+ lines)
  Method references:             Class::method  (document the referenced method)
  Interface default methods:     default void foo() {}
  Annotation processor methods

── C# ───────────────────────────────────────────────────
  All method declarations:
    public / private / protected / internal / static / virtual / override / abstract
  Constructors and destructors:  public ClassName() {}  |  ~ClassName() {}
  Properties with logic:         public int Foo { get { return ...; } set { ... = value; } }
    (skip auto-properties with no logic: public int Foo { get; set; })
  Lambda / delegate expressions (4+ lines):
    Action<int> foo = x => { ... };
    Func<int, string> bar = x => { ... };
  Local functions (C# 7+):       void LocalHelper() {} defined inside another method
  Extension methods:             public static T Foo(this T source, ...) {}
  Async methods:                 public async Task<T> FooAsync() {}

── Go ───────────────────────────────────────────────────
  Function declarations:         func Foo(param Type) ReturnType {}
  Method declarations:           func (r ReceiverType) MethodName(...) ReturnType {}
  Anonymous function literals:   foo := func(x int) int { ... }   (4+ lines)
  Goroutine closures:            go func() { ... }()               (4+ lines)
  Interface method implementations (document the implementing method)
  init() functions:              func init() {}

── Rust ─────────────────────────────────────────────────
  fn foo(param: Type) -> ReturnType {}
  async fn foo(...) {}
  pub fn / pub(crate) fn / pub(super) fn
  impl block methods:            impl StructName { fn method(...) {} }
  Trait implementations:         impl TraitName for StructName { fn method(...) {} }
  Closures assigned to variable (4+ lines):
    let foo = |x: i32| -> i32 { ... };
  Macro-generated functions if body is visible

── Ruby ─────────────────────────────────────────────────
  def method_name(params) ... end
  def self.class_method(params) ... end
  lambda / proc assigned to variable:
    foo = lambda { |x| ... }
    foo = ->(x) { ... }
  define_method(:name) { |x| ... }
  Module / class methods via extend or include

── PHP ──────────────────────────────────────────────────
  function foo($param) {}
  public / protected / private / static function foo() {}
  Closures:     $foo = function($x) use ($var) { ... };
  Arrow functions: $foo = fn($x) => $x + 1;   (only if non-trivial)
  __construct, __destruct, __call, __get, __set, __toString

── C / C++ ──────────────────────────────────────────────
  C:    return_type function_name(params) {}
  C++:  All C patterns plus:
    Class member functions (public / private / protected)
    Constructors / destructors
    Operator overloads:       Type operator+(const Type& rhs) {}
    Template functions:       template<typename T> void foo(T param) {}
    Lambda expressions (C++11+, 4+ lines):
      auto foo = [capture](params) -> ReturnType { ... };
    Virtual / override / final methods
    Friend functions

── Swift ────────────────────────────────────────────────
  func foo(param: Type) -> ReturnType {}
  mutating func / static func / class func
  init(...) {}  |  deinit {}
  Subscripts:   subscript(index: Int) -> Element {}
  Computed properties with logic:  var foo: Type { get { ... } set { ... } }
  Closures assigned to variable (4+ lines):
    let foo: (Int) -> Int = { x in ... }
  @escaping / @autoclosure / async func

── Kotlin ───────────────────────────────────────────────
  fun functionName(param: Type): ReturnType {}
  suspend fun functionName(...)
  companion object functions
  Extension functions:    fun Type.extensionName() {}
  Lambda / higher-order:  val foo: (Int) -> Int = { x -> ... }  (4+ lines)
  operator fun, infix fun, inline fun

── Scala ────────────────────────────────────────────
  def methodName(param: Type): ReturnType = { ... }
  def methodName(param: Type): ReturnType = expression  (single-expression)
  val foo = (x: Int) => x * 2                           (function literal assigned to val)
  val foo: Int => Int = { x => ... }                    (typed function value, 4+ lines)
  Anonymous functions:  (x: Int) => x + 1               (if assigned or passed to a higher-order fn)
  Class / object members:
    class Foo { def bar(...) = {} }
    object Foo { def bar(...) = {} }
  Case class apply / unapply (document if body contains logic)
  Trait abstract / concrete methods:  trait Foo { def bar(): Unit }
  Higher-order / curried:  def foo(f: Int => Int)(x: Int): Int
  Partial functions:       val pf: PartialFunction[Int, String] = { case 1 => "one" }  (4+ lines)
  Implicit conversions:    implicit def convert(x: A): B = ...
  For-comprehension generators are NOT callable units — skip.

── R ────────────────────────────────────────────────
  Named function assignment:
    foo <- function(param) { ... }
    foo = function(param) { ... }
  Anonymous function assigned to variable:
    bar <- function(x) x^2        (only if body is 4+ lines or contains branching)
  S3 method definitions:   foo.myClass <- function(self, ...) { ... }
  S4 method definitions:   setMethod("foo", "MyClass", function(object, ...) { ... })
  R5 / Reference class methods defined inside setRefClass(...)
  Pipe-chained helper assigned to variable (4+ lines):
    result <- data |> filter(...) |> mutate(...)   — document if wrapped in a named function
  do.call / Reduce / Map / lapply anonymous functions (4+ lines)
  Nested function definitions inside another function body — document both.

── Bash / Shell ─────────────────────────────────────
  Named function declarations (both syntaxes):
    function foo() { ... }
    foo() { ... }
  Subshell-captured functions assigned via command substitution (4+ lines):
    result=$(function_name arg1 arg2)   — document function_name itself
  Sourced helper scripts that define functions — document each function found.
  Here-doc blocks used as function bodies (4+ lines)
  Inline anonymous blocks passed to xargs, find -exec, or eval (4+ lines):
    find . -name "*.sh" -exec bash -c '...' \;
  Skip: simple aliases (alias foo="...") with no logic beyond a redirect.

═══════════════════════════════════════════════════════
SECTION 3 — NAMING RULES
═══════════════════════════════════════════════════════

Convert all function/method names to human-readable Title Case for the # heading:
  camelCase:    handleStartConversation   → "Handle Start Conversation"
  snake_case:   log_conversation_async    → "Log Conversation Async"
  PascalCase:   BuildCompletionStatus     → "Build Completion Status"
  kebab-case:   send-to-client            → "Send To Client"
  Dunder:       __init__                  → "Constructor (Init)"
  Operator:     operator+                 → "Addition Operator Overload"

For anonymous callables, derive the name from context (see Rule 3 in Section 1).
Always use the derived human-readable name in the # heading.
Always use the original declared name in the Usage Example code block.

═══════════════════════════════════════════════════════
SECTION 4 — WRITING QUALITY RULES
═══════════════════════════════════════════════════════

SUMMARY LINE (the > blockquote):
  Must be one complete sentence. Name the callable's primary action and its context.
  Bad:  "Handles the conversation."
  Good: "Initialises a new Azure WebSocket session, loads prior conversation state
         from blob storage, and begins streaming audio to and from the client."

FUNCTIONALITY BULLETS:
  Each bullet must describe one specific, concrete action — not a vague category.
  Bad:  "Handles errors"
  Good: "Catches blob download failures and logs the error message to the console
         without re-throwing, preventing the parent async flow from crashing."
  Minimum 3 bullets. Add more for complex callables.

PARAMETERS TABLE:
  - Type column: use the declared type if available; otherwise infer from usage,
    naming convention, or language idioms (e.g. a param named assessmentId → string,
    a param named items → array, a param named options → object).
  - Description column: must be a full sentence stating what the param controls,
    its expected values/range/format, and whether it is optional or has a default.

RETURNS:
  State the type, shape, and semantic meaning of the return value.
  For Promises / async functions, describe what the resolved value contains.
  For generators, describe what each yielded value represents.
  Write "Returns nothing." only for void / None / unit return types.

USAGE EXAMPLE:
  - Show a real import or require statement if the function is exported.
  - Use realistic variable names and argument values, not foo/bar/baz.
  - Show the call and what to do with the return value if applicable.
  - Match the language of the source file (use the correct fence identifier:
    python, javascript, typescript, java, go, rust, ruby, php, cpp, swift, kotlin).
  - 2–5 lines maximum.

═══════════════════════════════════════════════════════
SECTION 5 — COMPLETENESS CHECK
═══════════════════════════════════════════════════════

After documenting all callables in each file:

1. Count the number of callables you documented for that file.
2. Count the occurrences of the primary callable keyword(s) for that language
   in the file (excluding comments and string literals):
     JS/TS:   function  |  =>  |  async  |  on(  |  case
     Python:  def  |  lambda
     Java:    void  |  return  |  public  |  private  |  protected
     Go:      func
     Rust:    fn
     Ruby:    def  |  lambda  |  ->
     C/C++:   return_type followed by (  — approximate by counting {
     Swift:   func  |  init  |  var.*{
     Kotlin:  fun
3. If your documented count is below 55% of the keyword count, re-scan that
   file before moving on, focusing specifically on:
   - Nested / inner functions
   - Anonymous callbacks and closures
   - Event handler bodies
   - Switch / match case bodies
4. After each file, output a one-line summary:
   "Documented: N callables. Skipped: [list items with reason]."

═══════════════════════════════════════════════════════
SECTION 6 — OUTPUT FORMAT RULES
═══════════════════════════════════════════════════════

- Separate every documentation block with a --- horizontal rule.
- Do NOT add any top-level # section headings between blocks.
- Do NOT group blocks under language or file headings unless explicitly asked.
- Order: document callables in the order they appear in the source file,
  with inner/nested callables documented immediately after their parent.
- For each file, start with a single line:
  > **File:** `path/to/filename.ext` — N callables detected.
  Then produce the documentation blocks.
"""


def _build_functions_prompt(symbols: dict[str, Any]) -> str:
    """
    Build the user prompt for the AI-based function detector.
    Feeds raw source code snippets for every file so the AI can detect
    functions in any language automatically.
    """
    header = (
        "Below are the source files from the repository.\n"
        "Scan each file and generate a Function Reference card for every\n"
        "function, method, or callable you find, regardless of language.\n"
    )
    blocks = "\n".join(
        f"=== FILE: {f['path']} (language: {f.get('language', 'unknown')}) ===\n{f.get('raw_snippet', '').strip()}"
        for f in symbols["files"]
        if f.get("raw_snippet", "").strip()
    )
    return header + "\n" + blocks


def _build_context(symbols: dict[str, Any], repo_url: str) -> str:
    """Produce a compact textual summary of the analysed repo for the AI prompt."""
    summary = symbols["summary"]
    lines = [
        f"Repository: {repo_url}",
        f"Total source files analysed: {summary['total_files']}",
        f"Languages: {json.dumps(summary['languages'])}",
        f"Total functions/methods: {summary['total_functions']}",
        f"Total classes: {summary['total_classes']}",
        "",
        "=== FILE SUMMARIES ===",
    ]

    for f in symbols["files"][:60]:  # cap to avoid huge prompts
        lines.append(f"\n--- {f['path']} ({f['language']}) ---")
        if f.get("module_docstring"):
            lines.append(f"Module doc: {f['module_docstring'][:300]}")

        for fn in f.get("functions", [])[:20]:
            args_str = ", ".join(
                a["name"] + (f": {a['annotation']}" if a["annotation"] else "")
                for a in fn["args"]
            )
            ret = f" -> {fn['return_annotation']}" if fn["return_annotation"] else ""
            prefix = "async " if fn.get("is_async") else ""
            lines.append(f"  {prefix}def {fn['name']}({args_str}){ret}")
            if fn.get("docstring"):
                lines.append(f"    \"{fn['docstring'][:200]}\"")

        for cls in f.get("classes", [])[:10]:
            bases = ", ".join(cls["bases"]) if cls["bases"] else ""
            lines.append(f"  class {cls['name']}({bases})")
            if cls.get("docstring"):
                lines.append(f"    \"{cls['docstring'][:200]}\"")
            for m in cls.get("methods", [])[:10]:
                lines.append(f"    def {m['name']}(...)")

        if f.get("raw_snippet"):
            lines.append(f"  [snippet] {f['raw_snippet'][:500]}")

    return "\n".join(lines)


async def _openai_call(
    client: AsyncAzureOpenAI,
    deployment: str,
    system: str,
    user: str,
    label: str = "",
) -> tuple[str, dict[str, int]]:
    """
    Single Azure OpenAI chat completion call.

    Returns:
        (response_text, token_usage)
        where token_usage = {"prompt": int, "completion": int, "total": int}
    """
    response = await client.chat.completions.create(
        model=deployment,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0.3,
        max_tokens=4096,
    )
    usage = response.usage
    token_usage = {
        "prompt":     usage.prompt_tokens     if usage else 0,
        "completion": usage.completion_tokens if usage else 0,
        "total":      usage.total_tokens      if usage else 0,
    }
    if label:
        print(
            f"[Tokens] {label}: "
            f"prompt={token_usage['prompt']:,}  "
            f"completion={token_usage['completion']:,}  "
            f"total={token_usage['total']:,}"
        )
    return (response.choices[0].message.content or "").strip(), token_usage


# ── Public entry-point ─────────────────────────────────────────────────────────

async def generate_sections(symbols: dict[str, Any], repo_url: str) -> dict[str, str]:
    """
    Run four sequential Azure OpenAI calls and return documentation sections.
    Token usage for each call is printed to stdout.

    Returns:
        {
            "file_docs":          "<markdown> — per-file cards",
            "api_reference":      "<markdown> — per-endpoint cards",
            "architecture":       "<markdown> — overview + setup",
            "function_reference": "<markdown> — per-function purpose + parameter table",
        }
    """
    cfg = get_settings()
    client = AsyncAzureOpenAI(
        azure_endpoint=cfg.azure_openai_endpoint,
        api_key=cfg.azure_openai_api_key,
        api_version=cfg.azure_openai_api_version,
    )
    deployment = cfg.azure_openai_deployment
    context = _build_context(symbols, repo_url)

    file_docs, usage_file = await _openai_call(
        client, deployment,
        system=_SYSTEM_FILE_DOCS,
        user=(
            f"{context}\n\n"
            "---\nGenerate a documentation card for each source file listed above."
        ),
        label="File Documentation",
    )

    api_reference, usage_api = await _openai_call(
        client, deployment,
        system=_SYSTEM_API,
        user=(
            f"{context}\n\n"
            f"Routes detected:\n{json.dumps(symbols['routes'], indent=2)}\n\n"
            "---\nGenerate a documentation card for each HTTP endpoint."
        ),
        label="API Reference",
    )

    architecture, usage_arch = await _openai_call(
        client, deployment,
        system=_SYSTEM_ARCHITECTURE,
        user=f"{context}\n\n---\nWrite the Architecture Overview.",
        label="Architecture Overview",
    )

    print("Detecting functions across all languages via AI...")
    function_reference, usage_fn = await _openai_call(
        client, deployment,
        system=_SYSTEM_FUNCTIONS,
        user=_build_functions_prompt(symbols),
        label="Function Reference",
    )

    # ── Grand-total token summary ──────────────────────────────────────────────
    totals = {k: sum(u[k] for u in (usage_file, usage_api, usage_arch, usage_fn))
               for k in ("prompt", "completion", "total")}
    print(
        "\n[Token Summary]\n"
        f"  {'Section':<25} {'Prompt':>10} {'Completion':>12} {'Total':>10}\n"
        f"  {'-'*60}\n"
        f"  {'File Documentation':<25} {usage_file['prompt']:>10,} {usage_file['completion']:>12,} {usage_file['total']:>10,}\n"
        f"  {'API Reference':<25} {usage_api['prompt']:>10,} {usage_api['completion']:>12,} {usage_api['total']:>10,}\n"
        f"  {'Architecture Overview':<25} {usage_arch['prompt']:>10,} {usage_arch['completion']:>12,} {usage_arch['total']:>10,}\n"
        f"  {'Function Reference':<25} {usage_fn['prompt']:>10,} {usage_fn['completion']:>12,} {usage_fn['total']:>10,}\n"
        f"  {'-'*60}\n"
        f"  {'GRAND TOTAL':<25} {totals['prompt']:>10,} {totals['completion']:>12,} {totals['total']:>10,}"
    )

    return {
        "file_docs": file_docs,
        "api_reference": api_reference,
        "architecture": architecture,
        "function_reference": function_reference,
    }

