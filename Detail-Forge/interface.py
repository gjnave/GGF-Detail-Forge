"""Standalone local interface. Generation runs in an isolated, cancellable worker."""
import base64
import json
import math
import secrets
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

ROOT=Path(__file__).resolve().parent
os.environ.update(GRADIO_ANALYTICS_ENABLED='False',GRADIO_TEMP_DIR=str(ROOT/'cache/uploads'),HF_HOME=str(ROOT/'cache/hf'))
import gradio as gr
from download_models import MANIFEST, required_models, missing

IMAGE='Upscale a picture'
TEXT='Generate with MOSS'
SIZES={'Full detail · 1 MP base':1.0,'Preview · 0.25 MP base':0.25,'Quick check · 0.0625 MP base':0.0625}
lock=threading.Lock()
active=None
cancelled=None

def setup_state(mode, engine):
    names = required_models(mode == TEXT, engine)
    pending = missing(names)
    if pending:
        size = sum(MANIFEST[name]["size"] for name in pending) / 1024**3
        notice = (
            '<section class="model-note needed" role="status">'
            '<strong>L/iZ · Model setup required</strong>'
            f'<p>{engine} · {len(pending)} of {len(names)} files to download ({size:.2f} GiB).</p>'
            '<p>Choose <b>Download models</b> below, then open Create. '
            'Interrupted downloads resume when you try again.</p></section>'
        )
    else:
        notice = (
            '<section class="model-note ready" role="status">'
            f'<strong>Installed · {engine}</strong><p>All {len(names)} files are present. '
            'Open Create to start.</p></section>'
        )
    return (
        gr.update(selected="admin" if pending else "create"),
        notice,
        gr.update(value="Download models" if pending else "Verify models"),
        gr.update(interactive=not pending),
        gr.update(visible=bool(pending)),
    )


def opening_state():
    engine = "Steppe"
    if missing(required_models(False, engine)) and not missing(required_models(False, "PiD")):
        engine = "PiD"
    return engine, *setup_state(IMAGE, engine)


def install_models(mode, engine):
    args = [sys.executable, '-u', str(ROOT/'download_models.py'), '--engine', engine]
    if mode == TEXT:
        args.append('--moss')
    yield 'Checking workflow models...'
    with subprocess.Popen(args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding='utf-8', errors='replace') as proc:
        last = ''
        for line in proc.stdout:
            last = line.strip()
            if last:
                yield last
        if proc.wait():
            raise gr.Error('Model installation stopped. ' + last)
    yield 'Workflow models verified. Ready to generate.'

def stop():
    global cancelled
    with lock:
        if active is None or active.poll() is not None: return 'Ready'
        cancelled=active
        active.terminate()
    return 'Stopping worker…'

RATIOS = {"Square 1:1": 1, "Landscape 16:9": 16/9, "Portrait 9:16": 9/16,
          "Landscape 4:3": 4/3, "Portrait 3:4": 3/4, "Landscape 3:2": 3/2, "Portrait 2:3": 2/3}

def moss_dimensions(size, shape, width, height):
    if shape == "Custom":
        if any(n is None or n < 16 or n % 16 for n in (width, height)):
            raise ValueError("Enter width and height in multiples of 16 pixels.")
        return int(width), int(height)
    area = SIZES[size] * 1024**2
    ratio = RATIOS[shape]
    return tuple(round(math.sqrt(area * r) / 16) * 16 for r in (ratio, 1 / ratio))


def size_controls(mode, size, shape, width, height):
    custom = mode == TEXT and shape == "Custom"
    caption = ""
    if mode == TEXT:
        try:
            w, h = moss_dimensions(size, shape, width, height)
            caption = f"**Base** {w} × {h} px　 **Output** {4*w} × {4*h} px"
        except ValueError as exc:
            caption = str(exc)
    return (gr.update(visible=mode == TEXT), gr.update(visible=custom),
            gr.update(visible=not custom), caption)


