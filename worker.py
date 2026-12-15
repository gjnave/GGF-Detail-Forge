"""Execute the two Local Lab graphs with app-local inference modules, one job per process."""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import time
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_HOME=str(ROOT/'cache/hf'))
sys.path[:0] = [str(ROOT/'vendor/comfy_core'),str(ROOT/'vendor')]

def stage(text):
    print('STAGE '+text,flush=True)

def save(pixels, path):
    from PIL import Image
    rgb=pixels[0].detach().cpu().float().clamp(0,1).mul(255).round().byte().numpy()
    Image.fromarray(rgb).save(path)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--image',type=Path,help='Omit for four-step MOSS text-to-image.')
    parser.add_argument('--prompt',default='')
    parser.add_argument('--engine',choices=['Steppe','PiD','Both'],default='Steppe')
    parser.add_argument('--seed',type=int,default=0)
    parser.add_argument('--moss-size', type=int, nargs=2, metavar=('WIDTH','HEIGHT'))
    parser.add_argument('--megapixels',type=float,choices=[0.0625,0.25,1.0],default=1.0)
    parser.add_argument('--no-color-match',action='store_true')
    args=parser.parse_args()
    if args.moss_size and any(n < 16 or n % 16 for n in args.moss_size):
        parser.error('MOSS dimensions must be positive multiples of 16.')
    if not args.image and not args.prompt.strip(): parser.error('Enter a prompt to generate a base image.')
    if not 0<=args.seed<=2**32-1: parser.error('Seed must be between 0 and 4294967295.')
    workflow=next((ROOT/'workflows').glob(('4K-' if args.image else 'MOSS-')+'*.json'))
    graph=json.loads(workflow.read_text('utf-8'))
    w={n['id']:n.get('widgets_values',[]) for n in graph['nodes']}
    stage('Loading app-local Comfy core')
    from comfy.cli_args import args as core_args
    core_args.base_directory=str(ROOT)
    from PIL import Image,ImageOps
    import torch,numpy as np
    import nodes
    import comfy.utils
    import comfy.model_management as mm
    from comfy_extras import nodes_custom_sampler as sam
    from comfy_extras.nodes_flux import EmptyFlux2LatentImage
    if not torch.cuda.is_available(): raise RuntimeError('CUDA unavailable. Run the manual setup in README.md with a supported NVIDIA driver.')
    folder=ROOT/'outputs'/(time.strftime('%Y%m%d-%H%M%S')+'-'+uuid4().hex[:8])
    folder.mkdir(parents=True)
    def load_model(node): return nodes.UNETLoader().load_unet(*w[node])[0]
    def condition(node):
        clip=nodes.CLIPLoader().load_clip(*w[node])[0]
        return nodes.CLIPTextEncode().encode(clip,args.prompt)[0]
    def steppe():
        from steppe_nodes.nodes import SteppeModel,load_upscaler_file,resolve_dtype,SteppeUpscaleLatent
        up=SteppeModel(load_upscaler_file(str(ROOT/'models/latent_upscale_models'/w[905][0]),resolve_dtype(w[905][1])))
        latent=encoded
        for num,node in enumerate((909,910),1):
            stage(f'Steppe latent upscale {num}/2')
            spatial,temporal,hff,guidance,steps,_,_=w[node]
            latent=SteppeUpscaleLatent().upscale(up,latent,spatial,temporal,hff,guidance,steps,args.seed)[0]
        stage('Tiled VAE decode')
        return nodes.VAEDecodeTiled().decode(vae,latent,*w[911])[0]
    def pid():
        from comfy_extras.nodes_pid import PiDConditioning
        from comfy_extras.nodes_chroma_radiance import EmptyChromaRadianceLatentImage
        from comfy_extras.nodes_context_windows import ContextWindowsManualNode
        stage('PiD text conditioning and four-step LCM sampling')
        pos=condition(101)
        neg=nodes.ConditioningZeroOut().zero_out(pos)[0]
        pos=PiDConditioning.execute(pos,encoded,*w[110])[0]
        model=load_model(100)
        sigmas=sam.BasicScheduler.execute(model,*w[105])[0]
        ctx=list(w[108]);ctx[6]=2+int(width>=height)
        model=ContextWindowsManualNode.execute(model,*ctx)[0]
        latent=EmptyChromaRadianceLatentImage.execute(width=width*4,height=height*4,batch_size=1)[0]
        sampled=sam.SamplerCustom.execute(model,True,args.seed,1.0,pos,neg,sam.KSamplerSelect.execute(w[104][0])[0],sigmas,latent)[0]
        return nodes.VAEDecode().decode(nodes.VAELoader().load_vae('pixel_space')[0],sampled)[0]
    def moss():
        stage('MOSS SFT: four-step text-to-image')
        cond=condition(918)
        model=nodes.LoraLoaderModelOnly().load_lora_model_only(load_model(916),*w[917])[0]
        guider=sam.BasicGuider.execute(model,cond)[0]
        noise=sam.RandomNoise.execute(args.seed)[0]
        sigmas=sam.ManualSigmas.execute(w[925][0])[0]
        moss_width, moss_height = args.moss_size or w[919][:2]
        latent=EmptyFlux2LatentImage.execute(moss_width, moss_height, w[919][2])[0]
        sample=sam.SamplerCustomAdvanced.execute(noise,guider,sam.KSamplerSelect.execute(w[924][0])[0],sigmas,latent)[0]
        return nodes.VAEDecode().decode(vae,sample)[0]
    start=time.monotonic()
    with torch.inference_mode():
        vae=nodes.VAELoader().load_vae(w[23][0])[0]
        if args.image:
            with Image.open(args.image) as img:
                src=torch.from_numpy(np.array(ImageOps.exif_transpose(img).convert('RGB'))).float()[None]/255
        else:
            src=moss()
            save(src,folder/'MOSS-base.png')
            mm.unload_all_models()
        h0,w0=src.shape[1:3]
        if args.moss_size and not args.image:
            width, height = args.moss_size
        else:
            factor=math.sqrt(args.megapixels*1024**2/(h0*w0))
            width,height=(max(16,round(dim*factor/16)*16) for dim in (w0,h0))
            src=comfy.utils.common_upscale(src.movedim(-1,1),width,height,'lanczos','disabled').movedim(1,-1)
        stage(f'Encoding {width} × {height} base')
        encoded=nodes.VAEEncode().encode(vae,src)[0]
        outputs=[]
        for engine in (['Steppe','PiD'] if args.engine=='Both' else [args.engine]):
            out=steppe() if engine=='Steppe' else pid()
            if not args.no_color_match:
                stage('Matching source colors (MKL)')
                from color_matcher import ColorMatcher
                matched=ColorMatcher().transfer(src=out[0].cpu().float().numpy(),ref=src[0].cpu().float().numpy(),method='mkl')
                # MKL matrix square roots can carry a numerical imaginary component.
                if not np.isfinite(matched.real).all():
                    raise ValueError('Color matching failed on this picture. Retry with Match source colors off.')
                out=torch.from_numpy(matched.real)[None]
            path=folder/(engine+'.png')
            save(out,path);outputs.append(str(path))
            del out
            mm.unload_all_models()
        report=dict(workflow=workflow.name,source=str(args.image or 'MOSS'),prompt=args.prompt,engine=args.engine,seed=args.seed,color_match=not args.no_color_match,base_size=[width,height],seconds=round(time.monotonic()-start,2),peak_reserved_gib=round(torch.cuda.max_memory_reserved()/1024**3,2),outputs=outputs)
        (folder/'run.json').write_text(json.dumps(report,indent=2),'utf-8')
        print('RESULT '+json.dumps(report),flush=True)

if __name__=='__main__': main()
