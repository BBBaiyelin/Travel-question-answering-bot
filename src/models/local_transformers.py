from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any


class LocalModelError(RuntimeError):
    """Raised when the local Transformers model cannot be loaded or invoked."""


@dataclass(slots=True)
class LocalTransformersLLM:
    model_name_or_path: str
    adapter_path: str | None = None
    quantization: str = "none"
    device_map: str = "auto"
    temperature: float = 0.3
    max_tokens: int = 500

    def invoke(self, messages: list[dict[str, str]]) -> str:
        if not self.model_name_or_path:
            raise LocalModelError("未配置 LOCAL_MODEL_PATH")

        tokenizer, model = _load_model_bundle(
            self.model_name_or_path,
            self.adapter_path or "",
            self.quantization,
            self.device_map,
        )

        try:
            prompt = tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
            )
            inputs = tokenizer(prompt, return_tensors="pt")
            model_device = next(model.parameters()).device
            inputs = {key: value.to(model_device) for key, value in inputs.items()}
            outputs = model.generate(
                **inputs,
                max_new_tokens=self.max_tokens,
                do_sample=self.temperature > 0,
                temperature=max(self.temperature, 1e-5),
                top_p=0.9,
            )
            generated = outputs[0][inputs["input_ids"].shape[-1] :]
            text = tokenizer.decode(generated, skip_special_tokens=True).strip()
        except Exception as exc:  # noqa: BLE001
            raise LocalModelError(str(exc)) from exc

        if not text:
            raise LocalModelError("本地模型返回为空")
        return text


@lru_cache(maxsize=2)
def _load_model_bundle(
    model_name_or_path: str,
    adapter_path: str,
    quantization: str,
    device_map: str,
) -> tuple[Any, Any]:
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    except ImportError as exc:
        raise LocalModelError(
            "缺少 transformers/torch/bitsandbytes 依赖，请先安装 requirements-local-model.txt"
        ) from exc

    load_kwargs: dict[str, Any] = {
        "trust_remote_code": True,
        "device_map": device_map,
        "torch_dtype": "auto",
    }

    quantization = quantization.lower().strip()
    if quantization == "4bit":
        load_kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.float16,
        )
    elif quantization == "8bit":
        load_kwargs["quantization_config"] = BitsAndBytesConfig(load_in_8bit=True)

    tokenizer = AutoTokenizer.from_pretrained(model_name_or_path, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(model_name_or_path, **load_kwargs)

    if adapter_path:
        try:
            from peft import PeftModel
        except ImportError as exc:
            raise LocalModelError("缺少 peft 依赖，无法加载 LoRA 适配器") from exc
        model = PeftModel.from_pretrained(model, adapter_path)

    model.eval()
    return tokenizer, model