def generate(mode,image,prompt,engine,size,seed,match,shape=None,width=1024,height=1024):
    global active, cancelled
    if mode==IMAGE and not image: raise gr.Error('Choose a picture first.')
    if mode==TEXT and not (prompt or '').strip(): raise gr.Error('Describe the picture you want MOSS to create.')
    if size not in SIZES or mode not in (IMAGE,TEXT) or engine not in ('Steppe','PiD','Both'): raise gr.Error('Invalid workflow settings.')
    if missing(required_models(mode == TEXT, engine)):
        raise gr.Error('Open Admin and choose Download models before generating.')
    if seed == -1:
        seed = secrets.randbits(32)
    if seed is None or int(seed)!=seed or not 0<=seed<=2**32-1: raise gr.Error('Use -1 for random or a whole seed from 0 to 4294967295.')
    args=[sys.executable,'-u',str(ROOT/'worker.py'),'--prompt',prompt or '', '--seed',str(int(seed)),
          '--engine',engine,'--megapixels',str(SIZES[size])]
    if mode==IMAGE: args.extend(['--image',str(Path(image).resolve())])
    if mode == TEXT and shape is not None:
        try:
            dimensions = moss_dimensions(size, shape, width, height)
        except ValueError as exc:
            raise gr.Error(str(exc)) from exc
        args.extend(["--moss-size", *map(str, dimensions)])
    if not match: args.append('--no-color-match')
    folder=ROOT/'logs'
    folder.mkdir(exist_ok=True)
    logpath=folder/f'job-{time.time_ns()}.log'
    with lock:
        if active and active.poll() is None: raise gr.Error('A job is already running.')
        proc=subprocess.Popen(args,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,
                              encoding='utf-8',errors='replace',env={**os.environ,'PYTHONUTF8':'1'})
        active=proc
    try:
        yield 'Starting GPU worker…',[],[]
        report=None
        with logpath.open('w',encoding='utf-8') as log:
            for line in proc.stdout:
                log.write(line); log.flush()
                if line.startswith('STAGE '):yield line[6:].strip(),[],[]
                if line.startswith('RESULT '):report=json.loads(line[7:])
        code=proc.wait()
        if cancelled is proc:
            yield 'Cancelled. GPU worker stopped.',[],[]
            return
        if code or report is None:
            tail=logpath.read_text('utf-8').strip().splitlines()
            raise gr.Error('Worker stopped. '+(tail[-1][:250] if tail else '')+' | '+str(logpath))
        outputs=[Path(p) for p in report['outputs']]
        base=outputs[0].parent/'MOSS-base.png'
        pictures=([base] if base.is_file() else [])+outputs
        yield (f'Seed {int(seed)} · Finished in {report["seconds"]:.1f}s · {outputs[0].parent}',
               [(str(p),p.stem) for p in pictures], [str(p) for p in pictures])
    finally:
        with lock:
            if proc.poll() is None: proc.terminate()
            proc.wait()
            if active is proc: active=None
            if cancelled is proc: cancelled=None

