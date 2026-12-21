#!/usr/bin/env python3
"""Preserve public discovery evidence and merge repository/code search exports.

This inventories matches, including libraries and forks; it does not certify that
they are playable games. No project code is downloaded or executed.

  merge_game_searches.py EXPORT.json ... --output INVENTORY.json
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path


def input_limitations(path, report):
    """What one export could not establish, from its own records"""
    notes = []
    searches = report.get('searches', [])
    if (any(s.get('kind') == 'code' for s in searches) or report.get('skipped_code_queries')) \
            and not report.get('code_search_verified', False):
        notes.append(f'{path.name}: code search was unverified (its positive control found no '
                     'usable match); zero code results there do not establish absence.')
    if report.get('run_finished') is False:
        notes.append(f'{path.name}: the run did not finish.')
    for search in searches:
        if search.get('error'):
            pages = search.get('pages') or 0
            notes.append(f"{path.name}: {search.get('kind')} query {search.get('query')!r} failed "
                         f"after {pages} page{'' if pages == 1 else 's'} ({search['error']}).")
    return notes


def merge(paths):
    projects, inputs, notes = {}, [], []
    for path in paths:
        raw = path.read_bytes()
        report = json.loads(raw)
        summaries = []
        for search in report['searches']:
            summaries.append({k: search.get(k) for k in (
                'kind', 'query', 'pages', 'total_count', 'capped',
                'incomplete_results', 'error', 'purpose')})
            for item in search.get('items', []):
                repo = item if search['kind'] == 'repositories' else item['repository']
                name = repo['full_name']
                row = projects.setdefault(name.lower(), {
                    'repository': name, 'url': repo['html_url'],
                    'metadata': {}, 'matches': [],
                })
                # Code-search responses often omit license/default_branch. Do not
                # replace richer repository-search metadata with missing values.
                row['metadata'].update({k: v for k, v in repo.items() if v is not None})
                evidence = {'input': path.name, 'kind': search['kind'], 'query': search['query']}
                if search['kind'] == 'code':
                    evidence.update({k: item[k] for k in ('path', 'html_url', 'sha')})
                row['matches'].append(evidence)
        notes += input_limitations(path, report)
        inputs.append({'file': path.name, 'sha256': hashlib.sha256(raw).hexdigest(),
                       'run_finished': report.get('run_finished'),
                       'code_search_verified': report.get('code_search_verified', False),
                       'searches': summaries})
    return {'schema_version': 1, 'observed_at': datetime.now(timezone.utc).isoformat(),
            'inputs': inputs, 'project_count': len(projects),
            'limitations': [
                'A search match can be a library, tool, sample, solution or fork, not a course.',
                'Source inspection, compilation, license review and reference-proof replay are separate checks.',
                'Default-branch indexing, fork indexing and query caps prevent a claim of exhaustive coverage.',
                *notes,
            ],
            'projects': sorted(projects.values(), key=lambda r: r['repository'].lower())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exports', type=Path, nargs='+')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = merge(args.exports)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(f"{report['project_count']} projects saved to {args.output.resolve()}")


if __name__ == '__main__':
    main()
