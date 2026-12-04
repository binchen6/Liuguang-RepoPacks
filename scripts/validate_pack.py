#!/usr/bin/env python3
"""资源包结构与一致性自检脚本（仅标准库，无外部依赖）。

用法：
  py scripts/validate_pack.py                          # 校验 packs/ 下全部包与 manifest.json 一致性
  py scripts/validate_pack.py --pack packs/<id>        # 只校验单个包目录
  py scripts/validate_pack.py --zip dist/<id>-v<x.y.z>.zip
                                                       # 校验 ZIP：根目录 pack.json、允许的扩展名、
                                                       # scriptFile 存在、体积与条目上限；若清单中已有该 id
                                                       # 且 --zip 从公开地址发布过，可加 --verify-sha 对照清单摘要
  py scripts/validate_pack.py --manifest manifest.json # 指定清单路径

退出码：0 全部通过；1 存在错误。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

MAX_MANIFEST_BYTES = 2 * 1024 * 1024
MAX_ZIP_BYTES = 32 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 64 * 1024 * 1024
MAX_ENTRIES = 1024
ALLOWED_SUFFIXES = {".json", ".js", ".md", ".txt", ""}
ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
VERSION_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")
SHA_PATTERN = re.compile(r"^[0-9a-fA-F]{64}$")
KINDS = {"alias", "js", "cms", "bili-preset", "info"}


def load_json(path: Path):
    text = path.read_text(encoding="utf-8-sig")
    return json.loads(text)


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)

    def finish(self) -> int:
        for warning in self.warnings:
            print(f"[警告] {warning}")
        for error in self.errors:
            print(f"[错误] {error}")
        if self.errors:
            print(f"未通过：{len(self.errors)} 个错误，{len(self.warnings)} 个警告")
            return 1
        print(f"通过（{len(self.warnings)} 个警告）")
        return 0


def check_pack_json(pack_json: dict, source: str, report: Report, advanced: bool = False) -> str:
    pack_id = str(pack_json.get("id") or "")
    if not ID_PATTERN.match(pack_id):
        report.error(f"{source}: id 「{pack_id}」不合法（1-64 个 ASCII 字母/数字/连字符/下划线）")
    version = str(pack_json.get("version") or "")
    if not VERSION_PATTERN.match(version.strip().lstrip("vV")):
        report.error(f"{source}: version 「{version}」需为主.次.修订三段数字")
    if not str(pack_json.get("name") or "").strip():
        report.error(f"{source}: 缺少 name")

    restrict = bool(pack_json.get("restrictToRepository"))
    hosts = pack_json.get("matchHosts") or []
    if restrict and not (hosts or pack_json.get("repositoryFingerprints") or pack_json.get("matchRepositoryUrls")):
        report.error(f"{source}: restrictToRepository=true 但未声明 matchHosts")

    sites = pack_json.get("sites") or []
    seen_keys: dict[str, str] = {}
    for index, rule in enumerate(sites):
        where = f"{source} sites[{index}]"
        key = str(rule.get("key") or "")
        api = str(rule.get("api") or "")
        if not key and not api:
            report.error(f"{where}: 规则缺少 key 和 api，至少填写一项")
        if key:
            if key in seen_keys:
                report.error(f"{where}: key 「{key}」在本包内重复（ sites[{seen_keys[key]}]）")
            else:
                seen_keys[key] = str(index)
        kind = str(rule.get("kind") or "").lower()
        if kind not in KINDS | ({"protocol"} if advanced else set()):
            report.error(f"{where}: kind 「{rule.get('kind')}」不受支持（可选 {sorted(KINDS)}）")
            continue
        if advanced and (not rule.get("requires") or not all(isinstance(c, str) for c in rule["requires"])):
            report.error(f"{where}: 扩展规则必须声明非空 requires 能力列表")
        if rule.get("reuseIdentities") and ("rule-reuse-v1" not in rule.get("requires", []) or not all(SHA_PATTERN.fullmatch(s) for s in rule["reuseIdentities"])):
            report.error(f"{where}: 共享规则必须声明 rule-reuse-v1 和有效的 SHA-256 站点身份")
        if kind == "protocol" and ("http-json-v1" not in rule.get("requires", []) or not isinstance(rule.get("protocol", {}).get("requests"), dict)):
            report.error(f"{where}: 声明式协议缺少 http-json-v1 能力或 requests")
        if kind == "js":
            script = str(rule.get("scriptFile") or "")
            if not script:
                report.error(f"{where}: js 规则缺少 scriptFile")
            elif Path(script).is_absolute() or ".." in Path(script).parts:
                report.error(f"{where}: scriptFile 必须是包内相对路径：{script}")
        elif kind == "alias":
            if not str(rule.get("aliasApi") or "").strip():
                report.error(f"{where}: alias 规则缺少 aliasApi")
        elif kind == "cms":
            if not str(rule.get("endpoint") or "").strip():
                report.error(f"{where}: cms 规则缺少 endpoint")
        elif kind == "info":
            if not str(rule.get("message") or "").strip():
                report.warn(f"{where}: info 规则建议填写 message")
        if rule.get("overrideUniversal"):
            report.warn(f"{where}: overrideUniversal=true，请确认已在包说明中附通用层误判的复现与验证结果")
    extension = pack_json.get("extensions")
    if extension and extension.get("schemaVersion") == 1 and not advanced:
        check_pack_json({**pack_json, "sites": extension.get("sites", []), "extensions": None}, source + " extensions", report, True)
    return pack_id


def check_pack_directory(pack_dir: Path, report: Report) -> dict:
    pack_json_path = pack_dir / "pack.json"
    if not pack_json_path.is_file():
        report.error(f"{pack_dir}: 缺少 pack.json")
        return {}
    try:
        pack_json = load_json(pack_json_path)
    except (OSError, ValueError) as exc:
        report.error(f"{pack_json_path}: 读取或解析失败（{exc}）")
        return {}
    pack_id = check_pack_json(pack_json, str(pack_json_path), report)

    directory_name = pack_dir.name
    if pack_id and pack_id != directory_name:
        report.warn(f"{pack_dir}: 目录名 {directory_name} 与 pack.json id {pack_id} 不一致")

    for script_rule in pack_json.get("sites") or []:
        if str(script_rule.get("kind") or "").lower() != "js":
            continue
        script = str(script_rule.get("scriptFile") or "")
        if not script or Path(script).is_absolute() or ".." in Path(script).parts:
            continue
        if not (pack_dir / script).is_file():
            report.error(f"{pack_dir}: scriptFile 「{script}」在包目录中不存在")

    for child in sorted(pack_dir.rglob("*")):
        if child.is_file() and child.suffix.lower() not in ALLOWED_SUFFIXES:
            report.error(f"{child}: 目录源文件扩展名 {child.suffix} 不在允许列表（发布 ZIP 会被客户端拒绝）")
    return pack_json


def check_zip(zip_path: Path, report: Report) -> dict | None:
    size = zip_path.stat().st_size
    if size > MAX_ZIP_BYTES:
        report.error(f"{zip_path}: ZIP 超过 32 MiB 上限（{size} 字节）")
    sha256 = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    print(f"[信息] {zip_path.name}: {size} 字节, sha256={sha256}")
    try:
        with zipfile.ZipFile(zip_path) as archive:
            names = archive.namelist()
            if len(names) > MAX_ENTRIES:
                report.error(f"{zip_path}: 条目数超过 1024")
            root_pack = "pack.json" in names
            if not root_pack:
                report.error(f"{zip_path}: ZIP 根目录未直接包含 pack.json")
            total = 0
            seen: set[str] = set()
            for info in archive.infolist():
                normalized = info.filename.rstrip("/")
                if normalized in seen:
                    report.error(f"{zip_path}: 重复条目 {info.filename}")
                seen.add(normalized)
                if ":" in info.filename or info.filename.startswith("/") or ".." in Path(info.filename).parts:
                    report.error(f"{zip_path}: 可疑路径 {info.filename}")
                suffix = Path(info.filename).suffix.lower()
                if info.filename and not info.filename.endswith("/") and suffix not in ALLOWED_SUFFIXES:
                    report.error(f"{zip_path}: 条目扩展名 {suffix or '(无)'} 不在允许列表：{info.filename}")
                total += info.file_size
                if total > MAX_UNCOMPRESSED_BYTES:
                    report.error(f"{zip_path}: 解压后总大小超过 64 MiB")
                    break
            pack_json = None
            if root_pack:
                try:
                    pack_json = json.loads(archive.read("pack.json").decode("utf-8-sig"))
                    check_pack_json(pack_json, f"{zip_path}!pack.json", report)
                    zip_name = zip_path.name
                    expected = f"{pack_json.get('id')}-v{pack_json.get('version')}.zip"
                    if zip_name != expected:
                        report.warn(f"{zip_path}: 文件名建议为 {expected}")
                except (ValueError, KeyError) as exc:
                    report.error(f"{zip_path}!pack.json: 解析失败（{exc}）")
            for script_rule in (pack_json or {}).get("sites") or []:
                if str(script_rule.get("kind") or "").lower() != "js":
                    continue
                script = str(script_rule.get("scriptFile") or "")
                if script and script not in names:
                    report.error(f"{zip_path}: scriptFile 「{script}」不在 ZIP 内")
    except zipfile.BadZipFile as exc:
        report.error(f"{zip_path}: 不是有效的 ZIP（{exc}）")
        return None
    return {"sha256": sha256, "size": size, "pack": pack_json}


def check_manifest(manifest_path: Path, report: Report) -> list[dict]:
    try:
        raw = manifest_path.read_bytes()
    except OSError as exc:
        report.error(f"{manifest_path}: 读取失败（{exc}）")
        return []
    if len(raw) > MAX_MANIFEST_BYTES:
        report.error(f"{manifest_path}: 清单超过 2 MiB")
    try:
        manifest = json.loads(raw.decode("utf-8-sig"))
    except ValueError as exc:
        report.error(f"{manifest_path}: JSON 解析失败（{exc}）")
        return []
    if manifest.get("schemaVersion") != 1:
        report.error(f"{manifest_path}: schemaVersion 必须为 1")
    entries = manifest.get("packs")
    if not isinstance(entries, list) or not entries:
        report.error(f"{manifest_path}: 缺少 packs 数组")
        return []
    seen_ids: set[str] = set()
    for index, entry in enumerate(entries):
        where = f"{manifest_path} packs[{index}]"
        pack_id = str(entry.get("id") or "")
        if not ID_PATTERN.match(pack_id):
            report.error(f"{where}: id 「{pack_id}」不合法")
        elif pack_id.lower() in seen_ids:
            report.error(f"{where}: id 「{pack_id}」重复")
        else:
            seen_ids.add(pack_id.lower())
        if not VERSION_PATTERN.match(str(entry.get("version") or "").strip().lstrip("vV")):
            report.error(f"{where}: version 无效")
        if not SHA_PATTERN.match(str(entry.get("sha256") or "")):
            report.error(f"{where}: sha256 必须为 64 位十六进制")
        download_url = str(entry.get("downloadUrl") or "")
        if not download_url.startswith(("https://",)):
            report.error(f"{where}: downloadUrl 必须是公开 HTTPS 地址")
        if not hosts_or_keywords(entry):
            report.error(f"{where}: 缺少 matchHosts / matchUrlKeywords / matchSiteApis 中的至少一项匹配条件")
        size_bytes = entry.get("sizeBytes")
        if size_bytes is not None and size_bytes <= 0:
            report.warn(f"{where}: sizeBytes 已填写但为 {size_bytes}，应与实际 ZIP 大小一致")
    aliases = manifest.get("aliases", {})
    if not isinstance(aliases, dict):
        report.error(f"{manifest_path}: aliases 必须为对象")
    else:
        for old_id, target in aliases.items():
            if not ID_PATTERN.fullmatch(old_id) or old_id.lower() in seen_ids or not isinstance(target, str) or target.lower() not in seen_ids:
                report.error(f"{manifest_path}: aliases 必须从非活动旧 ID 指向唯一活动 ID")
    return entries


def hosts_or_keywords(entry: dict) -> bool:
    return bool(entry.get("matchHosts") or entry.get("matchUrlKeywords") or entry.get("matchSiteApis") or entry.get("repositoryFingerprints") or entry.get("matchRepositoryUrls"))


def cross_check(entries: list[dict], pack_dirs: dict[str, Path], report: Report) -> None:
    for entry in entries:
        pack_id = str(entry.get("id") or "")
        if pack_id not in pack_dirs:
            report.warn(f"manifest: 包 {pack_id} 在 packs/ 下没有对应目录（历史包可忽略）")
            continue
        pack_json = load_json(pack_dirs[pack_id] / "pack.json") if (pack_dirs[pack_id] / "pack.json").is_file() else {}
        if not pack_json:
            continue
        if str(pack_json.get("version") or "") != str(entry.get("version") or ""):
            report.error(
                f"manifest vs packs/{pack_id}: 版本不一致（清单 {entry.get('version')} / pack.json {pack_json.get('version')}）"
            )
        site_count = entry.get("siteCount")
        if site_count is not None and site_count != len(pack_json.get("sites") or []):
            report.error(
                f"manifest vs packs/{pack_id}: siteCount {site_count} 与规则数 {len(pack_json.get('sites') or [])} 不一致"
            )
    for pack_id in pack_dirs:
        if pack_id not in {str(e.get("id") or "") for e in entries}:
            report.warn(f"packs/{pack_id}: 尚未登记进 manifest.json（新包请先发布 Release 再更新清单）")


def main() -> int:
    parser = argparse.ArgumentParser(description="流光影院资源包自检")
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parent.parent, help="仓库根目录")
    parser.add_argument("--manifest", type=Path, default=None, help="清单路径（默认 <repo>/manifest.json）")
    parser.add_argument("--pack", type=Path, default=None, help="只校验指定包目录")
    parser.add_argument("--zip", type=Path, default=None, help="额外校验一个 ZIP 文件")
    args = parser.parse_args()

    report = Report()
    manifest_path = args.manifest or (args.repo / "manifest.json")

    pack_dirs: dict[str, Path] = {}
    if args.pack:
        pack_dirs[args.pack.name] = args.pack
    else:
        packs_root = args.repo / "packs"
        if packs_root.is_dir():
            for child in sorted(packs_root.iterdir()):
                if child.is_dir() and not child.name.startswith("."):
                    pack_dirs[child.name] = child

    for name, directory in pack_dirs.items():
        result = check_pack_directory(directory, report)
        if result:
            print(f"[信息] pack {name}: {len(result.get('sites') or [])} 条规则")

    if manifest_path.is_file():
        entries = check_manifest(manifest_path, report)
        if pack_dirs:
            cross_check(entries, pack_dirs, report)
    else:
        report.warn(f"未找到清单 {manifest_path}，跳过清单校验")

    if args.zip:
        check_zip(args.zip, report)

    return report.finish()


if __name__ == "__main__":
    sys.exit(main())
