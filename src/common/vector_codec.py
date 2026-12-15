"""Compact editable vector geometry; this format contains no raster pixels."""
import gzip
import json
from pathlib import Path


def put_delta(values, stream):
    previous = 0
    for value in values:
        value = int(value)
        delta = value - previous
        previous = value
        code = (delta << 1) ^ (delta >> 63)
        while code > 127:
            stream.append((code & 127) | 128)
            code >>= 7
        stream.append(code)


def get_delta(data, offset, count):
    previous = 0
    values = []
    for _ in range(count):
        code, shift = 0, 0
        while True:
            b = data[offset]
            offset += 1
            code |= (b & 127) << shift
            if b < 128:
                break
            shift += 7
            if shift > 63:
                raise ValueError('Invalid vector index')
        previous += (code >> 1) ^ -(code & 1)
        values.append(previous)
    return values, offset


def write(path, data):
    header = {k:v for k,v in data.items() if k != 'shapes'}
    header['codec'] = 'vector-delta16/1'
    header['shapes'] = [{'rgb':s['rgb'],'nv':len(s['vertices']),'nt':len(s['triangles'])}
                        for s in data['shapes']]
    body = bytearray(json.dumps(header,separators=(',',':')).encode()+b'\n')
    for shape in data['shapes']:
        put_delta((round(v[0]*16) for v in shape['vertices']),body)
        put_delta((round(v[1]*16) for v in shape['vertices']),body)
        put_delta((i for face in shape['triangles'] for i in face),body)
    Path(path).write_bytes(gzip.compress(bytes(body),compresslevel=9,mtime=0))


def read(path):
    raw = gzip.decompress(Path(path).read_bytes())
    header, offset = raw.split(b'\n',1)[0], raw.index(b'\n')+1
    data=json.loads(header)
    assert data['codec']=='vector-delta16/1'
    for shape in data['shapes']:
        x,offset=get_delta(raw,offset,shape['nv'])
        y,offset=get_delta(raw,offset,shape['nv'])
        faces,offset=get_delta(raw,offset,shape['nt']*3)
        shape['vertices']=[[a/16,b/16] for a,b in zip(x,y)]
        shape['triangles']=[faces[i:i+3] for i in range(0,len(faces),3)]
    assert offset==len(raw)
    return data
