# ---------------------------------------------------------------------------
# GENERATED FILE — managed by flake-hub (golden-service).
# Do not edit manually: `nix run .#generate` overwrites it.
# To change it, edit repo.nix, or the template in the pack that owns it.
# ---------------------------------------------------------------------------

# The same commands ci.yml runs for rust.

# Build the service.
[group('service')]
build:
    cargo build --release

# Run the tests.
[group('service')]
test:
    cargo test --all-features

# Run the linters.
[group('service')]
lint:
    cargo clippy -- -D warnings
