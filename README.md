[![GGF Detail Forge image generation and upscaling](https://raw.githubusercontent.com/gjnave/GGF-Detail-Forge/main/assets/detail-forge.jpg)](https://getgoingfast.pro/tools/detail-forge/)

# GGF Detail Forge

**[Quick Setup Helper and Windows download on Get Going Fast](https://getgoingfast.pro/tools/detail-forge/)**

[Explore the GGF tools directory](https://getgoingfast.pro/tools/) · [The AI Hobby Guy on YouTube](https://youtube.com/@theaihobbyguy)

Detail Forge runs two image workflows from The Local Lab on your Windows PC. Upscale an existing picture, or describe a scene and let MOSS generate the starting image. Choose Steppe, PiD, or Both to compare their results.

**Update an existing installation** by closing Detail Forge, extracting the latest installer ZIP beside your existing Detail-Forge folder, and running UPDATE.bat. Your models and outputs stay in place.

## Install and launch

1. Extract the lightweight installer ZIP into a writable folder. Run INSTALL.bat. It downloads the pinned app source from GitHub or Codeberg, checks its SHA-256, then sets up a private Python and CUDA runtime.
2. Open RUN.bat. Choose a workflow and upscaler. If files are missing, Detail Forge opens **Admin** and highlights **Download models**. Once installed, open **Create**. Use **Verify models** in Admin to check existing files. The app displays the download size, resumes partial downloads and verifies SHA-256. Switching workflows reuses shared models.
3. On 64-bit Windows, use an NVIDIA GPU with a CUDA 12.8-compatible driver. Allow about 40 GiB for the runtime, caches and all workflows. Installing every model uses 16.94 GiB for weights. Once your chosen models are installed, generation works offline.

## Make an image

For a photo, choose **Upscale a picture** and drop your file into **Source picture**. For text-to-image, choose **Generate with MOSS** and describe your scene. Pick an upscaler and click **Generate**. Steppe runs two consecutive 2× passes. PiD uses a four-step diffusion process and can use the scene description. Both saves separate PNGs. The seed controls MOSS and PiD. Steppe uses the source workflow’s fixed sampling settings.

MOSS offers square, landscape and portrait presets at three resolutions, or custom base dimensions in multiples of 16 pixels. Create shows the base and final dimensions. The seed defaults to -1 for a new random draw each run. Copy the seed shown in Progress to repeat a run.

Full detail prepares a roughly one-megapixel base, then multiplies each base dimension by four. A square base produces 4096 × 4096. Existing photos keep their aspect ratio subject to model rounding. Preview sizes reduce the base pixel count. Match source colors applies MKL color matching. Stop ends the active GPU worker.

Use **Save full-resolution PNGs** or open Detail-Forge/outputs. Each job has its own directory. Completed runs include a JSON record with dimensions, settings and timing. MOSS jobs also save the base PNG. Worker logs are in Detail-Forge/logs. If a job runs out of memory, close other GPU workloads and try a preview size.

## Verified hardware

On a 24 GB GeForce RTX 4090, a photo ran through both upscalers at full detail in 46 seconds. MOSS generation plus both upscalers took 56 seconds. Peak PyTorch reserved memory was 9.46 GiB and 12.25 GiB respectively. These figures measure the worker on that card. Lower-memory GPU configurations have not been verified.

## Workflows, software and model terms

The original JSONs are in Detail-Forge/workflows. Source video: https://youtu.be/wtaaIJk9occ . Creator’s free workflow post: https://www.patreon.com/TheLocalLab/posts/youtube-video-4k-176689751 . Consult the creator for redistribution rights before republishing the graphs.

The app calls a bundled subset of ComfyUI directly from a separate Python worker. It uses its own local interface and requires no existing ComfyUI installation or node manager. Core source and GPL license: https://github.com/Comfy-Org/ComfyUI/tree/892d255e7ad412fb318edad0a06b4e7b667f9ccc and Detail-Forge/vendor/comfy_core/LICENSE. The Steppe implementation and its notices are in Detail-Forge/vendor/steppe_nodes.

Exact model revisions, filenames and checksums are in Detail-Forge/models.json. Model cards: https://huggingface.co/Comfy-Org/MOSS-Image , https://huggingface.co/lvladikov/MOSS-SFT-Distill-4step-LoRA , https://huggingface.co/TensorForger/Steppe-Flux.2 and https://huggingface.co/Comfy-Org/PixelDiT . Upstream model and component terms apply. The customer ZIP contains a bootstrap installer. The app installs weights when requested.

**PiD is restricted to research or evaluation under NVIDIA’s non-commercial license.** Review section 3.3 before using this branch or distributing a commercial product: https://huggingface.co/Comfy-Org/PixelDiT/blob/f1aa9118da0a0b53a4433e5de9a4de2e9aae2193/LICENSE . A copy is in Detail-Forge/licenses/PiD.txt.
