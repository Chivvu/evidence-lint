"""Deterministic structural checks; never infer factual entailment."""
from dataclasses import dataclass, asdict
from typing import Any
from urllib.parse import urlsplit
import unicodedata


@dataclass(frozen=True)
class Issue:
    code: str
    path: str
    message: str


def _normalized(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).split())


def _valid_url(value: Any) -> bool:
    if not isinstance(value, str) or any(c.isspace() for c in value):
        return False
    try:
        u = urlsplit(value)
        return (u.scheme in {"https", "http"} and bool(u.hostname)
                and u.username is None and u.password is None)
    except ValueError:
        return False


def validate(bundle: Any, *, require_quotes: bool = False) -> list[Issue]:
    """Return deterministic issues for a bundle of sources and cited claims.

    Sources must have unique nonempty IDs, text and optionally URLs.
    Claims must have nonempty text and one or more source citations.
    A supplied quote must occur within its referenced evidence after
    Unicode and whitespace normalization. This is not fact checking.
    """
    issues: list[Issue] = []

    def report(code: str, path: str, message: str) -> None:
        issues.append(Issue(code, path, message))

    def nonempty(value: Any) -> bool:
        return isinstance(value, str) and bool(value.strip())

    if not isinstance(bundle, dict):
        return [Issue("invalid_bundle", "$", "Expected a JSON object.")]
    sources = bundle.get("sources")
    claims = bundle.get("claims")
    if not isinstance(sources, list):
        report("invalid_sources", "$.sources", "Expected a list.")
        sources = []
    if not isinstance(claims, list) or not claims:
        report("invalid_claims", "$.claims", "Expected a nonempty list.")
        claims = []

    index: dict[str, str] = {}
    seen: set[str] = set()
    for i, source in enumerate(sources):
        path = f"$.sources[{i}]"
        if not isinstance(source, dict):
            report("invalid_source", path, "Expected an object.")
            continue
        key, body = source.get("id"), source.get("text")
        if not nonempty(key):
            report("invalid_source_id", path + ".id", "Expected a nonempty string.")
        elif key in seen:
            report("duplicate_source_id", path + ".id", "Source IDs must be unique.")
        else:
            seen.add(key)
            if nonempty(body):
                index[key] = _normalized(body)
        if not nonempty(body):
            report("invalid_source_text", path + ".text", "Expected nonempty evidence.")
        if "url" in source and not _valid_url(source["url"]):
            report("invalid_source_url", path + ".url", "Expected an HTTP(S) URL without credentials.")

    for i, claim in enumerate(claims):
        path = f"$.claims[{i}]"
        if not isinstance(claim, dict):
            report("invalid_claim", path, "Expected an object.")
            continue
        if not nonempty(claim.get("text")):
            report("invalid_claim_text", path + ".text", "Expected a nonempty claim.")
        citations = claim.get("citations")
        if not isinstance(citations, list) or not citations:
            report("missing_citations", path + ".citations", "Provide at least one citation.")
            continue
        cited: set[tuple[str, str]] = set()
        for j, citation in enumerate(citations):
            cp = f"{path}.citations[{j}]"
            if not isinstance(citation, dict):
                report("invalid_citation", cp, "Expected an object.")
                continue
            sid, quote = citation.get("source_id"), citation.get("quote")
            if not nonempty(sid) or sid not in index:
                report("unknown_source", cp + ".source_id", "Citation does not identify valid supplied evidence.")
                continue
            if quote is None:
                if require_quotes:
                    report("missing_quote", cp + ".quote", "A supporting quote is required.")
                norm = ""
            elif not nonempty(quote):
                report("invalid_quote", cp + ".quote", "Expected a nonempty string.")
                continue
            else:
                norm = _normalized(quote)
                if norm not in index[sid]:
                    report("quote_not_found", cp + ".quote", "Quote was not found in the referenced evidence.")
            signature = (sid, norm)
            if signature in cited:
                report("duplicate_citation", cp, "Repeated citation to the same source and quote.")
            cited.add(signature)
    return issues


import argparse
import json
from pathlib import Path
import sys



def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate citations against supplied evidence.")
    parser.add_argument("file", help="JSON bundle file, or - for stdin")
    parser.add_argument("--require-quotes", action="store_true")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    try:
        raw = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        bundle = json.loads(raw)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"evidence-lint: {exc}", file=sys.stderr)
        return 2
    issues = validate(bundle, require_quotes=args.require_quotes)
    if args.as_json:
        print(json.dumps({"valid": not issues, "issues": [asdict(i) for i in issues]}, indent=2))
    elif issues:
        for issue in issues:
            print(f"{issue.path}: {issue.code}: {issue.message}")
    else:
        print("No structural citation issues found.")
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
