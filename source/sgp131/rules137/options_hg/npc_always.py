"""Install the always-on NPC clamp on an authenticated legacy NPC installation."""

from importlib.util import module_from_spec, spec_from_file_location
import struct
import subprocess

from sgp12.blocchi import npc
from sgp12.rom import bl_thumb, sha
from sgp13.compiler import compiler_environment, compiler_path
from sgp131 import menu_patch, reserve
from sgp131.ui_verify import Image


ROOT = reserve.SOURCE / 'features/native-core'
ORIGINAL_SOURCE = ROOT / 'sorgenti-v-finale/npc_tetto.c'
COMPILER_SHA = '47329d4bda4a5d8b231eafd906eb54d319e430157cd435bd89b7809cdbba70af'
SOURCE_SHA = '7c0f7d245c0f69a5c1e50ce46cbe36925757451deb1f6138fb123f6386c89d0f'
CHUNK_HEADER_SHA = '83dacd6c8624faddf7ced8616570c98a3d86f32d21416c72e41abb6463515a45'
OLD_SHA = '8345243c3f3de6fd5771910fecb32899cc66140c5b99aa8783c58d7f65cc8eee'
NEW_SHA = '32c22e2e8f7f9222c35336de9f69c4813687f3fd440780d202909debcac1672a'
HOOK_OFFSET, BLOB_SIZE = 0x80, 144
ENTRIES = {'sgp_npc_tetto': npc.BLOCK_BASE+1, 'sgp_npc_hook': npc.BLOCK_BASE+HOOK_OFFSET+1}
INSTALLED_HOOK = npc.PRE_CONTESTO_PIU_GANCIO[:-len(npc.PRE_GANCIO)] + bl_thumb(
    npc.A_GANCIO, ENTRIES['sgp_npc_hook'])
STATE = bytes((1, 1, 0x5A)) + bytes(npc.N_STATO-3)
CANARY = struct.pack('<4I', *(npc.CANARY_MOTIVO | i for i in range(4)))
TRAILER = (bytes(npc.OFF_STATO-BLOB_SIZE) + STATE
           + bytes(npc.BLOCK_N-npc.OFF_STATO-npc.N_STATO) + CANARY)
FLAGS = ('--target=armv5te-none-eabi', '-mcpu=arm946e-s', '-mthumb', '-Oz',
         '-ffreestanding', '-fno-builtin', '-fno-stack-protector', '-fno-unwind-tables',
         '-fno-asynchronous-unwind-tables', '-fno-jump-tables',
         '-DSGP_PLUS_BASE=0x23d8100u', '-DSGP_STATO_NPC_ADDR=0x23d89e0u')
OLD_POLICY = b'attivo = (u8)(sgp_chunk_opzione(SGP_CHUNK_NPC_ADDR) != 0u);'
NEW_POLICY = b'''/* Always enabled on an accepted load, regardless of the stored preference. */
    const SgpStato *plus = SGP_STATO;
    attivo = 0u;
    if (plus->guard == SGP_GUARD &&
        (plus->load_status == SGP_LOAD_ABSENT || plus->load_status == SGP_LOAD_VALID)) {
        attivo = 1u;
    }'''
OLD_ALIGN = b'__attribute__((naked, used, section(".text")))'
NEW_ALIGN = b'__attribute__((naked, used, aligned(128), section(".text")))'


def _need(condition, reason):
    if not condition:
        raise ValueError(reason)


def _sources():
    original = ORIGINAL_SOURCE.read_bytes()
    _need(sha(original) == SOURCE_SHA
          and sha(ORIGINAL_SOURCE.with_name('sgp_chunk.h').read_bytes()) == CHUNK_HEADER_SHA
          and original.count(OLD_POLICY) == original.count(OLD_ALIGN) == 1,
          'NPC source preimage differs')
    return original, original.replace(OLD_POLICY, NEW_POLICY).replace(OLD_ALIGN, NEW_ALIGN)


def compile_blobs():
    """Rebuild and verify both 144-byte Thumb images with the native NPC flags."""
    spec = spec_from_file_location('npc_arm_text', ROOT / 'tools/carica_text.py')
    loader = module_from_spec(spec)
    spec.loader.exec_module(loader)
    cc = compiler_path(COMPILER_SHA)
    flags = [cc, *FLAGS, '-I', str(ORIGINAL_SOURCE.parent), '-x', 'c', '-c', '-', '-o', '-']
    old_source, new_source = _sources()
    blobs = []
    for source, digest in ((old_source, OLD_SHA), (new_source, NEW_SHA)):
        obj = subprocess.run(flags, input=source, env=compiler_environment(),
                             check=True, capture_output=True, timeout=8).stdout
        code, symbols = loader.load_text(obj, npc.BLOCK_BASE, tuple(ENTRIES))
        _need(len(code) == BLOB_SIZE and sha(code) == digest
              and all(symbols[name] == address for name, address in ENTRIES.items()),
              'NPC Thumb image or symbol layout differs')
        blobs.append(code)
    old, new = blobs
    _need(old[HOOK_OFFSET:] == new[HOOK_OFFSET:], 'NPC resident trampoline differs')
    return old, new


def _check_input(image):
    base = npc.BLOCK_BASE
    size = BLOB_SIZE + len(TRAILER)
    limit = base + size
    _need(not any(row[1] < limit and base < row[1]+row[2]+row[3] for row in image.records),
          'NPC resident block overlaps an overlay')
    at = image.offset(base, size)
    _need(not any(lo < at+size and at < hi for lo, hi in image.files if lo < hi),
          'NPC resident block overlaps a FAT file')
    overlay = image.overlay(npc.OV_CAMPO)
    hook = npc.A_CONTESTO-image.records[npc.OV_CAMPO][1]
    _need(0 <= hook <= len(overlay)-len(INSTALLED_HOOK)
          and overlay[hook:hook+len(INSTALLED_HOOK)] == INSTALLED_HOOK,
          'NPC field hook or context differs')
    _need(sha(image.arm(base, BLOB_SIZE)) == OLD_SHA, 'NPC resident blob differs')
    _need(image.arm(base+BLOB_SIZE, len(TRAILER)) == TRAILER,
          'NPC legacy state, padding or canary differs')
    return at


def apply(data: bytes) -> bytes:
    """Return a same-size cartridge with only the resident clamp body changed."""
    image = Image(data)
    at = _check_input(image)
    old, new = compile_blobs()
    _need(data[at:at+BLOB_SIZE] == old, 'NPC rebuilt preimage differs')
    changes = menu_patch.ordered(data, [('npc-clamp', at, new[:HOOK_OFFSET])])
    result = menu_patch.apply(data, changes)
    menu_patch.readback(data, result, changes)
    _need(len(result) == len(data) and result[at:at+BLOB_SIZE] == new,
          'NPC output size or resident readback differs')
    return result
