"""
GitHub metadata for update_readme.py: lookups of repositories with GitHub's REST and GraphQL APIs, the records
made from their answers, and the refresh of saved records (#45).

Each function that asks GitHub takes the request headers, which update_readme.github_headers() makes.
"""

from __future__ import annotations

import json
import re
import sys
import time
from collections.abc import Iterable, Mapping
from typing import Any

import requests

GITHUB_API = "https://api.github.com"
GITHUB_GRAPHQL_URL = f"{GITHUB_API}/graphql"
# Repositories looked up per GraphQL query, by the metadata refresh and the seed pass.
GRAPHQL_BATCH_SIZE = 50

GITHUB_FULL_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
# A repo has at most 20 topics, so the first 20 are all of them (#51).
GRAPHQL_REPO_FRAGMENT = """
fragment RepoFields on Repository {
  databaseId
  nameWithOwner
  url
  description
  stargazerCount
  forkCount
  pushedAt
  isArchived
  isFork
  primaryLanguage { name }
  licenseInfo { spdxId }
  repositoryTopics(first: 20) { nodes { topic { name } } }
}
"""


# Rate limits, as GitHub asks clients to handle them:
# https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api#handle-rate-limit-errors-appropriately
REST_ATTEMPTS = 4  # the first request, then up to three retries after a rate limit
MAX_RATE_LIMIT_WAIT = 3600.0  # seconds; a primary rate-limit window lasts an hour


def rate_limit_wait(response: requests.Response, attempt: int) -> float | None:
    """Seconds to wait before retrying a rate-limited response, or None if it isn't a rate limit.

    GitHub answers primary and secondary rate limits with 403 or 429. Use retry-after when it is sent;
    when no requests remain, wait for the reset time; otherwise wait a minute, doubling on each retry.
    Every response carries a reset time, so it alone doesn't mean a rate limit: a 403 for another
    reason, such as a blocked repo, would fail again however long the wait.
    """
    if response.status_code not in (403, 429):
        return None
    retry_after = response.headers.get("retry-after", "")
    if retry_after.isdigit():
        return float(retry_after)
    backoff = 60.0 * 2 ** attempt
    if response.headers.get("x-ratelimit-remaining") == "0":
        reset = response.headers.get("x-ratelimit-reset", "")
        return max(int(reset) - time.time(), 0.0) if reset.isdigit() else backoff
    if response.status_code == 429 or "secondary rate limit" in response.text.lower():
        return backoff
    return None


class GitHubAPIError(RuntimeError):
    """An error response from the GitHub REST API; `status` is its HTTP status code."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def request_json(url: str, headers: dict[str, str]) -> dict[str, Any]:
    """GET a GitHub REST API URL and return its JSON.

    Waits and retries while rate-limited, making at most REST_ATTEMPTS requests. Raises GitHubAPIError
    for any other error response, or when the rate limit lasts longer than that. Network errors and
    bodies that aren't JSON raise requests exceptions instead.
    """
    for attempt in range(REST_ATTEMPTS):
        response = requests.get(url, headers=headers, timeout=30)
        if response.status_code < 400:
            return response.json()
        wait = rate_limit_wait(response, attempt)
        if wait is None or attempt == REST_ATTEMPTS - 1:
            break
        wait = min(wait, MAX_RATE_LIMIT_WAIT)
        print(
            f"GitHub rate limit ({response.status_code}) on {url}; "
            f"retry {attempt + 1} of {REST_ATTEMPTS - 1} in {wait:.0f}s",
            file=sys.stderr,
        )
        time.sleep(wait + 1.0)
    raise GitHubAPIError(response.status_code, f"GitHub API error {response.status_code}: {response.text[:300]}")


def fetch_repo_metadata(owner: str, repo: str, headers: dict[str, str]) -> dict[str, Any] | None:
    url = f"{GITHUB_API}/repos/{owner}/{repo}"
    try:
        return request_json(url, headers)
    except Exception as exc:
        print(f"Failed metadata: {owner}/{repo} — {exc}", file=sys.stderr)
        return None


def is_github_record(repo: dict[str, Any]) -> bool:
    """True for GitHub repository records (saved candidates have no "type" field)."""
    return repo.get("type", "github") == "github" and "github.com/" in (repo.get("html_url") or "")


def star_count(repo: Mapping[str, Any]) -> int:
    """A record's stars: its stargazers_count, or failing that its "stars", which a curated entry can give instead.
    A record made from GitHub's answer has both."""
    return repo.get("stargazers_count") or repo.get("stars") or 0


