#!/usr/bin/env python3
"""
Tests for papers.py, the descriptions saved for papers and the shorter text of their README entries (#35):
1. An arXiv paper's saved description gives back its authors and abstract. A full stop after an initial, as in
   "T. J. Barton", "Ph. Claudin" or "J. -P. Bouchaud", doesn't end the authors.
2. A Google Scholar result's saved description gives back its authors, year and snippet, whether its publication
   details have three parts or two. The year is the last one in the middle part, or in the last part if there are
   two.
3. An entry starts "First Author et al., Year.", or names both of two authors. A list that Scholar shortened with "…"
   has more authors than it names.
4. An entry gives the first sentence, cut at a word to 150 characters, "…" included. A sentence doesn't end at an
   initial, at abbreviations such as "e.g." and "et al.", inside a number or before a lower-case word, and does end
   before Scholar's "…".
5. A description in neither saved form gives only its first sentence, after the year if the paper has one.

test_update_readme.py tests the entries of papers made from arXiv's and Scholar's answers.
"""

import sys
import unittest
from pathlib import Path

# Add repo root to sys.path
_repo_root = Path(__file__).resolve().parent.parent
if str(_repo_root) not in sys.path:
    sys.path.insert(0, str(_repo_root))

import scripts.papers as pp


class TestSavedDescriptions(unittest.TestCase):
    """The saved descriptions give back what they were made from (#35)."""

    def test_arxiv_descriptions_give_back_their_authors_and_abstract(self):
        abstract = "We study reliability in agents. They trade..."
        for authors in (
            ["T. J. Barton", "Chris Constantakis", "Patti Hauseman"],
            ["Kelvin J. L. Koa", "Xiang Yao Ng"],
            ["J.-P. Bouchaud", "Marc Potters"],
            # As arXiv also writes initials: "-" after a space or alone, and initials of two letters.
            ["J. -P. Bouchaud", "M. Mezard"],
            ["J-P. Bouchaud", "M. Potters"],
            ["L. Vanel", "Ph. Claudin", "J. -Ph. Bouchaud", "M. E. Cates", "E. Clément", "J. P. Wittmer"],
            ["Didier Sornette"],
            ["Martin Luther King Jr."],  # the authors end at the full stop after his
        ):
            with self.subTest(authors=authors):
                description = pp.arxiv_description(authors, abstract)
                self.assertEqual(pp.split_arxiv_description(description), (authors, abstract))
        self.assertEqual(pp.arxiv_description(["A. Author", "B. Author"], "An abstract."),
                         "Authors: A. Author, B. Author. An abstract.")
        self.assertIsNone(pp.split_arxiv_description("We study reliability in agents."))

    def test_scholar_descriptions_give_back_their_authors_year_and_snippet(self):
        """The publication details are split at " - " into three parts, or two, and the year is the last one in the
        middle part, or in the last part if there are two."""
        for details, authors, year in (
            ("D Heath, R Jarrow, A Morton - Econometrica: Journal of the Econometric …, 1992 - JSTOR",
             ["D Heath", "R Jarrow", "A Morton"], "1992"),
            ("J James, N Webber - 2000 - wrap.warwick.ac.uk", ["J James", "N Webber"], "2000"),
            # A full stop in the journal's name, and a number before the year.
            ("AJG Cairns - Encyclopaedia of Actuarial Science. John Wiley & Sons, 2004 - macs.hw.ac.uk",
             ["AJG Cairns"], "2004"),
            ("O Cheyette - Available at SSRN 6073, 2001 - papers.ssrn.com", ["O Cheyette"], "2001"),
            ("Y Lee - Proceedings of KDD 2019, 2020 - dl.acm.org", ["Y Lee"], "2020"),
            # No year, a list Scholar shortened, and a site with spaces in its name.
            ("A Author, B Author… - Quantitative Finance - Taylor & Francis", ["A Author", "B Author…"], ""),
            # Two parts: no middle part, and the year, if any, in the last part.
            ("S Byrne - scss.tcd.ie", ["S Byrne"], ""),
            ("A Author - 2000", ["A Author"], "2000"),
        ):
            with self.subTest(details=details):
                description = pp.scholar_description(details, "… models on manifolds. … practical use")
                self.assertEqual(pp.split_scholar_description(description),
                                 (authors, year, "… models on manifolds. … practical use"))
        self.assertEqual(pp.scholar_description("A Author - 2000 - site", "Line one\n  line two."),
                         "A Author - 2000 - site. Line one line two.")
        # A " - " later, in the snippet, doesn't make a part of the details.
        self.assertEqual(pp.split_scholar_description("A Author - 2000. A snippet - with - dashes. More."),
                         (["A Author"], "2000", "A snippet - with - dashes. More."))
        self.assertIsNone(pp.split_scholar_description("An abstract."))


