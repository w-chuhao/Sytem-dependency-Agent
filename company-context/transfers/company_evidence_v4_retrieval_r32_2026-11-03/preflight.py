"""Read-only R32 integrity, company prerequisites and source comparison checks."""
import argparse
import ast
import hashlib
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent
FILES = ('backend/app/core/config.py', 'backend/app/services/evidence/retrieval.py',
         'backend/app/services/evidence/retrieval_intent.py', 'backend/app/services/evidence/reranking.py')
FORBIDDEN = ('GeminiTextClient', 'GeminiEmbeddingClient', 'GEMINI_', 'google-genai', 'langchain-google-genai')


def checked(root, relative):
    pure = PurePosixPath(relative)
    if pure.is_absolute() or '..' in pure.parts or '\\' in relative:
        raise ValueError('Unsafe relative path: ' + relative)
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('Path escapes selected directory: ' + relative)
    return path


def digest(path, normalized=False):
    data = path.read_text(encoding='utf-8-sig').encode() if normalized else path.read_bytes()
    return hashlib.sha256(data).hexdigest()


def manifest(name):
    return dict(line.split('  ', 1)[::-1] for line in (ROOT / name).read_text(encoding='utf-8').splitlines() if line)


def check_package():
    listed = (ROOT / 'FILES_TO_COPY.txt').read_text(encoding='utf-8').splitlines()
    if tuple(listed) != FILES:
        raise ValueError('Unexpected production file list')
    sums = manifest('SHA256SUMS.txt')
    actual = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file()}
    if actual != set(sums) | {'SHA256SUMS.txt'}:
        raise ValueError('Unexpected or missing package members')
    for relative, expected in sums.items():
        path = checked(ROOT, relative)
        if digest(path) != expected:
            raise ValueError('Package checksum mismatch: ' + relative)
        if path.suffix == '.json' or '__pycache__' in path.parts or 'tests' in path.parts or path.name == '.env':
            raise ValueError('Excluded transport member: ' + relative)
        if path.suffix == '.py':
            text = path.read_text(encoding='utf-8')
            ast.parse(text, filename=relative)
            if relative in FILES and any(token in text for token in FORBIDDEN):
                raise ValueError('Forbidden provider-specific production code: ' + relative)
    print('PASS: package inventory, SHA256, Python syntax and transport exclusions')


def check_target(target, installed, allow_merged):
    contracts = {
        'backend/app/services/evidence/opensearch_trial.py': ('class OpenSearchEvidenceIndex',),
        'backend/app/repositories/evidence_repository.py': ('active_chunks_by_ids', 'search_hybrid_chunks'),
        'backend/app/services/evidence/content_quality.py': ('class EvidenceContentQuality', 'def body'),
        'backend/app/services/evidence/service.py': ('search_with_backend', 'document_review'),
        'backend/app/services/evidence/document_review.py': ('typed_chunks',),
        'backend/app/services/evidence/refresh/service.py': ('class',),
        'backend/app/services/knowledge/service.py': ('class',),
        'backend/app/core/config.py': ('evidence_search_backend', 'opensearch_memory_index', 'docling_backend', 'ai_embedding_dimensions'),
        'backend/app/services/evidence/retrieval.py': ('_search_opensearch', 'active_chunks_by_ids', 'last_search_backend'),
    }
    for relative, markers in contracts.items():
        source = checked(target, relative).read_text(encoding='utf-8-sig')
        if any(marker not in source for marker in markers):
            raise ValueError('Missing company baseline contract: ' + relative)
    # The live checkout is the authority. Scan active application source and dependencies.
    for path in sorted((target / 'backend/app').rglob('*.py')) + [target / 'backend/requirements.txt']:
        source = path.read_text(encoding='utf-8-sig')
        if any(token in source for token in FORBIDDEN):
            raise ValueError('Resolve company provider restriction before rebuilding: ' + str(path.relative_to(target)))
    baseline = manifest('BASELINE_SHA256.txt')
    for relative in FILES:
        path = checked(target, relative)
        incoming = digest(ROOT / relative, normalized=True)
        current = digest(path, normalized=True) if path.exists() else None
        expected = incoming if installed else baseline[relative]
        valid = current == incoming or (not installed and (current == expected or (expected == 'NEW' and current is None)))
        if not valid:
            if not allow_merged or not path.exists():
                raise ValueError('Compare/manual merge required: ' + relative)
            ast.parse(path.read_text(encoding='utf-8-sig'), filename=relative)
            if installed:
                markers = {
                    FILES[0]: ('evidence_ranking_method', 'evidence_reranker_enabled'),
                    FILES[1]: ('EvidenceRetrievalIntent', '_finish_ranking', '_fuse_candidates'),
                    FILES[2]: ('class EvidenceRetrievalIntent', 'matched_terms'),
                    FILES[3]: ('class EvidenceReranker', 'relevance_score'),
                }
                if any(marker not in path.read_text(encoding='utf-8-sig') for marker in markers[relative]):
                    raise ValueError('Merged file lacks V4 contract: ' + relative)
            print('REVIEWED MERGE: ' + relative + ' (semantic correctness requires live verification)')
    print('PASS: company baseline contracts, provider scan and source comparisons')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', type=Path)
    parser.add_argument('--package-only', action='store_true')
    parser.add_argument('--installed', action='store_true')
    parser.add_argument('--allow-merged', action='store_true', help='Use only after personally reviewing newer/merged live edits')
    args = parser.parse_args()
    try:
        check_package()
        if not args.package_only:
            if args.target is None:
                raise ValueError('Supply --target or --package-only')
            check_target(args.target.resolve(), args.installed, args.allow_merged)
    except (OSError, ValueError, SyntaxError) as error:
        print('FAIL: ' + str(error))
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
