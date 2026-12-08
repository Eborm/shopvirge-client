"""Generate the Python client from ../openapi.json and sync the package version."""

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT.parent / "openapi.json"
PKG = ROOT / "shop_virge_api_client"


def suffix_titles(spec: dict) -> dict:
    # FastAPI emits X-Input / X-Output schema pairs that share the title "X".
    # Without unique titles openapi-python-client drops them (e.g. ShopConfig).
    for name, schema in spec.get("components", {}).get("schemas", {}).items():
        for suffix in ("Input", "Output"):
            if name.endswith(f"-{suffix}"):
                title = schema.get("title", name[: -len(suffix) - 1])
                if not title.endswith(suffix):
                    schema["title"] = f"{title} {suffix}"
    return spec


def drop_update_defaults(spec: dict) -> dict:
    # Update schemas inherit field defaults from their create counterparts
    # (e.g. ProductUpdate.stock default 1). The generator turns those into
    # constructor defaults and always serializes them, so a partial update
    # would silently overwrite the field. Update fields must default to UNSET.
    for name, schema in spec.get("components", {}).get("schemas", {}).items():
        if name.endswith("Update"):
            for prop in schema.get("properties", {}).values():
                prop.pop("default", None)
    return spec


def drop_nullable_ref_object_defaults(spec: dict) -> dict:
    # openapi-python-client only accepts `default: null` on a nullable $ref
    # (e.g. ProductWithDefaultPrice.prices has `default: {}`). Otherwise it
    # drops the model, every model referencing it and the response parsers
    # that use them, so successful responses come back as parsed=None.
    for schema in spec.get("components", {}).get("schemas", {}).values():
        for prop in schema.get("properties", {}).values():
            refs = any("$ref" in option for option in prop.get("anyOf", []))
            if refs and isinstance(prop.get("default"), dict):
                del prop["default"]
    return spec


def normalize(spec: dict) -> dict:
    return drop_nullable_ref_object_defaults(drop_update_defaults(suffix_titles(spec)))


# The generator exits 0 even when it drops schemas or response parsers.
GENERATOR_PROBLEMS = re.compile(r"^(WARNING|Unable to process)", re.MULTILINE)


def find_package(out: Path) -> Path:
    # Depending on the generator version the package is either `out` itself
    # or a directory inside it.
    if (out / "client.py").exists():
        return out
    for candidate in out.iterdir():
        if candidate.is_dir() and (candidate / "client.py").exists():
            return candidate
    raise SystemExit(
        f"Generated package not found in {out}: {sorted(p.name for p in out.iterdir())}"
    )


def main() -> None:
    spec = json.loads(SPEC.read_text())
    with tempfile.TemporaryDirectory() as tmp:
        patched = Path(tmp) / "openapi.json"
        patched.write_text(json.dumps(normalize(spec)))
        out = Path(tmp) / "out"
        result = subprocess.run(
            [
                "openapi-python-client",
                "generate",
                "--path",
                str(patched),
                "--config",
                str(ROOT / "config.yml"),
                "--meta",
                "none",
                "--output-path",
                str(out),
                "--overwrite",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        output = result.stdout + result.stderr
        print(output)
        result.check_returncode()
        if GENERATOR_PROBLEMS.search(output):
            raise SystemExit(
                "openapi-python-client reported problems (see above); "
                "the generated client would be incomplete. Fix them in normalize()."
            )
        shutil.rmtree(PKG, ignore_errors=True)
        shutil.copytree(find_package(out), PKG)
        (PKG / "py.typed").touch()  # PEP 561 marker, not emitted by --meta none

    pyproject = ROOT / "pyproject.toml"
    pyproject.write_text(
        re.sub(
            r'(?m)^version = ".*"$',
            f'version = "{spec["info"]["version"]}"',
            pyproject.read_text(),
            count=1,
        )
    )


if __name__ == "__main__":
    main()
