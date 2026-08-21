# MLX serves quantised weights and only runs on Apple Silicon. Everywhere else
# the demo falls back to transformers, which needs the unquantised repo.
MLX_MODEL_NAME = "HuggingFaceTB/SmolLM2-1.7B-Instruct-Q8-mlx"
TRANSFORMERS_MODEL_NAME = "HuggingFaceTB/SmolLM2-1.7B-Instruct"

# Swap both of these for the 135M variants if you want faster, dumber answers:
# "HuggingFaceTB/SmolLM2-135M-Instruct-Q8-mlx" and
# "HuggingFaceTB/SmolLM2-135M-Instruct".

# Passed to transformers as `device_map`. "auto" picks mps, cuda or cpu for you.
DEVICE = "auto"
