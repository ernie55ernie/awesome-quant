#!/usr/bin/env python3
"""
Offline tests of the language page, LANGUAGES.md, and the README's language badges (#15):
1. The page lists the GitHub repos of the README's sections under the main language GitHub gives each, with the
   section that lists each: the language with the most repos first, and each language's repos most starred first,
   ties going by name whatever its case. Papers, models, datasets, repos without a language, the awesome lists in
   Source Lists and the internal triage categories' repos aren't on it, and it says how many of the README's GitHub
   repos outside Source Lists it lists. An entry quotes a repo's description as the README does.
2. Each language's heading gets the anchor GitHub gives it. Of headings that make the same anchor, as C++, C and C#
   do, the first on the page gets it, the next one gets it with "-1" after it, the third with "-2", and so on.
3. The README's badges, under its description, are the languages #15 names, in its order: Python, C++, Rust, Julia
   and Go, each only while the page lists a repo in it, with its number of repos there and a link to its heading on
   the page, and then a link to the whole page. While the page lists no repo, the README has no badges.
4. Every link on the page leads to a heading: its contents to the page's own, and each entry's section link to the
   README section that lists the entry. Each badge leads to its language's heading.
5. The page says it's generated, in a comment above its title, as the README does, and each file it links exists.

test_update_readme.py checks that the run writes the page with the README, and that the daily job commits it
(item 45).
"""

import re
import sys
import unittest
from pathlib import Path

# Add repo root to sys.path
_repo_root = Path(__file__).resolve().parent.parent
if str(_repo_root) not in sys.path:
    sys.path.insert(0, str(_repo_root))

import scripts.language_page as lp
import scripts.update_readme as ur

PAPER = {"full_name": "A Paper on Markets", "type": "paper", "source": "arxiv",
         "html_url": "https://arxiv.org/abs/2401.00001", "language": None}
# A model card can name the natural language a model reads, which isn't a programming language.
MODEL = {"full_name": "org/model", "type": "huggingface", "source": "huggingface",
         "html_url": "https://huggingface.co/org/model", "language": "en"}


def repo(name, language=None, stars=10):
    return {"full_name": f"dev/{name}", "type": "github", "html_url": f"https://github.com/dev/{name}",
            "description": f"The {name} for trading", "stargazers_count": stars, "language": language}


def github_anchors(markdown):
    """Each heading of the markdown, by the anchor GitHub gives it, found as GitHub finds it, without
    text_utils.heading_anchor(): the heading in lower case without the characters that aren't word characters,
    hyphens or spaces, and each space made a hyphen. A heading whose anchor an earlier heading has gets "-1" after it,
    the next one "-2", and so on."""
    anchors = {}
    seen = {}
    for heading in re.findall(r"^#{1,6} (.+)$", markdown, re.M):
        anchor = re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        count = seen.get(anchor, 0)
        seen[anchor] = count + 1
        anchors[f"{anchor}-{count}" if count else anchor] = heading
    return anchors


def listed_under(markdown, heading):
    """The text under a heading of the markdown, up to the next heading."""
    return re.split(r"^#{1,6} ", markdown.split(f"\n{heading}\n", 1)[1], maxsplit=1, flags=re.M)[0]


