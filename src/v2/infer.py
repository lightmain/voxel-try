"""Offline geometry inference from local weights. Run one model per process."""
import argparse
import os
from pathlib import Path
import sys

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
ROOT = Path(__file__).resolve().parents[2] / "build/v2/ai"
HY = ROOT / "Hunyuan3D-2"
PART = ROOT / "PartCrafter"
FOLDERS = {"mini":"hunyuan3d-dit-v2-mini", "mv":"hunyuan3d-dit-v2-mv",
           "base":"hunyuan3d-dit-v2-0"}


def hunyuan(args, views):
    from accelerate import cpu_offload_with_hook
    sys.path.insert(0, str(HY))
    from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline
    from hy3dgen.shapegen.models.autoencoders import SurfaceExtractors

    path = ROOT / "weights" / FOLDERS[args.model]
    pipe = Hunyuan3DDiTFlowMatchingPipeline.from_single_file(
        str(path / "model.fp16.safetensors"), str(path / "config.yaml"),
        use_safetensors=True, device="cpu", dtype=torch.float16)
    # Move the encoder, denoiser and decoder onto the GPU one at a time.
    pipe.vae.surface_extractor = SurfaceExtractors["mc"]()
    pipe.device = torch.device("cuda:0")
    hook = None
    for module in (pipe.conditioner, pipe.model, pipe.vae):
        module.eval()
        _, hook = cpu_offload_with_hook(module, pipe.device, prev_module_hook=hook)
    return [pipe(image=views if args.model=="mv" else views["front"],
                 num_inference_steps=args.steps, num_chunks=2048,
                 octree_resolution=args.resolution,
                 generator=torch.manual_seed(args.seed))[0]]


def partcrafter(args, views):
    sys.path.insert(0, str(PART))
    from src.pipelines.pipeline_partcrafter import PartCrafterPipeline
    pipe = PartCrafterPipeline.from_pretrained(
        str(PART / "pretrained_weights/PartCrafter"), torch_dtype=torch.float16,
        local_files_only=True).to("cuda")
    image = views["front"]
    # The DINOv2 processor crops the center 224 pixels after resizing to 256.
    # Place the entire foreground inside that square, including boots and helmet.
    bounds = image.getchannel("A").getbbox()
    if not bounds:
        raise ValueError("Empty foreground")
    image = image.crop(bounds)
    side = round(max(image.size)*1.2)
    rgb = Image.new("RGB", (side,side), "white")
    rgb.paste(image, ((side-image.width)//2,(side-image.height)//2), image.getchannel("A"))
    return pipe(image=[rgb]*args.parts, attention_kwargs={"num_parts":args.parts},
                num_tokens=args.tokens, num_inference_steps=args.steps, guidance_scale=7.,
                generator=torch.Generator(device="cuda").manual_seed(args.seed),
                dense_octree_depth=6, hierarchical_octree_depth=7,
                use_flash_decoder=False).meshes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=[*FOLDERS,"parts"])
    parser.add_argument("--input", type=Path, default=HY / "assets/example_mv_images/1",
                        help="Folder of transparent PNG files: front, left, back")
    parser.add_argument("--steps", type=int)
    parser.add_argument("--resolution", type=int, default=192)
    parser.add_argument("--seed", type=int, default=12345)
    parser.add_argument("--parts", type=int, choices=range(1,17), default=2)
    parser.add_argument("--tokens", type=int, default=1024)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.steps is None:
        args.steps = 50 if args.model=="parts" else 25
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable")
    names = ("front","left","back") if args.model=="mv" else ("front",)
    views = {name:Image.open(args.input / f"{name}.png").convert("RGBA") for name in names}
    print(torch.cuda.get_device_name(), "free MiB", torch.cuda.mem_get_info()[0]//2**20)
    with torch.no_grad(), torch.autocast("cuda", enabled=args.model=="parts"):
        meshes = (partcrafter if args.model=="parts" else hunyuan)(args,views)
    if len(meshes)!=(args.parts if args.model=="parts" else 1):
        raise RuntimeError("Unexpected number of meshes")
    scene = trimesh.Scene()
    for i, mesh in enumerate(meshes):
        if mesh is None or not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
            raise RuntimeError(f"Invalid mesh {i}. Increase steps or resolution.")
        scene.add_geometry(mesh, geom_name=f"{args.model}_{i}")
    dest = args.output or ROOT / "results" / f"{args.model}.glb"
    dest.parent.mkdir(parents=True,exist_ok=True)
    scene.export(str(dest))
    loaded = trimesh.load_scene(str(dest))
    if len(loaded.geometry)!=len(meshes) or any(not len(m.faces) for m in loaded.geometry.values()):
        raise RuntimeError("Export did not retain all meshes")
    print(dest, "faces", sum(len(m.faces) for m in loaded.geometry.values()),
          "peak MiB", torch.cuda.max_memory_allocated()//2**20)


if __name__ == "__main__":
    import numpy as np
    import torch
    import trimesh
    from PIL import Image
    main()
