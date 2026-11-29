"""Inspect Python source dependencies without importing the application."""
import ast
from graphlib import CycleError, TopologicalSorter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = {
    'frontend': ('src.backend', 'src.external', 'src.infrastructure.persistence.repositories',
                 'src.infrastructure.persistence.connection', 'sqlite3'),
    'application': ('src.frontend', 'tkinter'),
    'backend': ('src.frontend', 'tkinter'),
    'external': ('src.backend', 'src.frontend'),
    'infrastructure': ('src.frontend',),
}


def check():
    files = {'.'.join(path.relative_to(ROOT).with_suffix('').parts): path
             for path in (ROOT / 'src').rglob('*.py')}
    graph = {}
    problems = []
    for module, path in files.items():
        layer = module.split('.')[1]
        tree = ast.parse(path.read_text(encoding='utf-8-sig'), filename=str(path))
        edges = graph[module] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                references = [name.name for name in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                references = [node.module]
                references.extend(node.module + '.' + name.name for name in node.names)
            else:
                continue
            for ref in references:
                if ref in files:
                    edges.add(ref)
                if any(ref == rule or ref.startswith(rule + '.') for rule in FORBIDDEN.get(layer, ())):
                    problems.append(f'{module}:{node.lineno} -> {ref}')
                if layer in FORBIDDEN and ref in files and len(ref.split('.')) == 2:
                    problems.append(f'{module}:{node.lineno} -> compatibility module {ref}')
    try:
        tuple(TopologicalSorter(graph).static_order())
    except CycleError as error:
        problems.append(' -> '.join(error.args[1]))
    return sorted(set(problems))


if __name__ == '__main__':
    issues = check()
    if issues:
        raise SystemExit('\n'.join(issues))
    print('Source dependency boundaries and import graph are clear.')