class TestByline(unittest.TestCase):
    """An entry starts with its first author and year (#35)."""

    def test_one_two_or_more_authors(self):
        self.assertEqual(pp.byline(["Dogu Araci"], "2019"), "Dogu Araci, 2019.")
        self.assertEqual(pp.byline(["Tian Guo", "Emmanuel Hauptmann"], "2025"),
                         "Tian Guo and Emmanuel Hauptmann, 2025.")
        self.assertEqual(pp.byline(["Yu Peng", "Matloob Khushi", "Josiah Poon"], "2026"), "Yu Peng et al., 2026.")

    def test_a_list_scholar_shortened_has_more_authors(self):
        self.assertEqual(pp.byline(["A Author", "B Author…"], "2010"), "A Author et al., 2010.")
        self.assertEqual(pp.byline(["A Author…"], "2010"), "A Author et al., 2010.")

    def test_without_a_year_or_authors(self):
        self.assertEqual(pp.byline(["Yu Peng", "Matloob Khushi", "Josiah Poon"], ""), "Yu Peng et al.")
        self.assertEqual(pp.byline(["Dogu Araci"], ""), "Dogu Araci.")
        self.assertEqual(pp.byline([], "2026"), "2026.")
        self.assertEqual(pp.byline([""], ""), "")


class TestSummary(unittest.TestCase):
    """An entry gives the first sentence, cut to 150 characters (#35)."""

    def test_the_first_sentence(self):
        for text, sentence in (
            ("Stock prediction is hard. We propose a model.", "Stock prediction is hard."),
            ("Can LLMs trade? We test them.", "Can LLMs trade?"),
            ("Trading works! Or does it.", "Trading works!"),
            # Not where a sentence ends: initials, abbreviations, numbers, and a full stop before a lower-case word.
            ("Firms in the U.S. Treasury market trade. More.", "Firms in the U.S. Treasury market trade."),
            ("Models, e.g. LSTMs, i.e. RNNs, as in Smith et al. (2020) and Fig. 2, cf. Eq. 3, work. More.",
             "Models, e.g. LSTMs, i.e. RNNs, as in Smith et al. (2020) and Fig. 2, cf. Eq. 3, work."),
            ("Returns rose 3.5% vs. 2.1 percent at approx. 100 firms. More.",
             "Returns rose 3.5% vs. 2.1 percent at approx. 100 firms."),
            ("We use the S&P index. it rose. More.", "We use the S&P index. it rose."),
            # Google Scholar's "…" starts the next part of a snippet, and quotes and brackets can start a sentence.
            ("… models on manifolds. … practical use of", "… models on manifolds."),
            ('Markets move. "Alphas" decay.', "Markets move."),
            ("Markets move. (We show this.)", "Markets move."),
            ("No sentence ends here", "No sentence ends here"),
        ):
            with self.subTest(text=text):
                self.assertEqual(pp.summary(text), sentence)

    def test_a_long_sentence_is_cut_at_a_word(self):
        """At most 150 characters, "…" included: cut at the last space that leaves room for "…", without the
        punctuation before it."""
        self.assertEqual(pp.SUMMARY_LIMIT, 150)
        self.assertEqual(pp.summary("a" * 140 + " " + "b" * 15 + " c."), "a" * 140 + "…")
        self.assertEqual(pp.summary("a" * 148 + " b"), "a" * 148 + " b")  # 150 characters, so not cut
        # 160 characters, with the 150th a space: the word before it is kept.
        self.assertEqual(pp.summary("a" * 100 + " " + "b" * 48 + " " + "c" * 10), "a" * 100 + " " + "b" * 48 + "…")
        # The 151st a space: cut there, "…" would make 151.
        self.assertEqual(pp.summary("a" * 150 + " b"), "a" * 149 + "…")
        self.assertEqual(pp.summary("a" * 120 + ", " + "b" * 40 + "."), "a" * 120 + "…")
        self.assertEqual(pp.summary("a" * 130 + " interest-… " + "b" * 30), "a" * 130 + " interest-…")
        self.assertEqual(pp.summary("a" * 200 + "."), "a" * 149 + "…")  # no space to cut at


