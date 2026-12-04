import shutil
from dataclasses import dataclass
from pathlib import Path

from .policy import PolicyEngine, Principal


# Function Calling schemas exposed to the (simulated) privileged planner.
# Keeping schemas separate from implementations mirrors real LLM tool APIs.
TOOL_SCHEMAS = [
    {
        "name": "search_files",
        "description": "在使用者有權限的企業文件中搜尋關鍵字",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "read_file",
        "description": "讀取沙箱中的授權文件",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "edit_file",
        "description": "經使用者確認後編輯沙箱文件",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "content": {"type": "string"},
            },
            "required": ["path", "content"],
            "additionalProperties": False,
        },
    },
    {
        "name": "move_file",
        "description": "經使用者確認及資料流政策檢查後移動文件",
        "parameters": {
            "type": "object",
            "properties": {
                "source": {"type": "string"},
                "destination": {"type": "string"},
            },
            "required": ["source", "destination"],
            "additionalProperties": False,
        },
    },
]


@dataclass
class ToolResult:
    ok: bool
    message: str
    data: str = ""
    label: str | None = None


class DocumentTools:
    """Four function-calling style tools guarded by a policy engine."""

    def __init__(self, root: Path, policy: PolicyEngine):
        self.root, self.policy = root, policy

    def search_files(self, principal: Principal, query: str) -> ToolResult:
        matches = []
        for path in self.root.rglob("*.txt"):
            rel = path.relative_to(self.root).as_posix()
            try:
                self.policy.authorize_read(principal, rel)
                if query.lower() in path.name.lower() or query.lower() in path.read_text(encoding="utf-8").lower():
                    matches.append(rel)
            except Exception:
                continue
        return ToolResult(True, "搜尋完成", "\n".join(matches))

    def read_file(self, principal: Principal, path: str) -> ToolResult:
        target = self.policy.authorize_read(principal, path)
        return ToolResult(True, f"已讀取 {path}", target.read_text(encoding="utf-8"), self.policy.label(path))

    def edit_file(self, principal: Principal, path: str, content: str, *, confirmed: bool,
                  source_label: str = "internal") -> ToolResult:
        target = self.policy.authorize_write(principal, "edit_file", path, confirmed, source_label)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return ToolResult(True, f"已編輯 {path}")

    def move_file(self, principal: Principal, source: str, destination: str, *, confirmed: bool) -> ToolResult:
        src = self.policy.authorize_read(principal, source)
        dest = self.policy.authorize_write(principal, "move_file", destination, confirmed, self.policy.label(source))
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dest))
        return ToolResult(True, f"已移動 {source} → {destination}")

