# Game rules


### 1.1 Objective
Celebrate how well friends “get” one another.

### 1.2 Setup
1. Each person enters a display name and selects a distinct emoji for the room.
2. One player becomes the Host, creates a room, and sets:
   - **Language**
   - **Public or private room**
   - **Target score** (default 10 for two players and 100 for standard mode, editable in lobby)
3. Other players select the room by its name, or by its code for a private room.
4. Minimum players to start: **2**. Exactly two players use two-player mode; three or more use standard mode.
5. Storyteller order is randomized once at game start, then rotates every round.
6. During a game, players can leave permanently from the **Game settings** button. If their departure would leave fewer than two players, reduce a standard game to two, or leave fewer than four in Hot Seat, they must confirm that the game will end for everyone. Otherwise the remaining players continue; if the host leaves, another player becomes host. A Hot Seat game ended by departure uses the remaining players' current scores.

### 1.3 Turn Structure
In standard mode, each round follows this flow:
1. **Theme and level selection** — Storyteller picks a theme and depth: **Shallow** or **Deep**.
2. **Question proposal** — A curated question is sampled; the Storyteller can edit, change, then confirm. Listeners can save questions for later turns.
3. **Answer entry** —
   - Storyteller submits the Storyteller answer.
   - Each listener submits one plausible answer.
   - Duplicate answers are blocked using exact-match checks.
4. **Guessing** — Listeners guess the Storyteller's answer from the other players' answers; their own answer is hidden.
5. **Reveal & scoring** — Storyteller answer is revealed, listener guesses are shown, points are applied.
6. **Rotation** — If no winner yet, next Storyteller starts the next round.

**Hot Seat** is an optional game style for at least four players, selected by the host in the lobby. If the lobby drops below four, it returns to Classic. The Storyteller chooses and confirms a theme and level, which remain fixed for that turn, then all Listeners privately vote Take or Pass on a sampled question. Each vote is final; everyone sees only the number of submitted votes. After all Listeners vote, more than half must choose Take for approval. Otherwise the question is rejected. The first player to choose Next starts sampling another question using the same theme and level; each other player remains on the rejected question until they choose Next themselves. If generation is interrupted, another player can retry after advancing. An approved question cannot be edited, and everyone proceeds directly to answer entry. There the Storyteller may answer or skip the round after confirmation; a skip awards exactly one point to each Listener regardless of level. Normal target-score checks apply. If a Listener leaves during voting, remaining eligible votes determine the result; a temporary disconnect does not remove a player.

When a question pool is exhausted, players are informed. If previously skipped questions remain eligible, the player selecting the question can restart that pool. In Classic, the Storyteller can also change the theme or level. In Hot Seat, those settings remain locked for the turn; if no eligible questions remain, the host can end the game from Game settings.

Question styles:
- **Shallow**: lightweight, realistic, low-pressure prompts about an everyday preference, habit, routine, simple choice, or plausible situation. A generic poll is allowed and humor is optional.
- **Deep**: reflective, emotionally safe prompts that invite a personally true answer.

The approved visual and interaction decisions, including loading states and the round recap, are recorded in [the Thorajit design notes](../design/thorajit/README.md). Update those notes when a design decision changes; written decisions supersede older mockups.

### 1.4 Scoring Details

In two-player mode, both players submit answers privately. The Storyteller judges the Listener's answer: **Even better!** awards 3 base points when the Listener's answer fits better than the Storyteller's own; **Exactly!** awards 2, **Almost!** awards 1, and **Not quite** awards 0. Shallow uses the base points; Deep doubles them. Matching answers are allowed. The game ends when a player reaches or exceeds the target score. The highest score wins, or equal scores tie. Incomplete rounds award no points. Any judgment earning points counts as correct in the Listener accuracy statistics.

Standard mode depth multiplier:
- **Shallow = x1**
- **Deep = x2**

Base scoring by listener correctness:
1. **Exactly one listener is correct**:
   - Correct listener: `+3 × Mult`
   - Storyteller: `+3 × Mult`
2. **More than one but not all listeners are correct**:
   - Each correct listener: `+2 × Mult`
   - Storyteller: `+2 × Mult`
3. **Everyone or nobody is correct**:
   - Every listener: `+1 × Mult`
   - Storyteller: `0`

When everyone or nobody is correct, every listener receives the base points, even if they guessed incorrectly or the host reveals before they submit a guess.

Decoy bonus (stacks with base scoring):
- If a listener’s submitted answer is selected by `N` other listeners, that listener gets:
  - `+N × Mult`

### 1.5 End Conditions
- Any player reaches or exceeds the target score in either mode.
- Host clicks **End game** (current top score wins).

---

