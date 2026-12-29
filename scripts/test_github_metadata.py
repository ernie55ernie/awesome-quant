#!/usr/bin/env python3
"""
Tests for github_metadata.py, the GitHub lookups that update_readme.py makes (#45):
1. Saved GitHub metadata is refreshed in batches of 50 repos, with a token only: renames are followed, deleted
   repos are dropped, failed lookups keep the saved data, a saved description stays when GitHub has none, and a
   refresh where every lookup fails, or too many repos come back not found, stops the run (#24).
2. Topics are asked for with the rest of a repo's metadata, and replace the saved ones (#51).
3. A saved repo whose name GitHub now gives to another repo is looked up by its saved id: it's refreshed under its
   new name, dropped if no repo has that id any more, and kept as saved if the lookup by id fails, marked as a
   record whose name is another repo's now. A repo looked up by id gets the fields of one looked up by name (#44).
4. A curated id is checked on every run, as a saved id is, and wins over a saved id for the same name. It finds the
   curated repo too when GitHub has no repo under the curated name. The run warns when it follows one to a repo under
   another name (#44).
5. GitHub REST requests wait out a rate limit and retry a bounded number of times, and fail at once on any other
   error, including a 403 that isn't a rate limit (#29).

test_update_readme.py uses the fakes of GitHub's API defined here.
"""

import collections
import contextlib
import io
import itertools
import json
import re
import sys
import time
import unittest
import datetime as dt
from pathlib import Path
from unittest import mock

# Add repo root to sys.path
_repo_root = Path(__file__).resolve().parent.parent
if str(_repo_root) not in sys.path:
    sys.path.insert(0, str(_repo_root))

# Auto-detect local .venv site-packages if available
_venv_lib = _repo_root / ".venv" / "lib"
if _venv_lib.exists():
    for _p in _venv_lib.glob("python*/site-packages"):
        if _p.is_dir() and str(_p) not in sys.path:
            sys.path.insert(0, str(_p))

import scripts.github_metadata as gm


# A push date that stays within update_readme.py's MAX_DAYS_SINCE_PUSH whenever the tests run.
RECENT_PUSH = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")


def gql_node(db_id, name, stars=100, forks=10, archived=False,
             description="Event-driven backtesting engine for trading", topics=()):
    """A GraphQL Repository node as returned for the RepoFields fragment."""
    return {
        "databaseId": db_id,
        "nameWithOwner": name,
        "url": f"https://github.com/{name}",
        "description": description,
        "stargazerCount": stars,
        "forkCount": forks,
        "pushedAt": RECENT_PUSH,
        "isArchived": archived,
        "isFork": False,
        "primaryLanguage": {"name": "Python"},
        "licenseInfo": {"spdxId": "MIT"},
        "repositoryTopics": {"nodes": [{"topic": {"name": topic}} for topic in topics]},
    }


class FakeGraphQL:
    """Stands in for requests.post against the GitHub GraphQL API.

    `table` maps lower-case "owner/name" to a node (found), None (NOT_FOUND) or "ERROR"
    (another error type), or to a tuple of those, one per lookup of the name (the last one
    repeats). Names not in the table are reported as NOT_FOUND. `status` is the HTTP status of
    every call, or a list with one status per call (the last one repeats). `queries` lists the
    names each call looked up, lower-case and sorted.
    """

    QUERY_FIELD_RE = re.compile(r'(r\d+): repository\(owner: "([^"]+)", name: "([^"]+)"\)')

    def __init__(self, table, status=200):
        self.table = table
        self.statuses = status if isinstance(status, list) else [status]
        self.calls = 0
        self.queries = []
        self.lookups = collections.Counter()

    def __call__(self, url, json=None, headers=None, timeout=None):
        response = mock.Mock()
        response.status_code = self.statuses[min(self.calls, len(self.statuses) - 1)]
        self.calls += 1
        response.headers = {}
        response.text = "upstream error"
        fields = self.QUERY_FIELD_RE.findall(json["query"])
        self.queries.append(sorted(f"{owner}/{name}".lower() for _, owner, name in fields))
        data, errors = {}, []
        for alias, owner, name in fields:
            key = f"{owner}/{name}".lower()
            node = self.table.get(key)
            if isinstance(node, tuple):
                node = node[min(self.lookups[key], len(node) - 1)]
            self.lookups[key] += 1
            data[alias] = node if isinstance(node, dict) else None
            if not isinstance(node, dict):
                error_type = "FORBIDDEN" if node == "ERROR" else "NOT_FOUND"
                errors.append({"type": error_type, "path": [alias], "message": f"{owner}/{name}"})
        response.json.return_value = {"data": data, "errors": errors}
        return response


class UnexpectedCall(BaseException):
    """A request no test expects. It isn't an Exception, so the code's `except Exception` can't take it for a failed
    lookup and let the test pass."""


def rest_repo(repo_id, name, stars=100, forks=10, description="Event-driven backtesting engine for trading", topics=()):
    """A repository as GitHub's REST API returns it, as from GET /repositories/{id}, with a few of its other fields."""
    return {
        "id": repo_id,
        "node_id": f"R_test{repo_id}",
        "full_name": name,
        "owner": {"login": name.split("/")[0]},
        "html_url": f"https://github.com/{name}",
        "description": description,
        "fork": False,
        "pushed_at": RECENT_PUSH,
        "stargazers_count": stars,
        "watchers_count": stars,
        "language": "Python",
        "forks_count": forks,
        "archived": False,
        "license": {"key": "mit", "name": "MIT License", "spdx_id": "MIT"},
        "topics": list(topics),
        "forks": forks,
    }


class FakeRestById:
    """Stands in for requests.get against GitHub's REST lookup by id, GET /repositories/{id} (#44).

    `answers` maps a repo id to a repository (see rest_repo), an HTTP status to answer with, or an
    exception to raise, or to a tuple of those, one per lookup of the id (the last one repeats). `ids`
    lists the ids asked for, in order. A lookup of any other id, or a GET of any other URL, fails the test.
    """

    PREFIX = "https://api.github.com/repositories/"

    def __init__(self, answers):
        self.answers, self.ids = answers, []

    def __call__(self, url, headers=None, timeout=None, **kwargs):
        # A lookup by id passes nothing else. A GET that does, such as Hugging Face's or SerpApi's with params=, fails
        # the test like any other GET, not with a TypeError the code's `except Exception` takes for a failed lookup.
        if not url.startswith(self.PREFIX) or kwargs:
            raise UnexpectedCall(f"unexpected HTTP GET: {url}")
        repo_id = int(url[len(self.PREFIX):])
        self.ids.append(repo_id)
        if repo_id not in self.answers:
            raise UnexpectedCall(f"unexpected lookup of repo id {repo_id}")
        answer = self.answers[repo_id]
        if isinstance(answer, tuple):
            answer = answer[min(self.ids.count(repo_id), len(answer)) - 1]
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, int):
            return api_response(answer, {"message": "Not Found" if answer == 404 else "Server Error"})
        return api_response(200, answer)


def saved_record(name, **extra):
    """A GitHub record as stored in data/github_repos.json before ids were saved."""
    record = {
        "full_name": name,
        "type": "github",
        "html_url": f"https://github.com/{name}",
        "description": "Event-driven backtesting engine for trading",
        "stars": 50,
        "stargazers_count": 50,
        "forks": 0,
        "forks_count": 0,
        "pushed_at": RECENT_PUSH,
    }
    record.update(extra)
    return record


