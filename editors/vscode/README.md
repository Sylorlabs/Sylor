# Sylor for VS Code

Syntax highlighting, diagnostics, completion, hover, and go to definition for Sylor.

## Requirements

VS Code 1.85 or later, and the Sylor LSP binary on your PATH.

Build it from the compiler tree:

```sh
cd zag-poc
./znc selfhost/lsp/zag-lsp.syl -o zag-lsp
cp zag-lsp ~/.local/bin/
```

If the binary lives somewhere else, set `sylor.serverPath` in VS Code settings.

## Install the extension

Building the VSIX requires Node.js 22 or later and npm.

```sh
cd editors/vscode
npm ci
npm run package
code --install-extension sylor-lang.vsix
```

`npm ci` installs the exact dependency graph recorded in `package-lock.json`.
The package command always writes `sylor-lang.vsix`, matching CI and the Sylor
release archive, and gives every ZIP entry a fixed source-date timestamp so the
same source and lockfile produce byte-identical VSIX files.

## Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `sylor.serverPath` | `zag-lsp` | Path to the LSP server binary |
| `sylor.trace.server` | `off` | LSP trace level |

## Example

```syl
fn process(buf: []f32) void @realtime {
    let i: i32 = 0;
    while (i < buf.len) {
        buf[i] = buf[i] * 0.5;
        i = i + 1;
    }
}
```

Annotations like `@realtime` are checked at compile time. The compiler rejects code that breaks the declared capability.
