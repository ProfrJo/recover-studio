"""Recover Studio MVP — Spanish, offline, safe image-first workflow."""
import os
import sys
import subprocess
import threading
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
from .core import ScanJob,ScanRunner,find_engine,build_command,recovered_files,validate_job,FORMATS
from .devices import list_devices

BG='#F4F7FB'; WHITE='#FFFFFF'; INK='#18253B'; MUTED='#65748A'; BLUE='#1769E0'; BORDER='#DEE6F1'

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Recover Studio  •  0.1');self.geometry('1100x740');self.minsize(860,600)
        self.configure(bg=BG)
        self.engine=tk.StringVar();self.source=tk.StringVar();self.dest=tk.StringVar();self.category=tk.StringVar(value='Todos')
        self.status=tk.StringVar(value='Listo para analizar una imagen de disco.')
        self.runner=ScanRunner();self.last_job=None;self._worker=None
        s=ttk.Style(self);s.theme_use('clam')
        s.configure('TFrame',background=BG);s.configure('White.TFrame',background=WHITE)
        s.configure('TLabel',background=BG,foreground=INK,font=('Segoe UI',10))
        s.configure('Muted.TLabel',background=BG,foreground=MUTED,font=('Segoe UI',9))
        s.configure('Title.TLabel',background=BG,foreground=INK,font=('Segoe UI Semibold',24))
        s.configure('White.TLabel',background=WHITE,foreground=INK,font=('Segoe UI',10))
        s.configure('Heading.TLabel',background=WHITE,foreground=INK,font=('Segoe UI Semibold',13))
        s.configure('TButton',font=('Segoe UI',10),padding=(11,9))
        s.configure('Accent.TButton',background=BLUE,foreground=WHITE,borderwidth=0)
        s.map('Accent.TButton',background=[('active','#0F55C6'),('disabled','#9AB9E3')])
        s.configure('TEntry',padding=8)
        self.build()
        self.after(200,self.refresh_devices)
        self.after(700,self.poll)

    def build(self):
        header=ttk.Frame(self,padding=(30,24,30,12));header.pack(fill='x')
        ttk.Label(header,text='Recover Studio',style='Title.TLabel').pack(anchor='w')
        ttk.Label(header,text='Recuperación de datos  /  Edición Windows  /  Software libre',style='Muted.TLabel').pack(anchor='w')
        bar=ttk.Frame(self,padding=(30,8));bar.pack(fill='x')
        ttk.Label(bar,text='01  Recuperación de imágenes',font=('Segoe UI Semibold',11)).pack(side='left')
        ttk.Label(bar,text='  •  02  Unidades conectadas  •  03  Archivos recuperados',style='Muted.TLabel').pack(side='left')
        content=ttk.Frame(self,padding=(30,12,30,10));content.pack(fill='both',expand=True)
        left=ttk.Frame(content,style='White.TFrame',padding=22);left.pack(side='left',fill='both',expand=True,padx=(0,12))
        right=ttk.Frame(content,style='White.TFrame',padding=22,width=320);right.pack(side='right',fill='both',expand=False);right.pack_propagate(False)
        ttk.Label(left,text='Recuperación desde imagen',style='Heading.TLabel').pack(anchor='w')
        self.note(left,'Selecciona un archivo .img, .dd o similar. El original no se modifica.')
        self.input_line(left,'Imagen de disco',self.source,lambda:self.pick_file(self.source,[('Imágenes de disco','*.img *.dd *.raw *.bin *.001 *.iso'),('Todos','*.*')]))
        self.input_line(left,'Guardar archivos recuperados en',self.dest,lambda:self.pick_folder(self.dest))
        ttk.Label(left,text='Tipos de archivo',style='White.TLabel').pack(anchor='w',pady=(13,5))
        combo=ttk.Combobox(left,textvariable=self.category,values=list(FORMATS),state='readonly');combo.pack(fill='x')
        ttk.Label(left,text='Motor PhotoRec',style='White.TLabel').pack(anchor='w',pady=(18,5))
        tools=ttk.Frame(left,style='White.TFrame');tools.pack(fill='x')
        ttk.Entry(tools,textvariable=self.engine).pack(side='left',fill='x',expand=True)
        ttk.Button(tools,text='Localizar',command=self.pick_engine).pack(side='left',padx=(8,0))
        existing=find_engine()
        if existing:self.engine.set(str(existing))
        self.note(left,'Descarga PhotoRec desde cgsecurity.org; no se incluye en el paquete.')
        self.ack=tk.BooleanVar(value=False)
        ttk.Checkbutton(left,text='Confirmo que el destino es seguro y preferentemente está en otra unidad física.',variable=self.ack).pack(anchor='w',pady=(22,14))
        btns=ttk.Frame(left,style='White.TFrame');btns.pack(fill='x')
        self.start_btn=ttk.Button(btns,text='Iniciar recuperación',style='Accent.TButton',command=self.start);self.start_btn.pack(side='left')
        ttk.Button(btns,text='Cancelar',command=self.stop).pack(side='left',padx=10)
        ttk.Button(btns,text='Ver resultados',command=self.show_results).pack(side='left')
        self.note(left,'Nota: PhotoRec recupera contenidos por firma; nombres y carpetas originales pueden perderse.\nPara particiones, BitLocker o memorias dañadas se requieren procesos específicos.')
        ttk.Label(right,text='Unidades detectadas',style='Heading.TLabel').pack(anchor='w')
        self.note(right,'Solo diagnóstico. No se escriben sectores ni se monta ningún disco.')
        self.device_text=tk.Text(right,height=15,wrap='word',background='#F8FAFE',foreground=INK,relief='flat',font=('Segoe UI',10),state='disabled',padx=12,pady=12)
        self.device_text.pack(fill='both',expand=True,pady=(10,10))
        ttk.Button(right,text='Actualizar dispositivos',command=self.refresh_devices).pack(fill='x')
        ttk.Button(right,text='Abrir PhotoRec (modo avanzado)',command=self.launch_photorec).pack(fill='x',pady=(8,0))
        footer=ttk.Frame(self,padding=(30,6,30,24));footer.pack(fill='x')
        ttk.Label(footer,textvariable=self.status,style='Muted.TLabel',wraplength=950).pack(anchor='w')

    def note(self,parent,text):
        lbl=ttk.Label(parent,text=text,background=WHITE,foreground=MUTED,wraplength=640,font=('Segoe UI',9));lbl.pack(anchor='w',pady=(7,10));return lbl
    def input_line(self,parent,title,var,callback):
        ttk.Label(parent,text=title,style='White.TLabel').pack(anchor='w',pady=(12,5))
        row=ttk.Frame(parent,style='White.TFrame');row.pack(fill='x')
        ttk.Entry(row,textvariable=var).pack(side='left',fill='x',expand=True)
        ttk.Button(row,text='Examinar',command=callback).pack(side='left',padx=(8,0))
    def pick_file(self,var,types):
        p=filedialog.askopenfilename(filetypes=types)
        if p:var.set(p)
    def pick_folder(self,var):
        p=filedialog.askdirectory()
        if p:var.set(p)
    def pick_engine(self):
        p=filedialog.askopenfilename(filetypes=[('PhotoRec','photorec_win.exe photorec.exe'),('Ejecutables','*.exe')])
        if p:self.engine.set(p)
    def refresh_devices(self):
        def work():
            disks=list_devices();self.after(0,lambda:self.display_devices(disks))
        threading.Thread(target=work,daemon=True).start()
    def display_devices(self,disks):
        lines=[]
        for d in disks:
            try:size=f"{int(d.get('Size',0))/1e9:.1f} GB"
            except (TypeError,ValueError):size='? GB'
            lines.append(f"Disco {d.get('Number','?')}  ·  {size}\n{d.get('FriendlyName','Sin nombre')}\n{d.get('BusType','')}  ·  {d.get('HealthStatus','')}\n")
        self.device_text.config(state='normal');self.device_text.delete('1.0','end')
        self.device_text.insert('end','\n'.join(lines) if lines else 'No se pudo consultar Get-Disk.\nDisponible en Windows 10/11.')
        self.device_text.config(state='disabled')
    def start(self):
        if self.runner.running():return
        engine=Path(self.engine.get().strip()) if self.engine.get().strip() else None
        if not engine or not engine.is_file():return messagebox.showerror('Falta PhotoRec','Selecciona photorec_win.exe descargado desde CGSecurity.')
        if not self.ack.get():return messagebox.showwarning('Protección de datos','Confirma la selección de un destino seguro, preferentemente en otra unidad física.')
        job=ScanJob(Path(self.source.get()),Path(self.dest.get()),self.category.get())
        try:
            command=build_command(engine,job)
            # Avoid accidental overwrite when origin is stored within selected output subtree.
            src,dest=validate_job(job)
            if dest in src.parents:return messagebox.showerror('Destino no seguro','La imagen de disco está dentro de la carpeta de recuperación.')
        except (ValueError,OSError) as e:return messagebox.showerror('Revisa los datos',str(e))
        self.last_job=job
        try:self.runner.run(command,cwd=str(engine.parent))
        except OSError as e:return messagebox.showerror('Error al iniciar',str(e))
        self.status.set('Análisis en ejecución. PhotoRec guarda los resultados en carpetas recup_dir.* dentro del destino.')
        self.start_btn.configure(state='disabled')
    def poll(self):
        if self.last_job and not self.runner.running() and str(self.start_btn.cget('state'))=='disabled':
            proc=self.runner.process
            rc=proc.returncode if proc else None
            self.status.set(f'Análisis finalizado (código {rc}). Revisa los archivos recuperados y el registro de PhotoRec.')
            self.start_btn.configure(state='normal')
        self.after(1000,self.poll)
    def stop(self):
        if self.runner.stop():self.status.set('Cancelación solicitada. Los archivos ya recuperados permanecen en el destino.')
    def launch_photorec(self):
        p=Path(self.engine.get().strip()) if self.engine.get().strip() else None
        if not p or not p.is_file():return messagebox.showerror('Motor no configurado','Selecciona PhotoRec primero.')
        q=p.parent/'qphotorec_win.exe'
        if not q.is_file():return messagebox.showinfo('QPhotoRec no encontrado','Para operar directamente sobre unidades físicas, instala el paquete completo que incluye qphotorec_win.exe.')
        try:subprocess.Popen([str(q)],cwd=str(q.parent))
        except OSError as e:messagebox.showerror('No se pudo abrir',str(e))
    def show_results(self):
        d=Path(self.dest.get().strip()) if self.dest.get().strip() else None
        if not d or not d.is_dir():return messagebox.showwarning('Sin destino','Selecciona primero la carpeta de recuperación.')
        popup=tk.Toplevel(self);popup.title('Resultados recuperados');popup.geometry('810x520');popup.configure(bg=BG)
        frame=ttk.Frame(popup,padding=20);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='Archivos recuperados',font=('Segoe UI Semibold',17)).pack(anchor='w',pady=(0,10))
        tree=ttk.Treeview(frame,columns=('name','size','path'),show='headings')
        for col,label,width in [('name','Archivo',200),('size','Tamaño',100),('path','Ubicación',460)]:tree.heading(col,text=label);tree.column(col,width=width)
        tree.pack(fill='both',expand=True)
        matches=recovered_files(d)
        for p,size in matches:tree.insert('','end',values=(p.name,f'{size/1024:.1f} KB',str(p)))
        ttk.Label(frame,text=f'{len(matches)} archivos mostrados (máximo 5000).',style='Muted.TLabel').pack(anchor='w',pady=8)
        def reveal():
            selected=tree.selection()
            if not selected:return
            p=Path(tree.item(selected[0],'values')[2])
            if os.name=='nt':subprocess.Popen(['explorer.exe','/select,',str(p)])
        ttk.Button(frame,text='Mostrar archivo en el Explorador',command=reveal).pack(anchor='e')

def main():App().mainloop()
if __name__=='__main__':main()
