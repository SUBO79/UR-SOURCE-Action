#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0
"""Read payload ZIPs and Xiaomi.eu raw/sparse/split-sparse image ZIPs.

Archive scripts are never executed. LP capacities and extents come from the
checksummed metadata, not from a guessed device layout.
"""
import argparse
import bisect
import hashlib
import heapq
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import struct
import tempfile
import zipfile

NAME = re.compile(r'[a-z][a-z0-9_]{0,35}')
# Physical firmware can contain hyphens (for example RYUOS's vm-bootsys.img).
IMAGE = re.compile(r'([a-z][a-z0-9_-]{0,35})\.img(?:\.(\d+))?')


def image_series(entries):
    """Validate complete numbered series before extracting anything from ZIP."""
    groups = {}
    for entry in entries:
        match = IMAGE.fullmatch(str(entry).replace('\\', '/').rsplit('/', 1)[-1])
        name, suffix = match.groups()
        groups.setdefault(name, []).append((None if suffix is None else int(suffix), entry))
    ordered = {}
    for name, parts in sorted(groups.items()):
        indexes = [index for index, _ in parts]
        if None in indexes:
            if len(parts) != 1:
                raise ValueError('Duplicate/mixed partition image: '+name)
        elif sorted(indexes) != list(range(len(parts))):
            raise ValueError('Missing/duplicate sparse shard index: '+name)
        ordered[name] = [entry for _, entry in sorted(parts)]
    return ordered


def archive_plan(archive):
    with zipfile.ZipFile(archive) as z:
        payloads, images = [], []
        for item in z.infolist():
            path = PurePosixPath(item.filename)
            if item.is_dir():
                continue
            match = IMAGE.fullmatch(item.filename.replace('\\', '/').rsplit('/', 1)[-1])
            if path.name != 'payload.bin' and not match:
                continue
            if path.is_absolute() or '..' in path.parts or '\\' in item.filename:
                raise ValueError('Unsafe ROM archive path: '+item.filename)
            if stat.S_ISLNK(item.external_attr >> 16) or item.flag_bits & 1:
                raise ValueError('Symlink/encrypted ROM image is unsupported: '+item.filename)
            if path.name == 'payload.bin':
                payloads.append(item.filename)
            elif match:
                images.append(item.filename)
        if payloads:
            if len(payloads) != 1:
                raise ValueError('Ambiguous payload.bin entries')
            return {'kind':'payload', 'entries':payloads}
        series = image_series(images)
        if 'super' not in series:
            raise ValueError('Expected one payload.bin or super.img[.N] series in the ROM ZIP')
        entries = series['super']+[entry for name, parts in series.items() if name != 'super' for entry in parts]
        return {'kind':'super', 'entries':entries}


def stage(archive, work):
    plan = archive_plan(archive)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    if (work/'images').exists() and any((work/'images').iterdir()):
        raise ValueError('ROM image destination is not empty')
    with tempfile.TemporaryDirectory(prefix='.rom-archive-', dir=work) as td:
        temp = Path(td)
        with zipfile.ZipFile(archive) as z:
            for entry in plan['entries']:
                name = PurePosixPath(entry).name
                print('[UNPACK] - ZIP -> '+name, flush=True)
                with z.open(entry) as src, (temp/name).open('wb') as dst:
                    shutil.copyfileobj(src, dst, 4 << 20)
        (work/'images').mkdir(exist_ok=True)
        for path in temp.iterdir():
            destination = work/path.name if path.name == 'payload.bin' else work/'images'/path.name
            if destination.exists():
                raise ValueError('Refusing to overwrite ROM input: '+str(destination))
            os.replace(path, destination)
    (work/'archive-kind').write_text(plan['kind']+'\n')
    print(f"[UNPACK] - Staged {plan['kind']} ZIP ({len(plan['entries'])} image entries)")