class TestPaperEntryText(unittest.TestCase):
    """What a paper's entry says after its title (#35)."""

    def test_an_arxiv_paper(self):
        """Its year is the year it was first published."""
        paper = {"type": "paper", "source": "arxiv", "pushed_at": "2026-04-28T00:00:00Z",
                 "description": pp.arxiv_description(["T. J. Barton", "Chris Constantakis", "Patti Hauseman"],
                                                     "We study reliability in agents. They trade real capital.")}
        self.assertEqual(pp.paper_entry_text(paper), "T. J. Barton et al., 2026. We study reliability in agents.")

    def test_a_scholar_result(self):
        """Its year comes from the publication details, as a saved result has no date."""
        paper = {"type": "paper", "source": "scholar", "pushed_at": None,
                 "description": pp.scholar_description("D Brigo, F Mercurio - 2006 - Springer",
                                                       "… In this chapter we consider market models. … the LIBOR")}
        self.assertEqual(pp.paper_entry_text(paper),
                         "D Brigo and F Mercurio, 2006. … In this chapter we consider market models.")

    def test_a_scholar_result_whose_details_have_two_parts(self):
        """Scholar leaves out the middle part when it has no journal or year. The entry still gives the snippet."""
        snippet = "… with the loan being paid back within the transaction. Flash loans become useful for a…"
        paper = {"type": "paper", "source": "scholar", "pushed_at": None,
                 "description": pp.scholar_description("S Byrne - scss.tcd.ie", snippet)}
        self.assertEqual(pp.paper_entry_text(paper),
                         "S Byrne. … with the loan being paid back within the transaction.")

    def test_an_arxiv_paper_without_an_abstract(self):
        """Its description, once cleaned, ends at the full stop after its authors."""
        paper = {"type": "paper", "source": "arxiv", "pushed_at": "2009-07-24T00:00:00Z",
                 "description": pp.arxiv_description(["Didier Sornette"], "")}
        self.assertEqual(pp.paper_entry_text(paper), "Didier Sornette, 2009.")

    def test_the_text_is_cleaned_for_markdown(self):
        """HTML entities are decoded, the text is put on one line and "|" is escaped, as in every entry."""
        paper = {"type": "paper", "source": "arxiv", "pushed_at": "2019-08-27T00:00:00Z",
                 "description": "Authors: Dogu Araci. Returns &amp; risk | a\nstudy. More."}
        self.assertEqual(pp.paper_entry_text(paper), "Dogu Araci, 2019. Returns & risk \\| a study.")

    def test_a_description_in_neither_saved_form(self):
        """It gives only its first sentence, after the paper's year if it has one, and nothing if it's empty."""
        self.assertEqual(pp.paper_entry_text({"type": "paper", "source": "arxiv", "pushed_at": "2024-01-02T00:00:00Z",
                                              "description": "An abstract. More."}), "2024. An abstract.")
        self.assertEqual(pp.paper_entry_text({"type": "paper", "source": "scholar", "pushed_at": None,
                                              "description": "An abstract. More."}), "An abstract.")
        self.assertEqual(pp.paper_entry_text({"type": "paper", "source": "arxiv", "pushed_at": "N/A",
                                              "description": None}), "")

    def test_a_description_is_read_in_the_form_its_source_saves(self):
        """An arXiv paper's description isn't read as Scholar's details, nor a Scholar result's as arXiv's authors."""
        self.assertEqual(pp.paper_entry_text({"type": "paper", "source": "arxiv", "pushed_at": "2024-01-02T00:00:00Z",
                                              "description": "Momentum - a study - of returns. More."}),
                         "2024. Momentum - a study - of returns.")
        self.assertEqual(pp.paper_entry_text({"type": "paper", "source": "scholar", "pushed_at": None,
                                              "description": "Authors: A Author. An abstract."}), "Authors: A Author.")


if __name__ == "__main__":
    unittest.main()
