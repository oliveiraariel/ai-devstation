#!/usr/bin/python3 -I
"""Polkit entry point. Only reviewed catalog packages or this exact application."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

PACKAGE = 'devstation-beta-2-21'
ENV = dict(PATH='/usr/sbin:/usr/bin:/sbin:/bin', HOME='/root', LC_ALL='C.UTF-8',
           DEBIAN_FRONTEND='noninteractive')


def removal_command(mode, names, catalog):
    if mode in ('pt-uninstall','en-uninstall') and not names:
        return ['/usr/bin/dpkg','--remove',PACKAGE]
    if mode not in ('pt-remove','en-remove') or not names or len(set(names))!=len(names):
        raise ValueError('selection')
    allowed={pkg for packages in catalog.values() for pkg in packages}
    for name in names:
        if not re.fullmatch('[a-z0-9][a-z0-9.+-]+',name) or name not in allowed:
            raise ValueError('selection')
    for name in names:
        status=subprocess.check_output(['/usr/bin/dpkg-query','-W',
            '-f=${db:Status-Abbrev}|${Essential}|${Protected}|${Priority}',name],env=ENV,text=True)
        fields=status.split('|')
        if len(fields)!=4 or fields[0].strip()!='ii' or 'yes' in fields or fields[-1] in ('required','important'):
            raise ValueError('protected')
    return ['/usr/bin/dpkg','--remove',*names]


if __name__=='__main__':
    if os.geteuid()!=0 or len(sys.argv)<2:
        sys.exit(1)
    os.chdir('/')
    catalog=json.loads(Path(__file__).with_name('apt-catalog.json').read_text())
    try:
        command=removal_command(sys.argv[1],sys.argv[2:],catalog)
        subprocess.run([command[0],'--no-act',*command[1:]],env=ENV,check=True)
    except (ValueError,subprocess.CalledProcessError):
        sys.exit(1)
    os.execve(command[0],command,ENV)
