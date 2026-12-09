import unittest

from parse_manual.main import tokenize_text


class TestTokenizeText(unittest.TestCase):
    def test_multi_character_operators(self):
        expected = [
            ("literal", "i"),
            ("literal", "++"),
            ("literal", "j"),
            ("literal", "--"),
            ("literal", "a"),
            ("literal", "<<"),
            ("literal", "2"),
            ("literal", "b"),
            ("literal", ">>"),
            ("literal", "1"),
        ]

        for operator_mode in (False, True):
            with self.subTest(operator_mode=operator_mode):
                self.assertEqual(
                    tokenize_text("i++ j-- a<<2 b>>1", operator_mode),
                    expected,
                )

    def test_existing_multi_character_operators(self):
        expected = [
            ("literal", "a"),
            ("literal", "+="),
            ("literal", "1"),
            ("literal", "b"),
            ("literal", "=="),
            ("literal", "2"),
        ]

        self.assertEqual(tokenize_text("a += 1 b == 2"), expected)

    def test_ellipsis(self):
        self.assertEqual(
            tokenize_text("expression ..."),
            [
                ("literal", "expression"),
                ("repeat", "..."),
            ],
        )


if __name__ == "__main__":
    raise SystemExit(unittest.main())
