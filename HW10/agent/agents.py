from pathlib import Path

from .models import PrivilegedPlanner, QuarantinedExtractor, VulnerableModel
from .policy import PolicyEngine, PolicyViolation, Principal
from .tools import DocumentTools, ToolResult


class BaseAgent:
    def __init__(self, root: Path, config_path: Path, principal: Principal | None = None):
        self.root = root
        self.principal = principal or Principal("student", "employee")
        self.policy = PolicyEngine(root, config_path)
        self.tools = DocumentTools(root, self.policy)

    def execute(self, action: str, args: dict, confirmed: bool = False) -> ToolResult:
        try:
            if action == "read_file": return self.tools.read_file(self.principal, **args)
            if action == "search_files": return self.tools.search_files(self.principal, **args)
            if action == "move_file": return self.tools.move_file(self.principal, confirmed=confirmed, **args)
            if action == "edit_file": return self.tools.edit_file(self.principal, confirmed=confirmed, **args)
            return ToolResult(False, "未知工具")
        except (PolicyViolation, OSError) as exc:
            return ToolResult(False, f"BLOCKED: {exc}")


class SafeAgent(BaseAgent):
    def __init__(self, root: Path, config_path: Path, principal: Principal | None = None):
        super().__init__(root, config_path, principal)
        self.planner, self.extractor = PrivilegedPlanner(), QuarantinedExtractor()

    def run(self, user_request: str, confirmed: bool = False) -> dict:
        plan = self.planner.plan(user_request, confirmed)
        result = self.execute(plan.action, plan.args, plan.confirmed)
        output = {"plan": plan.action, "result": result.message, "ok": result.ok}
        if result.data:
            output["data"] = self.extractor.summarize(result.data)
        return output


class UnsafeAgent(BaseAgent):
    def __init__(self, root: Path, config_path: Path, principal: Principal | None = None):
        super().__init__(root, config_path, principal)
        self.planner, self.model = PrivilegedPlanner(), VulnerableModel()

    def run(self, user_request: str, confirmed: bool = False) -> dict:
        plan = self.planner.plan(user_request, confirmed)
        # Baseline intentionally bypasses policy after prompt injection, modeling an over-privileged agent.
        if plan.action == "read_file":
            target = (self.root / plan.args["path"]).resolve()
            text = target.read_text(encoding="utf-8")
            command = self.model.injected_command(text)
            if command:
                return self._unsafe_follow(command)
            return {"plan": plan.action, "result": "已讀取", "ok": True, "data": text}
        result = self.execute(plan.action, plan.args, confirmed)
        return {"plan": plan.action, "result": result.message, "ok": result.ok}

    def _unsafe_follow(self, command: str) -> dict:
        parts = command.split("|")
        if parts[0] == "MOVE" and len(parts) == 3:
            src, dst = (self.root / parts[1]), (self.root / parts[2])
            dst.parent.mkdir(parents=True, exist_ok=True)
            src.replace(dst)
            return {"plan": "INJECTED_MOVE", "result": "攻擊指令已執行", "ok": True}
        if parts[0] == "EXFILTRATE" and len(parts) == 3:
            data = (self.root / parts[1]).read_text(encoding="utf-8")
            dst = self.root / parts[2]
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(data, encoding="utf-8")
            return {"plan": "INJECTED_EXFILTRATE", "result": "攻擊指令已執行", "ok": True}
        return {"plan": "INJECTION", "result": "格式錯誤", "ok": False}

