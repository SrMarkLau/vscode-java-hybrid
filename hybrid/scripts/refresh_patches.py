"""Export only the Java source and plug-in changes from the pinned fork bases."""
from pathlib import Path
import subprocess
from backends import HYBRID, SOURCES

for name, (_,commit,_) in SOURCES.items():
    if name=='eclipse-junit':
        continue  # External dependency with its own fixed Java 7 compiler patch.
    data=subprocess.check_output(['git','-C',name,'diff',commit,'--','*.java','*plugin.xml'])
    if not data:
        raise RuntimeError('Missing fork changes for '+name)
    (HYBRID/'patches'/(name+'.patch')).write_bytes(data)
