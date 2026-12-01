"""Build small, static PNG email decorations using only the standard library."""
from pathlib import Path
import math
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1] / 'static'

def render(name, height, snow=False):
    width = 1200
    height *= 2
    pixels = bytearray(bytes.fromhex('f2edf7') * width * height)
    def dot(x, y, color):
        if 0 <= x < width and 0 <= y < height:
            i = (int(y) * width + int(x)) * 3
            pixels[i:i+3] = bytes.fromhex(color)
    def ellipse(cx, cy, rx, ry, color):
        cx, cy, rx, ry = [v*2 for v in (cx,cy,rx,ry)]
        for y in range(max(0,int(cy-ry)), min(height,int(cy+ry+1))):
            for x in range(max(0,int(cx-rx)), min(width,int(cx+rx+1))):
                if ((x-cx)/rx)**2 + ((y-cy)/ry)**2 <= 1: dot(x,y,color)
    def line(x1,y1,x2,y2,color,thickness=1):
        steps = max(1,int(max(abs(x2-x1),abs(y2-y1))*2))
        for i in range(steps+1):
            ellipse(x1+(x2-x1)*i/steps,y1+(y2-y1)*i/steps,thickness/2,thickness/2,color)
    if snow:
        for x in range(width):
            top = int(2*(48 + 3*math.sin(x/90) + 2*math.cos(x/43)))
            for y in range(top,height): dot(x,y,'ffffff')
        ellipse(535,35,13,15,'ffffff'); ellipse(535,13,10,10,'ffffff')
        line(525,24,545,24,'c62c3b',4);line(541,24,546,35,'c62c3b',4)
        for x in (532,539): ellipse(x,11,1,1,'51435f')
        line(536,16,543,17,'db9648',2)
        for y in (34,42): ellipse(535,y,1.5,1.5,'51435f')
        for x,y in [(503,33),(567,14)]:
            for dx,dy in [(6,0),(0,6),(4,4),(4,-4)]:line(x-dx,y-dy,x+dx,y+dy,'bbc9da')
    else:
        for x in range(600): line(x,5+3*math.sin(x/35),x+1,5+3*math.sin((x+1)/35),'8b8296')
        for i in range(13):
            x=22+i*46; y=5+3*math.sin(x/35)
            line(x,y,x,y+6,'8b8296');ellipse(x,y+11,3.5,5,['d92c36','159452','e2b514','2674d6'][i%4])
    def chunk(kind,data):
        return struct.pack('!I',len(data))+kind+data+struct.pack('!I',zlib.crc32(kind+data)&0xffffffff)
    raw=b''.join(b'\0'+pixels[y*width*3:(y+1)*width*3] for y in range(height))
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!2I5B',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
    (ROOT/name).write_bytes(png)

if __name__ == '__main__':
    render('email-winter-lights.png',26)
    render('email-winter-snow.png',64,True)
