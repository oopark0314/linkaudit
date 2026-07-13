# linkaudit

Walk a directory tree, collect every symlink, and report the ones that are
broken, absolute, or escaping the scanned root. Plain text by default, a
stable JSON document with `--json`.

## Quick start

```
pip install -e .
linkaudit /srv --json
```

## Flags

| Flag | Default | Meaning |
| --- | --- | --- |
| `root` | required | directory to scan |
| `--json` | off | emit the JSON document |
| `--max-depth N` | unlimited | stop descending after N levels |
| `--skip NAME` | none | ignore a directory name, repeatable |
| `--kind KIND` | all kinds | restrict to one of broken/outside/absolute/ok |
| `--fail-on MODE` | `never` | exit 1 on `broken` or `any` findings |

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | scan finished, failure mode not matched |
| 1 | `--fail-on` matched a finding |
| 2 | missing root or bad arguments |

## Sample output

```
$ linkaudit /srv --json
{
  "schema_version": 1,
  "root": "/srv",
  "counts": {"broken": 1, "outside": 0, "absolute": 1, "ok": 4},
  "links": [
    {
      "path": "www/current",
      "target": "/srv/releases/2024-05",
      "kind": "absolute",
      "resolved": "/srv/releases/2024-05"
    }
  ]
}
```

Text mode prints one line per non-ok link plus a summary line.

## Notes

- `outside` means the resolved target leaves the root; absolute links that stay
  inside are labelled `absolute`.
- Broken links win over the other labels.
- Directory symlinks are reported but never followed, so loops are harmless.

## Tests

```
python -m unittest discover -s tests -v
```
