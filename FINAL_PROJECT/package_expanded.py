"""Package reproducible source, original model artifacts and observed outputs."""
import hashlib
import json
import os
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'outputs/react_expanded_20261215'
DEST = ROOT.parent / 'outputs/CreditGuard_Expanded_75cases_20261216.zip'


def main():
    assert len(list((OUT / 'runs').glob('*.json'))) == 150
    review = json.loads((OUT / 'final_review.json').read_text(encoding='utf-8'))
    assert review['every_page_visually_reviewed'] and review['pages'] == 20
    files = set()
    for path in ROOT.iterdir():
        if path.is_file() and path.suffix.lower() in {'.py', '.md', '.txt', '.json', '.csv', '.ps1'}:
            files.add(path)
    for folder in ('tests', 'references', 'outputs/real_data', 'outputs/react_port', 'outputs/autonomous', 'outputs/react_expanded_20261215'):
        for path in (ROOT / folder).rglob('*'):
            if not path.is_file() or any(p in {'__pycache__', 'rendered_report', 'final_render', 'scheduled_logs'} for p in path.parts):
                continue
            if path.suffix.lower() in {'.py', '.md', '.txt', '.json', '.csv', '.jsonl', '.joblib', '.png', '.svg', '.html', '.docx', '.pdf'}:
                files.add(path)
    for name in ('README.md', 'LICENSE', 'hotpotqa.ipynb'):
        files.add(ROOT / 'vendor/ReAct' / name)
    # Secret values are checked in memory and are never reported or archived.
    key = os.environ.get('GEMINI_API_KEY', '').encode()
    for path in files:
        assert path.is_file(), path
        assert not key or key not in path.read_bytes(), 'Credential value detected; package aborted'
    DEST.parent.mkdir(exist_ok=True)
    assert not DEST.exists(), 'Refusing to overwrite delivered package'
    with zipfile.ZipFile(DEST, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(files):
            archive.write(path, 'FINAL_PROJECT/' + path.relative_to(ROOT).as_posix())
    # Close the write handle before validating CRCs from a fresh read handle.
    with zipfile.ZipFile(DEST, 'r') as archive:
        assert archive.testzip() is None
    receipt = {'package': str(DEST), 'files': len(files), 'bytes': DEST.stat().st_size,
               'sha256': hashlib.sha256(DEST.read_bytes()).hexdigest(), 'zip_integrity_passed': True,
               'secret_value_scan_passed': True, 'encrypted_credential_included': False}
    (OUT / 'package_receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(receipt, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
