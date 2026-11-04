"""Safe PhotoRec process adapter. GPL-compatible glue, no bundled engine."""
from __future__ import annotations
import os
import shutil
import subprocess
import threading
from pathlib import Path
from dataclasses import dataclass

IMAGE_EXTS={'.img','.dd','.raw','.bin','.001','.iso'}
FORMATS={'Todos':None,'Fotografías':['jpg','png','gif','tif','bmp','webp'], 'Documentos':['pdf','doc','docx','xls','xlsx','ppt','pptx','txt'], 'Videos':['mov','mp4','avi','mkv'], 'Audio':['mp3','wav','flac','ogg']}

@dataclass
class ScanJob:
    source:Path
    destination:Path
    category:str='Todos'

def find_engine(configured=''):
    candidates=[]
    if configured: candidates.append(Path(configured))
    appdir=Path(__file__).resolve().parent.parent
    candidates.extend((appdir/'tools'/'photorec_win.exe', appdir/'tools'/'photorec.exe'))
    for name in ('photorec_win.exe','photorec.exe','photorec'):
        loc=shutil.which(name)
        if loc: candidates.append(Path(loc))
    return next((p for p in candidates if p.is_file()),None)

def validate_job(job:ScanJob):
    source=job.source.expanduser().resolve()
    dest=job.destination.expanduser().resolve()
    if not source.is_file(): raise ValueError('Selecciona una imagen de disco existente.')
    if source.suffix.lower() not in IMAGE_EXTS: raise ValueError('Utiliza una imagen .img, .dd, .raw, .bin, .001 o .iso.')
    if source.stat().st_size < 4096: raise ValueError('La imagen de disco es demasiado pequeña.')
    if source==dest or source in dest.parents: raise ValueError('El destino no puede ser la imagen ni una carpeta dentro de ella.')
    if not dest.is_dir(): raise ValueError('Selecciona una carpeta de destino existente.')
    if job.category not in FORMATS: raise ValueError('Categoría no válida.')
    # This checks paths, not physical volume identity: source and destination can share a disk.
    # Require explicit acknowledgment in the UI.
    return source,dest

def build_command(engine:Path,job:ScanJob):
    src,dst=validate_job(job)
    options=['partition_none','fileopt']
    formats=FORMATS[job.category]
    if formats is None: options.extend(['everything','enable'])
    else:
        options.extend(['everything','disable'])
        for ext in formats: options.extend([ext,'enable'])
    options.extend(['wholespace','search'])
    return [str(engine),'/d',str(dst),'/cmd',str(src),','.join(options)]

class ScanRunner:
    def __init__(self):self.process=None;self.lock=threading.Lock()
    def running(self):
        with self.lock:return self.process is not None and self.process.poll() is None
    def run(self,command,cwd=None):
        with self.lock:
            if self.process and self.process.poll() is None: raise RuntimeError('Ya existe un análisis en ejecución.')
            flags=getattr(subprocess,'CREATE_NEW_PROCESS_GROUP',0)
            self.process=subprocess.Popen(command,cwd=cwd,creationflags=flags)
            return self.process
    def stop(self):
        with self.lock:
            if self.process and self.process.poll() is None:
                self.process.terminate()
                return True
        return False

def recovered_files(destination:Path,limit=5000):
    """Only enumerate PhotoRec directories, don't follow symlinks."""
    if not destination.exists():return []
    out=[]
    try:
        for folder in destination.iterdir():
            if folder.is_dir() and not folder.is_symlink() and folder.name.startswith('recup_dir'):
                for root,dirs,files in os.walk(folder,followlinks=False):
                    dirs[:]=[d for d in dirs if not (Path(root)/d).is_symlink()]
                    for fn in files:
                        p=Path(root)/fn
                        if p.is_file() and not p.is_symlink():
                            try:out.append((p,p.stat().st_size))
                            except OSError:pass
                            if len(out)>=limit:return out
    except OSError:pass
    return out
