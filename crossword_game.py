from __future__ import annotations

import argparse
import random
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple


CellPos = Tuple[int, int]


@dataclass
class Cell:
    kind: str  # "void", "vacant", "occupied"
    letter: Optional[str] = None
    words: Set[str] = field(default_factory=set)

    def clone(self) -> "Cell":
        return Cell(kind=self.kind, letter=self.letter, words=set(self.words))


class CrosswordBoard:
    def __init__(self, size: int) -> None:
        self.size = size
        self.cells: Dict[CellPos, Cell] = {
            (row, col): Cell(kind="vacant") for row in range(size) for col in range(size)
        }
        self.placements: Dict[str, Placement] = {}
        self._init_border()

    def _init_border(self) -> None:
        for row in range(self.size):
            for col in range(self.size):
                if row in (0, self.size - 1) or col in (0, self.size - 1):
                    self.cells[(row, col)].kind = "void"
                    self.cells[(row, col)].letter = None
                    self.cells[(row, col)].words.clear()

    def in_bounds(self, pos: CellPos) -> bool:
        row, col = pos
        return 0 <= row < self.size and 0 <= col < self.size

    def get_cell(self, pos: CellPos) -> Cell:
        return self.cells[pos]

    def place_root(self, word: str) -> Placement:
        row = self.size // 2
        start_col = max(1, (self.size - len(word)) // 2)
        if start_col + len(word) > self.size - 1:
            raise ValueError("Root word does not fit horizontally on the board")
        coords = [(row, start_col + idx) for idx in range(len(word))]
        placement = Placement(coords=coords, orientation="H")
        self.apply_word(word, placement)
        return placement

    def apply_word(self, word: str, placement: "Placement") -> None:
        for idx, pos in enumerate(placement.coords):
            cell = self.get_cell(pos)
            if cell.kind == "void":
                raise ValueError(f"Cannot occupy void cell at {pos}")
            cell.kind = "occupied"
            cell.letter = word[idx]
            cell.words.add(word)
        self.placements[word] = placement
        self._mark_end_caps(placement)
        self._mark_neighbor_voids(placement)

    def _mark_end_caps(self, placement: "Placement") -> None:
        first = placement.coords[0]
        last = placement.coords[-1]
        if placement.orientation == "H":
            before = (first[0], first[1] - 1)
            after = (last[0], last[1] + 1)
        else:
            before = (first[0] - 1, first[1])
            after = (last[0] + 1, last[1])
        for pos in (before, after):
            if self.in_bounds(pos):
                cell = self.get_cell(pos)
                if cell.kind != "occupied":
                    cell.kind = "void"
                    cell.letter = None
                    cell.words.clear()

    def _mark_neighbor_voids(self, placement: "Placement") -> None:
        for pos in placement.coords:
            for neighbor in self._orthogonal_neighbors(pos):
                if neighbor in placement.coords:
                    continue
                if not self.in_bounds(neighbor):
                    continue
                cell = self.get_cell(neighbor)
                if cell.kind != "vacant":
                    continue
                if self._count_adjacent_occupied(neighbor) > 1:
                    cell.kind = "void"

    def _orthogonal_neighbors(self, pos: CellPos) -> List[CellPos]:
        row, col = pos
        return [
            (row - 1, col),
            (row + 1, col),
            (row, col - 1),
            (row, col + 1),
        ]

    def _count_adjacent_occupied(self, pos: CellPos) -> int:
        count = 0
        for neighbor in self._orthogonal_neighbors(pos):
            if not self.in_bounds(neighbor):
                continue
            cell = self.get_cell(neighbor)
            if cell.kind == "occupied":
                count += 1
        return count

    def render(self, revealed_words: Set[str]) -> str:
        rows: List[str] = []
        for row in range(self.size):
            symbols: List[str] = []
            for col in range(self.size):
                cell = self.get_cell((row, col))
                if cell.kind == "void":
                    symbols.append("#")
                elif cell.kind == "vacant":
                    symbols.append(".")
                elif cell.kind == "occupied":
                    if cell.words & revealed_words:
                        symbols.append(cell.letter.upper())
                    else:
                        symbols.append("_")
                else:
                    symbols.append("?")
            rows.append(" ".join(symbols))
        return "\n".join(rows)

    def reveal_all(self) -> str:
        rows: List[str] = []
        for row in range(self.size):
            symbols: List[str] = []
            for col in range(self.size):
                cell = self.get_cell((row, col))
                if cell.kind == "void":
                    symbols.append("#")
                elif cell.kind == "vacant":
                    symbols.append(".")
                elif cell.kind == "occupied":
                    symbols.append(cell.letter.upper())
                else:
                    symbols.append("?")
            rows.append(" ".join(symbols))
        return "\n".join(rows)

    def transpose(self) -> "CrosswordBoard":
        transposed = CrosswordBoard(self.size)
        for (row, col), cell in self.cells.items():
            transposed.cells[(col, row)] = cell.clone()
        new_placements: Dict[str, Placement] = {}
        for word, placement in self.placements.items():
            coords = [(col, row) for (row, col) in placement.coords]
            orientation = "H" if placement.orientation == "V" else "V"
            new_placements[word] = Placement(coords=coords, orientation=orientation)
        transposed.placements = new_placements
        return transposed


@dataclass
class Placement:
    coords: List[CellPos]
    orientation: str  # "H" or "V"


@dataclass
class CrosswordLevel:
    board: CrosswordBoard
    letter_pool: Sequence[str]
    words: List[str]
    root_word: str


def load_repository(path: Path) -> List[str]:
    if not path.exists():
        raise FileNotFoundError(f"Repository file not found: {path}")
    words: List[str] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            text = line.strip().lower()
            if text and text.isalpha():
                words.append(text)
    if not words:
        raise ValueError("Repository is empty or contains no valid words")
    return words


def formable_words(letter_pool: Sequence[str], repository: Sequence[str], min_length: int = 3) -> List[str]:
    pool_counter = Counter(letter_pool)
    matches: List[str] = []
    for word in repository:
        if len(word) < min_length:
            continue
        word_counter = Counter(word)
        if all(word_counter[ch] <= pool_counter.get(ch, 0) for ch in word_counter):
            matches.append(word)
    return matches


def generate_candidate_placements(word: str, board: CrosswordBoard) -> List[Placement]:
    size = board.size
    length = len(word)
    placements: List[Placement] = []
    # Horizontal placements
    for row in range(1, size - 1):
        for start_col in range(1, size - length):
            end_col = start_col + length - 1
            if end_col >= size - 1:
                continue
            coords = [(row, start_col + offset) for offset in range(length)]
            placements.append(Placement(coords=coords, orientation="H"))
    # Vertical placements
    for col in range(1, size - 1):
        for start_row in range(1, size - length):
            end_row = start_row + length - 1
            if end_row >= size - 1:
                continue
            coords = [(start_row + offset, col) for offset in range(length)]
            placements.append(Placement(coords=coords, orientation="V"))
    return placements


def check_valid(word: str, placement: Placement, board: CrosswordBoard) -> bool:
    overlapping_cells: List[Cell] = []
    coords = placement.coords

    for idx, pos in enumerate(coords):
        if not board.in_bounds(pos):
            return False
        cell = board.get_cell(pos)
        if cell.kind == "void":
            return False
        if cell.kind == "occupied":
            if cell.letter != word[idx]:
                return False
            overlapping_cells.append(cell)
        elif cell.kind != "vacant":
            return False

    if not overlapping_cells:
        # Must cross at least one existing word (except for root, which is placed separately)
        return False

    if len(overlapping_cells) > 1:
        for cell in overlapping_cells:
            if len(cell.words) >= 2:
                return False

    touched_words: List[str] = []
    for cell in overlapping_cells:
        touched_words.extend(cell.words)
    if len(set(touched_words)) != len(touched_words):
        return False

    if not _check_adjacent_clearance(word, placement, board):
        return False

    return True


def _check_adjacent_clearance(word: str, placement: Placement, board: CrosswordBoard) -> bool:
    coords_set = set(placement.coords)
    for idx, pos in enumerate(placement.coords):
        cell = board.get_cell(pos)
        is_overlap = cell.kind == "occupied"
        if placement.orientation == "H":
            neighbors = [(pos[0] - 1, pos[1]), (pos[0] + 1, pos[1])]
        else:
            neighbors = [(pos[0], pos[1] - 1), (pos[0], pos[1] + 1)]
        for neighbor in neighbors:
            if not board.in_bounds(neighbor):
                continue
            if neighbor in coords_set:
                continue
            neighbor_cell = board.get_cell(neighbor)
            if neighbor_cell.kind == "occupied" and not is_overlap:
                return False
    return True


def generate_level(
    repository: Sequence[str],
    k_min: int,
    k_max: int,
    k_target: int,
    words_needed: int,
    board_size: int,
    rng: random.Random,
    max_attempts: int = 50,
    allow_transpose: bool = True,
    min_word_length: int = 3,
) -> CrosswordLevel:
    root_candidates = [word for word in repository if k_min <= len(word) <= k_max]
    if not root_candidates:
        raise ValueError("No root candidates available with the given length constraints")

    for attempt in range(max_attempts):
        candidate_order = list(root_candidates)
        rng.shuffle(candidate_order)
        for root_word in candidate_order:
            letter_pool = list(root_word)
            if len(letter_pool) > k_target:
                continue
            while len(letter_pool) < k_target:
                letter_pool.append(rng.choice("abcdefghijklmnopqrstuvwxyz"))
            candidates = formable_words(letter_pool, repository, min_length=min_word_length)
            if root_word not in candidates:
                continue
            if len(candidates) < words_needed:
                continue

            board = CrosswordBoard(board_size)
            board.place_root(root_word)

            available_words = [word for word in candidates if word != root_word]
            rng.shuffle(available_words)

            placed_words = [root_word]
            for candidate_word in available_words:
                placements = generate_candidate_placements(candidate_word, board)
                rng.shuffle(placements)
                for placement in placements:
                    if check_valid(candidate_word, placement, board):
                        board.apply_word(candidate_word, placement)
                        placed_words.append(candidate_word)
                        break
                if len(placed_words) >= words_needed:
                    break

            if len(placed_words) < words_needed:
                continue

            if allow_transpose and rng.random() < 0.5:
                board = board.transpose()

            return CrosswordLevel(
                board=board,
                letter_pool=sorted(letter_pool),
                words=placed_words,
                root_word=placed_words[0],
            )

    raise RuntimeError(
        "Unable to generate a crossword level with the given constraints after multiple attempts",
    )


def play_game(level: CrosswordLevel, rng: random.Random) -> None:
    target_words = set(level.words)
    revealed_words: Set[str] = set()
    guessed_words: Set[str] = set()

    print("Welcome to Word Cross! Type your guesses or 'help' for assistance.\n")
    print(f"Letter pool: {' '.join(level.letter_pool).upper()}")
    print(level.board.render(revealed_words))
    print(f"You need to find {len(target_words)} words.\n")

    while guessed_words != target_words:
        try:
            guess = input("Enter a word (or command): ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            return

        if not guess:
            continue

        if guess in {"quit", "exit"}:
            print("Thanks for playing!")
            return

        if guess == "help":
            _print_help()
            continue

        if guess == "pool":
            print(f"Letter pool: {' '.join(level.letter_pool).upper()}")
            continue

        if guess == "board":
            print(level.board.render(revealed_words))
            continue

        if guess == "reveal":
            print("Revealing the full solution – puzzle marked complete.\n")
            revealed_words = set(target_words)
            guessed_words = set(target_words)
            print(level.board.render(revealed_words))
            print("Words:", ", ".join(sorted(target_words)))
            continue

        if guess == "words":
            if guessed_words:
                print("Found words:", ", ".join(sorted(guessed_words)))
            else:
                print("No words found yet. Keep going!")
            continue

        if guess == "hint":
            _give_hint(target_words, guessed_words, rng)
            continue

        if guess not in target_words:
            print("Not on the board. Try again!")
            continue

        if guess in guessed_words:
            print("You already found that word.")
            continue

        if not _is_formable(guess, level.letter_pool):
            print("That word cannot be formed from the letter pool.")
            continue

        guessed_words.add(guess)
        revealed_words.add(guess)
        print(f"Nice! Added '{guess.upper()}' to the board.")
        print(level.board.render(revealed_words))
        remaining = len(target_words) - len(guessed_words)
        if remaining:
            print(f"{remaining} word(s) remaining.\n")

    print("Congratulations! You completed the crossword.\n")
    print(level.board.render(target_words))


def _is_formable(word: str, letter_pool: Sequence[str]) -> bool:
    pool_counter = Counter(letter_pool)
    word_counter = Counter(word)
    return all(word_counter[ch] <= pool_counter.get(ch, 0) for ch in word_counter)


def _print_help() -> None:
    print(
        "Commands:\n"
        "  pool   - show the letter pool\n"
        "  board  - reprint the current board\n"
        "  reveal - show the solved board and words\n"
        "  words  - list words you've found\n"
        "  hint   - reveal the first letter of an unfound word\n"
        "  quit   - exit the game\n"
    )


def _give_hint(target_words: Set[str], guessed_words: Set[str], rng: random.Random) -> None:
    remaining_words = sorted(target_words - guessed_words)
    if not remaining_words:
        print("No hints available; you've found everything!")
        return
    word = rng.choice(remaining_words)
    print(f"Hint: the word starts with '{word[0].upper()}'.")


def run_demo(level: CrosswordLevel) -> None:
    print("Demo mode – generated crossword:")
    print(f"Letter pool: {' '.join(level.letter_pool).upper()}")
    print(level.board.render(set()))
    print("\nSolution:")
    print(level.board.reveal_all())
    print("Words:", ", ".join(sorted(level.words)))


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Terminal crossword mini-game")
    parser.add_argument("--word-file", type=Path, default=Path("words.txt"), help="Word list file")
    parser.add_argument("--k-min", type=int, default=4, help="Minimum length for a root word")
    parser.add_argument("--k-max", type=int, default=6, help="Maximum length for a root word")
    parser.add_argument("--k-target", type=int, default=6, help="Target letter pool size")
    parser.add_argument("--words", type=int, default=4, help="Number of words to place (including root)")
    parser.add_argument("--size", type=int, default=9, help="Crossword board size (s x s)")
    parser.add_argument("--seed", type=int, help="Random seed for reproducibility")
    parser.add_argument("--no-transpose", action="store_true", help="Disable random transpose")
    parser.add_argument("--demo", action="store_true", help="Print the board and solution instead of playing")
    parser.add_argument(
        "--min-word-length",
        type=int,
        default=3,
        help="Minimum length for non-root formable words",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    rng = random.Random(args.seed)

    try:
        repository = load_repository(args.word_file)
    except (FileNotFoundError, ValueError) as error:
        print(error)
        return 1

    try:
        level = generate_level(
            repository=repository,
            k_min=args.k_min,
            k_max=args.k_max,
            k_target=args.k_target,
            words_needed=args.words,
            board_size=args.size,
            rng=rng,
            allow_transpose=not args.no_transpose,
            min_word_length=args.min_word_length,
        )
    except RuntimeError as error:
        print(error)
        return 1

    if args.demo:
        run_demo(level)
    else:
        play_game(level, rng)

    return 0


if __name__ == "__main__":
    sys.exit(main())
