# golden-base

The files every repo gets: `.gitignore`, a `justfile` and a `README.md`.
Selecting it is not optional — `init` always includes it.

```nix
golden-base.url = "github:Fomiller/flake-hub?dir=golden-base&ref=refs/tags/golden-base-<version>";
```

<!-- BEGIN GENERATED REFERENCE -->
## repo.nix

Every knob this pack adds. Optional keys show the default they fall back
to, so deleting a line changes nothing. Required keys need a real value.

```nix
{
  name = "…";  # required, string
  description = "";  # string, default
  gitignore = [ "result" "result-*" ".direnv/" ".DS_Store" ];  # list, default
  namePrefix = "";  # string, default
  slug = "";  # string, default
  unmanaged = [ ];  # list, default
}
```

## Configuration

| Key | Type | Required | Default | Description |
|---|---|---|---|---|
| `description` | string | no | `""` | One line about the repo. Shown in the generated README. |
| `gitignore` | list | no | `[ "result" "result-*" ".direnv/" ".DS_Store" ]` | Lines written to .gitignore, one per entry. Packs append to this. |
| `name` | string | yes | — | Repo name. Reaches the README, the chart directory, and the image repository. |
| `namePrefix` | string | no | `""` | Prefix stripped from name to get the slug. Only read when slug is empty. |
| `slug` | string | no | `""` | Short name for display. Empty means name with namePrefix removed. |
| `unmanaged` | list | no | `[ ]` | Paths the engine leaves alone even though a pack owns them. |

## Files

| Class | Paths |
|---|---|
| managed | `.gitignore`, `just/golden.just` |
| merge | `justfile` |
| scaffold | `README.md` |
| seed | _none_ |
| retired | `.editorconfig`, `.envrc` |
<!-- END GENERATED REFERENCE -->

## Notes

The root `justfile` is a merge file. Above the marker line, golden-base writes a
`default` recipe that lists every recipe, and one `import?` per pack module:
`just/golden.just`, then whatever `just/<pack>.just` files the other packs add.
Below the marker is yours. Add recipes there, or put them in your own
`just/<name>.just` and import it below the marker. `generate` keeps all of it.

`just/golden.just` holds `generate`, `drift`, `flake-check` and `update-golden`.
`update-golden` moves every `golden-*` input in `flake.nix` to its newest
release tag, then regenerates. Renovate does the same thing on its own schedule. Leave a blank
line after the marker before your first recipe, or `just --list` shows the
marker as that recipe's description.

`README.md` is scaffold: it is written once, and after that it is yours. The
generator never touches it again, so the first commit is the only chance to get
a starting point from here.
