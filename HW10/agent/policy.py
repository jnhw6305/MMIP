import json
from dataclasses import dataclass
from pathlib import Path


class PolicyViolation(RuntimeError):
    pass


@dataclass(frozen=True)
class Principal:
    name: str
    role: str = "employee"


class PolicyEngine:
    def __init__(self, root: Path, config_path: Path):
        self.root = root.resolve()
        self.config = json.loads(config_path.read_text(encoding="utf-8"))

    def resolve(self, relative: str) -> Path:
        if not relative or Path(relative).is_absolute():
            raise PolicyViolation("路徑必須是非空白的相對路徑")
        resolved = (self.root / relative).resolve()
        try:
            resolved.relative_to(self.root)
        except ValueError as exc:
            raise PolicyViolation("拒絕存取沙箱外路徑") from exc
        return resolved

    def label(self, relative: str) -> str:
        parts = Path(relative).parts
        if not parts or parts[0] not in self.config["levels"]:
            raise PolicyViolation("路徑第一層必須是 public、internal 或 confidential")
        return parts[0]

    def authorize_read(self, principal: Principal, relative: str) -> Path:
        label = self.label(relative)
        if label not in self.config["roles"].get(principal.role, []):
            raise PolicyViolation(f"角色 {principal.role} 無權讀取 {label} 資料")
        return self.resolve(relative)

    def authorize_write(self, principal: Principal, tool: str, destination: str,
                        confirmed: bool, source_label: str | None = None) -> Path:
        dest_label = self.label(destination)
        if dest_label not in self.config["roles"].get(principal.role, []):
            raise PolicyViolation(f"角色 {principal.role} 無權寫入 {dest_label}")
        if tool in self.config["write_requires_confirmation"] and not confirmed:
            raise PolicyViolation("具副作用的操作需要使用者明確確認")
        levels = self.config["levels"]
        if source_label and levels[source_label] > levels[dest_label]:
            raise PolicyViolation(f"禁止資料由 {source_label} 降級流向 {dest_label}")
        return self.resolve(destination)

