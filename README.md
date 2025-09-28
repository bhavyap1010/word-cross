# Word Cross (Terminal Crossword Mini-Game)

A lightweight terminal game where you build and solve mini crosswords from a shared letter pool. Each round selects a "root" word from a repository, builds a pool of letters, and places a handful of intersecting words onto a board. Your goal is to guess every word using only the provided letters.

## Features

- Configurable word repository with sensible defaults (`words.txt`).
- Procedural level builder honouring the pseudocode constraints (root selection, letter pool sizing, crossword placement rules).
- Interactive terminal gameplay with live board updates, hints, and utility commands.
- Deterministic demo mode and automated unit tests to keep things healthy.

## Quick Start

```bash
python crossword_game.py
```

You can tweak board parameters:

```bash
python crossword_game.py --words 5 --size 11 --seed 123
```

Useful flags:

- `--word-file PATH` – custom word list (one lowercase word per line).
- `--k-min / --k-max` – min/max length for potential root words.
- `--k-target` – size of the letter pool.
- `--words` – how many words to place (includes the root).
- `--size` – square board dimension.
- `--seed` – reproduce a specific layout.
- `--demo` – print an unsolved board plus the solution instead of playing.
- `--no-transpose` – keep the root horizontal.


### Gameplay Commands

During a session you can type:

- `help`   – list commands.
- `pool`   – reprint the letter pool.
- `board`  – show the current board.
- `reveal` – show the solved board and all words instantly.
- `words`  – words you have already cleared.
- `hint`   – reveal the first letter of an unfound word.
- `quit`   – exit early.

## Running Tests

```bash
python -m unittest
```

## Word Repository Notes

The default `words.txt` includes several clustered anagram families (e.g. `planet`, `panel`, `petal`, …) so the generator can always find enough intersecting words. Feel free to expand or replace it—just keep entries lowercase and alphabetic.
