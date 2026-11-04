import json
import os
import subprocess

def list_devices():
    if os.name!='nt':return []
    script="Get-Disk | Select-Object Number,FriendlyName,Size,BusType,HealthStatus,OperationalStatus | ConvertTo-Json -Compress"
    try:
        run=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,text=True,timeout=15,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if run.returncode:return []
        data=json.loads(run.stdout.strip())
        return data if isinstance(data,list) else [data]
    except (OSError,subprocess.TimeoutExpired,ValueError):return []
