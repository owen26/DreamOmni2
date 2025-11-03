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
# from qwen_vl_utils import process_vision_info
from utils.vprocess import process_vision_info, resizeinput
import os
import argparse
from tqdm import tqdm
import json
from PIL import Image
import re
import argparse 
import gc

if USE_NPU:
    device = "npu"
else:
    device = "cuda"

def extract_gen_content(text):
    text = text[6:-7]
    
    # Use a regular expression to find text between <gen> and </gen>
    match = re.search(r'<gen>(.*?)</gen>', text, re.DOTALL)
    
    if match:
        return match.group(1).strip()
    else:
        return None

def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--vlm_path", 
        type=str, 
        default="./models/vlm-model", 
        help="Path to the VLM model directory."
    )
    parser.add_argument(
        "--edit_lora_path", 
        type=str, 
        default="./models/edit_lora", 
        help="Path to the FLUX.1-Kontext editing LoRA weights directory."
    )
    parser.add_argument(
        "--base_model_path", 
        type=str, 
        default="black-forest-labs/FLUX.1-Kontext-dev", 
        help="Path to the FLUX.1-Kontext editing."
    )
    parser.add_argument(
        "--input_img_path", 
        type=str, 
        nargs='+',  # Accept one or more input paths
        default=["example_input/edit_tests/src.jpg", "example_input/edit_tests/ref.jpg"], 
        help="List of input image paths (e.g., src and ref images)."
    )
    # Argument for the input instruction
    parser.add_argument(
        "--input_instruction", 
        type=str, 
        default="Make the woman from the second image stand on the road in the first image.", 
        help="Instruction for image editing."
    )
    # Argument for the output image path
    parser.add_argument(
        "--output_path", 
        type=str, 
        default="example_input/edit_tests/edi_res.png", 
        help="Path to save the output image."
    )
    
    args = parser.parse_args()
    return args

ARGS = parse_args()
vlm_path = ARGS.vlm_path
edit_lora_path = ARGS.edit_lora_path
base_model = ARGS.base_model_path

print("=" * 60)
print("MEMORY-OPTIMIZED INFERENCE")
print("=" * 60)
print("Using CPU offloading to reduce VRAM usage")
print("=" * 60)

# Load pipeline with CPU offloading enabled
print("\n[1/3] Loading FLUX pipeline with CPU offloading...")
pipe = DreamOmni2Pipeline.from_pretrained(
    base_model, 
    torch_dtype=torch.bfloat16
)

# Enable model CPU offload - moves models to CPU when not in use
pipe.enable_model_cpu_offload()
print("✓ Pipeline loaded with CPU offloading enabled")

pipe.load_lora_weights(
    edit_lora_path,
    adapter_name="edit" 
)
pipe.set_adapters(["edit"], adapter_weights=[1])   
print("✓ LoRA weights loaded")

# Load VLM with CPU offloading
print("\n[2/3] Loading VLM model with device_map='auto'...")
vlm_model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
    vlm_path, 
    torch_dtype=torch.bfloat16, 
    device_map="auto",  # Automatically distribute across GPU and CPU
    low_cpu_mem_usage=True,
    max_memory={0: "40GB", "cpu": "64GB"}  # Reserve some GPU memory
)
processor = AutoProcessor.from_pretrained(vlm_path)
print("✓ VLM model loaded with automatic device mapping")

def infer_vlm(input_img_path,input_instruction,prefix):
    tp=[]
    for path in input_img_path:
        tp.append({"type": "image", "image": path})
    tp.append({"type": "text", "text": input_instruction+prefix})
    messages = [
            {
                "role": "user",
                "content": tp,
            }
        ]

    # Preparation for inference
    text = processor.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    )
    image_inputs, video_inputs = process_vision_info(messages)
    inputs = processor(
        text=[text],
        images=image_inputs,
        videos=video_inputs,
        padding=True,
        return_tensors="pt",
    )
    inputs = inputs.to(device)

    # Inference: Generation of the output
    generated_ids = vlm_model.generate(**inputs, max_new_tokens=2048)
    generated_ids_trimmed = [
        out_ids[len(in_ids) :] for in_ids, out_ids in zip(inputs.input_ids, generated_ids)
    ]
    output_text = processor.batch_decode(
        generated_ids_trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
    )
    return output_text[0]

print("\n[3/3] Running inference...")
print("-" * 60)

prefix="Please generate a caption using <gen> </gen> for the new image by incorporating elements from the multi-view images, ensuring to include specific details about the lighting and object interactions"
res=infer_vlm(ARGS.input_img_path,ARGS.input_instruction,prefix)
prompt=extract_gen_content(res)
if prompt is None:
    print("Warning: No content found between <gen> tags, using raw VLM output")
    prompt = res

print(f"Generated prompt: {prompt}")
print("-" * 60)

# Load and process input image
image = load_image(ARGS.input_img_path[0])
image = resizeinput(image)

# Generate image with optimized pipeline
print("Generating image...")
result_img = pipe(
    height=image.height,
    width=image.width,
    images=[image],  # Note: parameter is 'images' (plural)
    prompt=prompt,
    guidance_scale=5,
    num_inference_steps=30,
    generator=torch.Generator().manual_seed(42),
).images[0]

result_img.save(ARGS.output_path)
print(f"✓ Image saved to: {ARGS.output_path}")
print("=" * 60)
print("INFERENCE COMPLETE")
print("=" * 60)

