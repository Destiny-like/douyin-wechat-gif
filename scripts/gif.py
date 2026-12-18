"""Inspect 5 fps thumbnails or encode a single 20 fps PNG sequence."""
import argparse
from pathlib import Path
from PIL import Image,ImageFilter,ImageSequence,ImageChops,ImageStat
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('folder',type=Path)
p.add_argument('out',nargs='?',type=Path)
p.add_argument('--colors',type=int,default=256,choices=[128,192,256])
p.add_argument('--fps',type=int,default=20,choices=[10,15,20])
p.add_argument('--frog',action='store_true',help='Only for the verified 718x656 sample')
a=p.parse_args()
files=sorted(a.folder.glob('*.png'))
if len(files)<2: p.error('Need at least two frames')
prev=None
frames=[]
delays=[]
for i,path in enumerate(files):
    with Image.open(path) as img: f=img.convert('RGB')
    small=f.resize((72,66))
    delta=0 if prev is None else sum(ImageStat.Stat(ImageChops.difference(small,prev)).mean)/3
    if a.out is None:
        if delta>=30: print('candidate',i/5,'s',round(delta,1))
        prev=small
        continue
    duration=10*(round((i+1)*100/a.fps)-round(i*100/a.fps))
    if a.frog:
        if f.size!=(718,656): p.error('Mismatched sample')
        if not i:
            patch=Image.new('RGB',(171,103))
            patch.putdata([tuple(int(c+y*.055-x*.019) for c in (133,137,76)) for y in range(103) for x in range(171)])
            mask=Image.new('L',patch.size)
            mask.putdata([int(255*min(1,(171-x)/10,(103-y)/10)) for y in range(103) for x in range(171)])
        f.paste(patch,(0,0),mask)
        small=f.resize((72,66))
        if prev is not None: delta=sum(ImageStat.Stat(ImageChops.difference(small,prev)).mean)/3
    if prev is not None and delta<1:
        delays[-1]+=duration
        continue
    prev=small
    frames.append(f.filter(ImageFilter.UnsharpMask(1.4,65,4)).quantize(a.colors,dither=0))
    delays.append(duration)
if a.out is None:
    print('sampled seconds',len(files)/5)
    raise SystemExit
if len(frames)<2: p.error('No visible motion detected')
with a.out.open('xb') as dest:
    frames[0].save(dest,format='GIF',save_all=True,append_images=frames[1:],duration=delays,loop=0,optimize=True)
with Image.open(a.out) as im:
    ms=sum(frame.info['duration'] for frame in ImageSequence.Iterator(im))
    if im.info.get('loop')!=0 or im.n_frames<2 or ms!=sum(delays): raise ValueError('GIF check failed')
    print(a.out,im.size,im.n_frames,ms,'ms',a.out.stat().st_size,'bytes')
