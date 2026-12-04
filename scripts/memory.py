"""Deterministic memory ledger; semantic/privacy decisions belong to the agent."""
import argparse
import copy
from contextlib import contextmanager
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unicodedata
from uuid import UUID

HEADER = "# Observations\n\n格式與處理規則見 ../rules/MEMORY.md；無觀察時保持空白。\n"
SECTIONS = ("觀察", "意義與適用條件", "尚待確認")


class MemoryError(Exception):
    def __init__(self, message, code=2):
        super().__init__(message)
        self.code = code


def require(condition, message):
    if not condition:
        raise MemoryError(message)


def stamp(value):
    require(isinstance(value, str), "時間必須是字串")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        require(dt.utcoffset() is not None, "時間必須含時區")
    except ValueError as exc:
        raise MemoryError("無效時間") from exc


def uid(value, prefix):
    require(isinstance(value, str) and value.startswith(prefix), "無效 ID")
    try:
        require(str(UUID(value[len(prefix):])) == value[len(prefix):], "ID 需 canonical UUID")
    except ValueError as exc:
        raise MemoryError("無效 UUID") from exc


def digest(data):
    return None if data is None else hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def read(path):
    return path.read_bytes() if path.exists() else None


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".memory-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def scope(value):
    require(isinstance(value, str) and re.fullmatch(r"(global|loom|project:[A-Za-z0-9_-]+)", value),
            "無效 scope")


def nonempty(value, label):
    require(isinstance(value, str) and bool(value.strip()), label + " 不可為空")


