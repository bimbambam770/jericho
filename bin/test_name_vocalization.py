"""Regression checks for book-wide name normalization, without story content."""

import tempfile
import unittest
from pathlib import Path

from apply_first_mention_nikud import process_file


class NameVocalizationTests(unittest.TestCase):
    def normalize(self, text, seen=None):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'chapter.md'
            path.write_text(text, encoding='utf-8')
            return process_file(path, seen)

    def test_first_mention_is_shared_across_chapters(self):
        seen = set()
        first = self.normalize('רחבת נכנסה. תרצת חיכתה.\n', seen)
        second = self.normalize('רַחַבַּת יצאה. תִּרְצַת נשארה.\n', seen)
        self.assertEqual(first, 'רַחַבַּת נכנסה. תִּרְצַת חיכתה.\n')
        self.assertEqual(second, 'רחבת יצאה. תרצת נשארה.\n')

    def test_heading_and_courtyard_do_not_consume_first_mention(self):
        text = '# רַחַבַּת\nרחבת המקדש הייתה ריקה. רחבת נכנסה.\n'
        result = self.normalize(text)
        self.assertEqual(result, '# רחבת\nרחבת המקדש הייתה ריקה. רַחַבַּת נכנסה.\n')
        self.assertEqual(self.normalize('רַחַבַּת אגן. רחבת נכנסה.\n'), 'רחבת אגן. רַחַבַּת נכנסה.\n')

    def test_aliases_share_identity_and_foreign_exceptions_stay_plain(self):
        result = self.normalize('חוות בת-אדם באה. חוות יצאה. לוּאִיסָה וקְלוֹבֶר חיכו.\n')
        self.assertEqual(result, 'חַוַּת בַּת-אָדָם באה. חוות יצאה. לואיסה וקלובר חיכו.\n')

    def test_late_cast_and_unrelated_vocalization_are_preserved(self):
        text = 'אסמה ולאתו ראו את אל-קנא. מית חיכתה. שָׁלוֹם.\n'
        normalized = self.normalize(text)
        self.assertEqual(normalized, 'אַסְמָה ולְאַתוּ ראו את אֶל-קַנָּא. מַיַּת חיכתה. שָׁלוֹם.\n')
        self.assertEqual(self.normalize(normalized), normalized)


if __name__ == '__main__':
    unittest.main()