def build():
    art=base64.b64encode((ROOT/'assets/ggf-brain-logo.png').read_bytes()).decode()
    try:
        gpu=subprocess.check_output(['nvidia-smi','--query-gpu=memory.total','--format=csv,noheader,nounits'],text=True,timeout=5)
        capacity=f'{int(gpu.splitlines()[0])/1024:.1f} GB'
    except (OSError,ValueError,subprocess.SubprocessError): capacity='GPU memory unavailable'
    with gr.Blocks(title='Detail Forge | Get Going Fast') as ui:
        gr.HTML(f'<header class="hero"><div><b>GET GOING FAST · LOCAL AI</b><h1>Detail Forge</h1><p>Upscale a picture or create one from a prompt.</p><span>Running mode: NVIDIA CUDA · {capacity}</span><p><a href="https://getgoingfast.pro">GetGoingFast.pro ↗</a>　<a href="https://youtube.com/@TheAIHobbyGuy">TheAIHobbyGuy on YouTube ↗</a></p></div><strong>Your Time Is Limited.<br><b>Get Going Fast.</b></strong><img alt="Get Going Fast" src="data:image/png;base64,{art}"></header>')
        first_engine, initial_tab, notice, action, initial_go, hint = opening_state()
        with gr.Row():
            mode = gr.Radio([IMAGE, TEXT], value=IMAGE, label="Workflow")
            engine = gr.Radio(["Steppe", "PiD", "Both"], value=first_engine, label="Upscaler")
        with gr.Tabs(selected=initial_tab["selected"]) as tabs:
            with gr.Tab("Create", id="create"):
                setup_hint = gr.Markdown("**Open Admin and choose Download models for this workflow.**", visible=hint["visible"])
                with gr.Row():
                    with gr.Column():
                        img=gr.Image(label='Source picture',type='filepath',sources=['upload','clipboard'],format='png')
                        prompt=gr.Textbox(label='Scene description',placeholder='Describe the image for PiD or enter a MOSS prompt.',lines=2)
                        scale=gr.Dropdown(list(SIZES),value=next(iter(SIZES)),label='Working resolution')
                        with gr.Column(visible=False, min_width=0) as moss_panel:
                            shape = gr.Dropdown([*RATIOS, "Custom"], value="Square 1:1", label="MOSS image shape")
                            with gr.Row(visible=False) as custom_size:
                                width = gr.Number(value=1024, precision=0, step=16, label="Base width (px)")
                                height = gr.Number(value=1024, precision=0, step=16, label="Base height (px)")
                            dimensions = gr.Markdown()
                        match=gr.Checkbox(label='Match source colors (MKL)',value=True)
                        seed=gr.Number(label='Generation seed (−1 = random)',value=-1,precision=0)
                        with gr.Row():
                            go=gr.Button('Generate',variant='primary',interactive=initial_go['interactive'],elem_id='forge-generate')
                            halt=gr.Button('Stop')
                    with gr.Column():
                        status=gr.Textbox(label='Progress',value='Ready',interactive=False)
                        gallery=gr.Gallery(label='Results',columns=2,height=420,object_fit='contain')
                        files=gr.File(label='Save full-resolution PNGs',file_count='multiple',interactive=False)
                gr.Markdown('Full detail uses a roughly one-megapixel base and enlarges each side four times. PiD uses NVIDIA research-licensed weights. Outputs and logs stay in the app folder.')
            with gr.Tab("Admin", id="admin"):
                models_info = gr.HTML(notice)
                get_models = gr.Button(action["value"], variant="primary", elem_id="model-action")
                progress = gr.Textbox(label="Download and verification progress", interactive=False)
        controls = [tabs, models_info, get_models, go, setup_hint]
        ui.load(opening_state, outputs=[engine, *controls], queue=False)
        mode.change(lambda m: gr.update(visible=m == IMAGE), mode, img, queue=False)

        geometry = [mode, scale, shape, width, height]
        gr.on([control.input for control in geometry], size_controls, geometry,
              [moss_panel, custom_size, scale, dimensions], queue=False, trigger_mode="always_last")

        def select_workflow(workflow, upscaler):
            tab, *state = setup_state(workflow, upscaler)
            return (tab if tab["selected"] == "admin" else gr.skip()), *state, ""

        for control in (mode, engine):
            control.input(select_workflow, [mode, engine], [*controls, progress], queue=False)

        def refresh_models(workflow, upscaler):
            return setup_state(workflow, upscaler)[1:]

        install = get_models.click(install_models, [mode, engine], progress, api_name="install_models")
        install.then(refresh_models, [mode, engine], controls[1:], queue=False)
        go.click(generate,[mode,img,prompt,engine,scale,seed,match,shape,width,height],[status,gallery,files],api_name='generate')
        halt.click(stop,outputs=status,queue=False)
    return ui

CSS=""".hero{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:20px 26px;border:1px solid #456584;border-radius:16px;background:linear-gradient(120deg,#172f4b,#0b1728);color:#eff4ff}.hero b,.hero h1,.hero a{color:#f5b942!important}.hero h1{font-size:38px!important;margin:4px 0!important}.hero p{color:#eff4ff;margin:7px 0}.hero strong{font-size:23px}.hero img{width:150px;height:150px}.hero span{border:1px solid #f5b942;border-radius:12px;padding:2px 8px;color:#f5b942}@media(max-width:650px){.hero{flex-wrap:wrap}.hero img{width:65px;height:65px}.hero strong{font-size:16px}}"""
CSS += """
.model-note{padding:16px 20px;border-radius:12px;background:#11243b;color:#eff4ff;border-left:5px solid}
.model-note p{margin:6px 0 0;color:#eff4ff}
.model-note.needed{border-color:#f5b942}.needed strong,.needed b{color:#f5b942}
.model-note.ready{border-color:#58de9c}.ready strong{color:#58de9c}
#model-action,#forge-generate{background:#f5b942;color:#091425;font-weight:700}
#forge-generate:disabled{opacity:.55}
"""
if __name__=='__main__':
    import webbrowser
    ui=build()
    _,url,_=ui.queue(max_size=4).launch(server_name='127.0.0.1',share=False,inbrowser=False,
        prevent_thread_lock=True,allowed_paths=[str(ROOT/'outputs')],css=CSS,theme=gr.themes.Soft(primary_hue='amber'),footer_links=[],ssr_mode=False)
    if not os.getenv('GGF_UNATTENDED'):webbrowser.open(url+'?__theme=dark')
    ui.block_thread()
