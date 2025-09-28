import random
import unittest

from crossword_game import formable_words, generate_level, _is_formable


class CrosswordLogicTests(unittest.TestCase):
    def setUp(self) -> None:
        # Focused repository to keep tests deterministic
        self.repository = [
            "planet",
            "panel",
            "plane",
            "pleat",
            "plant",
            "petal",
            "leant",
            "tale",
            "late",
            "peal",
            "lean",
        ]

    def test_formable_words_filters_by_letter_pool(self) -> None:
        pool = list("planet")
        matches = set(formable_words(pool, self.repository, min_length=4))
        expected = {"planet", "panel", "plane", "pleat", "plant", "petal", "leant"}
        self.assertTrue(expected <= matches)

    def test_is_formable_validates_pool_membership(self) -> None:
        pool = list("planet")
        self.assertTrue(_is_formable("planet", pool))
        self.assertFalse(_is_formable("planets", pool))

    def test_generate_level_places_requested_words(self) -> None:
        rng = random.Random(7)
        level = generate_level(
            repository=self.repository,
            k_min=5,
            k_max=6,
            k_target=6,
            words_needed=4,
            board_size=9,
            rng=rng,
            allow_transpose=False,
            max_attempts=20,
            min_word_length=4,
        )
        self.assertEqual(len(level.words), 4)
        self.assertIn(level.root_word, level.words)
        board_snapshot = level.board.render(set())
        self.assertIn("_", board_snapshot)
        solved_snapshot = level.board.render(set(level.words))
        for word in level.words:
            for letter in word:
                self.assertIn(letter.upper(), solved_snapshot)


if __name__ == "__main__":
    unittest.main()
