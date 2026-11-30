# How it works

This page explains what KataGo's neural networks and search actually do, and how kago asks them questions. No Go-engine background is needed.

## Three parts

```
index.html  ── KataGo's own JSON ──▶  server.py  ── one line on stdin ──▶  katago analysis
 (browser)  ◀── replies, by id ────  (127.0.0.1) ◀── JSON lines on stdout ─  (GPU)
```

A browser can't start a program, so a small Python server sits in between. Its job is narrow:

1. Start KataGo once, and keep it running.
2. Check that each request from the page is one JSON object with an id, then write it to KataGo as one line.
3. Keep KataGo's replies until the page collects them.

The page builds every request itself, in the format of KataGo's [analysis engine](https://github.com/lightvector/KataGo/blob/master/docs/Analysis_Engine.md). A typical request:

```json
{"id": "ponder-17", "moves": [["B","Q16"], ["W","D4"]], "rules": "chinese", "komi": 7.5,
 "boardXSize": 19, "boardYSize": 19, "analyzeTurns": [2], "maxVisits": 10000,
 "reportDuringSearchEvery": 0.4, "priority": 10, "includeOwnership": true}
```

The page also sends KataGo's control messages itself:

- `terminate` stops the previous search before a new one starts, so there is only one search for each purpose.
- `terminate_all` is sent when you switch KataGo off with the dot.
- `query_models` checks whether the human-style network is loaded.

### How replies travel

KataGo and the page never wait for each other:

- **Sending:** the server writes a request to KataGo and answers the page with "ok" at once. It doesn't wait for the result.
- **KataGo works on several requests at the same time** (4 positions at once) and decides the order by `priority`. The current position gets priority 10; the whole-game review gets 0.
- **Progress reports:** while searching the current position, KataGo sends a snapshot of its results about every 0.4 seconds, then a final one.
- **Storing:** the server keeps only the *latest* snapshot for each request.
- **Collecting:** the page asks the server for new results every 300 ms.

So snapshots are pushed by KataGo and pulled by the page. If KataGo writes faster than the page asks, the page simply skips the in-between snapshots. Nothing is lost that matters, because each new snapshot rests on more reading than the last.

## The network: a first instinct

KataGo's network (`b18c384nbt`) looks at a board **once** and returns:

- **Policy:** for each point, how likely a strong player is to play there.
- **Value:** the chance of winning, for example "Black wins 87%".
- **Score:** the expected final margin in points, for example "Black is ahead by 3.5".
- **Ownership:** for each point, who will own it at the end, from −1 (White) to +1 (Black). kago's territory squares come from this.

**Value and score answer different questions.** A safe 1.5-point lead can be a 90% win. A 15-point lead with a big group still in danger might only be 65%. Late in a game that's already decided, every move shows 99%, but the score can still tell a good move from a slightly worse one.

**It looks at the whole board at once.** It doesn't check the 361 points one by one. Each layer of the network processes the full 19×19 grid together, mixing every point with its neighbours. After 18 layers of this, information has spread across the whole board. One pass returns everything at once: 362 policy numbers (each point, plus pass), 361 ownership numbers, and the value and score.

**It's quick, but not free.** One evaluation is billions of multiply-adds: a few milliseconds on a GPU. Thousands of boards per second is the right order of magnitude, depending on the card.

This is instinct, with no reading.

### What the name means

`kata1-b18c384nbt-s9996604416-d4316597426`:

| Part | Meaning |
|---|---|
| `kata1` | KataGo's public training run, where volunteers' GPUs play games against themselves |
| `b18` | 18 blocks: how deep the network is |
| `c384` | 384 channels: how many features it tracks for each point |
| `nbt` | "Nested bottleneck", a block design from 2023 that gets more depth for the same compute |
| `s…`, `d…` | How much it had trained when this copy was saved (about 10 billion samples) |

## The search: reading

Running the network on the current position is the first **visit**. Every visit after that is one step of reading:

1. **Walk down the tree of moves.** At each step, choose a move by balancing two things: the network's instinct (policy), and what the reading has found so far.
2. **Reach a position not yet read.** Ask the network about it: one more evaluation.
3. **Pass the answer back up** the path, updating the average result of every move along the way.

At the default limit, 10,000 visits means about 10,000 positions read, each a different board somewhere in the tree. The policy decides *where* KataGo looks, so it rarely reads moves its instinct dismisses. The value and score at each position decide *how good* each line is.

**Instinct vs reading.** Before the search, the win rate and score are the network's raw guess. After 10,000 visits they are averages over the whole tree, and much more reliable. The policy never changes: it always stays the raw instinct. So a best move that started with a low policy is a move KataGo only found by reading, the kind instinct misses.

kago redraws the board about every 0.4 seconds while KataGo reads. Early snapshots are close to instinct; later ones rest on real reading.

**Why the 2nd move can show a better number than the 1st.** KataGo ranks its top moves mostly by how much it read them, not by their score. A move read 8,000 times outranks one read 300 times, even if the second shows a slightly better score.

**Points lost** compares KataGo's score before a move with its score after it. The "before" score already assumes best play, so the best move loses nothing and shows −0.0. If a move seems to *gain* points, kago shows 0: the gain only means KataGo corrected an estimate from less reading.

## The box: restricting the search

When you drag a box on the board, kago tells KataGo "you may only play inside this box" (the `allowMoves` setting). Another setting, `untilDepth`, says for how many moves that rule lasts:

