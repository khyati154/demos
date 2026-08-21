import platform
import sys
import warnings

import outlines
from outlines.types import Regex
from transformers import AutoTokenizer

from constants import DEVICE, MLX_MODEL_NAME, TRANSFORMERS_MODEL_NAME
from fn import build_regex_from_functions
from prompt import generate_prompt


def mlx_is_supported():
    return sys.platform == "darwin" and platform.machine() == "arm64"


class SmolMind:
    def __init__(self, functions, use_mlx=None):
        self.functions = functions
        self.fn_regex = build_regex_from_functions(functions)

        if use_mlx is None:
            use_mlx = mlx_is_supported()
        self.model_name = MLX_MODEL_NAME if use_mlx else TRANSFORMERS_MODEL_NAME
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)

        # ---- INITIALIZE OUTLINES MODEL ---- #
        self.model = self._load_mlx() if use_mlx else self._load_transformers()
        self.generator = outlines.Generator(self.model, Regex(self.fn_regex))
        # ---- INITIALIZE OUTLINES MODEL ---- #

    def _load_mlx(self):
        import mlx_lm

        return outlines.from_mlxlm(*mlx_lm.load(self.model_name))

    def _load_transformers(self):
        from transformers import AutoModelForCausalLM

        model = AutoModelForCausalLM.from_pretrained(
            self.model_name, device_map=DEVICE
        )
        return outlines.from_transformers(model, self.tokenizer)

    def get_function_call(self, user_prompt):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            prompt = generate_prompt(user_prompt, self.functions, self.tokenizer)
            response = self.generator(prompt)
        return response
