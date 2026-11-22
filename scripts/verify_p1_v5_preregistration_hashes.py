"""Read-only SHA-256 and LF line-ending verifier for P1V5 preregistration v5.1."""
from __future__ import annotations

import hashlib
import json
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PINNED_SHA256 = {
    "configs/p1v3_algorithm_manifest.yaml": (
        "4444709F243050BF14D3B48E20D253286EEBF70958BD851533F6C28AA98A7B28"
    ),
    "configs/p1_v4_causalarena_tranche50_incremental38_runner.yaml": (
        "7DBC276CEB2CB9C27B300AB38956480D651699C3733E363DDE9C27B73275FADF"
    ),
    "data/raw/t05/py-tetrad/pytetrad/resources/tetrad-current.jar": (
        "5A3BA56ADECE35DA8A209B39DB8B8BF29D4037FB79ED56C4B63F8D3B4C1A7051"
    ),
    "environment.lock": (
        "1271CC1D648B95AD771BD9AEF80FA6ED21108D4041F8912B8BA81D97F5710DD4"
    ),
    "pyproject.toml": (
        "B4F12EF304924B5EAF49BE52EC3BF0D2AAF2167D29AE99B9584D9E31C95DC5A4"
    ),
    "src/fourgraph/__init__.py": (
        "03840C4DF5FC327973A31928D57763B44119990D8077CD2A91F9F9128E79BAEA"
    ),
    "src/fourgraph/causalds_access.py": (
        "B0F84D93902E4F03E95B93CE5F31CC126D292C57B1ED8D3B9C8B6775B267AAF6"
    ),
    "src/fourgraph/causalds_public.py": (
        "9283D59F1828D1212D14917C86EC394123B17571C7E776A0C4FF4AA6C4B6F7B5"
    ),
    "src/fourgraph/conformance_audit.py": (
        "8C14849B249E46838720F2D7C76969B06EFD66B6ED5C2B169F4456A5F2D93C26"
    ),
    "src/fourgraph/graph_contract.py": (
        "C0EAFB5B15D1B0AFDF4D37020C5D70B428C1BDF302C29C125C3D57D7B83563AA"
    ),
    "src/fourgraph/llm_backend.py": (
        "D8C3832184028FEDC309A353D37005975F9169BCA830406EE34F7289608EC4D6"
    ),
    "src/fourgraph/p1_generation.py": (
        "0782337D96DBAC330100A062B64C1C0053E85973C662DA5D8A80E00BBB0C5D1C"
    ),
    "src/fourgraph/p1_stories.py": (
        "73915B96BBD7E690FB95E6C7D8CDAB7B88C815655255FEC54E31597BED6A1F81"
    ),
    "src/fourgraph/partial_graph.py": (
        "C303359DD2D1B955E895AA34719AE7F80BF2AAE50985F0A383028532A622BB35"
    ),
    "src/fourgraph/reasoner.py": (
        "A569572F039BD1EEDB69DF2E7F689E6E5616CCD858EE075E914E6DEAD0BA31BF"
    ),
    "src/fourgraph/semantic_stress_dev_contract.py": (
        "5C6451B4A6C26748898C4D0B0F799C05B080548886360CFDAA4EC585CF65FE0C"
    ),
    "src/fourgraph/semantic_stress_tooling.py": (
        "FEE1AEC7756290BD89D1820A40DD8DAD891FBAB788D7F1AA6B86E22851F94417"
    ),
    "reports/paper/p1_v5_preregistration_draft.md": (
        "1657AB699266034B45597AD352827A12FFB9D81651963856662C72C69CAEA8FE"
    ),
    "reports/paper/p1_v5_preregistration_draft_v2.md": (
        "CEE663A3F7903E62BADA82B45FEF048337505BFD87949CC119DF1B07A8F792C0"
    ),
    "reports/paper/p1_v5_preregistration_draft_v3.md": (
        "1D467B45CF629ABE714AB3031115DD0883097DC3322D5E24EF7E95E3D9F4814D"
    ),
    "reports/paper/p1_v5_preregistration_draft_v4.md": (
        "D1A6AA3A52A8C8A891BF7C8A32FAEFFF565A388ABBFEE3FD8AF00CF8EB061CC3"
    ),
    "reports/paper/p1_v5_preregistration_draft_v5.md": (
        "A710BB4F7F6907E8C7E080214AFB1E55665AB809007E7B7AB2D15416C014413E"
    ),
}

