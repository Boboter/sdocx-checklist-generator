"""Experimental template-based Samsung Notes checklist writer (stdlib only)."""
import argparse
import hashlib
import io
import struct
import zipfile
from pathlib import Path


def u32(data, offset):
    return struct.unpack_from('<I', data, offset)[0]


def put(data, offset, value):
    struct.pack_into('<I', data, offset, value)


def rewrite_note(data, title, items):
    # Strictly recognize the three-item Android template used in testing.
    if (len(data) != 1517 or data[-32:] != hashlib.sha256(data[:-32]).digest()
            or data[0x131:0x139] != 'Test'.encode('utf-16le')
            or data[0x276:0x29c] != 'Banane\nApfel\nBirne\n'.encode('utf-16le')):
        raise ValueError('Unsupported template: see README for exact setup')
    if not title or not items or any(not x or '\n' in x or '\r' in x for x in [title, *items]):
        raise ValueError('Title and items must be nonempty single lines')
    title_bytes = title.encode('utf-16le')
    text = ('\n'.join(items)+'\n').encode('utf-16le')
    units = len(text)//2
    prefix = bytearray(data[:0x276])
    # Paragraph formatting records: clone the verified unchecked paragraph.
    q = 0x2d8
    records = []
    for _ in range(8):
        size = struct.unpack_from('<H', data, q)[0]+2
        records.append(data[q:q+size]); q += size
    assert q == 0x390
    output_records = bytearray()
    for i in range(len(items)+1):
        for original in records:
            kind = u32(original, 2)
            if i == len(items) and kind in (2,3,5):
                continue
            record = bytearray(original)
            put(record, 6, i); put(record, 10, i+1)
            output_records.extend(record)
    styles = bytearray(data[0x29c:0x2d4])
    put(styles,14,units); put(styles,40,units)
    suffix = bytearray(data[0x56e:-32])
    put(suffix,23,units); put(suffix,27,units)
    # Nested size fields, expressed as deltas from the known template.
    dt = len(title_bytes)-8
    db = len(text)-38 + len(output_records)-(0x56e-0x2d8)
    for offset in (0x3c,0xeb,0x129):
        put(prefix,offset,u32(prefix,offset)+dt)
    for offset in (0x181,0x230,0x26e):
        put(prefix,offset,u32(prefix,offset)+db)
    put(prefix,0x12d,len(title_bytes)//2)
    put(prefix,0x272,units)
    prefix[0x131:0x139] = title_bytes
    result = prefix+text+styles+struct.pack('<I',8*len(items)+5)+output_records+suffix
    put(result,0,len(result)+32-60)
    return bytes(result)+hashlib.sha256(result).digest()


def generate(template, title, items):
    raw = Path(template).read_bytes()
    eocd = raw.rfind(b'PK\x05\x06')
    if eocd < 0 or raw[eocd+20:eocd+22] != b'\0\0':
        raise ValueError('Unsupported ZIP footer')
    trailer = raw[eocd+22:]
    if not trailer.endswith(b'Document for S-Pen SDK'):
        raise ValueError('Missing Samsung trailer')
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(out,'w') as dst:
        flags = []
        note = rewrite_note(src.read("note.note"),title,items)
        for info in src.infolist():
            content = src.read(info)
            flags.append((info.flag_bits, info.external_attr))
            if info.filename == 'note.note':
                content = note
            elif info.filename == "pageIdInfo.dat":
                if content[:32] != src.read("note.note")[-32:]:
                    raise ValueError("Unsupported page checksum")
                content = note[-32:] + content[32:]
            dst.writestr(info,content)
    result = bytearray(out.getvalue())
    # zipfile resets flag bits; restore Samsung's original flags in both headers.
    with zipfile.ZipFile(io.BytesIO(result)) as z:
        central = z.start_dir
        for info,(flag,attr) in zip(z.infolist(),flags):
            struct.pack_into("<I",result,central+38,attr)
            struct.pack_into('<H',result,info.header_offset+6,flag)
            struct.pack_into('<H',result,central+8,flag)
            central += 46+sum(struct.unpack_from('<HHH',result,central+28))
    result.extend(trailer)
    with zipfile.ZipFile(io.BytesIO(result)) as z:
        if z.testzip() is not None:
            raise ValueError('ZIP integrity check failed')
    return bytes(result)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path,help='UTF-8 text, one item per line')
    p.add_argument('output',type=Path)
    p.add_argument('--template',type=Path,required=True)
    p.add_argument('--title',default='Checklist')
    a=p.parse_args()
    try:
        items=[x.strip() for x in a.input.read_text(encoding='utf-8-sig').splitlines() if x.strip()]
        result=generate(a.template,a.title,items)
        with a.output.open('xb') as f: f.write(result)
    except (OSError,ValueError,zipfile.BadZipFile) as e:
        p.exit(1,f'Error: {e}\n')

if __name__=='__main__': main()