def github_id_key(repo: dict[str, Any]) -> str | None:
    """Key for GitHub's numeric repository id, which survives renames and transfers."""
    repo_id = repo.get("id")
    if isinstance(repo_id, int) and not isinstance(repo_id, bool) and is_github_record(repo):
        return f"github-id:{repo_id}"
    return None


def graphql_repo_to_record(node: dict[str, Any]) -> dict[str, Any]:
    """Convert a GraphQL Repository node into the REST-style fields used by this script."""
    stars = node.get("stargazerCount") or 0
    forks = node.get("forkCount") or 0
    return {
        "id": node.get("databaseId"),
        "full_name": node.get("nameWithOwner"),
        "html_url": node.get("url"),
        "description": node.get("description"),
        "language": (node.get("primaryLanguage") or {}).get("name"),
        "license": (node.get("licenseInfo") or {}).get("spdxId"),
        # Set both spellings so a stale value can never shadow a fresh 0.
        "stargazers_count": stars,
        "stars": stars,
        "forks_count": forks,
        "forks": forks,
        "pushed_at": node.get("pushedAt"),
        "archived": bool(node.get("isArchived")),
        "fork": bool(node.get("isFork")),
        "topics": [
            topic["topic"]["name"]
            for topic in (node.get("repositoryTopics") or {}).get("nodes") or []
            if topic and topic.get("topic")
        ],
    }


def rest_repo_to_record(data: dict[str, Any]) -> dict[str, Any]:
    """Convert a REST repository object into the fields graphql_repo_to_record() gives."""
    stars = data.get("stargazers_count") or 0
    forks = data.get("forks_count") or 0
    return {
        "id": data.get("id"),
        "full_name": data.get("full_name"),
        "html_url": data.get("html_url"),
        "description": data.get("description"),
        "language": data.get("language"),
        "license": (data.get("license") or {}).get("spdx_id"),
        "stargazers_count": stars,
        "stars": stars,
        "forks_count": forks,
        "forks": forks,
        "pushed_at": data.get("pushed_at"),
        "archived": bool(data.get("archived")),
        "fork": bool(data.get("fork")),
        "topics": list(data.get("topics") or []),
    }


def post_graphql(query: str, headers: dict[str, str], attempts: int = 3) -> dict[str, Any]:
    """POST a GraphQL query, retrying briefly on server errors and on rate limits that say when to retry."""
    response = None
    for attempt in range(attempts):
        response = requests.post(GITHUB_GRAPHQL_URL, json={"query": query}, headers=headers, timeout=60)
        if response.status_code == 200:
            return response.json()
        retry_after = response.headers.get("retry-after", "")
        if response.status_code in (403, 429) and retry_after.isdigit():
            time.sleep(min(int(retry_after), 120) + 1.0)
            continue
        if response.status_code in (500, 502, 503, 504):
            time.sleep(5.0 * (attempt + 1))
            continue
        break
    raise RuntimeError(f"GitHub GraphQL error {response.status_code}: {response.text[:300]}")


def fetch_repos_graphql(full_names: list[str], headers: dict[str, str]) -> dict[str, dict[str, Any] | None]:
    """Fetch current metadata for many repositories with batched GraphQL queries.

    Returns {name.lower(): record} for repositories GitHub found (lookups follow renames and
    transfers) and {name.lower(): None} for those it reports as NOT_FOUND. Names whose lookup
    failed for any other reason are left out: the refresh keeps their saved data, and the seed
    pass skips them until the next run.
    """
    results: dict[str, dict[str, Any] | None] = {}
    names = sorted({name.strip().lower() for name in full_names if GITHUB_FULL_NAME_RE.match(name.strip())})
    for start in range(0, len(names), GRAPHQL_BATCH_SIZE):
        batch = names[start:start + GRAPHQL_BATCH_SIZE]
        fields = []
        for index, name in enumerate(batch):
            owner, repo = name.split("/", 1)
            fields.append(
                f"r{index}: repository(owner: {json.dumps(owner)}, name: {json.dumps(repo)}) {{ ...RepoFields }}"
            )
        query = "query {\n" + "\n".join(fields) + "\n}\n" + GRAPHQL_REPO_FRAGMENT
        try:
            payload = post_graphql(query, headers)
        except Exception as exc:
            print(f"GitHub lookup failed for a batch of {len(batch)} repos: {exc}", file=sys.stderr)
            continue
        data = payload.get("data") or {}
        not_found = {
            error["path"][0]
            for error in payload.get("errors") or []
            if error.get("type") == "NOT_FOUND" and error.get("path")
        }
        for index, name in enumerate(batch):
            alias = f"r{index}"
            node = data.get(alias)
            if node:
                results[name] = graphql_repo_to_record(node)
            elif alias in not_found:
                results[name] = None
    return results


