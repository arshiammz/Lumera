"""Bounded local OCR with no shell or network access."""
import os, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageOps
from ..contracts import Refusal, require
Image.MAX_IMAGE_PIXELS=24_000_000

def command(args,timeout=45):
    try:
        p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,check=True,env={**os.environ,'OMP_THREAD_LIMIT':'1'})
    except (OSError,subprocess.TimeoutExpired,subprocess.CalledProcessError) as e:
        raise Refusal('LOCAL_TOOL_FAILURE: '+args[0]) from e
    return p.stdout.decode('utf-8',errors='replace')

def ocr(image,psm=6,scale=True):
    image=ImageOps.autocontrast(image.convert('L'))
    if scale and image.width<1800:
        factor=min(2,1800/image.width); image=image.resize((int(image.width*factor),int(image.height*factor)),Image.Resampling.LANCZOS)
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'page.png'; image.save(p)
        return command(['tesseract',str(p),'stdout','-l','eng','--psm',str(psm)])

def image_candidates(path):
    with Image.open(path) as raw:
        require(raw.width*raw.height<=24_000_000,'IMAGE_TOO_LARGE'); im=ImageOps.exif_transpose(raw).copy()
    # Portrait invoices are common, but all four rotations are considered.
    angles=(90,270,0,180) if im.width>im.height else (0,180,90,270)
    for angle in angles:
        base=im.rotate(angle,expand=True,fillcolor='white')
        t=ocr(base)
        if 'electricity bill' not in t.lower() and 'maintenance and energy' not in t.lower(): continue
        yield t
        for correction in (2,3,-3):
            yield ocr(base.rotate(correction,resample=Image.Resampling.BICUBIC,expand=True,fillcolor='white'))
        yield ocr(base,psm=11)

def pdf_pages(path):
    info=command(['pdfinfo',str(path)])
    import re
    m=re.search(r'^Pages:\s*(\d+)',info,re.M); require(m and 0<int(m[1])<=20,'PDF_PAGE_LIMIT')
    count=int(m[1]); pages=[]
    for i in range(1,count+1):
        t=command(['pdftotext','-f',str(i),'-l',str(i),'-layout',str(path),'-'])
        if len(t.strip())>=80 and any(x in t.lower() for x in ('work orders','energy notes','electricity bill','maintenance and energy')):
            pages.append(t); continue
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'page'; command(['pdftoppm','-f',str(i),'-l',str(i),'-scale-to','2400','-singlefile','-png',str(path),str(p)])
            with Image.open(p.with_suffix('.png')) as im: pages.append(ocr(im))
    return pages
