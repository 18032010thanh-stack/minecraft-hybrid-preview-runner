"""Java JSON parent/texture resolution and deterministic blockstate selection.

Unsupported runtime item selectors are rejected; no guessed visual replacement.
"""
from __future__ import annotations
from copy import deepcopy
import hashlib
import json
from .errors import AssetError, MissingAsset, UnsupportedAsset
from .packs import asset_path, resource_id


def stable_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True).encode()).hexdigest()


def canonical_id(value):
    return ":".join(resource_id(value))


def _predicate(condition, properties):
    if not isinstance(condition, dict):
        raise AssetError("Multipart condition must be an object")
    result = True
    for key, wanted in condition.items():
        if key in ("OR", "AND"):
            if not isinstance(wanted, list) or not wanted:
                raise AssetError(f"{key} condition must be a nonempty list")
            values = [_predicate(c, properties) for c in wanted]
            result &= any(values) if key == "OR" else all(values)
            continue
        if not isinstance(wanted, (str, bool, int)):
            raise AssetError(f"Unsupported condition {key}={wanted!r}")
        wanted = str(wanted).lower() if isinstance(wanted, bool) else str(wanted)
        invert = wanted.startswith("!")
        choices = (wanted[1:] if invert else wanted).split("|")
        match = key in properties and str(properties[key]).lower() in choices
        result &= not match if invert else match
    return bool(result)


def _variant_matches(key, properties):
    if not key:
        return True
    conditions = {}
    for piece in key.split(","):
        if "=" not in piece:
            raise AssetError(f"Malformed variant key {key!r}")
        prop, value = piece.split("=", 1)
        if prop in conditions:
            raise AssetError(f"Duplicate property in variant {key!r}")
        conditions[prop] = value
    return _predicate(conditions, properties)


def _select_weighted(value, seed):
    options = value if isinstance(value, list) else [value]
    if not options or any(not isinstance(x, dict) for x in options):
        raise AssetError("Blockstate apply must be a model object or nonempty array")
    weights = [x.get("weight", 1) for x in options]
    if any(isinstance(x, bool) or not isinstance(x, int) or x < 1 for x in weights):
        raise AssetError("Model weights must be positive integers")
    pick = int(stable_hash(seed), 16) % sum(weights)
    for option, weight in zip(options, weights):
        if pick < weight:
            out = deepcopy(option)
            if "model" not in out:
                raise AssetError("Blockstate model is absent")
            out["model"] = canonical_id(out["model"])
            for axis in ("x", "y"):
                angle = out.get(axis, 0)
                if angle not in (0, 90, 180, 270):
                    raise UnsupportedAsset(f"Blockstate {axis} rotation {angle}")
                out[axis] = angle
            out["uvlock"] = bool(out.get("uvlock", False))
            return out
        pick -= weight
    raise AssertionError("Weighted selection failed")