class Store:
    def __init__(self, root, allowed=()):
        self.root = Path(root).resolve()
        self.observations = self.root / "memory/OBSERVATIONS.md"
        self.operations = self.root / "memory/operations"
        self.allowed = {Path(p).resolve() for p in allowed}

    def local(self, locator):
        p = Path(locator)
        return (p if p.is_absolute() else self.root / p).resolve()

    def target(self, locator, internal=False):
        p = self.local(locator)
        if internal:
            require(p.is_relative_to(self.operations), "操作副本越界")
            return p
        if p == self.observations:
            return p
        if p.is_relative_to(self.root):
            rel = p.relative_to(self.root)
            require(p.suffix == ".md" and rel.parts[0] in
                    {"rules", "infra-dev", "personal-skills", "openspec", "projects", "contexts"},
                    "目的地不在知識文件範圍")
            require(not any(part.startswith(".") for part in rel.parts), "禁止隱藏路徑")
        else:
            require(p in self.allowed and p.suffix == ".md", "外部文件需 --allow-document 明確指定")
        return p

    @contextmanager
    def lock(self):
        self.operations.mkdir(parents=True, exist_ok=True)
        path = self.operations / ".lock"
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            raise MemoryError("記憶鎖已存在；確認持有程序結束後才移除殘留鎖", 3) from exc
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                stream.write(str(os.getpid()))
            yield
        finally:
            path.unlink()

    def sources(self, items, prospective=(), check_exists=True):
        require(isinstance(items, list) and items, "sources 不可為空")
        result = []
        for item in items:
            require(isinstance(item, dict) and set(item) == {"locator", "anchor", "revision"},
                    "來源需 locator、anchor、revision")
            nonempty(item["locator"], "locator")
            for key in ("anchor", "revision"):
                require(item[key] is None or isinstance(item[key], str), "無效來源欄位")
            entry = dict(item)
            if not re.match(r"^https?://", item["locator"]):
                p = self.local(item["locator"])
                require(not check_exists or p.is_file() or p in prospective, "本機來源不存在")
                entry["locator"] = p.as_posix()
            result.append(entry)
        result = [json.loads(s) for s in sorted({canonical(x) for x in result})]
        return result, digest(canonical(result).encode("utf-8"))

    def validate(self, records, prospective=(), check_exists=True):
        seen = set()
        fields = {"id", "recorded_at", "kind", "scope", "evidence", "sources", "source_key",
                  "status", "operation_id", "processing_history", "body"}
        for item in records:
            require(isinstance(item, dict) and set(item) == fields, "觀察欄位不符契約")
            uid(item["id"], "obs-")
            require(item["id"] not in seen, "重複 observation ID")
            seen.add(item["id"])
            uid(item["operation_id"], "op-")
            stamp(item["recorded_at"])
            scope(item["scope"])
            require(item["kind"] in {"lesson", "decision", "preference", "fact"}, "無效 kind")
            require(item["evidence"] in {"explicit_user", "documented", "inferred"}, "無效 evidence")
            require(item["status"] in {"pending", "integrated", "dismissed"}, "無效 status")
            _, key = self.sources(item["sources"], prospective, check_exists)
            require(key == item["source_key"], "source_key 不符")
            require(isinstance(item["body"], dict) and set(item["body"]) == set(SECTIONS), "正文欄位不符")
            for value in item["body"].values():
                nonempty(value, "正文")
                require("\n## " not in value and "\n### " not in value, "正文不可夾帶結構 heading")
            history = item["processing_history"]
            require(isinstance(history, list), "無效 history")
            require(item["status"] == "pending" or history, "已處理觀察需 history")
            for h in history:
                require(set(h) == {"operation_id", "at", "reason", "status", "destinations"}, "history 欄位不符")
                uid(h["operation_id"], "op-")
                stamp(h["at"])
                nonempty(h["reason"], "處理理由")
                require(h["status"] in {"pending", "integrated", "dismissed"}, "history 狀態不符")
                require(isinstance(h["destinations"], list), "destinations 需陣列")
                for dest in h["destinations"]:
                    require(set(dest) == {"path", "anchor"}, "destination 欄位不符")
                    nonempty(dest["path"], "path")
                    nonempty(dest["anchor"], "anchor")
                require(h["status"] != "integrated" or h["destinations"], "integrated 需目的地")
            if history:
                require(history[-1]["status"] == item["status"], "history 與狀態不符")
        return records

    def parse(self, data=None, check_exists=True):
        data = read(self.observations) if data is None else data
        if data is None:
            return []
        text = data.decode("utf-8-sig")
        require(text.startswith(HEADER), "observations 檔頭不符")
        tail = text[len(HEADER):]
        records = []
        pattern = re.compile(r"\n## (obs-[^\n]+)\n\n\x60\x60\x60json\n(.*?)\n\x60\x60\x60\n\n"
                             r"### 觀察\n(.*?)\n\n### 意義與適用條件\n(.*?)\n\n### 尚待確認\n(.*?)(?=\n## obs-|\Z)", re.S)
        pos = 0
        for match in pattern.finditer(tail):
            require(match.start() == pos, "無法解析 observation 區塊")
            meta = json.loads(match[2])
            require(meta["id"] == match[1], "heading ID 不符")
            meta["body"] = dict(zip(SECTIONS, (match[i].strip() for i in (3, 4, 5))))
            records.append(meta)
            pos = match.end()
        require(not tail[pos:].strip(), "有未解析內容")
        return self.validate(records, check_exists=check_exists)

    def render(self, records):
        output = HEADER
        for item in records:
            meta = {k: v for k, v in item.items() if k != "body"}
            output += "\n## " + item["id"] + "\n\n\x60\x60\x60json\n"
            output += json.dumps(meta, ensure_ascii=False, indent=2) + "\n\x60\x60\x60\n\n"
            output += "\n\n".join("### " + key + "\n" + item["body"][key].strip() for key in SECTIONS) + "\n"
        return output.encode("utf-8")

    def event(self, e):
        require(set(e) == {"id", "recorded_at", "kind", "scope", "source_label", "topic", "content"}, "事件欄位不符")
        uid(e["id"], "evt-")
        stamp(e["recorded_at"])
        scope(e["scope"])
        require(e["kind"] in {"work_log", "thought_review"}, "無效事件 kind")
        require(re.fullmatch(r"[a-z0-9-]+", e["topic"]), "topic 需小寫 slug")
        nonempty(e["source_label"], "source_label")
        nonempty(e["content"], "content")
        for key in ("source_label",):
            require("\n" not in e[key] and "\r" not in e[key], "frontmatter 必須單行")
        folder = "work_logs" if e["kind"] == "work_log" else "thought_review"
        path = self.root / "contexts" / folder / (e["recorded_at"][:10] + "_" + e["topic"] + "_" + e["id"][4:] + ".md")
        meta = {k: e[k] for k in ("id", "recorded_at", "kind", "scope", "source_label")}
        meta["l0"] = "事件來源紀錄"
        text = "---\n" + "\n".join(k + ": " + json.dumps(v, ensure_ascii=False) for k, v in meta.items())
        return path, (text + "\n---\n\n" + e["content"].strip() + "\n").encode("utf-8")

    def ledger_path(self, operation_id):
        uid(operation_id, "op-")
        return self.operations / (operation_id + ".json")

    def save(self, ledger):
        atomic(self.ledger_path(ledger["operation_id"]),
               (json.dumps(ledger, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))

    def load(self, operation_id):
        path = self.ledger_path(operation_id)
        require(path.is_file(), "操作不存在")
        ledger = json.loads(path.read_text(encoding="utf-8"))
        require(ledger["operation_id"] == operation_id and ledger["version"] == 1, "操作紀錄不符")
        for entry in ledger["files"]:
            self.target(entry["path"])
            for kind in ("before", "after"):
                if entry[kind + "_hash"] is not None:
                    p = self.target(entry[kind + "_copy"], internal=True)
                    require(p.is_relative_to(self.operations / operation_id), "副本不屬於此操作")
                    require(digest(read(p)) == entry[kind + "_hash"], "復原副本損壞")
        return ledger

    def prepare(self, payload):
        require(isinstance(payload, dict), "payload 需 object")
        required = {"operation_id", "type", "recorded_at", "reason", "observations_hash"}
        optional = {"events", "observations", "merges"} if payload.get("type") == "capture" else {"updates", "decisions"}
        require(required <= set(payload) and set(payload) <= required | optional, "payload 欄位不符")
        require(payload["type"] in {"capture", "reflect"}, "無效操作 type")
        uid(payload["operation_id"], "op-")
        stamp(payload["recorded_at"])
        nonempty(payload["reason"], "reason")
        fingerprint = digest(canonical(payload).encode("utf-8"))
        with self.lock():
            if self.ledger_path(payload["operation_id"]).exists():
                ledger = self.load(payload["operation_id"])
                require(ledger["payload_hash"] == fingerprint, "相同 operation ID 不同 payload")
                return ledger
            before_obs = read(self.observations)
            if digest(before_obs) != payload["observations_hash"]:
                raise MemoryError("observations hash 衝突", 4)
            records = self.parse()
            original_records = copy.deepcopy(records)
            writes = []
            counts = {"added": 0, "merged": 0, "skipped": 0, "integrated": 0, "pending": 0, "dismissed": 0}
            if payload["type"] == "capture":
                prospective = []
                for event in payload.get("events", []):
                    p, data = self.event(event)
                    require(not p.exists(), "事件已存在；重試需沿用 operation ID")
                    prospective.append(p)
                    writes.append((p, data, None))
                incoming = copy.deepcopy(payload.get("observations", []))
                for item in incoming:
                    item["sources"], item["source_key"] = self.sources(item["sources"], prospective)
                    item.setdefault("status", "pending")
                    item.setdefault("processing_history", [])
                    item["operation_id"] = payload["operation_id"]
                    require(item["status"] == "pending" and not item["processing_history"], "新觀察必須 pending")
                self.validate(incoming, prospective)
                require(not ({i["id"] for i in incoming} & {i["id"] for i in records}), "重複 observation ID")
                def identity(item):
                    body = unicodedata.normalize("NFC", canonical(item["body"]))
                    return (item["source_key"], item["kind"], item["scope"], item["evidence"],
                            " ".join(body.split()))
                keys = {identity(i) for i in records}
                for item in incoming:
                    if identity(item) in keys:
                        counts["skipped"] += 1
                    else:
                        records.append(item)
                        keys.add(identity(item))
                        counts["added"] += 1
                merged_ids = set()
                for merge in payload.get("merges", []):
                    require(set(merge) == {"id", "sources", "reason"}, "merge 欄位不符")
                    require(merge["id"] not in merged_ids, "重複 merge ID")
                    merged_ids.add(merge["id"])
                    nonempty(merge["reason"], "merge 理由")
                    found = next((i for i in records if i["id"] == merge["id"]), None)
                    require(found is not None, "找不到 merge observation")
                    combined, key = self.sources(found["sources"] + merge["sources"], prospective)
                    if key == found["source_key"]:
                        counts["skipped"] += 1
                        continue
                    found["sources"], found["source_key"] = combined, key
                    found["status"] = "pending"
                    found["processing_history"].append({
                        "operation_id": payload["operation_id"], "at": payload["recorded_at"],
                        "reason": merge["reason"], "status": "pending", "destinations": []})
                    counts["merged"] += 1
                self.validate(records, prospective)
            else:
                updates = {}
                for update in payload.get("updates", []):
                    require(set(update) == {"path", "before_hash", "content"}, "update 欄位不符")
                    p = self.target(update["path"])
                    require(p != self.observations and not p.is_relative_to(self.root / "contexts"),
                            "reflect 不直接改 observations 或事件")
                    require(p not in updates, "重複目的地")
                    nonempty(update["content"], "目的地內容")
                    updates[p] = update
                used = set()
                decided = set()
                for decision in payload.get("decisions", []):
                    require(set(decision) == {"id", "status", "reason", "destinations"}, "decision 欄位不符")
                    require(decision["id"] not in decided, "重複 decision ID")
                    decided.add(decision["id"])
                    item = next((i for i in records if i["id"] == decision["id"]), None)
                    require(item is not None and item["status"] == "pending", "只處理 pending observation")
                    require(decision["status"] in {"pending", "integrated", "dismissed"}, "未知 decision 狀態")
                    nonempty(decision["reason"], "decision 理由")
                    if decision["status"] != "integrated":
                        require(not decision["destinations"], "非 integrated 不可更新目的地")
                    else:
                        require(item["evidence"] != "inferred", "推測不可直接晉升")
                        require(decision["destinations"], "integrated 需目的地")
                    for dest in decision["destinations"]:
                        require(set(dest) == {"path", "anchor"}, "destination 欄位不符")
                        p = self.target(dest["path"])
                        require(p in updates, "目的地缺少 update")
                        nonempty(dest["anchor"], "anchor")
                        require(dest["anchor"] in updates[p]["content"], "目的地 anchor 不存在")
                        if item["scope"].startswith("project:"):
                            project = item["scope"].split(":", 1)[1]
                            require(p in self.allowed or p.is_relative_to(self.root / "projects" / project),
                                    "專案限定觀察不可晉升全域")
                        used.add(p)
                    item["status"] = decision["status"]
                    item["processing_history"].append({
                        "operation_id": payload["operation_id"], "at": payload["recorded_at"],
                        "reason": decision["reason"], "status": decision["status"],
                        "destinations": decision["destinations"]})
                    counts[decision["status"]] += 1
                require(used == set(updates), "update 必須由 integrated decision 引用")
                for p, update in updates.items():
                    writes.append((p, update["content"].encode("utf-8"), update["before_hash"]))
                self.validate(records)
            rendered = self.render(records)
            if records != original_records:
                writes.append((self.observations, rendered, digest(before_obs)))
            require(len({p for p, _, _ in writes}) == len(writes), "重複寫入路徑")
            prepared = []
            for p, data, expected in writes:
                self.target(str(p))
                old = read(p)
                if digest(old) != expected:
                    raise MemoryError("目的地 before hash 衝突: " + str(p), 4)
                prepared.append((p, old, data))
            # Validation is complete before persisting any payload or backups.
            ledger = {"version": 1, "operation_id": payload["operation_id"],
                      "type": payload["type"], "recorded_at": payload["recorded_at"],
                      "reason": payload["reason"], "payload_hash": fingerprint,
                      "input": payload, "status": "prepared", "files": [], "counts": counts}
            directory = self.operations / payload["operation_id"]
            require(not directory.exists(), "有未完成 prepare 副本；檢查後使用新 operation ID")
            for index, (p, old, data) in enumerate(prepared):
                entry = {"path": str(p), "before_hash": digest(old), "after_hash": digest(data),
                         "before_copy": None, "after_copy": str(directory / (str(index) + ".after")),
                         "status": "prepared"}
                if old is not None:
                    entry["before_copy"] = str(directory / (str(index) + ".before"))
                    atomic(Path(entry["before_copy"]), old)
                atomic(Path(entry["after_copy"]), data)
                ledger["files"].append(entry)
            self.save(ledger)
            return ledger

    def execute(self, operation_id, rollback=False):
        with self.lock():
            ledger = self.load(operation_id)
            if not rollback and ledger["status"] == "applied":
                return ledger
            if rollback and ledger["status"] == "rolled_back":
                return ledger
            require(rollback or ledger["status"] not in {"rolled_back", "rollback_failed", "rolling_back"},
                    "回復後不可接續；使用新 operation ID")
            entries = list(reversed(ledger["files"])) if rollback else ledger["files"]
            try:
                # Preflight all files before any further write. Repeat check at each write.
                for entry in entries:
                    current = digest(read(self.target(entry["path"])))
                    if current not in {entry["before_hash"], entry["after_hash"]}:
                        raise MemoryError("現況 hash 衝突: " + entry["path"], 4)
                ledger["status"] = "rolling_back" if rollback else "applying"
                self.save(ledger)
                for entry in entries:
                    p = self.target(entry["path"])
                    if not rollback and p == self.observations:
                        for destination in ledger["files"]:
                            if destination["path"] != str(self.observations):
                                if digest(read(self.target(destination["path"]))) != destination["after_hash"]:
                                    raise MemoryError("目的地完成後被修改，保留 pending", 4)
                    current = digest(read(p))
                    goal = "before" if rollback else "after"
                    if current != entry[goal + "_hash"]:
                        expected = entry["after_hash" if rollback else "before_hash"]
                        if current != expected:
                            raise MemoryError("寫入前 hash 衝突: " + str(p), 4)
                        if entry[goal + "_hash"] is None:
                            p.unlink()
                        else:
                            atomic(p, Path(entry[goal + "_copy"]).read_bytes())
                    require(digest(read(p)) == entry[goal + "_hash"], "寫入後驗證失敗")
                    entry["status"] = "restored" if rollback else "applied"
                    self.save(ledger)
                ledger["status"] = "rolled_back" if rollback else "applied"
                ledger.pop("error", None)
                self.save(ledger)
                return ledger
            except (OSError, MemoryError) as exc:
                ledger["status"] = "rollback_failed" if rollback else "failed"
                ledger["error"] = str(exc)
                self.save(ledger)
                raise MemoryError(str(exc), exc.code if isinstance(exc, MemoryError) else 5) from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--allow-document", action="append", default=[])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check")
    h = sub.add_parser("hash")
    h.add_argument("path")
    p = sub.add_parser("prepare")
    p.add_argument("payload", help="UTF-8 JSON path, or - for stdin")
    for name in ("apply", "recover", "inspect"):
        s = sub.add_parser(name)
        s.add_argument("operation_id")
        if name == "recover":
            s.add_argument("--mode", choices=("resume", "rollback"), default="resume")
    args = parser.parse_args(argv)
    store = Store(args.root, args.allow_document)
    try:
        if args.command == "check":
            result = {"observations": len(store.parse()), "status": "valid"}
        elif args.command == "hash":
            result = {"path": str(store.local(args.path)), "sha256": digest(read(store.local(args.path)))}
        elif args.command == "prepare":
            payload = json.load(sys.stdin) if args.payload == "-" else json.loads(Path(args.payload).read_text(encoding="utf-8-sig"))
            result = store.prepare(payload)
        elif args.command == "inspect":
            result = store.load(args.operation_id)
        else:
            result = store.execute(args.operation_id, getattr(args, "mode", "resume") == "rollback")
        # Do not echo input, backups or personal evidence into tool logs.
        print(json.dumps({k: v for k, v in result.items() if k not in {"input", "files"}}, ensure_ascii=False))
        return 0
    except (MemoryError, OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return exc.code if isinstance(exc, MemoryError) else (5 if isinstance(exc, OSError) else 2)


if __name__ == "__main__":
    sys.exit(main())
