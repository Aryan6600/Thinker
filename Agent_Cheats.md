# Agent Cheatsheet

This file records simple CLI and scripting checks for source syntax and library APIs.

## Check syntax from the CLI

Run syntax checks without starting an application or making requests.

### Python

Compile all Python source files (this checks syntax; it does not execute the files):

```bash
python -m compileall .
```

Compile selected files:

```bash
python -m compileall app.py routes qdrant_pdf_store.py
```

Or compile one file:

```bash
python -m py_compile app.py
```

When using a virtual environment:

```bash
.venv/bin/python -m py_compile app.py routes/uploads.py
.venv/bin/python -m compileall .
```

`ast.parse` can also check syntax in Python code:

```bash
.venv/bin/python - <<'PY'
import ast
from pathlib import Path

for path in [Path("app.py"), Path("routes/uploads.py")]:
    ast.parse(path.read_text(), filename=str(path))
    print(f"{path}: syntax OK")
PY
```

### JavaScript

Check JavaScript syntax with Node.js:

```bash
node --check static/chat.js
```

Check multiple explicitly named files:

```bash
node --check static/chat.js
node --check another-file.js
```

Node's `--check` does not run application code.

### HTML and CSS

Most CLI tools require an additional validator package or editor integration. HTMLHint and Stylelint can be installed separately and run locally:

```bash
npx --yes htmlhint static/index.html
npx --yes stylelint "static/*.css"
```

Do not assume a validator is installed without checking or installing it.

## Find whether a keyword or method exists in a Python library

First import the library or module, then use `hasattr`, `dir`, `inspect`, or `getattr`.

### Module or class methods

```bash
.venv/bin/python - <<'PY'
import inspect
from qdrant_client import QdrantClient

keyword = "query"

for name in dir(QdrantClient):
    if keyword.lower() in name.lower():
        print(name)

print("has query_points:", hasattr(QdrantClient, "query_points"))

method = getattr(QdrantClient, "query_points", None)
if method:
    print("signature:", inspect.signature(method))
    print("doc:", inspect.getdoc(method))
PY
```

For an already-created object:

```bash
.venv/bin/python - <<'PY'
from qdrant_client import QdrantClient

client = QdrantClient(":memory:")
print(hasattr(client, "query_points"))
print([name for name in dir(client) if "query" in name.lower()])
PY
```

Searching only `dir()`/`hasattr()` checks available names. It does not prove a method will work for every client configuration or call signature. Confirm the signature and test behavior separately.

### Search installed source code

Find a keyword in installed Python packages:

```bash
.venv/bin/python - <<'PY'
import qdrant_client
from pathlib import Path

package_dir = Path(qdrant_client.__file__).parent
print(package_dir)
PY
```

Then search that directory:

```bash
grep -RIn "query_points" .venv/lib/python*/site-packages/qdrant_client | head
```

Adjust the virtual-environment Python/site-packages path if it differs on another machine.

### Search a library's public names with Python

```bash
.venv/bin/python - <<'PY'
import importlib

module = importlib.import_module("qdrant_client")
keyword = "qdrant"

for name in dir(module):
    if keyword.lower() in name.lower():
        print(name)
PY
```

## Find whether a property or method exists in JavaScript

For an npm package already installed:

```bash
node - <<'JS'
const library = require("some-package");

const keyword = "query";
console.log("typeof query:", typeof library.query);
console.log(
  Object.keys(library)
    .filter((name) => name.toLowerCase().includes(keyword))
);
JS
```

For a browser global or object:

```javascript
const keyword = "query";

console.log(keyword in window);
console.log(typeof window.query);
console.log(
  Object.keys(window).filter((name) =>
    name.toLowerCase().includes(keyword)
  )
);
```

For an object method:

```javascript
console.log(Object.prototype.hasOwnProperty.call(object, "methodName"));
console.log(typeof object.methodName);
```

If the package is an ES module, CommonJS `require()` may not work. Import it instead:

```bash
node --input-type=module - <<'JS'
import * as library from "some-package";

const keyword = "query";
console.log(
  Object.keys(library)
    .filter((name) => name.toLowerCase().includes(keyword))
);
JS
```

## Search source or installed packages

Search a project or virtual environment for a keyword:

```bash
grep -RIn "store_pdf" .
grep -RIn "query_points" .venv/lib/python*/site-packages/qdrant_client | head
```

Useful ripgrep form:

```bash
rg -n "store_pdf|query_points" .
```

Check whether a shell command is available:

```bash
command -v python
command -v node
command -v rg
```

## Project-specific examples

Check whether `QdrantClient.query_points` exists:

```bash
.venv/bin/python - <<'PY'
from qdrant_client import QdrantClient
import inspect

print(hasattr(QdrantClient, "query_points"))
print(inspect.signature(QdrantClient.query_points))
PY
```
