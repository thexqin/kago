# kago

A minimal, offline Go review page for KataGo. The board is the app: no toolbar, no side panel, one line of numbers.

![A game under review: KataGo's top 3 moves in blue, the last move ringed by how much it lost, the win-rate graph below](docs/images/review.jpg)

I built kago over ten days by directing Claude Code agents. I set the goal and the rules, judged each version by using it, and decided what stayed. The agents researched KataGo, wrote and tested the code, and kept the dev log. This repo's v1 is the 14th version: two of those 14 were deliberate restarts from an earlier version, and those restarts taught me the most ([the story](docs/story.md)).

## Run it

Windows 10/11, a GPU with a normal driver (OpenCL), and [Python 3](https://www.python.org/).

1. Download this repo and double-click `start.bat`.
2. The first run downloads KataGo and two networks into `engine/` (about 200 MB, checked against SHA-256), then KataGo tunes itself to your GPU for a few minutes. Both happen once.
3. The page opens at http://127.0.0.1:8765/. Drop an `.sgf` file on the board, or click to play.

Nothing is installed outside the folder: Python runs from a local `.venv`, and everything stays on 127.0.0.1.

## Using it

| Do | How |
|---|---|
| Play a stone | Click an empty point |
| Step through moves | Mouse wheel, ← / →, Home / End, or drag the graph |
| Load a game | Drop an `.sgf` file on the board |
| KataGo on / off | Click the dot or press Space (off = GPU idle) |
| Best move in one area | Drag a box across the board; Esc clears it |
| Who owns each point | T |
| Everything else | The ⋯ menu, seven lines |

| | |
|---|---|
| ![Hovering a move shows how the game may go, as numbered stones](docs/images/line.jpg) | ![Territory squares, dead stones marked, and the best move inside a box](docs/images/territory-box.jpg) |
| **Hover a blue move** to see how the game may go. | **Territory** (T): dead stones get a square of the other colour. **Box**: the best local move and what it costs (`▢ H7 −3.0`). |
| ![The 3-3 invasion: the best move in the box, and the line leaving the box where the joseki ends](docs/images/box-joseki.jpg) | ![The same opening with "Moves from: 6k": the three moves 6k players most often choose](docs/images/moves-6k.jpg) |
| **Box, first move only:** the line plays the joseki, then leaves the box (move 5). That's where the joseki ends. | **Moves from 6k:** the blue moves are what 6k players most often choose, each scored by KataGo. |

## The design rules

- **The board is the app.** Every control that isn't a gesture lives in one seven-line menu.
- **One meaning per colour.** Blue = suggested moves. Green, yellow and red = how much a move lost. Nothing else is coloured.
- **One point of view.** The status line and the graph are always Black's view; only the move circles are from the side to play.
- **Hover hints instead of a manual.** Every number explains itself in one short line.
- **Every number is KataGo's.** The human-style network only chooses *which* moves to show. Scores, win rates and the graph always come from KataGo's own reading.
- **The page speaks KataGo's language.** The browser sends KataGo's own JSON. The small Python server only does what a browser can't: start KataGo and carry messages.

## What's inside

| Path | What |
|---|---|
| `index.html` | The whole app: board, rules, SGF parser, graph. No libraries, no build step. |
| `server.py` | Starts KataGo and passes each request through unchanged. Standard library only. |
| `get_engine.py` | First-run setup: fetches KataGo and the networks into `engine/`, checks their hashes. |
| `analysis.cfg` | KataGo settings: 4 positions at a time, 32 threads each, Black's view. |
| `start.bat` | Creates `.venv`, runs setup, starts the server. |
| `samples/` | Two SGF files to try. |
| [`docs/story.md`](docs/story.md) | How it got here, version by version, and what I learned directing the agents. |
| [`docs/how-it-works.md`](docs/how-it-works.md) | What the neural networks and the search actually do, and how kago asks them. |

## Credits

[KataGo](https://github.com/lightvector/KataGo) by David J Wu (lightvector), MIT licence. The networks come from [katagotraining.org](https://katagotraining.org/) and the KataGo releases, and are downloaded from there on first run, not redistributed here.
