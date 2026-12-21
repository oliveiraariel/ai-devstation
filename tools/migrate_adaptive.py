"""Migração local da Beta 2.9 com Equilíbrio já configurado. Execute como usuário."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile

OLD='977498f0eb9a0a28fa20b9e5dd49597e923c51db'
NEW='dc4bd7ea63ad4ef659440ba8e46ffb4f7be3a9e9'
OLD_DIGEST='3f4a8062ad186169b600590d1edc03f72f04a510c170d72a971099607ceeaf9a'
MODULE=Path(__file__).resolve().parents[1]/'desktop/src-tauri/src/workspace.py'


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def git(root,*args):
    return subprocess.check_output(['/usr/bin/git','-C',root,*args],text=True).strip()


def verify_old(root, digest):
    # Exclui os produtos de instalação do setuptools e do Python.
    with tempfile.TemporaryDirectory() as tmp:
        tree=Path(tmp)/'tree'
        def ignore(folder,names):
            skip={'__pycache__'}
            if Path(folder)==root:
                skip.update({'.venv','.ready','build'})
            if Path(folder)==root/'src':
                skip.add('adaptive_ai_orchestrator.egg-info')
            return skip
        shutil.copytree(root,tree,symlinks=True,ignore=ignore)
        check(digest(tree)==OLD_DIGEST,'Fontes privadas alteradas. Operação interrompida.')
        for f in (root/'build').rglob('*'):
            if not f.is_dir():
                rel=f.relative_to(root/'build')
                src=tree/'src'/Path(*rel.parts[1:])
                check(rel.parts[0]=='lib' and src.is_file() and src.read_bytes()==f.read_bytes(),
                      'Arquivo desconhecido no build antigo.')


def migrate(home, apply):
    base=home/'.local/share/ai-devstation/workspace-2.9'
    private=base/'adaptive-ai-orchestrator'
    marker=base/'adaptive.sha'
    repo=home/'Projetos/adaptive-ai-orchestrator'
    new=home/'Projetos/adaptive-equilibrio-0.5.0'
    bin_dir=home/'.local/bin'
    cli=bin_dir/'adaptive-orchestrator'
    profile=home/'.config/adaptive-ai-orchestrator/equilibrio-0.5.0.json'
    mod=runpy.run_path(str(MODULE),init_globals=dict(BIN=bin_dir,Path=Path,os=os,
        tempfile=tempfile,hashlib=hashlib,Stop=RuntimeError))
    digest=mod['tree_digest']
    expected=mod['SNAPSHOTS']['adaptive']
    for folder in (private,repo,new,bin_dir,private/'.venv',new/'.venv'):
        check(folder.resolve()==folder and folder.is_dir(),f'Confira o diretório {folder}')
    check(marker.resolve()==marker and marker.read_text()==OLD_DIGEST,'Marcador antigo inesperado.')
    check(not os.path.lexists(cli),'Já existe um comando no destino.')
    check(git(repo,'remote','get-url','origin')=='https://github.com/oliveiraariel/adaptive-ai-orchestrator.git',
          'Origem do repositório diferente.')
    check(git(repo,'branch','--show-current')=='main' and git(repo,'rev-parse','HEAD') in (OLD,NEW),
          'Revisão local inesperada.')
    check(not git(repo,'status','--porcelain','--ignored','--untracked-files=all'),
          'Há arquivos locais em Projetos/adaptive-ai-orchestrator.')
    check(git(new,'rev-parse','HEAD')==NEW and not git(new,'status','--porcelain','-uno'),
          'A revisão do Equilíbrio foi modificada.')
    def version(root):
        return subprocess.check_output([root/'.venv/bin/python','-I','-m','adaptive_orchestrator','--version'],text=True).strip()
    check(version(private)=='0.4.0' and version(new)=='0.5.0','Versões inesperadas.')
    check(json.loads(profile.read_text())['default_profile']=='equilibrio','Perfil inesperado.')
    verify_old(private,digest)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        stage=Path(tmp)/'new'
        stage.mkdir()
        archive=subprocess.check_output(['/usr/bin/git','-C',new,'archive',NEW])
        subprocess.run(['/usr/bin/tar','-x','-C',stage],input=archive,check=True)
        check(digest(stage)==expected,'Conteúdo da versão 0.5.0 divergente.')
        (stage/'.venv').symlink_to(new/'.venv',target_is_directory=True)
        (stage/'.ready').touch()
        check(version(stage)=='0.5.0','Falha ao validar o ambiente compartilhado.')
        print('Fontes verificadas. Adaptive 0.5.0 disponível.')
        if not apply:
            return
        if git(repo,'rev-parse','HEAD')==OLD:
            git(repo,'fetch','--no-tags','--depth=2',str(new),NEW)
            git(repo,'merge','--ff-only',NEW)
        check(git(repo,'rev-parse','HEAD')==NEW,'Falha ao atualizar a cópia em Projetos.')
        # Diretório temporário fora da limpeza automática até confirmar a troca.
        previous=base/'.adaptive-migration-in-progress'
        check(not os.path.lexists(previous),'Existe uma migração incompleta.')
        private.rename(previous)
        installed=False
        try:
            stage.rename(private)
            marker.write_text(expected)
            mod['ensure_adaptive_cli']()
            installed=True
            def run(*args):
                return subprocess.check_output([cli,*args],text=True,env=dict(os.environ,HOME=str(home))).strip()
            check(run('--version')=='0.5.0','CLI incorreta.')
            check(json.loads(run('execution-profile','default'))['default']=='equilibrio','Perfil incorreto.')
            roles=json.loads(run('agent-roles','default'))
            check(roles.get('planner')=='main' and roles.get('worker')=='executor','Papéis incorretos.')
            check((private/'.venv').samefile(new/'.venv'),'Ambiente divergente.')
        except BaseException:
            if installed:
                cli.unlink()
            if private.exists():
                private.rename(stage)
            previous.rename(private)
            marker.write_text(OLD_DIGEST)
            raise
        shutil.rmtree(previous)
        print('Adaptive 0.5.0 instalado. Perfil equilibrio, main e executor verificados.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--aplicar',action='store_true')
    args=parser.parse_args()
    home=Path.home()
    try:
        check(os.geteuid()!=0,'Execute sem sudo.')
        with (home/'.local/share/ai-devstation/batch.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            migrate(home,args.aplicar)
    except (OSError,RuntimeError,ValueError,KeyError,subprocess.CalledProcessError) as error:
        raise SystemExit(f'Migração interrompida. {error}')
