{
  name = "golden-base";
  templates = ./templates;
  partials = ./partials;
  defaults = {
    description = "";
    namePrefix = "";
    slug = "";
    # Packs concatenate list defaults, so a pack adds its build output here
    # rather than shipping its own .gitignore.
    gitignore = [ "result" "result-*" ".direnv/" ".DS_Store" ];
    # Each pack appends its own module, and the root justfile imports them in
    # pack order. Not in the schema: a repo imports its own below the marker.
    just.modules = [ "just/golden.just" ];
    unmanaged = [ ];
  };
  registry = { };
  merge.justfile = {
    globs = [ "justfile" ];
    marker = "# ===== ADD YOUR OWN IMPORTS AND RECIPES BELOW THIS LINE — preserved across regeneration =====";
    # Earlier releases managed the whole justfile, so a copy with no marker is
    # one this pack wrote and is safe to replace.
    whenUnmarked = "reseed";
  };
  ownership = {
    managed = [ ".gitignore" "just/golden.just" ];
    scaffold = [ "README.md" ];
    # Editor and shell setup is the developer's, not the repo's. Listed here so
    # a repo that already has the generated copies gets them removed.
    retired = [ ".editorconfig" ".envrc" ];
  };
  overrides = [ ];
  executable = [ ];
  removedKeys = {
    "just.recipes" = "move each recipe below the marker line in justfile";
    "just.variables" = "move each variable below the marker line in justfile";
    "just.enabled" = "the justfile is always generated; list \"justfile\" in `unmanaged` to own it";
  };
  schema = {
    "name" = {
      type = "string";
      required = true;
      description = "Repo name. Reaches the README, the chart directory, and the image repository.";
    };
    "namePrefix" = {
      type = "string";
      description = "Prefix stripped from name to get the slug. Only read when slug is empty.";
    };
    "slug" = {
      type = "string";
      description = "Short name for display. Empty means name with namePrefix removed.";
    };
    "description" = {
      type = "string";
      description = "One line about the repo. Shown in the generated README.";
    };
    "gitignore" = {
      type = "list";
      description = "Lines written to .gitignore, one per entry. Packs append to this.";
    };
    "unmanaged" = {
      type = "list";
      description = "Paths the engine leaves alone even though a pack owns them.";
    };
  };
}
