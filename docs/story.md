# How kago got here

Fourteen versions over ten days, all built by Claude Code agents under my direction. I'm a 6-kyu Go player, not a front-end developer. My job was to know what I wanted, notice when I wasn't getting it, and decide.

## Version by version

My own words are quoted as I typed them.

| Version | What I asked or noticed | What came out |
|---|---|---|
| v1 | "Is it possible … an html that can talk to katago … all local without internet?" | A working demo: a small Python bridge (standard library only), KataGo in analysis mode, and a page with a toolbar and a side panel. |
| v2 | Lizzie needs Java, KaTrain's UI is complex, Sabaki is about looks. "Simple/minimalism is top priority." | The board became the app: the wheel steps through moves, a click plays, you drop an SGF to load it, a dot turns KataGo on and off, plus one graph and one menu. A whole game reviewed in about 10 seconds. |
| v3–v4 | The colours confused me: green meant both "2nd best move" and "good move", and the numbers switched sides every move. | One meaning per colour. A temporary switch between two points of view, and side-by-side screenshots so I could compare them. |
| v5 | "I think we got it right in V2." v2 already showed Black's view in the status line and only switched sides for the move circles. | **First restart:** back to v2's code, keeping only what v3–v4 had proved useful (three shades of blue, a score shade on the graph, hover hints). |
| v6–v7 | "Hover text … too long. simplify." Then: review everything. | Shorter hints, a game-info line, and a code review that found a security hole: a crafted player name in an SGF file could inject HTML into the page. |
| v8 | Copying the app meant four files and three loose folders. | Everything KataGo needs moved into one `engine/` folder. |
| — | A separate chat about *learning*: "Katago is pro level strength. Im like 6k … Sometimes a #1 is play somewhere else … i have no idea why." | A learning plan: questions about one area of the board, how big a move is, and suggestions at a human level. |
| v9–v12 | Built the plan, one feature per version: is this group alive, the best move in a box, "what if they ignore it", what a 1-dan would play. | Each feature worked and was tested. The menu grew to about 35 lines. |
| — | "since v9, i feel most features are not very useful. and i don't understand them fully … do not build any new version." | **A research session, no code.** A guide to each feature, real request/response examples, and experiments to answer my questions. |
| v13 | "start from v8, disregard … v9-12." "html sends the correct api info already." | **Second restart:** v8 plus territory, a box with two modes, and a "Moves from" switch between KataGo and human players. The page now speaks KataGo's own JSON. The menu went from about 35 lines to 7. |
| v14 = this repo's v1 | "make v14 a standalone package." | A first-run setup that downloads KataGo and the networks and checks them. Testing it showed that a second copy of kago could silently share the port with the first; now the second copy refuses to start. |

![The v13 menu: seven lines](images/menu.png)

## What directing looked like

- **Rules before code.** First rule: nothing is changed outside the project folder, ever. Then: keep a dev log, and save a frozen copy of every version before adding anything, so nothing could be lost and any two versions could be compared.
- **Decide by seeing, not by description.** When I couldn't choose between two points of view, I asked for both, plus v2, as screenshots of the same position.
- **Ask for confirmation before moving on.** Asking "please confirm before we move on" is how I learned that v2 had been right all along.
- **Be willing to throw work away.** Agents make new versions cheap, so the expensive mistake is keeping a feature just because it was built. Both restarts made the app smaller and clearer.
- **Stop building to understand.** When I no longer understood my own app, I asked for explanations, real examples and experiments, not more features. That one session shaped everything after it.
- **Ask "why" about the plumbing.** Asking "why format the JSON twice?" replaced a home-made message format with KataGo's own. That made the server tiny, and every message can now be looked up in KataGo's docs.
- **Make claims prove themselves.** KataGo details from a chat were marked "(verify)" and checked against the docs and with live queries. The agents' own tests overturned two plans:
  - **v11:** to measure how urgent a move is, the plan was to let one side pass and see what the other side gains. But a pass hands over a whole free move, so it always looked like 13–20 points. It measured the free move, not the threat.
  - **v13:** a box that forced both players to stay in it for many moves made KataGo invent moves after the joseki had ended.

## What I learned

**About the neural networks** (details in [how-it-works.md](how-it-works.md)):

- The network gives a first instinct from one look at the board. The search turns that into reading: each "visit" reads one more position.
- "Points lost" is always measured against best play. That's why the best move shows −0.0 and nothing ever shows a gain.
- The human-style network does no reading at all: it only knows how often players of a given rank choose each move. So kago lets it pick *which* moves to show, and lets KataGo score them.
- Restricting the search changes what the numbers mean. A score that's only true "if nobody may play elsewhere" isn't worth showing.

**About minimalism:** a feature I need explained to me isn't finished, however well it works. Fewer, clearer features beat more of them.

**About agents:** the agents built faster than I could absorb what they built. The bottleneck was my own judgement, so the work that mattered most was looking, asking and deciding.
