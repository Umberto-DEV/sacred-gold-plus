"""One ordered list of reviewed five-language releases on the r1 layout."""
import json
from pathlib import Path

# Append a version here alongside game-<version>.json. Never infer support
# from a filename in an output directory or an arbitrary version argument.
R1 = ('1.3.3', '1.3.4', '1.3.5')
VERSIONS = ('1.3.2', *R1)
STAGED = R1[2:]  # The first two r1 contracts predate the staging command.


def combined_layout(cfg):
    version, revision = cfg.get('version'), cfg.get('package_revision')
    return (version == '1.3.2' and revision == 'r4') or (version in R1 and revision == 'r1')


def predecessor(version):
    index = R1.index(version)
    return Path(__file__).with_name('release-' + (R1[index - 1] if index else '1.3.2-r4') + '.json')


def publication_counts(version):
    """The five previous targets become inputs, including the corrected 1.3.2."""
    old = json.loads(predecessor(version).read_text())
    sources = len(old['sources']) + len(old['targets'])
    return sources, sources * len(old['targets'])
