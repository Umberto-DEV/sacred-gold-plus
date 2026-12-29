"""One ordered list of reviewed five-language releases on the r1 layout."""
import json
from pathlib import Path

# Append a version here alongside game-<version>.json. Never infer support
# from a filename in an output directory or an arbitrary version argument.
R1 = ('1.3.3', '1.3.4', '1.3.5', '1.3.6', '1.3.7')
VERSIONS = ('1.3.2', *R1)
STAGED = R1[2:]  # The first two r1 contracts predate the staging command.
_REGIONAL_SOURCES = {'EN': 'clean-us', 'IT': 'clean-it', 'FR': 'clean-fr',
                     'ES': 'clean-es', 'DE': 'clean-de'}


def primary_sources(version):
    """From 1.3.5 onward all five primary patches use HeartGold USA."""
    if VERSIONS.index(version) >= VERSIONS.index('1.3.5'):
        return dict.fromkeys(_REGIONAL_SOURCES, 'clean-us')
    return _REGIONAL_SOURCES.copy()


def retired_sources(version):
    """Only retire regional retail inputs, never a previous Plus image."""
    return set(_REGIONAL_SOURCES.values()).difference(primary_sources(version).values())


def combined_layout(cfg):
    version, revision = cfg.get('version'), cfg.get('package_revision')
    return (version == '1.3.2' and revision == 'r4') or (version in R1 and revision == 'r1')


def predecessor(version):
    index = R1.index(version)
    return Path(__file__).with_name('release-' + (R1[index - 1] if index else '1.3.2-r4') + '.json')


def publication_counts(version):
    """The five previous targets become inputs, including the corrected 1.3.2."""
    old = json.loads(predecessor(version).read_text())
    retired = retired_sources(version)
    sources = sum(row['id'] not in retired for row in old['sources']) + len(old['targets'])
    return sources, sources * len(old['targets'])
