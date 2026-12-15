[![GGF Detail Forge artwork](https://getgoingfast.pro/assets/images/detail-forge-aviator.jpg)](https://getgoingfast.pro/tools/detail-forge/)

# [GGF Detail Forge](https://getgoingfast.pro/tools/detail-forge/)

Compare Steppe and PiD enlargements or start with a MOSS prompt.

[Packaged Windows edition and support](https://getgoingfast.pro/tools/detail-forge/)

## Manual setup

Use 64-bit Windows, an appropriate NVIDIA driver and Python 3.12 with the Windows Python launcher. Open Command Prompt in the extracted source directory. Use a fresh environment or reactivate an existing one.

~~~bat
py -3.12 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install torch==2.10.0 torchvision==0.25.0 --index-url https://download.pytorch.org/whl/cu128
python -m pip install -r requirements-lock.txt
~~~

Check that Python can import torch and torch.cuda.is_available() returns True.

## Run

In the same directory with the environment active, run the following command.

~~~bat
python interface.py
~~~

Choose a workflow in Settings and download the weights. Steppe with an uploaded picture needs the smallest download.

Keep models, projects, settings and outputs when updating. Compare revisions in a separate folder before replacing source.

## Credits and terms

[ComfyUI](https://github.com/Comfy-Org/ComfyUI/tree/892d255e7ad412fb318edad0a06b4e7b667f9ccc) and Steppe retain their vendor licenses. PiD weights are restricted to research or evaluation under the [NVIDIA terms](licenses/PiD.txt).

See LICENSE and NOTICE.md. Model providers set their own conditions. No model weights are included.
