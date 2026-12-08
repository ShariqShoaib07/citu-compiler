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

## What is in the interface

- **Compiler Shehar**: the 10 stages as locations; click one to inspect its real output.
- **Courtroom**: real compiler error first (line, column, source line), then Citu's reaction.
- **Optimizer Fight Club**: the original TAC vs Code Gen 2, Optimizer 1 and Optimizer 2, with the
  real instruction counts, real removed instructions and a replayable animation.
- **VM Debugger**: step forward/back, run, pause, reset, speed, scrubber and breakpoints over the
  real execution trace (`/api/trace`): operand stack, call stack, data memory, output.

## Round 3: game layer
XP / levels, 12 badges, daily challenge, 4 boss battles and Chaos Mode. A mission is judged by the
real compiler on the server (`web/challenges.py`, `goal` in `/api/run`). Progress is stored in the
browser (`localStorage: citu.game`); "Progress reset" in the Badges tab clears it.
Endpoints: `GET /api/challenges`, `GET /api/chaos?seed=N`. Tests: `tests/test_challenges.py`.
