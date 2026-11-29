from pathlib import Path
import subprocess,sys
ROOT=Path(__file__).resolve().parent
uv=ROOT.parent/'runtime/uv.exe'
def run(*args):
    subprocess.run([str(x) for x in args],check=True,cwd=ROOT)
run(uv,'pip','install','--python',sys.executable,'torch==2.10.0','torchvision==0.25.0','--index-url','https://download.pytorch.org/whl/cu128')
run(uv,'pip','install','--python',sys.executable,'-r',ROOT/'requirements-lock.txt')
run(uv,'pip','check','--python',sys.executable)
run(sys.executable,'-c',"import torch; print(torch.__version__,torch.version.cuda,torch.cuda.get_device_name(),torch.cuda.get_device_capability(),torch.cuda.get_arch_list()); assert (torch.ones(4,device='cuda')+1).sum().item()==8")
print('Open RUN.bat, choose your workflow, then click Install workflow models.')
