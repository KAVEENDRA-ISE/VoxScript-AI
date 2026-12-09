"""Check the local translator and use verified local files for future runs."""
import hashlib, os, sys, shutil, time
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError
from dotenv import dotenv_values, set_key
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from backend.services.translation import _repo, translate_part, load_model
from huggingface_hub import try_to_load_from_cache

ENV = ROOT / ".env"
DEST = Path.home()/".cache"/"voxscript"/"indic-en-200m"
FILES = {'model.bin': 'f6d84c3a17072d086407cff4dfca08cf444a2fb550b2ba8589d3fb10d62d1201', 'model.TGT': '3cedc5cbcc740369b76201942a0f096fec7287fee039b55bdb956f301235b914', 'model.SRC': 'ac9257c8e76b8b607705b959cc3d075656ea33032f7a974e467b8941df6e98d4', 'target_vocabulary.json': '7dabfabf69dd1cf567dac17f01528f0e38e71bbf0ba78287cb60697ca1346a39', 'source_vocabulary.json': '2ff49c008d38db52374040405d7e44d15b5397355307defdb2896b4b0135a7bf', 'config.json': '8f6496adfc930cbfecbe8281112197705c488fab47d34b4829b06d7f478909af'}

def valid(path, digest):
    if not path.is_file(): return False
    with path.open("rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()==digest

def prepare(name, sha):
    path = DEST / name
    if valid(path,sha): return
    for rev in ("42a77c8d182f005185f2b56e57cce2a252a2a928","main"):
        try: cached=try_to_load_from_cache(_repo,name,revision=rev)
        except Exception: cached=None
        if isinstance(cached,str) and valid(Path(cached),sha):
            shutil.copyfile(cached,path)
            return
    for attempt in range(3):
        try:
            tmp=path.with_suffix(path.suffix+".part")
            with urlopen("https://huggingface.co/"+_repo+"/resolve/main/"+name,timeout=100) as response, tmp.open("wb") as out:
                total=0
                while data:=response.read(1048576):
                    out.write(data)
                    total+=len(data)
                    if total%(10*1048576)==0: print(total//1048576,"MiB")
            if not valid(tmp,sha): raise ValueError("File integrity check failed")
            tmp.replace(path)
            return
        except Exception as error:
            print(name, type(error).__name__, getattr(error,"code",""))
            if attempt==2: raise
            time.sleep(2)

def run():
    if not ENV.exists(): raise FileNotFoundError("Place these files beside your existing .env")
    DEST.mkdir(parents=True, exist_ok=True)
    for name,digest in FILES.items():
        print("Checking",name)
        prepare(name,digest)
    os.environ["VOX_TRANSLATOR"]=DEST.as_posix()
    load_model()
    for sample in ("मैं बेंगलुरु में रहता हूँ।","ನಾನು ಬೆಂಗಳೂರಿನಲ್ಲಿ ವಾಸಿಸುತ್ತೇನೆ."):
        result=translate_part(sample)
        if not any(c.isascii() and c.isalpha() for c in result): raise ValueError("Unexpected output")
        print(result.encode("ascii","replace").decode())
    if dotenv_values(ENV).get("VOX_TRANSLATOR")!=DEST.as_posix():
        set_key(str(ENV),"VOX_TRANSLATOR", DEST.as_posix())
    print("TRANSLATION READY")
if __name__=="__main__":
    try: run()
    except Exception as error:
        print("FAILED:",type(error).__name__,("HTTP "+str(error.code)) if isinstance(error,HTTPError) else str(error).split("https://")[0][:220])
        sys.exit(1)
