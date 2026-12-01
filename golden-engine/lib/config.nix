{ lib }:
let
  # Stops descending at a schema-declared `attrs` key, so its contents are the
  # value rather than a set of unknown dotted keys. An empty attrset is a leaf
  # too, otherwise it flattens to nothing and escapes validation entirely.
  flatten = schema: prefix: value:
    let
      isLeafAttrs = prefix != "" && builtins.isAttrs value
        && (value == { } || builtins.elem (schema.${prefix}.type or null) [ "attrs" "attrsOf" ]);
    in
    if builtins.isAttrs value && !isLeafAttrs
    then
      lib.concatLists
        (lib.mapAttrsToList
          (k: v: flatten schema (if prefix == "" then k else "${prefix}.${k}") v)
          value)
    else [{ key = prefix; inherit value; }];

  typeOk = key: entry: value:
    if entry.type == "string" then builtins.isString value
    else if entry.type == "bool" then builtins.isBool value
    else if entry.type == "int" then builtins.isInt value
    else if entry.type == "list" then builtins.isList value
    else if entry.type == "attrs" then builtins.isAttrs value
    else if entry.type == "attrsOf" then builtins.isAttrs value
    else if entry.type == "enum" then builtins.elem value entry.values
    else throw "mkGolden: schema for '${key}' has unknown type '${entry.type}'";

  # attrsOf is one block shape repeated under names the repo picks: every
  # value is checked against `fields`, and `keys` (when set) fixes the names.
  blockErrors = key: entry: value:
    let
      names = builtins.attrNames value;
      badName = map (n: "'${key}.${n}' in repo.nix is not a known ${key} name (expected ${lib.concatStringsSep ", " entry.keys})")
        (if entry ? keys then builtins.filter (n: !(builtins.elem n entry.keys)) names else [ ]);
      perBlock = n:
        let
          block = value.${n};
          unknown = map (f: "unknown key '${key}.${n}.${f}' in repo.nix")
            (builtins.filter (f: !(entry.fields ? ${f})) (builtins.attrNames block));
          badType = map (f: "key '${key}.${n}.${f}' in repo.nix failed its schema: expected ${entry.fields.${f}.type}")
            (builtins.filter
              (f: entry.fields ? ${f} && !(typeOk "${key}.${n}.${f}" entry.fields.${f} block.${f}))
              (builtins.attrNames block));
        in
        if !(builtins.isAttrs block)
        then [ "key '${key}.${n}' in repo.nix failed its schema: expected an attrset" ]
        else unknown ++ badType;
    in
    badName ++ lib.concatMap perBlock names;
in
{
  mergeConfig = merged: repoConfig:
    let
      resolved = lib.recursiveUpdate (lib.recursiveUpdate merged.defaults merged.registry) repoConfig;
      flat = flatten merged.schema "" repoConfig;

      removed = merged.removedKeys or { };
      removedKeyOf = key: lib.findFirst (k: key == k || lib.hasPrefix "${k}." key) null (builtins.attrNames removed);

      undeclared = builtins.filter (e: !(merged.schema ? ${e.key})) flat;

      # An attrs value flattens to one key per entry, so a removed key is
      # reported once rather than once per entry the repo set under it.
      removedUsed = lib.unique (builtins.filter (k: k != null) (map (e: removedKeyOf e.key) undeclared));

      unknown = map (k: "key '${k}' in repo.nix was removed: ${removed.${k}}") removedUsed
        ++ map (e: "unknown key '${e.key}' in repo.nix")
        (builtins.filter (e: removedKeyOf e.key == null) undeclared);

      badType = map
        (e: "key '${e.key}' in repo.nix failed its schema: expected ${merged.schema.${e.key}.type}")
        (builtins.filter (e: merged.schema ? ${e.key} && !(typeOk e.key merged.schema.${e.key} e.value)) flat);

      missing = map (k: "required key '${k}' is not set in repo.nix or any pack default")
        (builtins.filter
          (k: (merged.schema.${k}.required or false) && !(builtins.elem k (map (e: e.key) (flatten merged.schema "" resolved))))
          (builtins.attrNames merged.schema));

      blocks = lib.concatMap
        (e: blockErrors e.key merged.schema.${e.key} e.value)
        (builtins.filter
          (e: merged.schema ? ${e.key} && merged.schema.${e.key}.type == "attrsOf" && builtins.isAttrs e.value)
          flat);

      errors = unknown ++ badType ++ blocks ++ missing;
    in
    if errors == [ ]
    then resolved
    else throw "mkGolden: repo.nix is not valid:\n  ${lib.concatStringsSep "\n  " errors}";
}
