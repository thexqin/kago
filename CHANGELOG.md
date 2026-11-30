# Changelog

## v1 (2026-11-30)

First public version. It is the 14th internal version; [docs/story.md](docs/story.md) covers the 13 before it.

- Board-first review page: top 3 moves, points lost per move, win-rate graph with a score shade, SGF loading with variations.
- Territory overlay (T). Best move in a box, in two modes: First move (with its cost) and Whole line.
- "Moves from": KataGo, Pro before AlphaGo, 1d, 6k or 10k, from KataGo's human-style network, every move scored by KataGo.
- The page sends KataGo's own analysis JSON; `server.py` only carries it.
- First-run setup (`get_engine.py`, run by `start.bat`): downloads KataGo v1.18.1 (OpenCL) and both networks into `engine/`, checks SHA-256, and skips anything already there. Files placed in `downloads/` are used instead of downloading.
- A second copy started on the same port now exits and opens the running one. Before this, both copies took the port on Windows and split the requests between them.
