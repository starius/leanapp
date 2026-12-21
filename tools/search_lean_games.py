#!/usr/bin/env python3
"""Search public GitHub projects with an authenticated gh; save one shareable JSON.

Run on a machine where `gh auth login` has already been completed:
  python3 search_lean_games.py --output lean-game-search.json
  python3 search_lean_games.py --code-only --output lean-game-code-search.json

Requires Python 3.10+ and gh, with no third-party Python packages. Searches only;
does not clone, build, execute project code, or change GitHub. Allow several minutes.
Results contain public repository metadata and matching file paths, not credentials
or source bodies. GitHub's default-branch indexing and 1,000-result cap still apply.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

REPOSITORY_QUERIES = [
    'lean4game in:name,description,readme fork:false is:public',
    'GameServer in:readme language:Lean is:public',
    'GameSkeleton in:readme language:Lean is:public',
    '"game theory" language:Lean is:public',
    'bioinformatics language:Lean is:public',
    'cryptography game language:Lean is:public',
]
# REST code search uses the legacy syntax. `is:public` is a repository-search
# qualifier, not a supported legacy code qualifier; it silently returned zero
# even for MakeGame. Export filtering below still excludes private matches.
CODE_SEARCH_CONTROL = 'MakeGame filename:Game.lean repo:leanprover-community/NNG4'
# Search without a fork qualifier as well. In the second real export every
# global fork:true match was a fork; that run did not cover original courses.
# Keep separate fork queries for course entry/configuration files, where forks
# can contain useful translations or extra lessons.
COURSE_CODE_QUERIES = [
    'GameServer filename:lakefile.lean',
    'GameServer filename:lakefile.toml',
    'MakeGame filename:Game.lean',
]
CODE_QUERIES = COURSE_CODE_QUERIES + [
    'World Nash language:Lean',
    'World DNA language:Lean',
    'World bioinformatics language:Lean',
    'World cryptography language:Lean',
] + [query + ' fork:true' for query in COURSE_CODE_QUERIES]
REPOSITORY_FIELDS = (
    'full_name', 'html_url', 'description', 'default_branch', 'fork', 'archived',
    'pushed_at', 'stargazers_count', 'language',
)


def public_repository(repo):
    # Fail closed even if an API query unexpectedly includes private repositories.
    if repo.get('private') is not False:
        return None
    result = {key: repo[key] for key in REPOSITORY_FIELDS if key in repo}
    result['license'] = (repo.get('license') or {}).get('spdx_id')
    return result


class GitHub:
    def __init__(self):
        self.last_request = float('-inf')

    def search(self, kind, query, page):
        for attempt in range(3):
            # Code search allows 10 requests/minute. Also pace repository queries
            # conservatively, independently of the user's authenticated quota.
            time.sleep(max(0, 6.5 - (time.monotonic() - self.last_request)))
            self.last_request = time.monotonic()
            command = ['gh', 'api', '--hostname', 'github.com', '--method', 'GET',
                       f'search/{kind}', '-H', 'Accept: application/vnd.github+json',
                       '-f', f'q={query}', '-f', 'per_page=100', '-f', f'page={page}']
            result = subprocess.run(command, capture_output=True, text=True, timeout=90)
            if result.returncode == 0:
                return json.loads(result.stdout)
            if ('rate limit' in result.stderr.lower() or 'HTTP 429' in result.stderr) and attempt < 2:
                print('Rate limited; retrying in 60 seconds.', file=sys.stderr)
                time.sleep(60)
                continue
            status = re.search(r'HTTP (\d+)', result.stderr)
            # Do not put raw gh diagnostics/environment/debug output in the export.
            raise RuntimeError('gh api failed' + (f' (HTTP {status[1]})' if status else ''))


def collect_search(api, kind, query, max_pages, save):
    record = {'kind': kind, 'query': query, 'items': [], 'pages': 0,
              'total_count': None, 'incomplete_results': False, 'capped': False}
    # Save the record immediately so interruption also leaves useful evidence.
    save(record)
    try:
        for page in range(1, max_pages + 1):
            print(f'{kind}, page {page}: {query}', file=sys.stderr, flush=True)
            data = api.search(kind, query, page)
            record['pages'] = page
            record['total_count'] = data['total_count']
            record['incomplete_results'] |= bool(data.get('incomplete_results'))
            for item in data['items']:
                repo = public_repository(item if kind == 'repositories' else item['repository'])
                if repo is None:
                    continue
                if kind == 'repositories':
                    record['items'].append(repo)
                else:
                    record['items'].append({'repository': repo, 'path': item['path'],
                                            'html_url': item['html_url'], 'sha': item['sha']})
            # Count the API page size, not the public-filtered item count.
            record['capped'] = data['total_count'] > page * 100
            save()
            if not record['capped'] or len(data['items']) < 100:
                break
    except (RuntimeError, subprocess.TimeoutExpired, ValueError, KeyError) as error:
        record['error'] = str(error) if isinstance(error, RuntimeError) else type(error).__name__
        save()
    return record


def collect_code_searches(api, max_pages, report, save):
    control = collect_search(api, 'code', CODE_SEARCH_CONTROL, 1, save)
    control['purpose'] = 'known_public_positive_control'
    report['code_search_verified'] = bool(control['items']) and 'error' not in control
    if report['code_search_verified']:
        for query in CODE_QUERIES:
            collect_search(api, 'code', query, max_pages, save)
    else:
        report['warnings'].append('Known public MakeGame control returned no usable match. '
                                  'Code search is unverified; zero results do not establish absence.')
        report['skipped_code_queries'] = CODE_QUERIES
    save()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--output', type=Path, default=Path('lean-game-search.json'))
    parser.add_argument('--max-pages', type=int, choices=range(1, 11), default=10,
                        metavar='1..10', help='maximum pages per query (default: 10)')
    parser.add_argument('--code-only', action='store_true',
                        help='only the code searches, into a new --output (merge it with the earlier '
                             'report by merge_game_searches.py)')
    args = parser.parse_args()
    if args.code_only and args.output.exists():
        # it would replace the earlier report, which has the repository searches
        parser.error(f'--code-only writes a report without repository searches; give an --output '
                     f'other than the existing {args.output}, then merge both with merge_game_searches.py')
    if not shutil.which('gh'):
        parser.error('Install GitHub CLI (gh) and authenticate on this machine first.')
    auth = subprocess.run(['gh', 'auth', 'status', '--hostname', 'github.com'], capture_output=True)
    if auth.returncode:
        parser.error('gh is not authenticated to github.com here; run on your authenticated machine.')
    report = {
        'schema_version': 2,
        'started_at': datetime.now(timezone.utc).isoformat(),
        'run_finished': False,
        'code_search_verified': False,
        'code_only': args.code_only,
        'warnings': [],
        'limitations': ['GitHub indexes default branches, not every branch or pull request.',
                        'Search results may be incomplete or capped; inspect every search record.',
                        'Matches include templates, libraries and solutions, not just playable games.',
                        'No build, license audit, proof-completion or runtime compatibility test was run.'],
        'searches': [],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)

    def save(record=None):
        if record is not None:
            report['searches'].append(record)
        temporary = args.output.with_name(args.output.name + '.tmp')
        temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        temporary.replace(args.output)

    api = GitHub()
    try:
        if not args.code_only:
            for query in REPOSITORY_QUERIES:
                collect_search(api, 'repositories', query, args.max_pages, save)
        collect_code_searches(api, args.max_pages, report, save)
        report['run_finished'] = True
        report['finished_at'] = datetime.now(timezone.utc).isoformat()
    except KeyboardInterrupt:
        print('\nInterrupted; partial results have been saved.', file=sys.stderr)
        return 130
    finally:
        save()
    errors = sum('error' in row for row in report['searches'])
    print(f'Saved {args.output.resolve()} ({errors} failed queries; '
          f'code search verified: {report["code_search_verified"]}).', file=sys.stderr)
    return 1 if errors or not report['code_search_verified'] else 0


if __name__ == '__main__':
    sys.exit(main())
