# How it works

## Three parts

```
index.html  ── KataGo's own JSON ──▶  server.py  ── one line on stdin ──▶  katago analysis
 (browser)  ◀── replies, by id ────  (127.0.0.1) ◀── JSON lines on stdout ─  (GPU)
```

A browser can't start a program, so a small server sits in between. It starts KataGo and checks that each request is one JSON object with an id. It writes the request to KataGo as one line, then keeps KataGo's replies until the page fetches them. The page builds every request itself, in the format of KataGo's [analysis engine](https://github.com/lightvector/KataGo/blob/master/docs/Analysis_Engine.md):

```json
{"id": "ponder-17", "moves": [["B","Q16"], ["W","D4"]], "rules": "chinese", "komi": 7.5,
 "boardXSize": 19, "boardYSize": 19, "analyzeTurns": [2], "maxVisits": 10000,
 "reportDuringSearchEvery": 0.4, "priority": 10, "includeOwnership": true}
```

The page also sends KataGo's control messages itself:
- `terminate` ends the previous search before a new one starts, so there's one search per purpose.
- `terminate_all` is sent by the on/off dot.
- `query_models` checks whether the human-style network is loaded.

## The network: a first instinct

KataGo's network (`b18c384nbt`) looks at a board once and returns:

- **policy**: for each point, how likely a strong player is to play there;
- **value** and **score**: who is winning, and by how many points;
- **ownership**: for each point, who will own it at the end, from −1 (White) to +1 (Black). kago's territory squares are this output.

That's instinct, with no reading.

## The search: reading

A **visit** reads one position. The search follows the most promising line a little deeper, asks the network about the position at the end, and averages the answer back up the tree. At the default limit, 10,000 visits means 10,000 positions read. More visits means the numbers rest on reading, not instinct.

KataGo ranks its top moves mostly by how much it searched them, not by their raw score. So the 2nd blue circle can show a slightly better number than the 1st.

**Points lost** compares two positions: KataGo's score before a move, which already assumes best play, and its score after. Best play loses nothing by definition, so the best move shows −0.0, and an apparent gain is counted as 0. A gain only means KataGo corrected a shallower estimate.

## The box: restricting the search

`allowMoves` limits which points a player may choose, for a given number of moves (`untilDepth`). I compared depth 1 with restricting both players for 4, 8 and 12 moves, on three positions:

- The best move inside the box hardly changed with depth.
- **Depth 1 shows where a joseki ends.** After the 3-3 invasion, KataGo plays `D3 C4 D5 B6` and then leaves for another corner. Leaving the box is the information.
- **Deep restriction invents moves.** When both sides must stay in the corner, the line goes on with small moves nobody would play, and the score becomes "if nobody may play elsewhere".

So kago has two modes:

- **First move** (the default) shows what playing locally costs.
- **Whole line** (both sides, 20 moves) reads out a fight or a life-and-death problem. It shows no points, because they would mean nothing.

## The human-style network: probabilities only

`b18c384nbt-humanv0` was trained on human games to predict human moves. It's one network, told *who* is playing by a profile: `rank_10k` to `rank_9d`, `preaz_…` (the same ranks, pre-AlphaGo style), or `proyear_1990` and similar. It answers in one look, "6k players play R9 26% of the time", and does no reading.

| KataGo | Moves from: 6k |
|---|---|
| ![KataGo's top 3 in the opening: O17, C3, C17](images/moves-katago.jpg) | ![The 6k profile's top 3: R9 26%, F3 16%, Q9 12%](images/moves-6k.jpg) |

Same position. KataGo prefers the modern 3-3 and approach moves. 6k players extend to R9. Every move costs about 0.1 points, so in a calm opening almost anything is fine.

**How kago uses it.** The setting `humanSLRootExploreProbWeightless: 0.8` makes KataGo spend about 80% of its visits reading the profile's likely moves, so each one gets a real score. "Weightless" means those visits don't count toward the evaluation of the whole position. Measured on one position at a 10,000-visit limit:

| | Visits counted for the position | Visits across all moves | Score | Black wins |
|---|---|---|---|---|
| KataGo | 10,031 | 10,029 | −1.07 | 36.4% |
| 6k profile | 2,130 | 9,358 | −1.06 | 36.5% |

So with a profile on, the status line shows about 2k visits, while the work done is still about 10k.

**Why not spend all of it on the profile's moves?** Points lost needs a reference: the score of best play. Only KataGo's own search finds that, and those ~2,000 visits are it.

**What kago doesn't use:** the human network's own win-rate guess. In the opening tests it said 48–54% where KataGo said 37%. That's a different question ("who usually wins this between two 6-kyus?"), answered without reading. How closely a profile matches real players of that rank wasn't measured.

## Why these files

- **KataGo v1.18.1, OpenCL build.** It works with a normal GPU driver; the CUDA builds need NVIDIA's libraries installed system-wide.
- **The `b18c384nbt` network.** It's a convolutional net. The newer transformer nets are stronger, but much slower on OpenCL.
- **4 × 32 threads** (4 positions at once, 32 search threads each). With these, a 250-move game gets its quick 64-visit pass in about 10 seconds on a recent desktop GPU.
