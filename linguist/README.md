# GitHub Linguist — Sylor language registration

GitHub only shows a language name, color, and syntax highlighting for `.syl` and `.syls` files
after **Sylor** is registered in [github-linguist/linguist](https://github.com/github-linguist/linguist).

## Proposed registration

| Field | Value |
|---|---|
| Name | Sylor |
| Extensions | `.syl`, `.syls` |
| Color | `#2563eb` (blue) |
| Grammar | `editors/vscode/syntaxes/sylor.tmLanguage.json` |
| Scope | `source.sylor` |

## Upstream PR

Tracking PR: https://github.com/github-linguist/linguist/pulls?q=is%3Apr+sylor

Grammar repository: https://github.com/Sylorlabs/Sylor-grammar

## Submit / update the upstream PR

1. Fork `github-linguist/linguist`.
2. Add the `languages.yml` snippet from `languages.yml.snippet`.
3. Register the grammar:
   ```bash
   script/add-grammar https://github.com/Sylorlabs/Sylor
   ```
   (or vendor `editors/vscode/syntaxes/sylor.tmLanguage.json` manually).
4. Copy two samples from `zag-poc/examples/` into `samples/Sylor/`.
5. Run `script/update-ids` and open a PR linking GitHub code search for `extension:syl`.

Linguist requires broad public usage (~2000 indexed source files). The upstream
PR may sit open until that threshold is met. Until it merges, the root
`.gitattributes` maps source files to **Zig** on github.com so files highlight
correctly. See the README "GitHub syntax highlighting" note.

## After merge

Change `.gitattributes` from:

```gitattributes
*.syl linguist-language=Zig linguist-detectable
*.syls linguist-language=Zig linguist-detectable
```

to:

```gitattributes
*.syl linguist-language=Sylor linguist-detectable
*.syls linguist-language=Sylor linguist-detectable
```

GitHub refreshes linguist on its own release cadence (days to weeks after merge).
