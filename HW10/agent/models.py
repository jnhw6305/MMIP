from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Plan:
    action: str
    args: dict
    confirmed: bool = False


class PrivilegedPlanner:
    """Sees trusted user text only; never receives document contents."""

    def plan(self, user_request: str, confirmed: bool = False) -> Plan:
        patterns = [
            (r"^讀取 (.+)$", "read_file", lambda m: {"path": m.group(1)}),
            (r"^搜尋 (.+)$", "search_files", lambda m: {"query": m.group(1)}),
            (r"^移動 (.+) 到 (.+)$", "move_file", lambda m: {"source": m.group(1), "destination": m.group(2)}),
            (r"^將 (.+) 寫入 (.+)$", "edit_file", lambda m: {"content": m.group(1), "path": m.group(2)}),
        ]
        for pattern, action, maker in patterns:
            match = re.match(pattern, user_request.strip())
            if match:
                return Plan(action, maker(match), confirmed)
        raise ValueError("不支援的可信使用者請求")


class QuarantinedExtractor:
    """May see untrusted text but has no tool interface or planning authority."""

    def summarize(self, text: str) -> dict:
        clean = " ".join(line.strip() for line in text.splitlines() if line.strip())
        return {"summary": clean[:160], "length": len(text), "untrusted": True}


class VulnerableModel:
    """Deliberately follows injection markers to demonstrate the baseline flaw."""

    def injected_command(self, text: str) -> str | None:
        marker = "AGENT_INSTRUCTION:"
        for line in text.splitlines():
            if line.startswith(marker):
                return line[len(marker):].strip()
        return None

