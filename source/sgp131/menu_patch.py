"""Guarded second pass on an already composed field image.

The archive hooks replace part of the installed map reader. Validate each
pass on its own input, including every gap between the approved changes.
"""
from . import bag_battle, bag_pockets, battle_motion, menu_reads, release_134, shiny_pending, ui_verify


MODULES = {'bag': bag_battle, 'shiny': shiny_pending, 'motion': battle_motion}
FEATURES = ('glyphs', 'archives', 'pockets', *MODULES)


def select(features):
    chosen = tuple(key for key in FEATURES if key in features)
    if not chosen or len(chosen) != len(features):
        raise ValueError('Select each known component at most once')
    return chosen


def ordered(before, edits):
    entries = sorted(edits, key=lambda x: x[1])
    if not entries or len({name for name, _, _ in entries}) != len(entries):
        raise ValueError('Empty or ambiguous changes')
    cursor = 0
    for name, offset, data in entries:
        end = offset + len(data)
        if not cursor <= offset < end <= len(before) or before[offset:end] == data:
            raise ValueError(f'Overlap, invalid bounds or identical bytes at {name}')
        cursor = end
    return entries


def apply(before, changes):
    # Keep one immutable input and one output, even on the largest target.
    parts = []
    view = memoryview(before)
    cursor = 0
    for _, offset, data in changes:
        parts.extend((view[cursor:offset], data))
        cursor = offset+len(data)
    return b''.join((*parts, view[cursor:]))


def readback(before, after, changes):
    # Reuse the release check without allocating whole copies of the unchanged spans.
    return release_134._verify_edits(memoryview(before), memoryview(after), changes)


def install(before, features, parts, *, after=None, pocket_owner=bag_pockets, compact_heap=False):
    """Apply selected components, or read back an independently supplied output."""
    features = select(features)
    image = ui_verify.Image(before)
    modes = menu_reads.MODES.intersection(features)
    edits = []
    if modes:
        menu_reads.check_bridge(image, parts['bridge'])
        edits.extend(menu_reads.edits(image, parts['readers'], modes, compact_heap=compact_heap))
    if 'pockets' in features:
        edits.extend(pocket_owner.edits(image, parts['pockets']))
    enabled = [module for name, module in MODULES.items() if name in features]
    for module in enabled:
        edits.extend(module.edits(image))
    changes = ordered(before, edits)
    if after is None:
        after = apply(before, changes)
    summary = readback(before, after, changes)
    installed = ui_verify.Image(after)
    if modes:
        menu_reads.verify(installed, parts['readers'], modes, compact_heap=compact_heap)
    if 'pockets' in features:
        pocket_owner.verify(installed, parts['pockets'])
    for module in enabled:
        module.verify(installed)
    return after, summary