def fetch_repo_by_id(repo_id: int, headers: dict[str, str]) -> dict[str, Any] | None:
    """Look a GitHub repository up by its id, which stays the same through renames and transfers.

    Returns it under its current name, with the fields graphql_repo_to_record() gives, or None when
    GitHub has no repository with that id (it was deleted, or the token can't see it). Raises for any
    other failure.
    """
    try:
        data = request_json(f"{GITHUB_API}/repositories/{repo_id}", headers)
    except GitHubAPIError as exc:
        if exc.status == 404:
            return None
        raise
    return rest_repo_to_record(data)


def follow_saved_ids(
    saved_ids: Mapping[str, int], fresh: dict[str, dict[str, Any] | None], headers: dict[str, str],
    curated_ids: Mapping[str, int] | None = None,
) -> dict[str, Any]:
    """Answer a reused name with the repo saved or curated under it, looked up by id, not the repo now under it (#44).

    `saved_ids` maps lower-case names to the id of a repo saved under them, and `curated_ids` to the one curated for
    them. A curated id wins over a saved one for the same name: it says which repo the curated name means. GitHub
    redirects a renamed or transferred repo's old name to it until a repo is created under that name; from
    then on, a lookup by name finds the new repo, which has another id. So when the id found under a name
    isn't the id given for it, the repo with that id is looked up, and that answer replaces the one in
    `fresh` for the name: the repo under its current name, or None (not found) if GitHub has no repo with
    that id any more, as for a repo deleted and then created again under its name. If the lookup by id
    fails, the name's answer is removed, so a record keeps its saved data, as for any failed lookup.
    Returns the names whose answers were removed so, each with the id of the repo that has it now: names
    whose saved or curated repo wasn't found under its current name. Records saved without an id can't be
    checked; the refresh gives them one.

    A curated name answered this way by a repo gets a warning, on every run until its entry is updated: the
    curated repo may have been renamed after another repo took its name, or the curated id may be mistyped,
    and only a person can tell which. A saved name needs none, since its record moves to the new name.
    """
    curated_ids = curated_ids or {}
    unfollowed: dict[str, Any] = {}
    for name, repo_id in {**saved_ids, **curated_ids}.items():
        found = fresh.get(name)
        if not found or found.get("id") == repo_id:
            continue
        kind = "curated" if name in curated_ids else "saved"
        print(f"  reused name: {name} is now repo id {found.get('id')}, not the {kind} id {repo_id}; "
              f"looking the {kind} repo up by id", file=sys.stderr)
        try:
            fresh[name] = fetch_repo_by_id(repo_id, headers)
        except Exception as exc:
            print(f"  lookup by id failed for {name} (id {repo_id}): {exc}", file=sys.stderr)
            del fresh[name]
            unfollowed[name] = found.get("id")
            continue
        followed = fresh[name]
        if kind == "curated" and followed:
            print(f"::warning::Curated name {name} now belongs to repo id {found.get('id')}, not its curated id "
                  f"{repo_id}, so the entry follows repo {repo_id}, now named {followed.get('full_name')}. If that's "
                  "the curated repo, update the entry's name in data/curated_mappings.json; if not, correct its id "
                  "there.", file=sys.stderr)
    return unfollowed


