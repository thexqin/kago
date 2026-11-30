# kago

A minimal, offline Go review page for KataGo. The board is the app: no toolbar and no side panel, only a status line and a win-rate graph below the board.

![A game under review: KataGo's top 3 moves in blue, the last move ringed by how much it lost, the win-rate graph below](docs/images/review.jpg)

I built kago over ten days by directing Claude Code agents. I set the goal and the rules, judged each version by using it, and decided what stayed. The agents researched KataGo, wrote and tested the code, and kept the dev log.

This repo's v1 is my 14th version. Twice along the way I deliberately threw work away and restarted from an earlier version, and those restarts taught me the most ([the story](docs/story.md)).

## Run it

You need Windows 10/11, a GPU with a normal driver (kago uses OpenCL), and [Python 3](https://www.python.org/).

1. Download this repo and double-click `start.bat`.
2. The first run downloads KataGo and two networks into `engine/` (about 200 MB) and checks each file against its SHA-256 hash. Then KataGo tunes itself to your GPU, which takes a few minutes. Both steps happen only once.
3. The page opens at http://127.0.0.1:8765/. Drop an `.sgf` file on the board, or click to play.

Nothing is installed outside the folder. Python runs from a local `.venv`, and nothing leaves your computer: everything runs on 127.0.0.1.

## Using it

| To | Do this |
|---|---|
| Play a stone | Click an empty point |
| Step through moves | Mouse wheel, ← / →, Home / End, or drag along the graph |
| Load a game | Drop an `.sgf` file on the board |
| Pass | Press P |
| Turn KataGo on or off | Click the dot or press Space (off = the GPU rests) |
| Find the best move in one area | Drag a box across the board; Esc clears it |
| See who owns each point | Press T |
| Everything else | The ⋯ menu (seven lines) |

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/images/line.jpg" width="100%" alt="Hovering a move shows how the game may go, as numbered stones"></td>
    <td width="50%" valign="top"><img src="docs/images/territory-box.jpg" width="100%" alt="Territory squares, dead stones marked, and the best move inside a box"></td>
  </tr>
  <tr>
    <td valign="top"><b>Hover over a blue move</b> to see how the game may go.</td>
    <td valign="top"><b>Territory</b> (T): dead stones get a square of the other colour. <b>Box</b>: the best move inside the box, and how many points it costs compared with the best move anywhere (<code>▢ H7 −3.0</code>).</td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/images/box-joseki.jpg" width="100%" alt="The 3-3 invasion: the best move in the box, and the line leaving the box where the joseki ends"></td>
    <td valign="top"><img src="docs/images/moves-6k.jpg" width="100%" alt="The same opening with &quot;Moves from: 6k&quot;: the three moves 6k players most often choose"></td>
  </tr>
  <tr>
    <td valign="top"><b>Box, first move only:</b> KataGo plays the joseki inside the box, then leaves it at move 5. That's where the joseki ends.</td>
    <td valign="top"><b>Moves from: 6k:</b> the blue moves are the ones 6k players choose most often, and KataGo scores each of them.</td>
  </tr>
</table>

## The design rules

- **The board is the app.** Anything you can't do with a click, a drag, the wheel or a key lives in one seven-line menu.
- **One meaning per colour.** Blue = suggested moves. Green, yellow and red = how much a move lost (under 2 points, 2 to 5, 5 or more). Nothing else is coloured.
- **One point of view.** The status line and the graph always show Black's side. Only the move circles show the side to play.
- **Hover hints instead of a manual.** Hover over any number and one short line explains it.
- **Every number is KataGo's.** The human-style network only chooses *which* moves to show. Scores, win rates and the graph always come from KataGo's own reading.
- **The page speaks KataGo's language.** The browser sends KataGo's own JSON. The small Python server only does what a browser can't: start KataGo and pass messages to and from it.

## What's inside

| Path | What it is |
|---|---|
| `index.html` | The whole app: board, Go rules, SGF reader, graph. No libraries, no build step. |
| `server.py` | Starts KataGo and passes each request through unchanged. Uses only Python's standard library. |
| `get_engine.py` | First-run setup: downloads KataGo and the networks into `engine/` and checks their hashes. |
| `analysis.cfg` | KataGo settings: 4 positions at a time, 32 threads each, win rates always from Black's side. |
| `start.bat` | Creates `.venv`, runs the setup, starts the server. |
| `samples/` | Two SGF files to try. |
| [`docs/story.md`](docs/story.md) | How kago got here, version by version, and what I learned directing the agents. |
| [`docs/how-it-works.md`](docs/how-it-works.md) | What the neural networks and the search actually do, and how kago asks them questions. |

## Licence and credits

kago is released under the MIT licence ([LICENSE](LICENSE)).

[KataGo](https://github.com/lightvector/KataGo) by David J Wu (lightvector), MIT licence. The networks come from [katagotraining.org](https://katagotraining.org/) and the KataGo releases. They are downloaded from there on the first run, not included in this repo.