V5_1_REL_PATH = "reports/paper/p1_v5_preregistration_draft_v5_1.md"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def inspect_text_bytes(path: Path) -> dict[str, object]:
    raw = path.read_bytes()
    ends_with_lf = raw.endswith(b"\n")
    ends_with_double_lf = raw.endswith(b"\n\n")
    return {
        "bytes": len(raw),
        "cr_bytes": raw.count(b"\r"),
        "ends_with_lf": ends_with_lf,
        "ends_with_double_lf": ends_with_double_lf,
        "ends_with_single_lf": ends_with_lf and not ends_with_double_lf,
        "has_utf8_bom": raw.startswith(b"\xef\xbb\xbf"),
        "read_only": not bool(path.stat().st_mode & stat.S_IWRITE),
        "sha256": hashlib.sha256(raw).hexdigest().upper(),
    }


def main() -> int:
    errors: list[str] = []
    pinned_results: dict[str, dict[str, object]] = {}

    for rel, expected in PINNED_SHA256.items():
        target = ROOT / rel
        if not target.is_file():
            errors.append(f"MISSING_FILE:{rel}")
            pinned_results[rel] = {"exists": False, "expected_sha256": expected}
            continue
        actual = sha256_file(target)
        matched = actual == expected
        if not matched:
            errors.append(f"HASH_MISMATCH:{rel}:{actual}!={expected}")
        pinned_results[rel] = {
            "exists": True,
            "bytes": target.stat().st_size,
            "expected_sha256": expected,
            "actual_sha256": actual,
            "match": matched,
        }

    gitattributes_path = ROOT / ".gitattributes"
    if not gitattributes_path.is_file():
        errors.append("MISSING_FILE:.gitattributes")
        gitattributes_ok = False
    else:
        lines = [
            line.strip()
            for line in gitattributes_path.read_text(encoding="utf-8").splitlines()
        ]
        gitattributes_ok = "*.md text eol=lf" in lines
        if not gitattributes_ok:
            errors.append("MISSING_MD_LF_RULE_IN_GITATTRIBUTES")

    editorconfig_path = ROOT / ".editorconfig"
    if not editorconfig_path.is_file():
        errors.append("MISSING_FILE:.editorconfig")
        editorconfig_ok = False
    else:
        ec_lines = {
            line.strip()
            for line in editorconfig_path.read_text(encoding="utf-8").splitlines()
        }
        required_ec = {
            "end_of_line = lf",
            "insert_final_newline = true",
            "trim_final_newlines = true",
        }
        editorconfig_ok = required_ec.issubset(ec_lines)
        if not editorconfig_ok:
            errors.append("MISSING_LF_RULES_IN_EDITORCONFIG")

    v5_1_path = ROOT / V5_1_REL_PATH
    if not v5_1_path.is_file():
        errors.append(f"MISSING_FILE:{V5_1_REL_PATH}")
        v5_1_info: dict[str, object] = {"exists": False}
    else:
        v5_1_info = {"exists": True, **inspect_text_bytes(v5_1_path)}
        if v5_1_info["cr_bytes"] != 0:
            errors.append(f"CR_BYTES_DETECTED:{V5_1_REL_PATH}:{v5_1_info['cr_bytes']}")
        if not v5_1_info["ends_with_lf"]:
            errors.append(f"MISSING_TRAILING_LF:{V5_1_REL_PATH}")
        if v5_1_info["ends_with_double_lf"]:
            errors.append(f"DOUBLE_TRAILING_LF:{V5_1_REL_PATH}")
        if v5_1_info["has_utf8_bom"]:
            errors.append(f"UTF8_BOM_DETECTED:{V5_1_REL_PATH}")
        if not v5_1_info["read_only"]:
            errors.append(f"NOT_READ_ONLY:{V5_1_REL_PATH}")

    report = {
        "status": "PASS" if not errors else "FAIL",
        "gitattributes_md_lf": gitattributes_ok,
        "editorconfig_lf_rules": editorconfig_ok,
        "pinned_files": pinned_results,
        "v5_1": {V5_1_REL_PATH: v5_1_info},
        "errors": errors,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())