class ModelResolver:
    def __init__(self, pack, *, max_parent_depth=64):
        self.pack = pack
        self.max_parent_depth = max_parent_depth
        self._models = {}
        self._states = {}
        self.metrics = pack.metrics

    def model(self, name, _trail=()):
        name = canonical_id(name)
        if name in _trail:
            raise AssetError("Model parent cycle: " + " -> ".join((*_trail, name)))
        if len(_trail) > self.max_parent_depth:
            raise AssetError("Model parent depth limit exceeded")
        if name in self._models:
            self.metrics.count("model_cache_hits")
            return deepcopy(self._models[name])
        if name in ("minecraft:builtin/generated", "minecraft:builtin/entity"):
            return {"_builtin": name.split("/")[-1], "textures": {}, "elements": [], "_dependencies": []}
        path = asset_path("models", name)
        raw = self.pack.read_json(path)
        if not isinstance(raw, dict):
            raise AssetError(f"Model is not an object: {name}")
        if raw.get("loader"):
            raise UnsupportedAsset(f"Custom model loader: {raw['loader']}")
        parent = self.model(raw["parent"], (*_trail, name)) if "parent" in raw else {}
        result = deepcopy(parent)
        result.update({k: deepcopy(v) for k, v in raw.items() if k not in ("parent", "textures", "display")})
        result["textures"] = {**parent.get("textures", {}), **raw.get("textures", {})}
        result["display"] = {**parent.get("display", {}), **raw.get("display", {})}
        result.setdefault("elements", [])
        result["_model_id"] = name
        result["_dependencies"] = list(dict.fromkeys([*parent.get("_dependencies", []), path]))
        result["_content_key"] = stable_hash({k: v for k, v in result.items() if not k.startswith("_")})
        self._models[name] = deepcopy(result)
        self.metrics.count("models_resolved")
        return result

    def texture(self, value, model):
        seen = set()
        while value.startswith("#"):
            key = value[1:]
            if key in seen:
                raise AssetError(f"Texture variable cycle: {key}")
            seen.add(key)
            if key not in model.get("textures", {}):
                raise MissingAsset(f"Undefined texture #{key} in {model.get('_model_id')}")
            value = model["textures"][key]
            if not isinstance(value, str):
                raise AssetError(f"Invalid texture variable #{key}")
        return canonical_id(value)

    def blockstate(self, name, properties=None, *, position=(0, 0, 0), seed=0):
        name = canonical_id(name)
        properties = properties or {}
        if name not in self._states:
            self._states[name] = self.pack.read_json(asset_path("blockstates", name))
        state = self._states[name]
        if not isinstance(state, dict):
            raise AssetError("Blockstate must be an object")
        if "variants" in state and "multipart" in state:
            raise UnsupportedAsset("Both variants and multipart in one blockstate")
        key = [name, properties, list(position), seed]
        if "variants" in state:
            matches = [(k, v) for k, v in state["variants"].items() if _variant_matches(k, properties)]
            if len(matches) != 1:
                raise AssetError(f"Expected one variant for {name}{properties}, found {len(matches)}")
            return [_select_weighted(matches[0][1], [key, matches[0][0]])]
        if "multipart" in state:
            result = []
            for index, part in enumerate(state["multipart"]):
                if not isinstance(part, dict) or "apply" not in part:
                    raise AssetError("Malformed multipart application")
                if "when" not in part or _predicate(part["when"], properties):
                    result.append(_select_weighted(part["apply"], [key, index]))
            return result
        raise UnsupportedAsset(f"No supported variants/multipart in {name}")

    def item(self, name, *, properties=None):
        """Simple Java item definitions + legacy model path; selectors fail closed."""
        name = canonical_id(name)
        path = asset_path("items", name)
        if path in self.pack:
            root = self.pack.read_json(path)
            definition = root.get("model", {})
            kind = definition.get("type", "")
            if kind not in ("minecraft:model", "model"):
                raise UnsupportedAsset(f"Item {name} needs runtime selector {kind!r}; supply its evaluated model explicitly")
            if definition.get("tints"):
                raise UnsupportedAsset(f"Item {name} requires explicit evaluated tint providers")
            return self.model(definition["model"])
        namespace, value = resource_id(name)
        model = self.model(f"{namespace}:item/{value}")
        if model.get("overrides"):
            raise UnsupportedAsset("Legacy item overrides need an explicitly selected runtime model")
        return model

    def dependencies(self, name, *, kind="model", properties=None, position=(0, 0, 0)):
        """Resolve only selected model chain and textures, including animation metadata."""
        if kind == "block":
            applications = self.blockstate(name, properties, position=position)
            models = [self.model(a["model"]) for a in applications]
            paths = {asset_path("blockstates", name)}
        elif kind == "item":
            models = [self.item(name)]
            paths = {asset_path("items", name)} if asset_path("items", name) in self.pack else set()
        else:
            models = [self.model(name)]
            paths = set()
        for model in models:
            paths.update(model["_dependencies"])
            values = [f["texture"] for e in model.get("elements", []) for f in e.get("faces", {}).values()]
            values += ["#" + k for k in model.get("textures", {}) if k.startswith("layer")]
            for value in values:
                tex = asset_path("textures", self.texture(value, model), ".png")
                if tex not in self.pack:
                    raise MissingAsset(tex)
                paths.add(tex)
                if tex + ".mcmeta" in self.pack:
                    paths.add(tex + ".mcmeta")
        return sorted(paths)
