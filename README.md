# EvidenceLint

A small, dependency-free Python library and CLI for validating the structure of citations in retrieval-augmented generation (RAG) outputs.

EvidenceLint checks references against **evidence you supply**, not a live model or search engine. Use it in test suites, CI pipelines or offline audits to catch missing citations, invented source IDs, unmatched quotes and duplicate references before displaying generated content.

## Quick start

Requires Python 3.10 or newer.

```sh
python -m pip install .
evidence-lint example.json --require-quotes
```

Machine-readable output: `evidence-lint example.json --json`. The CLI returns 0 for a passing bundle, 1 for structural issues, and 2 for input or parse errors. Pipe JSON through stdin using `-`.

## Input format

```json
{
  "sources": [{"id": "sample-1", "text": "This fictional dataset contains 12 observations."}],
  "claims": [{"text": "The sample has 12 observations.", "citations": [{"source_id": "sample-1", "quote": "contains 12 observations"}]}]
}
```

Each source needs a unique ID and nonempty text, with an optional HTTP(S) URL. Each claim needs text and at least one citation. Citation quotes are optional by default and required with `--require-quotes`. Unicode compatibility and whitespace normalization are applied to exact substring comparisons.

## Python integration

```python
from evidence_lint import validate

issues = validate(bundle, require_quotes=True)
for issue in issues:
    print(issue.code, issue.path, issue.message)
```

## Scope and limitations

This tool is **not a fact-checker**. A matching quote can still be misleading, out of context, or unrelated to a claim. It does not validate scientific claims, trustworthiness of sources, source availability, licenses, or semantic entailment. Source data must come from your own trusted retrieval pipeline. It does not access the network or transmit inputs.

## Development

```sh
python -m unittest discover -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution workflow and [LICENSE](LICENSE) for the MIT license.

## Roadmap

- JSON Schema for cross-language adapters
- Configurable citation style and stricter quotation policies
- Evaluation examples for real retrieval pipelines
- Optional semantic verification as a separate experimental interface
