import torch
try:
    import torch_npu
    from torch_npu.contrib import transfer_to_npu
    import importlib
    import transformers.utils
    import transformers.models
    origin_utils = transformers.utils
    origin_models = transformers.models
    import flash_attn
    flash_attn.hack_transformers_flash_attn_2_available_check()
    importlib.reload(transformers.utils)
    importlib.reload(transformers.models)
    origin_func = torch.nn.functional.interpolate
    def new_func(input, size=None, scale_factor=None, mode='nearest', align_corners=None, recompute_scale_factor=None, antialias=False):
        if mode == "bilinear":
            dtype = input.dtype
            res = origin_func(input.to(torch.bfloat16), size, scale_factor, mode, align_corners, recompute_scale_factor, antialias)
            return res.to(dtype)
        else:
            return origin_func(input, size, scale_factor, mode, align_corners, recompute_scale_factor, antialias)
    torch.nn.functional.interpolate = new_func
    from utils import patch_npu_record_stream
    from utils import patch_npu_diffusers_get_1d_rotary_pos_embed
    patch_npu_record_stream()
    patch_npu_diffusers_get_1d_rotary_pos_embed()
    USE_NPU = True
except:
    USE_NPU = False
from dreamomni2.pipeline_dreamomni2 import DreamOmni2Pipeline
from diffusers.utils import load_image
from transformers import Qwen2_5_VLForConditionalGeneration, AutoTokenizer, AutoProcessor
from utils.vprocess import process_vision_info, resizeinput
import os
import argparse
from tqdm import tqdm
import json
from PIL import Image
import re
import gc

if USE_NPU:
    device = "npu"
else:
    device = "cuda"

def clear_gpu_memory():
    """Aggressively clear GPU memory"""
    gc.collect()
    torch.cuda.empty_cache()
    torch.cuda.synchronize()

def extract_gen_content(text):
    text = text[6:-7]
    match = re.search(r'<gen>(.*?)</gen>', text, re.DOTALL)
    if match:
        return match.group(1).strip()
    else:
        return None

def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vlm_path", type=str, default="./models/vlm-model")
    parser.add_argument("--edit_lora_path", type=str, default="./models/edit_lora")
    parser.add_argument("--base_model_path", type=str, default="black-forest-labs/FLUX.1-Kontext-dev")
    parser.add_argument("--input_img_path", type=str, nargs='+', 
                        default=["example_input/edit_tests/src.jpg", "example_input/edit_tests/ref.jpg"])
    parser.add_argument("--input_instruction", type=str, 
                        default="Make the woman from the second image stand on the road in the first image.")
    parser.add_argument("--output_path", type=str, default="example_input/edit_tests/edi_res.png")
    return parser.parse_args()

def run_vlm_inference(vlm_path, input_img_path, input_instruction):
    """Load VLM, run inference, then unload"""
    print("\n" + "=" * 60)
    print("STAGE 1: VLM PROMPT GENERATION")
    print("=" * 60)
    print(f"Loading VLM model from {vlm_path}...")
    
    # Load VLM with minimal GPU memory
    vlm_model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
        vlm_path, 
        torch_dtype=torch.bfloat16, 
        device_map="auto",
        max_memory={0: "44GB", "cpu": "64GB"}  # Use most of GPU for VLM
    )
    processor = AutoProcessor.from_pretrained(vlm_path)
    print("✓ VLM loaded")
    
    # Prepare input
    prefix = "Please generate a caption using <gen> </gen> for the new image by incorporating elements from the multi-view images, ensuring to include specific details about the lighting and object interactions"
    
    tp = []
    for path in input_img_path:
        tp.append({"type": "image", "image": path})
    tp.append({"type": "text", "text": input_instruction + prefix})
    messages = [{"role": "user", "content": tp}]
    
    # Process and run inference
    text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    image_inputs, video_inputs = process_vision_info(messages)
    inputs = processor(text=[text], images=image_inputs, videos=video_inputs, 
                      padding=True, return_tensors="pt")
    inputs = inputs.to(device)
    
    print("Running VLM inference...")
    generated_ids = vlm_model.generate(**inputs, max_new_tokens=2048)
    generated_ids_trimmed = [
        out_ids[len(in_ids):] for in_ids, out_ids in zip(inputs.input_ids, generated_ids)
    ]
    output_text = processor.batch_decode(
        generated_ids_trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
    )[0]
    
    prompt = extract_gen_content(output_text)
    if prompt is None:
        print("⚠ Warning: No <gen> tags found, using raw output")
        prompt = output_text
    
    print(f"✓ Generated prompt: {prompt[:100]}..." if len(prompt) > 100 else f"✓ Generated prompt: {prompt}")
    
    # Explicitly delete VLM and free memory
    print("\nUnloading VLM model...")
    del vlm_model
    del processor
    del inputs
    del generated_ids
    clear_gpu_memory()
    print("✓ VLM unloaded, GPU memory freed")
    
    return prompt

def run_diffusion_inference(base_model, edit_lora_path, input_img_path, prompt, output_path):
    """Load diffusion pipeline and generate image"""
    print("\n" + "=" * 60)
    print("STAGE 2: IMAGE GENERATION")
    print("=" * 60)
    print(f"Loading FLUX pipeline from {base_model}...")
    
    # Load pipeline - now we have more GPU memory available
    pipe = DreamOmni2Pipeline.from_pretrained(base_model, torch_dtype=torch.bfloat16)
    pipe.to(device)
    print("✓ Pipeline loaded")
    
    # Load LoRA
    pipe.load_lora_weights(edit_lora_path, adapter_name="edit")
    pipe.set_adapters(["edit"], adapter_weights=[1])
    print("✓ LoRA weights loaded")
    
    # Load and process input image
    image = load_image(input_img_path[0])
    image = resizeinput(image)
    
    # Generate
    print(f"Generating image ({image.width}x{image.height})...")
    result_img = pipe(
        height=image.height,
        width=image.width,
        images=[image],  # Note: parameter is 'images' (plural)
        prompt=prompt,
        guidance_scale=5,
        num_inference_steps=30,
        generator=torch.Generator().manual_seed(42),
    ).images[0]
    
    # Save result
    result_img.save(output_path)
    print(f"✓ Image saved to: {output_path}")
    
    # Cleanup
    del pipe
    clear_gpu_memory()

def main():
    args = parse_args()
    
    print("\n" + "=" * 60)
    print("SEQUENTIAL LOADING INFERENCE")
    print("=" * 60)
    print("Strategy: Load VLM → Generate prompt → Unload VLM")
    print("          → Load FLUX → Generate image")
    print("This avoids loading both models simultaneously")
    print("=" * 60)
    
    # Stage 1: VLM prompt generation
    prompt = run_vlm_inference(args.vlm_path, args.input_img_path, args.input_instruction)
    
    # Stage 2: Image generation
    run_diffusion_inference(args.base_model_path, args.edit_lora_path, 
                           args.input_img_path, prompt, args.output_path)
    
    print("\n" + "=" * 60)
    print("✅ INFERENCE COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    main()