class TestLanguagePage(unittest.TestCase):

    def test_repos_are_listed_by_language_with_the_most_repos_and_stars_first(self):
        """Python has the most repos, so it comes first, then Go, jq and Rust, which tie at one each and go by name
        whatever its case: GitHub writes jq in lower case. The Python repos go most starred first, and dev/engine and
        dev/Vector, which tie, by name whatever their case. The paper, the model, whose card names English, and the
        repo GitHub gives no language aren't listed, nor is the awesome list in Source Lists, though GitHub gives it
        Python. LISTS_SECTION is one of the README's sections, so renaming that section fails this test instead of
        putting the lists back on the page."""
        sections = {
            "Backtesting": [repo("engine", "Python", 50), repo("rusty", "Rust", 70), repo("Vector", "Python", 50)],
            "Utilities": [repo("tool", "Python", 90), repo("plain", None, 500), repo("feed", "Go", 5),
                          repo("filters", "jq", 3)],
            "Research Papers & Articles": [PAPER],
            "AI Models & Datasets": [MODEL],
            "Source Lists": [repo("awesome-trading", "Python", 900)],
        }
        by_language = lp.repos_by_language(sections)
        self.assertEqual(list(by_language), ["Python", "Go", "jq", "Rust"])
        self.assertEqual([(listed["full_name"], section) for listed, section in by_language["Python"]],
                         [("dev/tool", "Utilities"), ("dev/engine", "Backtesting"), ("dev/Vector", "Backtesting")])
        self.assertEqual([(listed["full_name"], section) for listed, section in by_language["Rust"]],
                         [("dev/rusty", "Backtesting")])
        page = " ".join(lp.generate_language_page(sections).split())
        self.assertIn("Of the 7 GitHub repos the [README](README.md) lists outside Source Lists, the 6 that GitHub "
                      "gives a main language are here, under that language", page)
        self.assertIn("The awesome lists in Source Lists aren't here: a list's main language is that of the code that "
                      "builds it", page)
        self.assertLess(page.index("## Python"), page.index("## Go"))
        self.assertLess(page.index("## Go"), page.index("## jq"))
        self.assertLess(page.index("## jq"), page.index("## Rust"))
        self.assertLess(page.index("[dev/tool]"), page.index("[dev/engine]"))
        self.assertLess(page.index("[dev/engine]"), page.index("[dev/Vector]"))
        for absent in ("dev/plain", "A Paper on Markets", "org/model", "## en", "dev/awesome-trading"):
            self.assertNotIn(absent, page)
        self.assertIn(lp.LISTS_SECTION, [section for sections in ur.PILLARS.values() for section in sections])

    def test_an_entry_gives_the_description_the_readme_quotes_its_stars_and_its_section(self):
        """The entry quotes a description as the README does, and when nothing is left to quote, of a description of
        only emoji or of none, it says so as the README does."""
        engine = dict(repo("engine", "Rust", 1234), description="An engine 🚀 for trading | fast")
        entry = lp.page_entry(engine, "Execution and HFT")
        self.assertEqual(entry, "- [dev/engine](https://github.com/dev/engine) — An engine for trading \\| fast "
                                "⭐ 1,234 · listed in [Execution and HFT](README.md#execution-and-hft)")
        for description in ("🚀 :rocket:", None):
            with self.subTest(description=description):
                quiet = dict(repo("quiet", "Rust", 5), description=description)
                self.assertEqual(lp.page_entry(quiet, "Utilities"),
                                 "- [dev/quiet](https://github.com/dev/quiet) — No description provided. ⭐ 5 · "
                                 "listed in [Utilities](README.md#utilities)")
                self.assertIn("(https://github.com/dev/quiet) — No description provided. `", ur.repo_to_markdown(quiet))

    def test_headings_that_make_one_anchor_get_the_anchors_github_gives_them(self):
        """C++, C and C# each make "c". GitHub's Markdown API gave the headings "## C++", "## C" and "## C#", in that
        order, the anchors c, c-1 and c-2. So whichever comes first on the page gets "c". The page's title and its
        Contents heading come before every language, so a language whose heading made one of their anchors would get
        it with "-1" after it."""
        self.assertEqual(lp.page_anchors(["Python", "C++", "C", "C#", "Jupyter Notebook"]),
                         {"Python": "python", "C++": "c", "C": "c-1", "C#": "c-2",
                          "Jupyter Notebook": "jupyter-notebook"})
        self.assertEqual(lp.page_anchors(["C", "C++"]), {"C": "c", "C++": "c-1"})
        self.assertEqual(lp.page_anchors(["Contents"]), {"Contents": "contents-1"})
        sections = {"Execution and HFT": [repo("fast", "C++"), repo("faster", "C++"), repo("plain", "C"),
                                          repo("sharp", "C#")]}
        page = lp.generate_language_page(sections)
        self.assertEqual(listed_under(page, "## Contents").split(),
                         ["-", "[C++](#c)", "2", "-", "[C](#c-1)", "1", "-", "[C#](#c-2)", "1"])
        self.assertEqual({anchor: heading for anchor, heading in github_anchors(page).items() if anchor[0] == "c"},
                         {"contents": "Contents", "c": "C++", "c-1": "C", "c-2": "C#"})

    def test_the_badges_are_the_languages_the_issue_names_that_have_repos(self):
        """Python, C++, Rust, Julia and Go get badges, in that order, each with its number of repos, but only while
        the page lists a repo in it: an awesome list in Source Lists, which the page leaves out, gives its language
        none. Java has no badge, but the link to the whole page leads to it. C's heading comes first on the page, so
        C++'s badge leads to "c-1". With no repo in any language, there are no badges."""
        sections = {"Backtesting": [repo("a", "Go"), repo("b", "Python"), repo("c", "Python"), repo("d", "Rust"),
                                    repo("e", "Java")]}
        self.assertEqual(lp.language_badges(sections),
                         "**Repos by language:** [`Python`](LANGUAGES.md#python) 2 · [`Rust`](LANGUAGES.md#rust) 1 · "
                         "[`Go`](LANGUAGES.md#go) 1 · [all languages](LANGUAGES.md)")
        sections["Utilities"] = [repo("f", "Julia"), repo("g", "C++"), repo("h", "C")]
        self.assertEqual(lp.language_badges(sections),
                         "**Repos by language:** [`Python`](LANGUAGES.md#python) 2 · [`C++`](LANGUAGES.md#c-1) 1 · "
                         "[`Rust`](LANGUAGES.md#rust) 1 · [`Julia`](LANGUAGES.md#julia) 1 · "
                         "[`Go`](LANGUAGES.md#go) 1 · [all languages](LANGUAGES.md)")
        self.assertEqual(lp.language_badges({"Backtesting": [repo("e", "Java")],
                                             "Source Lists": [repo("awesome-go", "Go")]}),
                         "**Repos by language:** [all languages](LANGUAGES.md)")
        self.assertEqual(lp.language_badges({"Backtesting": [repo("plain")], "Research Papers & Articles": [PAPER],
                                             "AI Models & Datasets": [MODEL]}), "")

    def test_the_readme_shows_the_badges_under_its_description(self):
        """The badges count the repos the page lists: not the candidates, which the README doesn't list (#15), nor
        the awesome lists in Source Lists. A README without a repo in any language has no badges."""
        readme = ur.generate_readme({"Backtesting": [repo("engine", "Rust")],
                                     "Source Lists": [repo("awesome-rust", "Rust")],
                                     "Candidates to Review": [repo("unsorted", "Python")]})
        self.assertIn("market microstructure resources.\n\n**Repos by language:** [`Rust`](LANGUAGES.md#rust) 1 · "
                      "[all languages](LANGUAGES.md)\n\nThe list is automatically refreshed", readme)
        self.assertNotIn("Repos by language", ur.generate_readme({"Backtesting": [repo("engine")]}))

    def test_every_link_on_the_page_and_every_badge_leads_to_a_heading(self):
        """The page's contents lead to its headings, each badge to its language's heading, and each entry's section
        link to the heading of the README section that lists the entry. The anchors are found as GitHub finds them,
        not with the code that makes the links."""
        grouped = {
            "Backtesting": [repo("engine", "Python", 300), repo("fast", "C++", 200)],
            "Execution and HFT": [repo("plain", "C", 400), repo("sharp", "C#", 100), repo("rusty", "Rust", 50)],
            "LLM / AI Agents for Finance": [repo("agent", "Python", 80), repo("site", "TypeScript", 20)],
            "Research Papers & Articles": [PAPER],
            "Candidates to Review": [repo("unsorted", "Go")],
        }
        readme = ur.generate_readme(grouped)
        page = lp.generate_language_page(ur.readme_sections(grouped))
        page_headings, readme_headings = github_anchors(page), github_anchors(readme)

        contents = re.findall(r"^- \[([^\]]+)\]\(#([^)]+)\)", listed_under(page, "## Contents"), re.M)
        self.assertEqual([language for language, _ in contents], ["Python", "C", "C#", "C++", "Rust", "TypeScript"])
        self.assertEqual([(page_headings.get(anchor), language) for language, anchor in contents],
                         [(language, language) for language, _ in contents])

        badges = re.findall(r"\[`([^`]+)`\]\(LANGUAGES\.md#([^)]+)\)", readme)
        self.assertEqual([language for language, _ in badges], ["Python", "C++", "Rust"])
        self.assertEqual([(page_headings.get(anchor), language) for language, anchor in badges],
                         [(language, language) for language, _ in badges])

        entries = re.findall(r"^- \[([^\]]+)\]\([^)]+\) — .* listed in \[([^\]]+)\]\(README\.md#([^)]+)\)$", page,
                             re.M)
        self.assertEqual(len(entries), 7)
        for name, section, anchor in entries:
            with self.subTest(entry=name):
                self.assertEqual(readme_headings.get(anchor), section)
                self.assertIn(f"- [{name}](", listed_under(readme, f"### {section}"))
        self.assertNotIn("dev/unsorted", page)

    def test_the_page_says_its_generated(self):
        """As the README does, the page says it's generated in a comment above its title, which names CONTRIBUTING.md.
        Each file it links exists."""
        page = lp.generate_language_page({"Backtesting": [repo("engine", "Python")]})
        lines = page.splitlines()
        self.assertRegex(lines[0], r"^<!-- Generated .*scripts/update_readme\.py.*CONTRIBUTING\.md.* -->$")
        self.assertEqual(lines[2], "# Awesome Quant by Language")
        files = re.findall(r"\]\(([^)#:]+)(?:#[^)]*)?\)", page)
        self.assertEqual(sorted(set(files)), ["README.md"])
        self.assertTrue((_repo_root / "README.md").is_file())
        self.assertEqual(ur.LANGUAGES_PATH, _repo_root / lp.PAGE_NAME)


if __name__ == "__main__":
    unittest.main()