def follow_missing_names(
    names: Iterable[str], fresh: dict[str, dict[str, Any] | None], headers: dict[str, str],
    curated_ids: Mapping[str, int],
) -> None:
    """Answer each of `names`, curated names GitHub has no repo under, with the repo curated for it, by its id in
    `curated_ids` (#44).

    A renamed repo's old name stops leading to it once another repo takes the name, and leads nowhere once that repo is
    deleted or made private. Then only the curated id finds the curated repo: without it, a run that can't list the
    repo's saved record would lose the repo for good, as the next runs look up only its entry's name. The repo is looked
    up by its id, unless `fresh` has it under another name, such as the new one it's saved under. The answer goes to
    `fresh`, as in follow_saved_ids(): the repo under its current name, with a warning that the entry has an old one,
    or None still if GitHub has no repo with the id either. If the lookup by id fails, the name's answer is removed,
    so the curated repo's record under the name keeps its saved data, as for any failed lookup.
    """
    found_repos = {meta["id"]: meta for meta in fresh.values() if meta and meta.get("id") is not None}
    for name in names:
        repo_id = curated_ids[name]
        found = found_repos.get(repo_id)
        if found is None:
            print(f"  not found: {name}; looking the curated repo up by id {repo_id}", file=sys.stderr)
            try:
                found = fetch_repo_by_id(repo_id, headers)
            except Exception as exc:
                print(f"  lookup by id failed for {name} (id {repo_id}): {exc}", file=sys.stderr)
                del fresh[name]
                continue
        if not found:
            continue
        fresh[name] = found
        if (found.get("full_name") or "").strip().lower() != name:
            print(f"::warning::GitHub has no repo under the curated name {name} any more, so the entry follows its "
                  f"curated id to repo {repo_id}, now named {found.get('full_name')}. If that's the curated repo, "
                  "update the entry's name in data/curated_mappings.json; if not, correct its id there.",
                  file=sys.stderr)


def update_record(repo: dict[str, Any], meta: Mapping[str, Any]) -> None:
    """Update `repo`, a saved record, with `meta`, GitHub's answer for its own repo. A saved description is kept when
    GitHub has none, as it may be hand-written. The marks that said the record wasn't up to date go: it isn't a cached
    record any more ("_cached"), its name is its repo's now ("_name_reused"), and it isn't kept for another lookup
    ("saved_under_taken_name") (#44)."""
    saved_description = repo.get("description")
    repo.update(meta)
    if not repo.get("description") and saved_description:
        repo["description"] = saved_description
    repo["type"] = "github"
    for mark in ("_cached", "_name_reused", "saved_under_taken_name"):
        repo.pop(mark, None)


def look_up_record_by_id(
    repo: Mapping[str, Any], reason: str, by_id: dict[int, Any], headers: dict[str, str]
) -> dict[str, Any] | None | Exception:
    """The answer for the repo of `repo`, a saved record, looked up by its id: a record, None if GitHub has no repo
    with the id, or the error if the lookup fails. `by_id` holds the answers so far, so each id is looked up once;
    `reason` is logged before the lookup."""
    name, repo_id = (repo.get("full_name") or "").strip().lower(), repo["id"]
    if repo_id not in by_id:
        print(f"  {reason}", file=sys.stderr)
        try:
            by_id[repo_id] = fetch_repo_by_id(repo_id, headers)
        except Exception as exc:
            print(f"  lookup by id failed for {name} (id {repo_id}): {exc}", file=sys.stderr)
            by_id[repo_id] = exc
        if by_id[repo_id] is None:
            print(f"  not found: repo id {repo_id}, saved as {name}", file=sys.stderr)
    return by_id[repo_id]


def refresh_kept_records(records: list[dict[str, Any]], headers: dict[str, str]) -> list[dict[str, Any]]:
    """Look the records kept for another lookup ("saved_under_taken_name") up by their ids on a run without a token,
    which GitHub's REST API answers too, unlike its GraphQL API. Without this, such a record would stay kept on every
    run without a token, also one of a repo that has its name, kept for another repo's stale record. Returns the
    records to keep, as refresh_github_records() does (#44)."""
    by_id: dict[int, Any] = {}
    kept = []
    for repo in records:
        if github_id_key(repo) is not None and repo.get("saved_under_taken_name"):
            reason = f"{repo.get('full_name')}, repo id {repo['id']}, was kept for another lookup; looking it up by id"
            answer = look_up_record_by_id(repo, reason, by_id, headers)
            if answer is None:
                continue
            if not isinstance(answer, Exception):
                update_record(repo, answer)
        kept.append(repo)
    return kept


