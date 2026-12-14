"""Bounded local OCR with no shell or network access."""
import os, signal, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageOps
from ..contracts import Refusal, require
Image.MAX_IMAGE_PIXELS=24_000_000

def command(args,timeout=45):
    """Run one local tool with a hard process-group timeout and no shell."""
    try:
        proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                              env={**os.environ,'OMP_THREAD_LIMIT':'1'},start_new_session=True)
        try:
            stdout,_=proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired as e:
            # Kill descendants too; a child retaining stdout/stderr can otherwise
            # keep communicate() blocked after the direct child is terminated.
            try: os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            proc.communicate()
            raise Refusal('LOCAL_TOOL_TIMEOUT: '+args[0]) from e
        if proc.returncode:
            raise Refusal('LOCAL_TOOL_FAILURE: '+args[0])
    except OSError as e:
        raise Refusal('LOCAL_TOOL_FAILURE: '+args[0]) from e
    return stdout.decode('utf-8',errors='replace')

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
    # Try likely orientations until a supported header is recognized; then
    # compare a small, bounded set of independent OCR variants for that layout.
    angles=(90,270,0,180) if im.width>im.height else (0,180,90,270)
    for angle in angles:
        base=im.rotate(angle,expand=True,fillcolor='white')
        t=ocr(base)
        if 'electricity bill' not in t.lower() and 'maintenance and energy' not in t.lower(): continue
        yield t
        # One small deskew and one sparse-layout pass provide independent
        # readings without multiplying expensive OCR work unnecessarily.
        yield ocr(base.rotate(2,resample=Image.Resampling.BICUBIC,expand=True,fillcolor='white'))
        yield ocr(base,psm=11)
        # The first orientation with the invoice header is the candidate layout;
        # further 90/180/270-degree passes add cost but not useful independent
        # evidence for a page already recognized in the upright orientation.
        return

def pdf_pages(path):
    info=command(['pdfinfo',str(path)])
    import re
    m=re.search(r'^Pages:\s*(\d+)',info,re.M); require(m and 0<int(m[1])<=20,'PDF_PAGE_LIMIT')
    count=int(m[1]); pages=[None]*count; needs_ocr=[]
    for i in range(1,count+1):
        t=command(['pdftotext','-f',str(i),'-l',str(i),'-layout',str(path),'-'])
        if len(t.strip())>=80 and any(x in t.lower() for x in ('work orders','energy notes','electricity bill','maintenance and energy')):
            pages[i-1]=t
        else:
            needs_ocr.append(i)
    if needs_ocr:
        # Render the needed page range in one Poppler process. Repeated
        # per-page launches were slower and intermittently stalled on scanned
        # multi-page PDFs in constrained environments.
        with tempfile.TemporaryDirectory() as tmp:
            prefix=Path(tmp)/'page'
            args=['pdftoppm','-f',str(min(needs_ocr)),'-l',str(max(needs_ocr)),'-scale-to','2100']
            if count==1: args.append('-singlefile')
            args += ['-png',str(path),str(prefix)]
            command(args,timeout=90)
            for i in needs_ocr:
                image_path=prefix.with_suffix('.png') if count==1 else Path(f'{prefix}-{i}.png')
                with Image.open(image_path) as im:
                    pages[i-1]=ocr(im)
    require(all(page is not None for page in pages),'PDF_PAGE_EXTRACTION_INCOMPLETE')
    return pages
