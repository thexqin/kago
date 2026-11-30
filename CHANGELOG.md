# Changelog

## v1 (2026-11-30)

First public version. Internally it is the 14th version; [docs/story.md](docs/story.md) covers the 13 before it.

- A review page built around the board: KataGo's top 3 moves, the points each move lost, a win-rate graph with a shaded score, and SGF loading with variations.
- Territory overlay (T). The best move inside a box, in two modes: **First move** (shows how many points it costs) and **Whole line**.
- "Moves from": KataGo, Pro before AlphaGo, 1d, 6k or 10k. The human choices come from KataGo's human-style network, and KataGo scores every move.
- The page sends KataGo's own analysis JSON; `server.py` only passes it on.
- First-run setup (`get_engine.py`, run by `start.bat`): downloads KataGo v1.18.1 (OpenCL) and both networks into `engine/`, checks their SHA-256 hashes, and skips anything already there. Files placed in `downloads/` are used instead of downloading.
- If kago is already running, a second copy now exits and opens the running one in the browser. Before this, on Windows both copies could use the same port and split the requests between them.
