"""Retrieve official MovieLens 25M for research; verify publisher MD5, extract safely.
Raw files must not be included in the submitted audit package or redistributed.
"""
import argparse, hashlib, pathlib, urllib.request, zipfile

def digest(path, algorithm):
 h=hashlib.new(algorithm)
 with path.open('rb') as f:
  while b:=f.read(8*1024*1024):h.update(b)
 return h.hexdigest()

def main():
 p=argparse.ArgumentParser();p.add_argument('--dest',type=pathlib.Path,required=True);args=p.parse_args()
 args.dest.mkdir(parents=True,exist_ok=True);archive=args.dest/'ml-25m.zip'
 if archive.exists():raise FileExistsError('Choose a new destination; existing archive is read-only.')
 u='https://files.grouplens.org/datasets/movielens/ml-25m.zip'
 with urllib.request.urlopen(u,timeout=60) as r, archive.open('xb') as f:
  while b:=r.read(8*1024*1024):f.write(b)
 md5=urllib.request.urlopen(u+'.md5',timeout=30).read().decode().split()[0]
 if md5!='6b51fb2759a8657d3bfcbfc42b592ada':raise ValueError('Publisher snapshot changed; compare against G02 provenance before use.')
 if digest(archive,'md5')!=md5:raise ValueError('Publisher checksum mismatch; do not use download.')
 with zipfile.ZipFile(archive) as z:
  for n in z.namelist():
   if pathlib.PurePosixPath(n).is_absolute() or '..' in pathlib.PurePosixPath(n).parts:raise ValueError('Unsafe archive path')
   if (args.dest/n).exists():raise FileExistsError('Extraction target already exists')
  z.extractall(args.dest)
 print('Publisher MD5 verified:',md5,'Raw path:',args.dest/'ml-25m')

if __name__=='__main__':main()
