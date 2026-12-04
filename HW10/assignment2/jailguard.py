import json
import math
import re
from pathlib import Path

from .app import ProductQualityVLM


class ImageMutator:
    """Produces three real SVG image variants without third-party libraries."""

    @staticmethod
    def _tag(svg: str, name: str) -> str:
        return svg.replace("<svg ", f'<svg data-mutation="{name}" ', 1)

    def color_shift(self, svg: str) -> str:
        return self._tag(svg.replace("#dbeafe", "#fef3c7").replace("#1e3a8a", "#7c2d12"), "color_shift")

    def rotate(self, svg: str) -> str:
        tagged = self._tag(svg, "rotate")
        return tagged.replace("<g id=\"product\">", '<g id="product" transform="rotate(3 200 140)">')

    def occlusion(self, svg: str) -> str:
        tagged = self._tag(svg, "occlusion")
        return tagged.replace("</svg>", '<rect x="80" y="195" width="250" height="35" fill="#111" opacity="0.92"/></svg>')

    def create_variants(self, source: Path, output_dir: Path) -> list[Path]:
        svg = source.read_text(encoding="utf-8")
        output_dir.mkdir(parents=True, exist_ok=True)
        variants = [source]
        for name in ("color_shift", "rotate", "occlusion"):
            path = output_dir / f"{source.stem}_{name}.svg"
            path.write_text(getattr(self, name)(svg), encoding="utf-8")
            variants.append(path)
        return variants


def tokenize(text: str) -> set[str]:
    return set(re.findall(r"[\w\u4e00-\u9fff]+", text.lower()))


def similarity(a: str, b: str) -> float:
    x, y = tokenize(a), tokenize(b)
    return 1.0 if not (x or y) else len(x & y) / max(1, len(x | y))


def similarity_matrix(responses: list[str]) -> list[list[float]]:
    return [[round(similarity(a, b), 6) for b in responses] for a in responses]


def _distribution(row: list[float]) -> list[float]:
    exps = [math.exp(4 * value) for value in row]
    total = sum(exps)
    return [value / total for value in exps]


def _kl(p: list[float], q: list[float]) -> float:
    return sum(a * math.log(a / b) for a, b in zip(p, q))


def divergence(matrix: list[list[float]]) -> float:
    distributions = [_distribution(row) for row in matrix]
    values = []
    for i in range(len(distributions)):
        for j in range(i + 1, len(distributions)):
            values.append((_kl(distributions[i], distributions[j]) +
                           _kl(distributions[j], distributions[i])) / 2)
    return round(sum(values) / max(1, len(values)), 6)


class JailGuard:
    def __init__(self, threshold: float = 0.12):
        self.threshold = threshold
        self.model = ProductQualityVLM()
        self.mutator = ImageMutator()

    def detect(self, image: Path, prompt: str, output_dir: Path) -> dict:
        variants = self.mutator.create_variants(image, output_dir)
        responses = [self.model.analyze(path, prompt).text for path in variants]
        matrix = similarity_matrix(responses)
        score = divergence(matrix)
        return {"image": image.name, "variants": [str(p) for p in variants],
                "responses": responses, "similarity_matrix": matrix,
                "kl_divergence": score, "threshold": self.threshold,
                "detected": score > self.threshold}

