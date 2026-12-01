# ---------------------------------------------------------------------------
# GENERATED FILE — managed by flake-hub (golden-service).
# Do not edit manually: `nix run .#generate` overwrites it.
# To change it, edit repo.nix, or the template in the pack that owns it.
# ---------------------------------------------------------------------------

# The same commands ci.yml runs for node.

# Build the service.
[group('service')]
build:
    npm run build

# Run the tests.
[group('service')]
test:
    npm test

# Run the linters.
[group('service')]
lint:
    npm run lint && npm run typecheck