- **Depth 1:** only the next move must be inside the box. After that, both players can play anywhere.
- **Deeper (4, 8, 12):** both players must keep playing inside the box for that many moves.

I tested these depths on three positions. What I found:

- **The best move barely changed.** Whether the rule lasted 1 move or 12, KataGo almost always chose the same first move in the box. So depth 1 is enough to find the best local move.
- **Depth 1 shows where a joseki ends.** After the 3-3 invasion, KataGo plays the standard sequence `D3 C4 D5 B6` in the corner, then plays in another corner. That jump is the useful part: KataGo is saying "this corner is finished; nothing here is worth more than a move elsewhere".
- **Deep restriction invents moves.** If both players are forced to stay in the corner after the joseki is over, KataGo still has to play there, so it plays tiny moves no one would choose. (Passing is allowed, but giving away a whole move is worse than any small move.) The score then means "if nobody could play anywhere else", which never happens in a real game. In one test it even showed a local move as *better* than the best move on the whole board.

So kago has two box modes:

- **First move** (the default): for joseki, and for "is a move here big enough?" It shows how many points playing locally costs, and that number is honest.
- **Whole line** (both players stay in the box for 20 moves): for reading out a fight or a life-and-death problem, where you *want* KataGo to keep reading in one place. It shows no points, because they would mean nothing.

## The human-style network: probabilities only

`b18c384nbt-humanv0` has the same shape as KataGo's main network, but it was trained on human games to predict human moves. It's told *who* is playing through a profile: `rank_20k` to `rank_9d` (amateur ranks, roughly as on the KGS server), `preaz_20k` to `preaz_9d` (the same ranks, with the opening style from before AlphaZero), or `proyear_1800` to `proyear_2023` (professionals of a given year). It answers in one look, for example "6k players play R9 26% of the time", and does no reading.

| KataGo | Moves from: 6k |
|---|---|
| ![KataGo's top 3 in the opening: O17, C3, C17](images/moves-katago.jpg) | ![The 6k profile's top 3: R9 26%, F3 16%, Q9 12%](images/moves-6k.jpg) |

Same position. KataGo prefers the modern 3-3 invasion and approach moves; 6k players extend to R9. Every one of these moves costs about 0.1 points, so in a calm opening almost anything is fine.

### How kago uses it: "weightless" visits

kago sets `humanSLRootExploreProbWeightless: 0.8`. At the start of every visit, KataGo decides at random how to choose the first move:

- **80% of the time**, it is guided by the human network instead of its own: moves that 6-kyus often play (R9 at 26%, F3 at 16%, …) get chosen much more often than KataGo's own instinct would choose them. After that first move, the reading is normal KataGo reading.
- **20% of the time**, it searches normally.

So the profile's favourite moves get thousands of visits, and each gets a real score from reading.

**"Weightless"** means those 80% visits update the score of *the move they played*, but are left out of the score of *the whole position*. Without that rule, the overall score would drift towards "what happens if a 6-kyu picks the next move", and would no longer mean "the score with best play".

Measured on one position at a 10,000-visit limit:

| | Visits counted for the position | Visits across all moves | Score | Black wins |
|---|---|---|---|---|
| KataGo | 10,031 | 10,029 | −1.07 | 36.4% |
| 6k profile | 2,130 | 9,358 | −1.06 | 36.5% |

- Only about 2,100 visits (the normal 20%) went into the overall score, but the total work was almost the same.
- The overall score barely moved (−1.06 vs −1.07). Reading 6-kyu moves didn't change KataGo's view of the position, which is what "weightless" is for.

That's why, with a profile on, the status line shows about 2k visits: it counts only the visits behind the overall score. KataGo hasn't slowed down.

**Why not spend every visit on the profile's moves?** Points lost = the overall score minus the move's score. The overall score has to come from KataGo's own normal search, and those ~2,000 visits are it. With nothing but 6-kyu moves read, there would be nothing reliable to compare them with.

**Is 2,000 visits enough?** In calm positions, yes: KataGo's overall score usually settles within a few thousand visits, and more changes it by a few tenths of a point. In sharp fights (a big capturing race, a group whose life depends on a tricky sequence), more reading can still move it by several points. Meanwhile the profile's moves get *more* reading than they would without a profile. To get the overall score back to about 10,000 visits, raise the visit limit to about 50,000. It takes about five times as long.

**What kago doesn't use:** the human network's own win-rate guess. In the opening tests it said 48–54% where KataGo said 37%. It answers a different question ("who usually wins this between two 6-kyus?"), without reading. How closely a profile matches real players of that rank wasn't measured.

## Why these files

- **KataGo v1.18.1, OpenCL build.** It works with a normal GPU driver; the CUDA builds need NVIDIA's libraries installed on the whole system.
- **The `b18c384nbt` network.** It's a convolutional network, and fast on OpenCL. Since August 2026 KataGo's training run has moved to transformer networks (for example `tf3-b11c768`), which rate several hundred Elo higher on [katagotraining.org](https://katagotraining.org/networks/) but run much more slowly on OpenCL. Version 1.18.1 can load them. kago uses the last network in `engine/models/` by file name, and a `kata1-tf3…` file sorts after `kata1-b18…`, so dropping one in is enough. Check the speed before keeping it.
- **4 × 32 threads** (4 positions at once, 32 search threads each). With these, the quick 64-visit review of a 250-move game takes about 10 seconds on a recent desktop GPU.
