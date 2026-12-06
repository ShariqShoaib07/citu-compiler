# CITU Arcade (web interface)

A browser front end for the real Citu compiler. Nothing is simulated: every
stage's output (tokens, AST, symbol table, TAC, optimizer results, object file,
executable, VM output) comes from the Python compiler in `src/citu`.

## Run it

```
python web/server.py
```

It opens http://127.0.0.1:8000 (use `--port 9000` or `--no-browser` if needed).
Only the Python standard library is used; fonts are bundled, so it works offline.

## Layout

```
web/
  server.py      tiny HTTP server + JSON API (stdlib only, localhost only)
  pipeline.py    runs the real compiler stages in-process, returns JSON
  examples/      example programs (manifest.json lists them)
  static/        the interface: index.html, css/, js/, fonts/
```

API: `GET /api/examples`, `POST /api/run {source, lang}`, `POST /api/trace {source, lang}`.

## Safety

Source size is capped, the VM/interpreter have a hard step limit (an infinite loop
becomes a normal runtime error), output is capped, and the server binds to
127.0.0.1 only.
