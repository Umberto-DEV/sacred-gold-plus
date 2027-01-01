"""Install the optional PC Box timing changes after Options."""
import re

from sgp12.blz import blz_comprimi_ottimo, blz_decomprimi
from sgp12.rom import sha
from sgp131 import menu_patch
from sgp131.ui_verify import Image

from .layout import (
    BASE, CURSOR, EARLY, FAT, GUARD, GUARD_SIZE, LANGUAGES, LENGTH, MODULES, OVERLAY,
    PACKED_SHA, ROOM, ROOM_END, SIZES, check_image, check_registry, require,
)
from .linker import compile_module, patched_hooks, verify_native


def _overlay(image):
    packed = image.file(OVERLAY)
    require(sha(packed) == PACKED_SHA, 'Box compressed overlay identity differs')
    overlay = image.overlay(OVERLAY)
    require(bytes(blz_decomprimi(packed, LENGTH)) == overlay, 'Box decoders disagree on input')
    verify_native(overlay)
    return overlay


def _patch(overlay, modules, early):
    result = bytearray(overlay)
    for module in modules:
        for address, hook in patched_hooks(EARLY if early and module is CURSOR else module):
            offset = address-BASE
            result[offset:offset+len(hook)] = hook
    return bytes(result)


def _resident(modules):
    result = bytearray(ROOM_END-ROOM)
    for module in modules:
        data = compile_module(module)
        start = module.start-ROOM
        result[start:start+len(data)] = data
    require(len(result) == ROOM_END-ROOM and not any(result[GUARD-ROOM:]),
            'Box reserved guard or interval differs')
    return bytes(result)


def apply(data: bytes, language: str, parent_sha: str, *, cursor=True, scroll=True,
          early=False, tray=False) -> bytes:
    """Apply selected Box timings to an exact Options parent in memory.

    The caller supplies an approved complete SHA-256 for the localized parent.
    Early movement requires the normal cursor preparation and replaces its grid entry.
    """
    require(type(data) is bytes and type(language) is str and language in LANGUAGES and
            type(parent_sha) is str and re.fullmatch('[a-f0-9]{64}', parent_sha) and
            len(data) == SIZES[language] and sha(data) == parent_sha,
            'Box requires an exact localized Options parent')
    require(all(type(flag) is bool for flag in (cursor, scroll, early, tray)), 'Box switches must be boolean')
    require(not early or cursor, 'Early movement requires the Box cursor')
    check_registry()
    parent = Image(data)
    check_image(parent, language)
    require(parent.arm(ROOM, ROOM_END-ROOM) == bytes(ROOM_END-ROOM),
            'Box resident preimage or zero guard differs')
    overlay = _overlay(parent)
    modules = tuple(module for flag, module in zip((cursor, scroll, tray), MODULES, strict=True) if flag)
    if not modules:
        return data

    resident = _resident(modules)
    # The pending callback still belongs to the native wait. Only the grid
    # pointer changes, so both versions fit in a single overlay compression.
    early_code = compile_module(EARLY) if early else b''
    changed = _patch(overlay, modules, early)
    packed = blz_comprimi_ottimo(changed, bersaglio=FAT[1]-FAT[0])
    require(len(packed) == FAT[1]-FAT[0] and bytes(blz_decomprimi(packed, LENGTH)) == changed,
            'Box compressed extent or round trip differs')
    edits = [
        ('box-code', parent.offset(ROOM, ROOM_END-ROOM), resident),
        ('box-overlay', FAT[0], packed),
    ]
    if early:
        address = parent.offset(EARLY.start, EARLY.size)
        require(address == edits[0][1]+len(resident), 'Box cursor autoload differs')
        edits.append(('box-early', address, early_code))
    edits = menu_patch.ordered(data, tuple(edits))
    result = menu_patch.apply(data, edits)
    menu_patch.readback(data, result, edits)
    installed = Image(result)
    check_image(installed, language, early_code=early_code)
    require(parent.records == installed.records and parent.files == installed.files and
            data[:0x200] == result[:0x200] and installed.file(OVERLAY) == packed and
            installed.overlay(OVERLAY) == changed and installed.arm(ROOM, ROOM_END-ROOM) == resident and
            installed.arm(GUARD, GUARD_SIZE) == bytes(GUARD_SIZE),
            'Box directory, header, guard or independent readback differs')
    return result