class SuperImage:
    """Random reads over Android sparse chunks without a second full raw super."""
    def __init__(self, path):
        self.fd = Path(path).open('rb')
        try:
            self._load()
        except Exception:
            self.fd.close()
            raise

    def _load(self):
        self.fd.seek(0, 2)
        self.physical_size = self.fd.tell()
        self.fd.seek(0)
        head = self.fd.read(28)
        self.chunks, self.starts = [], []
        self.sparse, self.block_size = False, None
        self.size = self.physical_size
        if len(head) < 4 or struct.unpack_from('<I', head)[0] != 0xed26ff3a:
            return
        if len(head) < 28:
            raise ValueError('Truncated Android sparse header')
        _, major, _, header, chunk_header, block, blocks, count, _ = struct.unpack('<I4H4I', head)
        if major != 1 or header < 28 or chunk_header < 12 or not block or block % 4:
            raise ValueError('Invalid Android sparse header')
        self.sparse, self.block_size = True, block
        pos, logical = header, 0
        for _ in range(count):
            if pos+chunk_header > self.physical_size:
                raise ValueError('Truncated sparse chunk header')
            self.fd.seek(pos)
            kind, _, length, total = struct.unpack('<HHII', self.fd.read(12))
            size = length*block
            required = size if kind == 0xcac1 else 4 if kind in (0xcac2, 0xcac4) else 0
            if kind not in (0xcac1, 0xcac2, 0xcac3, 0xcac4) or total != chunk_header+required:
                raise ValueError('Invalid sparse chunk size/type')
            if pos+total > self.physical_size or (kind == 0xcac4 and length):
                raise ValueError('Truncated/invalid sparse chunk')
            if size:
                value = pos+chunk_header
                if kind == 0xcac2:
                    self.fd.seek(value)
                    value = self.fd.read(4)
                self.starts.append(logical)
                self.chunks.append((logical, logical+size, kind, value))
                logical += size
            pos += total
        if logical != blocks*block or pos != self.physical_size:
            raise ValueError('Sparse expanded size mismatch')
        self.size = logical

    def close(self):
        self.fd.close()

    def read(self, offset, size):
        if offset < 0 or size < 0 or offset+size > self.size:
            raise ValueError('Super read exceeds image bounds')
        if not self.chunks:
            self.fd.seek(offset)
            data = self.fd.read(size)
            if len(data) != size:
                raise ValueError('Truncated super image')
            return data
        out = bytearray()
        while size:
            index = bisect.bisect_right(self.starts, offset)-1
            start, end, kind, value = self.chunks[index]
            length = min(size, end-offset)
            if kind == 0xcac1:
                self.fd.seek(value+offset-start)
                data = self.fd.read(length)
                if len(data) != length:
                    raise ValueError('Truncated sparse data')
            elif kind == 0xcac2:
                shift = (offset-start)%4
                data = (value*((length+shift+3)//4))[shift:shift+length]
            else:
                data = bytes(length)
            out += data
            offset += length
            size -= length
        return bytes(out)


class SparseOverlay:
    """Independent sparse shards share an address space, not concatenated bytes.

    DONT_CARE leaves earlier writes intact (as AOSP simg2img does); later RAW
    and FILL chunks win on overlap. Index only written ranges, never expand a
    second full-size raw super image. Reads use bounded buffers.
    """
    def __init__(self, paths):
        self.readers, self.segments, self.starts = [], [], []
        try:
            for path in paths:
                reader = SuperImage(path)
                self.readers.append(reader)
                if not reader.sparse:
                    raise ValueError('Split image shards must all be Android sparse images')
            if not self.readers:
                raise ValueError('Empty sparse shard series')
            self.size = self.readers[0].size
            if any((r.size, r.block_size) != (self.size, self.readers[0].block_size) for r in self.readers):
                raise ValueError('Incompatible sparse shard geometry')
            events, sources = {}, []
            for priority, reader in enumerate(self.readers):
                for start, end, kind, _ in reader.chunks:
                    if kind == 0xcac3:
                        continue
                    key = len(sources)
                    sources.append(reader)
                    events.setdefault(start, []).append((True, priority, key))
                    events.setdefault(end, []).append((False, priority, key))
            points = sorted(set(events) | {0, self.size})
            active, queue = set(), []
            for index, start in enumerate(points[:-1]):
                for add, priority, key in events.get(start, ()):
                    if add:
                        active.add(key)
                        heapq.heappush(queue, (-priority, key))
                    else:
                        active.discard(key)
                while queue and queue[0][1] not in active:
                    heapq.heappop(queue)
                source = sources[queue[0][1]] if queue else None
                self.starts.append(start)
                self.segments.append((points[index+1], source))
        except Exception:
            self.close()
            raise

    def close(self):
        for reader in self.readers:
            reader.close()

    def read(self, offset, size):
        if offset < 0 or size < 0 or offset+size > self.size:
            raise ValueError('Super read exceeds image bounds')
        out = bytearray()
        while size:
            index = bisect.bisect_right(self.starts, offset)-1
            end, source = self.segments[index]
            length = min(size, end-offset)
            out += source.read(offset, length) if source else bytes(length)
            offset += length
            size -= length
        return bytes(out)


def open_image(paths):
    return SuperImage(paths[0]) if len(paths) == 1 and paths[0].suffix == '.img' else SparseOverlay(paths)


def normalize_firmware(images, work):
    """Keep physical firmware; normalize split/sparse sidecars such as cust."""
    series = image_series([str(p) for p in images.iterdir() if IMAGE.fullmatch(p.name) and not p.name.startswith('super.img')])
    for name, entries in series.items():
        paths = list(map(Path, entries))
        reader = open_image(paths)
        try:
            if isinstance(reader, SuperImage) and not reader.sparse:
                continue
            with tempfile.TemporaryDirectory(prefix='.firmware-', dir=work) as td:
                output = Path(td)/(name+'.img')
                with output.open('wb') as dst:
                    for offset in range(0, reader.size, 4 << 20):
                        data = reader.read(offset, min(4 << 20, reader.size-offset))
                        if data.count(0) == len(data):
                            dst.seek(len(data), 1)
                        else:
                            dst.write(data)
                    dst.truncate(reader.size)
                reader.close()
                os.replace(output, images/output.name)
                for path in paths:
                    if path.name != output.name:
                        path.unlink()
            print('[UNPACK] - Normalized '+name+'.img')
        finally:
            reader.close()


def lp_metadata(image):
    errors = []
    for geometry_offset in (4096, 8192):
        try:
            geometry = image.read(geometry_offset, 4096)
            magic, size = struct.unpack_from('<II', geometry)
            if magic != 0x616c4467 or not 52 <= size <= 4096:
                raise ValueError('Invalid LP geometry')
            if hashlib.sha256(geometry[:8]+bytes(32)+geometry[40:size]).digest() != geometry[8:40]:
                raise ValueError('LP geometry checksum mismatch')
            maximum, slots, block = struct.unpack_from('<III', geometry, 40)
            if not maximum or maximum % 512 or not 1 <= slots <= 4 or not block or block % 512:
                raise ValueError('Invalid LP geometry sizes')
            break
        except ValueError as error:
            errors.append(str(error))
    else:
        raise ValueError('; '.join(errors))
    for offset in (12288, 12288+maximum*slots):
        try:
            prefix = image.read(offset, 128)
            magic, major, minor, header_size = struct.unpack_from('<IHHI', prefix)
            tables_size = struct.unpack_from('<I', prefix, 44)[0]
            if magic != 0x414c5030 or major != 10 or minor > 2 or not 128 <= header_size <= maximum:
                raise ValueError('Unsupported LP metadata header')
            if header_size+tables_size > maximum:
                raise ValueError('LP tables exceed metadata area')
            header = image.read(offset, header_size)
            tables = image.read(offset+header_size, tables_size)
            if hashlib.sha256(header[:12]+bytes(32)+header[44:]).digest() != header[12:44]:
                raise ValueError('LP header checksum mismatch')
            if hashlib.sha256(tables).digest() != header[48:80]:
                raise ValueError('LP tables checksum mismatch')
            records = []
            for at, fmt in ((80, '<36sIIII'), (92, '<QIQI'), (104, '<36sIQ'), (116, '<QIIQ36sI')):
                begin, count, stride = struct.unpack_from('<III', header, at)
                if stride != struct.calcsize(fmt) or begin+count*stride > len(tables):
                    raise ValueError('Invalid LP table descriptor')
                records.append([struct.unpack_from(fmt, tables, begin+i*stride) for i in range(count)])
            flags = struct.unpack_from('<I', header, 128)[0] if minor >= 2 and header_size >= 132 else 0
            return {'partitions':records[0], 'extents':records[1], 'groups':records[2],
                    'devices':records[3], 'flags':flags}
        except ValueError as error:
            errors.append(str(error))
    raise ValueError('; '.join(errors))


def lp_name(value):
    name = value.split(b'\0', 1)[0].decode('ascii')
    if not NAME.fullmatch(name):
        raise ValueError('Invalid LP partition/group name: '+repr(name))
    return name


def select_partitions(metadata, slot=None):
    populated = []
    for partition in metadata['partitions']:
        name = lp_name(partition[0])
        _, attributes, first, count, _ = partition
        if first+count > len(metadata['extents']):
            raise ValueError('LP partition references invalid extent')
        if not attributes & 8 and any(e[0] for e in metadata['extents'][first:first+count]):
            populated.append((name, partition))
    available = {name[-1] for name, _ in populated if name.endswith(('_a', '_b'))}
    if slot is None:
        if len(available) > 1:
            raise ValueError('Both super slots contain data; set ROM_SUPER_SLOT=a or b')
        slot = next(iter(available), None)
    if slot is not None and available and slot not in available:
        raise ValueError('Requested super slot has no populated partitions')
    chosen, names = [], set()
    for name, partition in populated:
        if name.endswith(('_a', '_b')):
            if name[-1] != slot:
                continue
            name = name[:-2]
        if name in names:
            raise ValueError('Ambiguous logical partition: '+name)
        names.add(name)
        chosen.append((name, partition))
    if 'system' not in names:
        raise ValueError('Super image has no populated system partition')
    return slot, chosen


def expand(work, skip=(), base_map=None, slot=None):
    work = Path(work)
    images = work/'images'
    series = image_series([str(p) for p in images.iterdir() if IMAGE.fullmatch(p.name)])
    if 'super' not in series:
        raise ValueError('Missing staged super image')
    sources = list(map(Path, series['super']))
    image = open_image(sources)
    try:
        metadata = lp_metadata(image)
        if len(metadata['devices']) != 1:
            raise ValueError('Multi-device super images are not supported')
        super_size = metadata['devices'][0][3]
        if super_size <= 0 or super_size > image.size:
            raise ValueError('LP block device capacity exceeds super image')
        selected_slot, partitions = select_partitions(metadata, slot)
        selected = dict(partitions)
        groups = {}
        # Validate all names, extents and destinations before extracting any partition.
        for name, (_, _, first, count, group) in partitions:
            if first+count > len(metadata['extents']) or group >= len(metadata['groups']):
                raise ValueError('LP partition references invalid extent/group')
            if name in series:
                raise ValueError('ZIP and super both supply '+name+'.img')
            for sectors, kind, start, device in metadata['extents'][first:first+count]:
                if kind not in (0, 1) or device != 0 or (kind == 0 and (
                        start < metadata['devices'][0][0] or (start+sectors)*512 > super_size)):
                    raise ValueError('Invalid/unsupported LP extent')
            group_name, _, capacity = metadata['groups'][group]
            group_name = lp_name(group_name)
            if group_name.endswith(('_a', '_b')):
                group_name = group_name[:-2]
            groups.setdefault(group_name, {'name':group_name, 'size':capacity, 'partitions':[]})['partitions'].append(name)
        # Preflight every sidecar destination before normalizing/deleting any input.
        slot_moves = []
        for name in series:
            if name.endswith(('_a', '_b')):
                if selected_slot is None:
                    raise ValueError('Slot-suffixed firmware needs ROM_SUPER_SLOT=a or b')
                destination = name[:-2] if name[-1] == selected_slot else None
                if destination is not None and (destination in series or destination in selected):
                    raise ValueError('Ambiguous standalone slot image: '+destination+'.img')
                slot_moves.append((images/(name+'.img'), images/(destination+'.img') if destination else None))
        # Sidecars such as cust.img can also be sparse or numbered sparse shards.
        normalize_firmware(images, work)
        for path, destination in slot_moves:
            if destination is None:
                path.unlink()
            else:
                path.rename(destination)
        with tempfile.TemporaryDirectory(prefix='.super-parts-', dir=work) as td:
            temp = Path(td)
            for name, (_, _, first, count, _) in partitions:
                if name in skip:
                    continue
                with (temp/(name+'.img')).open('wb') as output:
                    for sectors, kind, start, _ in metadata['extents'][first:first+count]:
                        remaining, offset = sectors*512, start*512
                        if kind == 1:
                            output.seek(remaining, 1)
                            continue
                        while remaining:
                            length = min(remaining, 4 << 20)
                            output.write(image.read(offset, length))
                            remaining -= length
                            offset += length
                    output.truncate()
                print('[UNPACK] - super -> '+name+'.img')
            for path in temp.iterdir():
                os.replace(path, images/path.name)
        if base_map:
            static = [p.stem for p in sorted(images.glob('*.img')) if p.name != 'super.img' and p.stem not in selected]
            base = {'source':'super ZIP', 'partial_update':True, 'partitions':static+list(selected),
                    'groups':list(groups.values()), 'has_dynamic_metadata':True,
                    'snapshot_enabled':bool(metadata['flags'] & 1), 'vabc_enabled':False,
                    'vabc_compression_param':'', 'cow_version':0, 'compression_factor':0, 'vabc_features':{}}
            Path(base_map).parent.mkdir(parents=True, exist_ok=True)
            Path(base_map).write_text(json.dumps(base, indent=2)+'\n')
        report = {'kind':'super', 'slot':selected_slot, 'super_size':super_size,
                  'partitions':list(selected), 'groups':list(groups.values())}
        (work/'archive-report.json').write_text(json.dumps(report, indent=2)+'\n')
    finally:
        image.close()
    for source in sources:
        source.unlink()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    inspect = sub.add_parser('inspect'); inspect.add_argument('archive', type=Path)
    extract = sub.add_parser('stage'); extract.add_argument('archive', type=Path); extract.add_argument('work', type=Path)
    unpack = sub.add_parser('expand'); unpack.add_argument('work', type=Path)
    unpack.add_argument('--base-map', type=Path)
    unpack.add_argument('--skip', default='')
    unpack.add_argument('--slot', choices=['a','b'], default=os.environ.get('ROM_SUPER_SLOT') or None)
    args = parser.parse_args()
    try:
        if args.command == 'inspect': print(json.dumps(archive_plan(args.archive)))
        elif args.command == 'stage': stage(args.archive, args.work)
        else: expand(args.work, set(filter(None, args.skip.split(','))), args.base_map, args.slot)
    except (ValueError, OSError, zipfile.BadZipFile) as error:
        parser.exit(1, '[UNPACK] - '+str(error)+'\n')


if __name__ == '__main__':
    main()