class TestMetadataRefresh(unittest.TestCase):
    """Offline tests for the metadata refresh (#24), with lookups by saved or curated id (#44)."""

    TOKEN_HEADERS = {"Authorization": "Bearer test-token"}

    def setUp(self):
        for patcher in (
            mock.patch.object(gm.time, "sleep", lambda *_: None),
            # Any real network call is a test failure.
            mock.patch.object(gm.requests, "get", side_effect=UnexpectedCall("unexpected HTTP GET")),
            mock.patch.object(gm.requests, "post", side_effect=UnexpectedCall("unexpected HTTP POST")),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def refresh(self, records, table, headers=None, status=200, extra_names=(), curated_ids=None):
        fake = FakeGraphQL(table, status=status)
        with mock.patch.object(gm.requests, "post", fake):
            kept, renamed = gm.refresh_github_records(records, self.TOKEN_HEADERS if headers is None else headers,
                                                      extra_names, curated_ids)
        return kept, renamed, fake

    def test_refresh_updates_stale_metadata_and_follows_renames(self):
        record = saved_record("old-owner/engine", _cached=True)
        kept, renamed, _ = self.refresh([record], {"old-owner/engine": gql_node(101, "new-owner/engine", 900, 120)})
        self.assertEqual(renamed, {"old-owner/engine": "new-owner/engine"})
        repo = kept[0]
        self.assertEqual(repo["full_name"], "new-owner/engine")
        self.assertEqual(repo["html_url"], "https://github.com/new-owner/engine")
        self.assertEqual(repo["id"], 101)
        self.assertEqual((repo["stars"], repo["stargazers_count"]), (900, 900))
        self.assertEqual((repo["forks"], repo["forks_count"]), (120, 120))
        self.assertEqual(repo["license"], "MIT")
        self.assertNotIn("_cached", repo)

    def test_refresh_reads_topics(self):
        """Topics are asked for with the rest of a repo's metadata, and replace the saved ones (#51)."""
        self.assertIn("repositoryTopics(first: 20) { nodes { topic { name } } }", gm.GRAPHQL_REPO_FRAGMENT)
        record = saved_record("owner/engine", topics=["old-topic"])
        node = gql_node(101, "owner/engine", topics=("backtesting", "python"))
        kept, _, _ = self.refresh([record], {"owner/engine": node})
        self.assertEqual(kept[0]["topics"], ["backtesting", "python"])

    def test_refresh_drops_missing_repos_and_keeps_failed_lookups(self):
        paper = {"type": "paper", "full_name": "A paper", "html_url": "https://arxiv.org/abs/2401.00001"}
        records = [saved_record("gone/repo"), saved_record("blocked/repo", _cached=True), paper]
        with contextlib.redirect_stderr(io.StringIO()) as log:
            kept, _, _ = self.refresh(records, {"gone/repo": None, "blocked/repo": "ERROR"})
        self.assertEqual([r["full_name"] for r in kept], ["blocked/repo", "A paper"])
        self.assertTrue(kept[0]["_cached"], "a failed lookup must keep the saved record unchanged")
        self.assertIn("::warning::Metadata refresh failed for 1 of 2 repos", log.getvalue())

    def test_refresh_fails_when_every_lookup_fails(self):
        # A token or API problem must fail the run, not quietly keep stale data (#24).
        records = [saved_record("a/b", _cached=True), saved_record("c/d", _cached=True)]
        fake = FakeGraphQL({}, status=502)
        # Capture stderr: on GitHub Actions, the ::error:: line would show as an error on a passing run.
        with (
            mock.patch.object(gm.requests, "post", fake),
            contextlib.redirect_stderr(io.StringIO()) as log,
            self.assertRaises(RuntimeError),
        ):
            gm.refresh_github_records(records, self.TOKEN_HEADERS)
        self.assertEqual(fake.calls, 3, "the batch should be retried before giving up")
        self.assertIn("::error::GitHub metadata refresh failed for all 2 repos", log.getvalue())

    def test_refresh_fails_when_too_many_repos_come_back_not_found(self):
        # GitHub also answers NOT_FOUND for repos the token can't see. A flood of them must fail the
        # run instead of deleting the list, while a normal day's deletions are still dropped.
        names = [f"owner/repo{i:03d}" for i in range(120)]
        table = {name: gql_node(i + 1, name) for i, name in enumerate(names)}
        with contextlib.redirect_stderr(io.StringIO()):
            # 11 of 120 is within the limit (a tenth of the answered lookups), so those are dropped.
            kept, _, _ = self.refresh([saved_record(name) for name in names], {**table, **dict.fromkeys(names[:11])})
        self.assertEqual([r["full_name"] for r in kept], names[11:])
        with contextlib.redirect_stderr(io.StringIO()) as log, self.assertRaises(RuntimeError):
            self.refresh([saved_record(name) for name in names], {})  # every name comes back NOT_FOUND
        self.assertIn("::error::GitHub reported 120 of 120 answered lookups as not found", log.getvalue())
        # The log names the first 20, so a token problem can be told apart from real deletions.
        self.assertEqual(log.getvalue().count("  not found: "), 20)
        self.assertIn("  not found: owner/repo000\n", log.getvalue())
        self.assertIn("  ... and 100 more\n", log.getvalue())

    def test_refresh_fails_when_the_only_answered_batch_is_all_not_found(self):
        # Every batch but the first fails, and the first answers NOT_FOUND for all 50 of its repos. The limit
        # counts answered lookups, so the run still fails; a tenth of all 550 names (55) would let it through.
        names = [f"owner/repo{i:03d}" for i in range(11 * gm.GRAPHQL_BATCH_SIZE)]
        with contextlib.redirect_stderr(io.StringIO()) as log, self.assertRaises(RuntimeError):
            self.refresh([saved_record(name) for name in names], {}, status=[200, 502])
        self.assertIn(f"::error::GitHub reported {gm.GRAPHQL_BATCH_SIZE} of {gm.GRAPHQL_BATCH_SIZE} answered lookups",
                      log.getvalue())

    def test_refresh_keeps_saved_data_for_a_failed_batch(self):
        # The first batch fails after its retries and the second succeeds: only the failed batch keeps
        # its saved data, the run goes on, and the warning counts the failed lookups.
        names = [f"owner/repo{i:02d}" for i in range(gm.GRAPHQL_BATCH_SIZE + 5)]
        table = {name: gql_node(i + 1, name) for i, name in enumerate(names)}
        records = [saved_record(name, _cached=True) for name in names]
        with contextlib.redirect_stderr(io.StringIO()) as log:
            kept, _, fake = self.refresh(records, table, status=[502, 502, 502, 200])
        self.assertEqual(fake.calls, 4)
        self.assertEqual([r["full_name"] for r in kept if r.get("_cached")], names[:gm.GRAPHQL_BATCH_SIZE])
        self.assertEqual([r["id"] for r in kept if not r.get("_cached")],
                         list(range(gm.GRAPHQL_BATCH_SIZE + 1, len(names) + 1)))
        self.assertIn(f"::warning::Metadata refresh failed for {gm.GRAPHQL_BATCH_SIZE} of {len(names)} repos",
                      log.getvalue())

    def refresh_with_ids(self, records, table, answers, extra_names=(), curated_ids=None):
        """Refresh `records` while GraphQL answers from `table`, and lookups by id from `answers` (see FakeRestById).
        `extra_names` and `curated_ids` are the curated names and ids passed to the refresh.

        Returns the records kept, the renames, the ids looked up, and the stderr log.
        """
        by_id = FakeRestById(answers)
        with mock.patch.object(gm.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
            kept, renamed, _ = self.refresh(records, table, extra_names=extra_names, curated_ids=curated_ids)
        return kept, renamed, by_id.ids, log.getvalue()

    def test_refresh_follows_the_saved_id_when_another_repo_has_the_name(self):
        """A repo renamed after it was saved, whose old name another repo now has, is found by its id. The old name
        isn't reported as renamed: it's the other repo's now. No other repo is looked up by id: not one found under
        its saved id, saved without one, not found, or whose lookup failed (#44)."""
        records = [
            saved_record("Foo/Bar", id=1, description="Saved description"),  # GitHub's answers are keyed lower-case
            saved_record("owner/same", id=3),
            saved_record("owner/no-id"),  # saved before ids were: it can't be checked, and gets one
            saved_record("gone/repo", id=5),
            saved_record("blocked/repo", id=6),
        ]
        table = {
            "foo/bar": gql_node(2, "foo/bar", description="Another repo, created under the old name"),
            "owner/same": gql_node(3, "owner/same"),
            "owner/no-id": gql_node(4, "owner/no-id"),
            "gone/repo": None,
            "blocked/repo": "ERROR",
        }
        moved = rest_repo(1, "foo/bar-legacy", stars=900, description="The saved repo, renamed")
        kept, renamed, ids, log = self.refresh_with_ids(records, table, {1: moved})
        self.assertEqual(ids, [1])
        self.assertEqual(renamed, {})
        self.assertEqual([(r["full_name"], r["id"]) for r in kept],
                         [("foo/bar-legacy", 1), ("owner/same", 3), ("owner/no-id", 4), ("blocked/repo", 6)])
        self.assertEqual((kept[0]["html_url"], kept[0]["stars"], kept[0]["description"]),
                         ("https://github.com/foo/bar-legacy", 900, "The saved repo, renamed"))
        self.assertIn("reused name: foo/bar is now repo id 2, not the saved id 1", log)

    def test_a_repo_looked_up_by_id_gets_the_fields_of_one_looked_up_by_name(self):
        """GitHub's REST answer for a repo makes the same record as its GraphQL answer (#44)."""
        node = gql_node(1, "foo/bar", stars=900, forks=120, archived=True, topics=("backtesting", "python"))
        node["isFork"] = True
        rest = rest_repo(1, "foo/bar", stars=900, forks=120, topics=("backtesting", "python"))
        rest.update(archived=True, fork=True)
        self.assertEqual(gm.rest_repo_to_record(rest), gm.graphql_repo_to_record(node))

    def test_refresh_drops_a_saved_repo_that_is_gone_when_another_has_its_name(self):
        """No repo has the saved id any more (deleted, maybe then created again): the record is dropped (#44)."""
        records = [saved_record("foo/bar", id=1), saved_record("owner/same", id=3)]
        table = {"foo/bar": gql_node(2, "foo/bar"), "owner/same": gql_node(3, "owner/same")}
        kept, renamed, ids, log = self.refresh_with_ids(records, table, {1: 404})
        self.assertEqual(([r["full_name"] for r in kept], renamed, ids), (["owner/same"], {}, [1]))
        self.assertIn("  not found: foo/bar\n", log)

    def test_refresh_keeps_saved_data_when_the_lookup_by_id_fails(self):
        """If the saved repo can't be looked up by id, the record is kept as saved, as for any failed lookup, and
        marked: its name is another repo's now (#44)."""
        for failure in (500, gm.requests.ConnectionError("connection reset")):
            with self.subTest(failure=failure):
                records = [saved_record("foo/bar", id=1, _cached=True), saved_record("owner/same", id=3)]
                table = {
                    # The other repo under the name has moved since: that isn't a rename of the saved repo.
                    "foo/bar": gql_node(2, "new-owner/bar", description="Another repo"),
                    "owner/same": gql_node(3, "owner/same"),
                }
                kept, renamed, ids, log = self.refresh_with_ids(records, table, {1: failure})
                self.assertEqual((renamed, ids), ({}, [1]))
                self.assertEqual((kept[0]["full_name"], kept[0]["id"]), ("foo/bar", 1))
                self.assertTrue(kept[0]["_cached"], "a failed lookup must keep the saved record unchanged")
                self.assertEqual([r.get("_name_reused") for r in kept], [True, None])
                self.assertIn("lookup by id failed for foo/bar (id 1)", log)
                self.assertIn("::warning::Metadata refresh failed for 1 of 2 repos", log)

    def test_each_of_two_records_under_a_name_gets_its_own_repos_answer(self):
        """The saved data can hold two records under one name: the repo that has the name now, and another repo that
        had it, which update_readme.py keeps for a later lookup. Whichever is saved first, and whichever id is smaller,
        the name's answer updates the record of the repo found under it, and the other repo is looked up by its id for
        its own record, so neither record takes the other's data. That isn't a rename of the name, which is still the
        first repo's. If GitHub has no repo with that id, its record is dropped; if the lookup fails, its record keeps
        its saved data and is marked, as its name is another repo's now. The log counts that lookup (#44)."""
        for (found, other), first, (case, answer, rows, line, counts) in itertools.product(
            ((1, 9), (9, 1)), ("found", "other"),
            (("is found", "moved", [("a/new", "found", None, None, 300), ("x/moved", "other", None, None, 400)],
              "reused name: a/new is now repo id {found}, not the saved id {other}; looking the saved repo up by id",
              "Refreshed 3 repos: 0 renamed, 0 not found, 0 lookups failed"),
             ("is gone", 404, [("a/new", "found", None, None, 300)], "  not found: repo id {other}, saved as a/new\n",
              "Refreshed 2 repos: 0 renamed, 1 not found, 0 lookups failed"),
             ("fails", 500, [("a/new", "found", None, None, 300), ("a/new", "other", True, True, 50)],
              "lookup by id failed for a/new (id {other})", "Refreshed 2 repos: 0 renamed, 0 not found, 1 lookups "
              "failed (saved data kept).\n::warning::Metadata refresh failed for 1 of 3 repos")),
        ):
            ids_of = {"found": found, "other": other}
            with self.subTest(found_id=found, saved_first=first, lookup_by_id=case):
                table = {"a/new": gql_node(found, "a/new", stars=300), "owner/same": gql_node(3, "owner/same")}
                records = [saved_record("a/new", id=ids_of[first], _cached=True),
                           saved_record("a/new", id=ids_of["other" if first == "found" else "found"], _cached=True),
                           saved_record("owner/same", id=3)]
                answer = rest_repo(other, "x/moved", stars=400) if answer == "moved" else answer
                kept, renamed, ids, log = self.refresh_with_ids(records, table, {other: answer})
                self.assertEqual((renamed, ids), ({}, [other]))
                self.assertEqual(sorted((r["full_name"], r["id"], r.get("_cached"), r.get("_name_reused"), r["stars"])
                                        for r in kept),
                                 sorted([(name, ids_of[which], *rest) for name, which, *rest in rows]
                                        + [("owner/same", 3, None, None, 100)]))
                self.assertIn(line.format(found=found, other=other), log)
                self.assertIn(counts, log)
                self.assertNotIn("  not found: a/new", log)

    def test_each_of_two_records_under_a_name_both_repos_left_gets_its_own_repos_answer(self):
        """Neither of two records under a name need be the repo's that has it now: both repos can have left it. The
        name's answer is checked against one of them, and when that repo's lookup by id fails, the other repo is still
        looked up by its own id. Its record isn't left with its saved data under a name whose link opens the third
        repo, where it could take the first record's place under the same URL (#44)."""
        for order in ((1, 2), (2, 1)):
            with self.subTest(saved_order=order):
                records = [saved_record("n/name", id=repo_id, _cached=True) for repo_id in order]
                records.append(saved_record("o/same", id=3))
                table = {"n/name": gql_node(5, "n/name", description="Another repo"), "o/same": gql_node(3, "o/same")}
                kept, renamed, ids, log = self.refresh_with_ids(records, table, {1: 500, 2: rest_repo(2, "b/moved")})
                self.assertEqual((renamed, sorted(ids)), ({}, [1, 2]))
                self.assertEqual(sorted((r["full_name"], r["id"], bool(r.get("_cached")), r.get("_name_reused"))
                                        for r in kept),
                                 [("b/moved", 2, False, None), ("n/name", 1, True, True), ("o/same", 3, False, None)])
                self.assertIn("reused name: n/name is now repo id 5, not the saved id 2; looking the saved repo up by "
                              "id", log)
                self.assertIn("::warning::Metadata refresh failed for 1 of 3 repos", log)

    def test_a_record_kept_for_another_lookup_is_looked_up_by_its_id_when_no_repo_has_its_name(self):
        """A record update_readme.py kept for another lookup ("saved_under_taken_name") is saved under the name of
        another repo, which can be deleted or made private since: then GitHub has no repo under the name. The kept
        record's repo may have moved, so it's looked up by its id, whether or not the other repo's record is saved
        under the name too, and listed under its new name. An ordinary record under the name, not kept so, isn't: its
        repo is gone. If GitHub has no repo with the id either, the kept record is dropped; if the lookup fails, it
        keeps its saved data and its mark, so update_readme.py keeps it again (#44)."""
        kept_record = saved_record("a/new", id=9, _cached=True, saved_under_taken_name=True)
        for (case, answer, rows), beside in itertools.product(
            (("is found", rest_repo(9, "x/moved", stars=400), [("x/moved", 9, False, None, None)]),
             ("is gone", 404, []),
             ("fails", 500, [("a/new", 9, True, True, None)])),
            ((), (saved_record("a/new", id=1, _cached=True),)),
        ):
            with self.subTest(lookup_by_id=case, other_repos_record_saved=bool(beside)):
                records = [dict(kept_record), *(dict(r) for r in beside), saved_record("owner/same", id=3)]
                table = {"a/new": None, "owner/same": gql_node(3, "owner/same")}
                kept, renamed, ids, log = self.refresh_with_ids(records, table, {9: answer})
                self.assertEqual((renamed, ids), ({}, [9]))
                self.assertEqual(sorted((r["full_name"], r["id"], bool(r.get("_cached")),
                                         r.get("saved_under_taken_name"), r.get("_name_reused"))
                                        for r in kept if r["id"] != 3), rows)
                self.assertIn("not found: a/new, where repo id 9 was kept for another lookup; looking it up by id", log)

    def test_a_kept_record_whose_names_lookup_fails_is_looked_up_by_its_id(self):
        """The lookup of a kept record's name can fail, or the run can have no token, which GitHub's lookups by name
        need, not its lookups by id. The record's repo is looked up by its id then, and found under its new name, or
        under the very name the record has. An ordinary record beside it isn't looked up by its id (#44)."""
        for run, (case, answer, rows) in itertools.product(("the lookup of a/new fails", "no token"), (
            ("is found under a new name", rest_repo(9, "x/moved", stars=400), [("x/moved", 9, 400, None)]),
            ("has the name itself", rest_repo(9, "a/new", stars=400), [("a/new", 9, 400, None)]),
            ("is gone", 404, []),
            ("fails", 500, [("a/new", 9, 50, True)]),
        )):
            with self.subTest(run=run, lookup_by_id=case):
                records = [saved_record("a/new", id=9, _cached=True, saved_under_taken_name=True),
                           saved_record("a/new", id=1, _cached=True), saved_record("o/same", id=3, _cached=True)]
                by_id = FakeRestById({9: answer})
                with mock.patch.object(gm.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
                    kept, renamed, _ = self.refresh(
                        records, {"a/new": "ERROR", "o/same": gql_node(3, "o/same")},
                        headers={} if run == "no token" else None)
                self.assertEqual((renamed, by_id.ids), ({}, [9]))
                self.assertEqual([(r["full_name"], r["id"], r["stars"], r.get("saved_under_taken_name"))
                                  for r in kept if r["id"] == 9], rows)
                self.assertTrue(all(r.get("_cached") is None for r in kept if r["id"] == 9 and rows[0][3] is None))
                self.assertEqual([(r["full_name"], r["id"], r["_cached"]) for r in kept if r["id"] == 1],
                                 [("a/new", 1, True)])
                self.assertIn("lookup failed: a/new, where repo id 9 was kept for another lookup; looking it up by id"
                              if run != "no token" else "a/new, repo id 9, was kept for another lookup; looking it up "
                              "by id", log.getvalue())

    def test_two_records_of_a_repo_under_names_other_repos_have_share_one_lookup_by_id(self):
        """Two records of one repo, each under a name another repo has now, are looked up by the repo's id once. Both
        take the answer, or, if the lookup fails, keep their saved data, which counts as one failed lookup (#44)."""
        for case, answer, rows, failed in (
            ("finds the repo", rest_repo(9, "x/moved", stars=400), [("x/moved", 400), ("x/moved", 400)], 0),
            ("fails", 500, [("a/n1", 50), ("a/n2", 50)], 1),
        ):
            with self.subTest(lookup_by_id=case):
                records = [saved_record(name, id=repo_id, _cached=True)
                           for name, repo_id in (("a/n1", 9), ("a/n2", 9), ("a/n1", 7), ("a/n2", 8))]
                table = {"a/n1": gql_node(7, "a/n1"), "a/n2": gql_node(8, "a/n2")}
                kept, _, ids, log = self.refresh_with_ids(records, table, {9: answer})
                self.assertEqual(ids, [9])
                self.assertEqual([(r["full_name"], r["stars"]) for r in kept if r["id"] == 9], rows)
                self.assertIn(f", {failed} lookups failed (saved data kept).\n", log)

    def test_a_kept_record_whose_repo_the_refresh_followed_is_looked_up_by_its_id_once(self):
        """GitHub answers a kept record's name with another repo, and has no repo with the record's id any more: the
        refresh follows the id, once, and drops the record. It isn't looked up again as if GitHub had no repo under the
        name, counted twice, or kept when a second lookup fails (#44)."""
        records = [saved_record("a/newer", id=1, _cached=True), saved_record("o/same", id=3, _cached=True),
                   saved_record("a/new", id=9, _cached=True, saved_under_taken_name=True)]
        table = {"a/newer": gql_node(1, "a/newer"), "a/new": gql_node(1, "a/newer"), "o/same": gql_node(3, "o/same")}
        kept, _, ids, log = self.refresh_with_ids(records, table, {9: (404, 500)})
        self.assertEqual(ids, [9])
        self.assertEqual([(r["full_name"], r["id"]) for r in kept], [("a/newer", 1), ("o/same", 3)])
        self.assertIn("1 not found, 0 lookups failed (saved data kept).\n", log)
        self.assertNotIn("::warning::Metadata refresh failed", log)
        self.assertNotIn("was kept for another lookup", log)

    def test_the_warning_counts_only_the_lookups_whose_records_kept_their_saved_data(self):
        """The refresh warns when lookups fail, as their records keep their saved data. Not for a failed lookup whose
        record took a curated name's answer instead, as a record of the curated repo does: it kept no saved data. That
        holds for the lookup of the record's name, and for its lookup by id, as for a record saved under a name beside
        the record of the repo found under it. Nor for the failed lookup of a curated name no record has any more, when
        its repo's record, under the repo's new name, was refreshed. A record saved without an id under the name keeps
        its saved data, so the name's failed lookup counts, and so does that of a curated repo no record of which took
        an answer. A record looked up by its id counts by that lookup alone (#44)."""
        curated = gql_node(1, "zz/tool", stars=500)
        mine = saved_record("zz/tool", id=1, _cached=True, stars=10, stargazers_count=10)
        failing = {"aa/tool": curated, "zz/tool": "ERROR", "owner/gone": "ERROR"}
        for case, records, table, answers, line in (
            ("only the curated repo's record", [mine], failing, {},
             "Refreshed 1 repos: 1 renamed, 0 not found, 0 lookups failed (saved data kept).\n"),
            ("and another record whose lookup fails", [mine, saved_record("owner/gone", id=4, _cached=True)], failing,
             {}, "Refreshed 1 repos: 1 renamed, 0 not found, 1 lookups failed (saved data kept).\n"
             "::warning::Metadata refresh failed for 1 of 3 repos"),
            ("and a record saved under its name without an id", [mine, saved_record("zz/tool", _cached=True)],
             failing, {}, "Refreshed 1 repos: 1 renamed, 0 not found, 1 lookups failed (saved data kept).\n"
             "::warning::Metadata refresh failed for 1 of 2 repos"),
            ("beside the record of the repo found under its name, and its lookup by id fails",
             [saved_record("zz/tool", id=2, _cached=True), mine],
             {"aa/tool": curated, "zz/tool": gql_node(2, "zz/tool", stars=7)}, {1: 500},
             "Refreshed 2 repos: 1 renamed, 0 not found, 0 lookups failed (saved data kept).\n"),
        ):
            with self.subTest(saved=case):
                kept, renamed, ids, log = self.refresh_with_ids([dict(r) for r in records], table, answers,
                                                                extra_names=["aa/tool"], curated_ids={"aa/tool": 1})
                self.assertEqual(renamed, {"aa/tool": "zz/tool"})
                self.assertEqual([(r["full_name"], r["stars"], bool(r.get("_cached")))
                                  for r in kept if r.get("id") == 1],
                                 [("zz/tool", 500, False)])
                self.assertEqual(ids, list(answers))
                self.assertIn(line, log)
                if "::warning::" not in line:
                    self.assertNotIn("::warning::", log)

    def test_a_failed_lookup_of_a_curated_name_counts_only_if_its_repo_went_without_an_answer(self):
        """A renamed curated repo's entry can keep the old name, which no record of the repo is saved under. If that
        name's lookup fails, or its follow by the curated id does, and the repo's record, under its new name, is
        refreshed, no saved data was kept for the name. Another repo's kept record under the name is looked up by its
        id: that lookup counts if it fails, and the name doesn't count again (#44)."""
        curated_record = saved_record("a/new", id=1, _cached=True)
        same = saved_record("o/same", id=3, _cached=True)
        other = saved_record("a/old", id=9, _cached=True, saved_under_taken_name=True)
        answered = {"a/new": gql_node(1, "a/new"), "o/same": gql_node(3, "o/same")}
        taken = dict(answered, **{"a/old": gql_node(7, "a/old")})
        failed_name = dict(answered, **{"a/old": "ERROR"})
        moved = rest_repo(9, "x/moved")
        also_new = dict(answered, **{"a/new": "ERROR", "a/old": gql_node(1, "a/new")})
        for case, records, table, answers, ids_curated, failed, *extra in (
            ("the old name's lookup fails", [curated_record, same], failed_name, {}, {"a/old": 1}, 0),
            ("and a kept record under it is found by its id", [curated_record, same, other], failed_name, {9: moved},
             {"a/old": 1}, 0),
            ("and the kept record's lookup by its id fails", [curated_record, same, other], failed_name, {9: 500},
             {"a/old": 1}, 1),
            ("the follow fails, and a kept record under the name is found by its id", [curated_record, same, other],
             taken, {1: 500, 9: moved}, {"a/old": 1}, 0),
            ("the follow and the kept record's lookup by its id fail", [curated_record, same, other], taken,
             {1: 500, 9: 500}, {"a/old": 1}, 1),
            ("no record of the curated repo is saved", [same], failed_name, {}, {"a/old": 1}, 1),
            ("the name is curated without an id", [curated_record, same], failed_name, {}, {}, 1),
            ("the repo's record isn't refreshed either", [curated_record, same],
             dict(failed_name, **{"a/new": "ERROR"}), {}, {"a/old": 1}, 2),
            ("the new name is curated too, without an id, and its record took the old name's answer",
             [curated_record, same], also_new, {}, {"a/old": 1}, 0, "a/new"),
        ):
            with self.subTest(case):
                _, _, ids, log = self.refresh_with_ids([dict(r) for r in records], table, answers,
                                                       extra_names=["a/old", *extra], curated_ids=ids_curated)
                self.assertEqual(sorted(ids), sorted(answers))
                self.assertIn(f", {failed} lookups failed (saved data kept).\n", log)
                if failed:
                    self.assertIn(f"::warning::Metadata refresh failed for {failed} of ", log)
                else:
                    self.assertNotIn("::warning::Metadata refresh failed", log)

    def test_refresh_follows_a_curated_id_when_another_repo_has_the_curated_name(self):
        """A curated name is checked against the id curated for it on every run, so its repo is found when no saved
        record has the name any more, as after the run that moved the record to the repo's new name. A curated name
        found under its curated id, or curated without one, isn't looked up by id (#44)."""
        records = [saved_record("foo/bar-legacy", id=1), saved_record("owner/same", id=3)]
        table = {
            "foo/bar": gql_node(2, "foo/bar", description="Another repo, created under the old name"),
            "foo/bar-legacy": gql_node(1, "foo/bar-legacy"),
            "owner/same": gql_node(3, "owner/same"),
            "owner/no-id": gql_node(4, "owner/no-id"),
        }
        kept, renamed, ids, log = self.refresh_with_ids(
            records, table, {1: rest_repo(1, "foo/bar-legacy")},
            extra_names=["Foo/Bar", "owner/same", "owner/no-id"], curated_ids={"foo/bar": 1, "owner/same": 3})
        self.assertEqual(ids, [1])
        self.assertEqual(renamed, {"foo/bar": "foo/bar-legacy"})
        self.assertEqual([(r["full_name"], r["id"]) for r in kept], [("foo/bar-legacy", 1), ("owner/same", 3)])
        self.assertIn("reused name: foo/bar is now repo id 2, not the curated id 1", log)
        self.assertIn("::warning::Curated name foo/bar now belongs to repo id 2, not its curated id 1, so the entry "
                      "follows repo 1, now named foo/bar-legacy.", log)

    def test_refresh_follows_a_curated_id_when_no_repo_has_the_curated_name(self):
        """GitHub can have no repo under a curated name, as when the repo that took it from the curated repo was deleted
        since. The curated repo is found by its curated id then, though no record of it is saved, and the run warns
        that the entry has an old name. It isn't looked up if the refresh found it under another name, or for a name
        curated without an id. If GitHub has no repo with the id either, a record saved under the name is dropped; if
        the lookup fails, it keeps its saved data, which counts as a failed lookup. Another repo's record under the
        name is dropped, whatever that lookup finds: it doesn't take the curated repo's data (#44)."""
        moved = rest_repo(1, "a/new", description=None)
        same = saved_record("o/same", id=3, _cached=True)
        base = {"o/same": gql_node(3, "o/same"), "a/old": None}
        saved = [("a/new", 1, False, "Saved description")]
        for case, records, table, answers, ids, rows, failed, warned in (
            ("nothing is saved, and the id finds the repo", [], {}, {1: moved}, [1], [("a/new", 1, False, None)], 0,
             True),
            ("its record is saved under the curated name", [("a/old", 1)], {}, {1: moved}, [1], saved, 0, True),
            ("its record is saved under a name whose lookup fails", [("a/mid", 1)], {"a/mid": "ERROR"}, {1: moved}, [1],
             saved, 0, True),
            ("the refresh finds it under the name it's saved under", [("a/new", 1)],
             {"a/new": gql_node(1, "a/new", description=None)}, {}, [], saved, 0, True),
            ("it has the curated name after all", [("a/old", 1)], {}, {1: rest_repo(1, "A/Old", description=None)}, [1],
             [("A/Old", 1, False, "Saved description")], 0, False),
            ("another repo's record is saved under the curated name", [("a/old", 9)], {}, {1: moved}, [1],
             [("a/new", 1, False, None)], 0, True),
            ("no repo has the id", [("a/old", 1), ("a/old", 9)], {}, {1: 404}, [1], [], 0, False),
            ("the lookup by id fails", [("a/old", 1)], {}, {1: 500}, [1], [("a/old", 1, True, "Saved description")], 1,
             False),
        ):
            with self.subTest(case):
                records = [saved_record(name, id=repo_id, _cached=True, description="Saved description")
                           for name, repo_id in records] + [dict(same)]
                kept, renamed, looked_up, log = self.refresh_with_ids(
                    records, dict(base, **table), answers, extra_names=["a/old", "no/id"], curated_ids={"a/old": 1})
                self.assertEqual(looked_up, ids)
                self.assertEqual([(r["full_name"], r["id"], bool(r.get("_cached")), r["description"])
                                  for r in kept if r["id"] != 3], rows)
                self.assertEqual(renamed, {"a/old": "a/new"} if warned else {})
                self.assertEqual([line.split(" If that's")[0] for line in log.splitlines()
                                  if line.startswith("::warning::GitHub has no repo")],
                                 ["::warning::GitHub has no repo under the curated name a/old any more, so the entry "
                                  "follows its curated id to repo 1, now named a/new."] if warned else [])
                gone = ["a/old"] if answers.get(1) == 404 else []
                self.assertIn(f", {len(gone) + 1} not found, {failed} lookups failed (saved data kept).\n", log)
                self.assertEqual(re.findall(r"^  not found: (\S+)$", log, re.M), gone + ["no/id"])

    def test_a_curated_repos_own_kept_record_under_a_name_no_repo_has_is_looked_up_once(self):
        """A record kept for another lookup can be the curated repo's own by now, under its curated name. When no repo
        has the name, the lookup by the curated id is the record's too: it isn't looked up twice. A kept record of
        another repo under the name is looked up by its own id (#44)."""
        for case, mine, rows in (("finds the repo", rest_repo(1, "a/new"), [("a/new", 1, None), ("x/moved", 9, None)]),
                                 ("finds no repo", 404, [("x/moved", 9, None)]),
                                 ("fails", 500, [("a/old", 1, True), ("x/moved", 9, None)])):
            with self.subTest(lookup_by_curated_id=case):
                records = [saved_record("a/old", id=repo_id, _cached=True, saved_under_taken_name=True)
                           for repo_id in (1, 9)] + [saved_record("o/same", id=3, _cached=True)]
                kept, _, ids, _ = self.refresh_with_ids(
                    records, {"a/old": None, "o/same": gql_node(3, "o/same")}, {1: mine, 9: rest_repo(9, "x/moved")},
                    extra_names=["a/old"], curated_ids={"a/old": 1})
                self.assertEqual(ids, [1, 9])
                self.assertEqual([(r["full_name"], r["id"], r.get("saved_under_taken_name")) for r in kept
                                  if r["id"] != 3], rows)

    def test_a_curated_repos_record_is_dropped_when_github_has_no_repo_with_its_curated_id(self):
        """The lookup of a curated repo by its id can find that GitHub has no repo with it, when none has its entry's
        name, or another repo does. Its saved record is dropped then under any name, also one whose own lookup failed,
        or that another repo has now. The record stays if the lookup of its name finds the repo after all, or if the
        lookup by id fails. Another repo's record under the name stays too (#44)."""
        same = saved_record("o/same", id=3, _cached=True)
        no_repo, other = {"a/old": None}, {"a/old": gql_node(5, "a/old")}
        gone, kept_too = "  not found: repo id 1, saved as a/new\n", [("a/new", 9, True)]
        for case, table, answer, saved, rows, logged, counts in (
            ("no repo has the entry's name", dict(no_repo, **{"a/new": "ERROR"}), 404, [1], [], True, (1, 0)),
            ("another repo has the entry's name", dict(other, **{"a/new": "ERROR"}), 404, [1], [], True, (1, 0)),
            # The log names a/new among the names not found, so it doesn't name the id too.
            ("no repo has the record's name either", dict(no_repo, **{"a/new": None}), 404, [1], [], False, (2, 0)),
            # The refresh looks id 1 up for the record's name first, then for the entry's.
            ("another repo has the record's name too", dict(other, **{"a/new": gql_node(7, "a/new")}), (500, 404), [1],
             [], True, (1, 0)),
            ("another repo's record is saved under the name", dict(no_repo, **{"a/new": "ERROR"}), 404, [1, 9],
             kept_too, True, (1, 1)),
            ("the name's lookup finds the repo after all", dict(other, **{"a/new": gql_node(1, "a/new")}), 404, [1],
             [("a/new", 1, False)], False, (1, 0)),
            ("the lookup by id fails", dict(no_repo, **{"a/new": "ERROR"}), 500, [1], [("a/new", 1, True)], False,
             (0, 2)),
        ):
            with self.subTest(case):
                records = [saved_record("a/new", id=repo_id, _cached=True) for repo_id in saved] + [dict(same)]
                kept, _, ids, log = self.refresh_with_ids(
                    records, dict(table, **{"o/same": gql_node(3, "o/same")}), {1: answer}, extra_names=["a/old"],
                    curated_ids={"a/old": 1})
                self.assertEqual(ids, [1] * (len(answer) if isinstance(answer, tuple) else 1))
                self.assertEqual([(r["full_name"], r["id"], bool(r.get("_cached"))) for r in kept if r["id"] != 3],
                                 rows)
                self.assertEqual(gone in log, logged)
                self.assertIn(", {} not found, {} lookups failed (saved data kept).\n".format(*counts), log)

    def test_no_curated_repo_is_looked_up_by_its_id_when_too_many_names_are_not_found(self):
        """A token that sees no repos gets NOT_FOUND for every name. The run stops before it looks each curated repo up
        by its id (#44)."""
        names = [f"owner/repo{i}" for i in range(20)]
        by_id = FakeRestById({})
        with (
            mock.patch.object(gm.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()),
            self.assertRaisesRegex(RuntimeError, "reported 20 of 20 answered lookups as not found"),
        ):
            self.refresh([saved_record(name, id=i + 1) for i, name in enumerate(names)], {}, extra_names=names,
                         curated_ids={name: i + 1 for i, name in enumerate(names)})
        self.assertEqual(by_id.ids, [])

    def test_a_curated_id_wins_over_a_saved_one_for_the_same_name(self):
        """A record saved under a curated name with another repo's id, as one saved before the id was curated could
        be, gives way to the curated repo, found by its id: the curated id says which repo the name means. The curated
        repo is looked up once, also when its own record is saved under the name beside that one (#44)."""
        other_desc = "Another repo, created under the old name"
        table = {"foo/bar": gql_node(2, "foo/bar", description=other_desc)}
        moved = rest_repo(1, "foo/bar-legacy", description="The curated repo, renamed")
        for case, records in (
            ("another repo's record", [saved_record("foo/bar", id=2, description=other_desc)]),
            ("and the curated repo's record", [saved_record("foo/bar", id=2, description=other_desc),
                                               saved_record("foo/bar", id=1, description="The curated repo")]),
        ):
            with self.subTest(saved_under_the_name=case):
                kept, renamed, ids, _ = self.refresh_with_ids(records, table, {1: moved}, extra_names=["foo/bar"],
                                                              curated_ids={"foo/bar": 1})
                self.assertEqual((ids, renamed), ([1], {"foo/bar": "foo/bar-legacy"}))
                self.assertEqual({(r["full_name"], r["id"], r["description"]) for r in kept},
                                 {("foo/bar-legacy", 1, "The curated repo, renamed")})

    def test_a_curated_repo_the_refresh_finds_is_kept_when_no_record_of_it_is_saved(self):
        """A curated repo the refresh finds, under its curated name or by its curated id when another repo has the name
        now, is kept as a record of its own if no record of it is saved, under the name or another: the run can list
        it without looking it up again. Another repo's record under the name gets its own repo's answer. Each record of
        the curated repo, saved under any name, takes the answer, also when its own lookup fails (#44)."""
        mid = {"x/mid": gql_node(8, "x/mid", description="Another repo"), "c/gone": "ERROR"}
        taken = dict(mid, **{"c/old": gql_node(7, "c/old", description="A to-do list app"), "c/new": "ERROR"})
        mine = rest_repo(1, "c/new", stars=15)
        other = {9: rest_repo(9, "x/moved", stars=400)}
        for how, table, by_id, fails, failed_ids in (
            # The record's lookup by id comes first, and fails; the refresh's own lookup of the curated id works.
            ("by its curated id", taken, {1: mine}, {1: (500, mine)}, [1, 1]),
            ("under its curated name", dict(mid, **{"c/old": gql_node(1, "c/new", stars=15), "c/new": "ERROR"}), {},
             {1: 500}, [1]),
        ):
            for case, records, answers, expected, looked_up in (
                ("nothing is saved", [], by_id, [("c/new", 1, False)], sorted(by_id)),
                ("another repo's record is saved under the name", [saved_record("c/old", id=9, _cached=True)],
                 {**by_id, **other}, [("c/new", 1, False), ("x/moved", 9, False)], sorted({**by_id, **other})),
                ("the curated repo's record is saved under its new name", [saved_record("c/new", id=1, _cached=True)],
                 by_id, [("c/new", 1, False)], sorted(by_id)),
                ("the curated repo's record is saved under a name another repo has now, and its lookup by id fails",
                 [saved_record("x/mid", id=1, _cached=True, description="Saved description")], fails,
                 [("c/new", 1, False)], failed_ids),
                ("records of the curated repo are saved under its new name, and under a name whose lookup fails",
                 [saved_record("c/new", id=1, _cached=True), saved_record("c/gone", id=1, _cached=True)], by_id,
                 [("c/new", 1, False), ("c/new", 1, False)], sorted(by_id)),
            ):
                with self.subTest(how, saved=case):
                    kept, renamed, ids, _ = self.refresh_with_ids(records, table, answers, extra_names=["c/old"],
                                                                  curated_ids={"c/old": 1})
                    self.assertEqual(renamed, {"c/old": "c/new"})
                    self.assertEqual(sorted(ids), looked_up)
                    self.assertEqual(sorted((r["full_name"], r["id"], bool(r.get("_cached"))) for r in kept), expected)
                    self.assertEqual([r.get("type") for r in kept if not r.get("_cached")],
                                     ["github"] * sum(not cached for _, _, cached in expected))
                    self.assertEqual({r.get("_name_reused") for r in kept if r["id"] == 1}, {None})

    def test_a_stale_copy_of_a_curated_repos_record_takes_the_answer_for_its_curated_name(self):
        """A curated repo can have more than one saved record: one the refresh updates, and a copy under a name whose
        lookup fails. The copy takes the answer for the curated name too, so it doesn't keep stale data (#44)."""
        records = [saved_record("c/new", id=1, _cached=True),
                   saved_record("c/gone", id=1, _cached=True, description="Saved description")]
        table = {"c/old": gql_node(1, "c/new", stars=300), "c/new": gql_node(1, "c/new", stars=300), "c/gone": "ERROR"}
        kept, renamed, ids, _ = self.refresh_with_ids(records, table, {}, extra_names=["c/old"],
                                                      curated_ids={"c/old": 1})
        self.assertEqual((renamed, ids), ({"c/old": "c/new"}, []))
        self.assertEqual([(r["full_name"], r["id"], bool(r.get("_cached")), r["stars"]) for r in kept],
                         [("c/new", 1, False, 300), ("c/new", 1, False, 300)])

    def test_the_run_warns_when_it_follows_a_curated_id(self):
        """The run can't tell a curated repo renamed after another repo took its name from a mistyped curated id that
        is another repo's id: it follows both, to the repo with that id. So it warns, on every run until the entry is
        updated: with nothing saved under the curated name, the data test can't catch the mistyped id. A followed
        saved id needs no warning, since its record moves to the new name, and a curated id that no repo has gets
        none here, since the curated pass warns about that name. Of the names followed, only the curated one is
        reported as renamed: its section goes to the new name (#44)."""
        records = [saved_record("foo/bar", id=1)]
        table = {
            "owner/engine": gql_node(10, "owner/engine"),
            "owner/gone": gql_node(8, "owner/gone"),
            "foo/bar": gql_node(2, "foo/bar", description="Another repo, created under the old name"),
        }
        answers = {999: rest_repo(999, "someone/todo-app", stars=3, description="A to-do list app"), 7: 404,
                   1: rest_repo(1, "foo/bar-legacy")}
        _, renamed, ids, log = self.refresh_with_ids(
            records, table, answers, extra_names=["owner/engine", "owner/gone"],
            curated_ids={"owner/engine": 999, "owner/gone": 7})
        self.assertEqual(sorted(ids), [1, 7, 999])
        self.assertEqual(renamed, {"owner/engine": "someone/todo-app"})
        self.assertIn("reused name: owner/engine is now repo id 10, not the curated id 999", log)
        warnings = [line for line in log.splitlines() if line.startswith("::warning::")]
        self.assertEqual(warnings, [
            "::warning::Curated name owner/engine now belongs to repo id 10, not its curated id 999, so the entry "
            "follows repo 999, now named someone/todo-app. If that's the curated repo, update the entry's name in "
            "data/curated_mappings.json; if not, correct its id there."])

    def test_refresh_keeps_saved_description_when_github_has_none(self):
        records = [saved_record("a/blank", description="Hand-written summary"),
                   saved_record("a/changed", description="Old description")]
        kept, _, _ = self.refresh(records, {
            "a/blank": gql_node(1, "a/blank", description=None),
            "a/changed": gql_node(2, "a/changed", description="New description"),
        })
        self.assertEqual([r["description"] for r in kept], ["Hand-written summary", "New description"])

    def test_refresh_is_skipped_without_token(self):
        records = [saved_record("a/b")]
        kept, renamed, fake = self.refresh(records, {}, headers={})
        self.assertEqual(fake.calls, 0)
        self.assertEqual((kept, renamed), (records, {}))

    def test_refresh_batches_graphql_queries(self):
        names = [f"owner/repo{i}" for i in range(gm.GRAPHQL_BATCH_SIZE + 5)]
        table = {name: gql_node(i + 1, name) for i, name in enumerate(names)}
        kept, _, fake = self.refresh([saved_record(name) for name in names], table)
        self.assertEqual(fake.calls, 2)
        self.assertTrue(all(isinstance(r["id"], int) for r in kept))


def api_response(status, body=None, headers=None):
    """A requests.Response as the GitHub REST API sends it. Every real response carries a reset time."""
    response = gm.requests.Response()
    response.status_code = status
    response.headers.update({"x-ratelimit-remaining": "4941", "x-ratelimit-reset": str(int(time.time()) + 2835)})
    response.headers.update(headers or {})
    response._content = json.dumps({} if body is None else body).encode("utf-8")
    response.encoding = "utf-8"
    return response


class TestRequestJson(unittest.TestCase):
    """Offline tests for GitHub REST requests and rate limits (#29)."""

    URL = "https://api.github.com/repos/owner/repo"
    SECONDARY = {"message": "You have exceeded a secondary rate limit. Please wait a few minutes before you try again."}

    def setUp(self):
        self.sleeps = []
        for patcher in (
            mock.patch.object(gm.time, "sleep", self.sleeps.append),
            # Any real network call is a test failure.
            mock.patch.object(gm.requests, "get", side_effect=UnexpectedCall("unexpected HTTP GET")),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def request(self, *responses):
        """Call request_json while GitHub answers with `responses` in turn.

        Returns the JSON or the RuntimeError raised, the number of requests made, and the stderr log.
        """
        get = mock.Mock(side_effect=list(responses))
        with mock.patch.object(gm.requests, "get", get), contextlib.redirect_stderr(io.StringIO()) as log:
            try:
                result = gm.request_json(self.URL, {})
            except RuntimeError as exc:
                result = exc
        return result, get.call_count, log.getvalue()

    def test_403_that_is_not_a_rate_limit_fails_at_once(self):
        # GitHub sends a reset time with every response. Before #29, any 403 meant sleeping until that
        # time and asking again, without end, because the same request keeps getting the same 403.
        forbidden = api_response(403, {"message": "Must have push access to view repository collaborators."})
        result, calls, _ = self.request(forbidden)
        self.assertIsInstance(result, RuntimeError)
        self.assertIn("GitHub API error 403: ", str(result))
        self.assertIn("Must have push access", str(result))
        self.assertEqual((calls, self.sleeps), (1, []))

    def test_waits_for_the_reset_when_no_requests_remain(self):
        reset = str(int(time.time()) + 120)
        limited = api_response(403, {"message": "API rate limit exceeded for installation ID 1."},
                               {"x-ratelimit-remaining": "0", "x-ratelimit-reset": reset})
        result, calls, log = self.request(limited, api_response(200, {"full_name": "owner/repo"}))
        self.assertEqual((result, calls), ({"full_name": "owner/repo"}, 2))
        self.assertEqual(len(self.sleeps), 1)
        self.assertAlmostEqual(self.sleeps[0], 121, delta=2)
        self.assertIn(f"GitHub rate limit (403) on {self.URL}; retry 1 of 3 in", log)

    def test_a_reset_time_already_past_waits_one_second(self):
        # The local clock can run ahead of GitHub's, or the window can end while the response is on its way.
        # The wait must not go negative: time.sleep() raises ValueError for that, and the request would fail.
        reset = str(int(time.time()) - 30)
        limited = api_response(403, {"message": "API rate limit exceeded for installation ID 1."},
                               {"x-ratelimit-remaining": "0", "x-ratelimit-reset": reset})
        result, calls, _ = self.request(limited, api_response(200, {"ok": True}))
        self.assertEqual((result, calls, self.sleeps), ({"ok": True}, 2, [1.0]))

    def test_honors_retry_after(self):
        limited = api_response(403, self.SECONDARY, {"retry-after": "30"})
        result, calls, _ = self.request(limited, api_response(200, {"ok": True}))
        self.assertEqual((result, calls, self.sleeps), ({"ok": True}, 2, [31.0]))

    def test_retries_a_429(self):
        # Before #29, a 429 was a plain error, so callers skipped the repo for the day.
        too_many = api_response(429, {"message": "Too Many Requests"})
        result, calls, _ = self.request(too_many, api_response(200, {"ok": True}))
        self.assertEqual((result, calls, self.sleeps), ({"ok": True}, 2, [61.0]))

    def test_backs_off_on_a_secondary_rate_limit_and_gives_up(self):
        limited = api_response(403, self.SECONDARY)
        result, calls, _ = self.request(*[limited] * 10)
        self.assertIsInstance(result, RuntimeError)
        self.assertIn("secondary rate limit", str(result))
        self.assertEqual(calls, gm.REST_ATTEMPTS)
        self.assertEqual(self.sleeps, [61.0, 121.0, 241.0])

    def test_a_long_wait_is_capped(self):
        result, _, _ = self.request(api_response(429, {}, {"retry-after": "86400"}), api_response(200, {}))
        self.assertEqual((result, self.sleeps), ({}, [gm.MAX_RATE_LIMIT_WAIT + 1.0]))

    def test_other_errors_are_not_retried(self):
        result, calls, _ = self.request(api_response(404, {"message": "Not Found"}))
        self.assertIn("GitHub API error 404: ", str(result))
        self.assertEqual((calls, self.sleeps), (1, []))

    def test_fetch_repo_metadata_skips_a_repo_that_answers_403(self):
        blocked = api_response(403, {"message": "Repository access blocked"})
        with (
            mock.patch.object(gm.requests, "get", return_value=blocked),
            contextlib.redirect_stderr(io.StringIO()) as log,
        ):
            self.assertIsNone(gm.fetch_repo_metadata("owner", "repo", {}))
        self.assertIn("Failed metadata: owner/repo — GitHub API error 403", log.getvalue())
        self.assertEqual(self.sleeps, [])


if __name__ == "__main__":
    unittest.main()