def refresh_github_records(
    records: list[dict[str, Any]], headers: dict[str, str], extra_names: Iterable[str] = (),
    curated_ids: Mapping[str, int] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Re-fetch saved GitHub records so stars, forks, renames and deletions stay current.

    Records GitHub reports as not found are dropped; records whose lookup failed keep their
    saved data, and a saved description is kept when GitHub has none. A record whose name GitHub
    now gives to another repo is looked up by its saved id instead (see follow_saved_ids). If that
    lookup fails, the record keeps its saved data and is marked "_name_reused": its name is another
    repo's now, so update_readme.py doesn't curate the name by the record's id (#44). Two records can
    share a name: the repo that has it now, and another repo saved under it before it left the name,
    which update_readme.py keeps for a later lookup ("saved_under_taken_name"). Each gets the answer
    for its own repo: the name's answer goes to the record of the repo found under it, and the other
    repo is looked up by its id, which isn't a rename of the name. Only the other record is marked if
    that lookup fails. A kept record is looked up by its id too when the lookup of its name finds no
    repo: GitHub has none under it any more, or the lookup failed, or the run has no token. It loses
    the mark when its repo's answer updates it.
    Raises RuntimeError, so the run fails and nothing is committed, when the answers point to a
    token or API problem: every lookup failed, or more repos came back not found than real
    deletions explain (GitHub also answers NOT_FOUND for repos the token can't see, and dropping
    those would empty the list). `extra_names` (the curated keys) are looked up too, so a repo
    curated under an old name is matched on every run, not only on the run that first sees the
    rename. `curated_ids` maps some of them to the id curated for them, which is checked as a saved
    id is, on every run. It wins over a record's id for the same name: it says which repo the curated
    name means. A curated repo is found by its id too when GitHub has no repo under the curated name
    (see follow_missing_names). When the run follows an id to a repo under another name, it warns. A
    curated repo found under its curated name or by its curated id gets that answer in each of its
    records, also those that couldn't be looked up, or it's kept as a record of its own if none is
    saved. If GitHub has no repo with the curated id, its records are dropped, also those that couldn't
    be looked up. Returns the records to keep and a {old_name: new_name} map (lower-case) of every
    looked-up repository that was renamed or transferred. Not of one whose old name another repo has
    now, unless the name is curated: nothing that has the name, such as a seed list's link, leads to the
    renamed repo any more.
    """
    record_names = {(r.get("full_name") or "").strip().lower() for r in records if is_github_record(r)}
    curated_names = {name.strip().lower() for name in extra_names}
    all_names = record_names | curated_names
    names = sorted(name for name in all_names if GITHUB_FULL_NAME_RE.match(name))
    if not names:
        return records, {}
    if "Authorization" not in headers:
        print("Skipping metadata refresh because GITHUB_TOKEN is not set (GitHub GraphQL requires a token).", file=sys.stderr)
        return refresh_kept_records(records, headers), {}

    print(f"Refreshing metadata for {len(names)} GitHub repos (saved entries and curated names)...", file=sys.stderr)
    fresh = fetch_repos_graphql(names, headers)
    saved_ids: dict[str, set[int]] = {}  # the ids saved under each name
    for r in records:
        if github_id_key(r):
            saved_ids.setdefault((r.get("full_name") or "").strip().lower(), set()).add(r["id"])
    found_ids = {name: meta.get("id") for name, meta in fresh.items() if meta}  # the id found under each name
    # A name's answer is checked against the id of the repo found under it, if a record of that repo is saved under the
    # name, and otherwise against the id saved under it (the smallest, if there are more).
    name_ids = {name: found_ids[name] if found_ids.get(name) in ids else min(ids) for name, ids in saved_ids.items()}
    unfollowed = follow_saved_ids(name_ids, fresh, headers, curated_ids)
    missing = sorted(name for name, meta in fresh.items() if meta is None)
    # GitHub answers NOT_FOUND for repos the token can't see, too, and only a few listed repos are deleted
    # on any one day, so NOT_FOUND for more than a tenth of the answered lookups means a token or API problem.
    # The limit counts answered lookups, not every name, so it still holds when most batches failed.
    not_found_limit = max(10, len(fresh) // 10)
    problem = ""
    if not fresh:
        problem = f"GitHub metadata refresh failed for all {len(names)} repos"
    elif len(missing) > not_found_limit:
        problem = f"GitHub reported {len(missing)} of {len(fresh)} answered lookups as not found (more than {not_found_limit})"
    if problem:
        # Name some of them, so a token problem (every repo) can be told apart from real deletions.
        for name in missing[:20]:
            print(f"  not found: {name}", file=sys.stderr)
        if len(missing) > 20:
            print(f"  ... and {len(missing) - 20} more", file=sys.stderr)
        message = f"{problem}; check GITHUB_TOKEN and the GraphQL API. The saved data was left unchanged."
        print(f"::error::{message}", file=sys.stderr)  # GitHub Actions annotation
        raise RuntimeError(message)
    # After that check, as a token that sees no repos would have every curated one looked up by its id. Not for a name
    # follow_saved_ids() answered with no repo: it has looked the curated id up already.
    curated_ids = curated_ids or {}
    missing_curated = [name for name in missing if name in curated_ids and name not in found_ids]
    follow_missing_names(missing_curated, fresh, headers, curated_ids)
    missing = sorted(name for name, meta in fresh.items() if meta is None)
    # The curated ids GitHub has no repo with: the answer for a name curated with an id is None now only if the lookup
    # by that id found none.
    gone_curated = {curated_ids[name] for name in missing if name in curated_ids}
    renamed = {
        name: meta["full_name"].lower()
        for name, meta in fresh.items()
        if meta and meta.get("full_name") and meta["full_name"].lower() != name
    }

    # The ids whose records get a name's answer: the one it was checked against, a curated one first, and the one found
    # under the name, whose record gives way to the curated repo when they differ (follow_saved_ids()).
    checked_ids = {**name_ids, **curated_ids}
    by_id: dict[int, Any] = {}  # the answer for each other record's repo: a record, None (no such repo) or the error
    kept: list[dict[str, Any]] = []
    unanswered: list[tuple[str, dict[str, Any]]] = []  # each GitHub record whose name's lookup failed, with the name
    unanswered_by_id: list[dict[str, Any]] = []  # each record whose lookup by id failed
    updated: set[int] = set()  # id() of each record that took its repo's answer
    answered_ids: set[int] = set()  # the ids of their repos

    def take(repo: dict[str, Any], meta: dict[str, Any]) -> None:
        """Update `repo`, a record, with `meta`, the answer for its repo."""
        update_record(repo, meta)
        updated.add(id(repo))
        if meta.get("id") is not None:
            answered_ids.add(meta["id"])

    for repo in records:
        name = (repo.get("full_name") or "").strip().lower()
        has_id = is_github_record(repo) and github_id_key(repo) is not None
        if has_id and repo["id"] in gone_curated and found_ids.get(name) != repo["id"]:
            # A curated repo that's gone. Its record goes too, also if the lookup of the name it's saved under failed:
            # kept, it would be listed in its entry's section by its id, with a link that opens nothing (#44).
            if name not in missing:
                print(f"  not found: repo id {repo['id']}, saved as {name}", file=sys.stderr)
            continue
        # Another repo's record under the name: neither the repo found under it nor the one it was checked against. It
        # gets its own repo's answer, also when the follow of the checked id failed and took the name's answer away.
        other_repo = has_id and name in found_ids and repo["id"] not in (found_ids[name], checked_ids.get(name))
        # A record update_readme.py kept for this lookup, under a name GitHub found no repo under: it has none now, as
        # when the repo that took the name was deleted or made private since, or the name's lookup failed. The record's
        # own repo may have moved, or have the name itself, so it's looked up by id. Not one whose name did find a repo:
        # follow_saved_ids() has looked its id up already. Nor the curated repo's own record under its curated name:
        # follow_missing_names() has.
        of_missing_curated = name in missing_curated and repo.get("id") == curated_ids[name]
        kept_alone = (has_id and repo.get("saved_under_taken_name") and name not in found_ids
                      and not of_missing_curated)
        if not (other_repo or kept_alone) and (not is_github_record(repo) or name not in fresh):
            if is_github_record(repo):
                if name in unfollowed and repo.get("id") != unfollowed[name]:
                    repo["_name_reused"] = True
                unanswered.append((name, repo))
            kept.append(repo)  # not a GitHub repo, or the lookup failed: keep the saved data
            continue
        meta = fresh.get(name)
        if other_repo or kept_alone:
            # It gets its own repo's answer, not the other record's or the name's.
            if other_repo:
                reason = (f"reused name: {name} is now repo id {found_ids[name]}, not the saved id {repo['id']}; "
                          "looking the saved repo up by id")
            else:
                reason = (f"{'not found' if name in fresh else 'lookup failed'}: {name}, where repo id {repo['id']} "
                          "was kept for another lookup; looking it up by id")
            meta = look_up_record_by_id(repo, reason, by_id, headers)
            if isinstance(meta, Exception):
                if other_repo:
                    repo["_name_reused"] = True
                unanswered_by_id.append(repo)
                kept.append(repo)  # keep the saved data, as for any failed lookup
                continue
        elif name in missing_curated and has_id and not of_missing_curated:
            meta = None  # another repo's record: GitHub has no repo under its name, and the answer isn't its repo's
        if meta is None:
            continue  # deleted, made private, or renamed without a redirect
        take(repo, meta)
        kept.append(repo)

    # A curated repo the refresh found, under its curated name or by its curated id: each record of it takes the answer,
    # also one whose own lookup failed, or the answer is kept as a record of its own if none is saved. So the run lists
    # the repo though its other lookups fail: update_readme.py doesn't look a name up again once the refresh has
    # followed it, and holds a curated repo's stale record back (#44).
    for name, repo_id in sorted(curated_ids.items()):
        meta = fresh.get(name)
        if not meta or meta.get("id") != repo_id:
            continue
        mine = [repo for repo in kept if github_id_key(repo) and repo["id"] == repo_id]
        for repo in mine:
            take(repo, meta)
        if not mine:
            record: dict[str, Any] = {}
            take(record, meta)
            kept.append(record)

    # The other records' repos, looked up by id, count as repos looked up too. A failed lookup counts only if something
    # went without an answer for it. For a name's: a record under it that kept its saved data, not one that took a
    # curated name's answer above or was looked up by its id, whose own lookup counts. For a curated name's, also its
    # curated repo, if no record took that repo's answer, or, curated without an id, if no record is saved under it.
    found_by_id = sum(isinstance(answer, dict) for answer in by_id.values())
    gone_by_id = sum(answer is None for answer in by_id.values())
    still_saved = {name for name, repo in unanswered if id(repo) not in updated}
    with_records = {name for name, _ in unanswered}

    def went_without(name: str) -> bool:
        """Whether something went without an answer when the lookup of `name` failed, as above."""
        if name in still_saved or name not in curated_names:
            return name in still_saved
        if name in curated_ids:
            return curated_ids[name] not in answered_ids
        return name not in with_records

    failed = sum(name not in fresh and went_without(name) for name in names)
    failed += len({repo["id"] for repo in unanswered_by_id if id(repo) not in updated})
    print(
        f"Refreshed {len(fresh) - len(missing) + found_by_id} repos: {len(renamed)} renamed, "
        f"{len(missing) + gone_by_id} not found, {failed} lookups failed (saved data kept).",
        file=sys.stderr,
    )
    if failed:
        # GitHub Actions annotation, so partial failures show on the run's summary page.
        print(f"::warning::Metadata refresh failed for {failed} of {len(names) + len(by_id)} repos; their saved data "
              "was kept.", file=sys.stderr)
    for old_name, new_name in sorted(renamed.items()):
        print(f"  renamed: {old_name} -> {new_name}", file=sys.stderr)
    for name in missing:
        print(f"  not found: {name}", file=sys.stderr)
    # A name another repo has now, whose saved repo was followed by its id (follow_saved_ids()), is that repo's.
    return kept, {
        name: new_name for name, new_name in renamed.items()
        if name in curated_names or found_ids.get(name) == fresh[name].get("id")
    }
