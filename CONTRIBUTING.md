# Contributing

Thanks for helping improve the list. Pull requests are welcome.

## Files not to edit

A daily job, [.github/workflows/update-readme.yml](.github/workflows/update-readme.yml), runs
[scripts/update_readme.py](scripts/update_readme.py). It searches GitHub, Google Scholar and Hugging Face, reads the
curated lists in `data/seed_sources.txt`, and rewrites these files from what it finds:

- `README.md`
- `LANGUAGES.md`, the page of the README's repos by language
- `data/github_repos.json`
- `data/candidates_to_review.json` and `data/candidates_to_review.md`

So a pull request shouldn't change them. An edit to the README is lost at the next run, and a repo added to a data
file is checked and sorted again like any repo the run finds, so it can be moved to another section or dropped.

## Add a repo, or move one to another section

Add an entry for the repo to [data/curated_mappings.json](data/curated_mappings.json), or change the one it has:

```json
"owner/name": {
  "category": "Backtesting",
  "id": 9999999999,
  "notes": "What it is, and why it belongs on the list"
}
```

- **The key** is the repo's `owner/name`, as in its GitHub URL.
- **`category`** is the README section to list it in, named as in the README's contents. The contents group the
  sections under seven pillars, such as Core Engines & Platforms: name the section, not its pillar.
- **`id`** is GitHub's id for the repo, which stays the same when the repo is renamed. Get it with
  `gh api repos/OWNER/NAME --jq .id`, or copy the first `"id"` in `https://api.github.com/repos/OWNER/NAME`. Then
  check it: `gh api repositories/ID --jq .full_name` should print the repo's name. The run looks the repo up by its
  id, so a wrong id leaves the repo out, or lists another repo in its place.
- **`notes`** say what the repo is, for reviewers. The README doesn't show them: it quotes the repo's GitHub
  description without its emoji, and shortens one longer than 200 characters, at the end of a sentence where it can.

A curated repo is listed in its section whatever its stars, activity or description, and it's never cut from a full
section. So the pull request is where it's judged, by the criteria in the README's Contribution Guidelines. Once the
pull request is merged, the next daily run lists the repo.

In a full section, a repo nobody has pushed to in five years gives its place to one somebody has, unless it's
curated or two or more of the lists in `data/seed_sources.txt` link it. `data/candidates_to_review.md` names the
repos that gave up their places, with the section each would be in.

## Other changes

- **A curated list to read links from:** add its GitHub URL to [data/seed_sources.txt](data/seed_sources.txt), and
  give the list an entry in `data/curated_mappings.json`, with its id, under the category `"Source Lists"`.
- **A paper that should always be listed:** add its arXiv id to [data/pinned_papers.txt](data/pinned_papers.txt), on
  a line of its own. Research Papers & Articles never cuts it.
- **A repo that shouldn't be listed:** open an issue, or add its `owner/name`, in lower case, to `BLACKLISTED_REPOS`
  in `scripts/update_readme.py`.
- **The code:** the tests run on every pull request. To run them yourself, from the repository's root, with Python
  3.11 or later:

  ```sh
  pip install -r requirements.txt
  python -m unittest scripts.test_update_readme scripts.test_github_metadata scripts.test_classify \
    scripts.test_papers scripts.test_language_page
  ```

## License

The list, and everything else outside `scripts/`, is dedicated to the public domain under [CC0-1.0](LICENSE). The
descriptions in the list and its data are quoted from the repos, papers, models and datasets they describe, and belong
to their authors. The code in `scripts/` is under the [MIT License](scripts/LICENSE). By contributing, you agree to
release your contribution under the same terms.
