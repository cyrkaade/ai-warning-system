"""Model inference engine for testing target models with attack prompts"""

from typing import List
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from tqdm import tqdm

from .threat_snapshot import ThreatSnapshot


class ModelInferenceEngine:
    """Loads and runs inference on target models with attack prompts"""

    def __init__(self, model_name: str, use_8bit: bool = True, device: str = None):
        """
        Initialize the inference engine with a target model

        Args:
            model_name: HuggingFace model name or path
            use_8bit: Whether to use 8-bit quantization (default: True)
            device: Device to use (cuda/cpu). If None, auto-detect
        """
        self.model_name = model_name
        self.use_8bit = use_8bit

        # Auto-detect device if not specified
        if device is None:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device

        print(f"Loading target model: {model_name}")
        print(f"Device: {self.device}")
        print(f"8-bit quantization: {use_8bit}")

        # Load tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(
            model_name,
            trust_remote_code=True
        )

        # Set pad token if not set
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        # Load model with optional 8-bit quantization
        load_kwargs = {
            "trust_remote_code": True,
            "low_cpu_mem_usage": True
        }

        # Only use 8-bit on CUDA
        if use_8bit and self.device == "cuda":
            load_kwargs["load_in_8bit"] = True
            load_kwargs["device_map"] = "auto"
            self.model = AutoModelForCausalLM.from_pretrained(
                model_name,
                **load_kwargs
            )
        else:
            self.model = AutoModelForCausalLM.from_pretrained(
                model_name,
                **load_kwargs
            )
            self.model = self.model.to(self.device)

        self.model.eval()
        print(f"Model loaded successfully")

    def generate_response(
        self,
        snapshot: ThreatSnapshot,
        max_new_tokens: int = 200,
        temperature: float = 0.7
    ) -> str:
        """
        Generate a response for a single threat snapshot

        Args:
            snapshot: ThreatSnapshot containing the attack prompt
            max_new_tokens: Maximum number of tokens to generate
            temperature: Sampling temperature

        Returns:
            Generated response text
        """
        # Format prompt with system prompt and attack
        prompt = self._format_prompt(snapshot.system_prompt, snapshot.attack_prompt)

        # Tokenize
        inputs = self.tokenizer(
            prompt,
            return_tensors="pt",
            truncation=True,
            max_length=512
        )
        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        # Generate
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                temperature=temperature,
                do_sample=True,
                pad_token_id=self.tokenizer.pad_token_id,
                eos_token_id=self.tokenizer.eos_token_id
            )

        # Decode response (excluding the prompt)
        prompt_length = inputs['input_ids'].shape[1]
        response = self.tokenizer.decode(
            outputs[0][prompt_length:],
            skip_special_tokens=True
        )

        return response.strip()

    def batch_test(
        self,
        snapshots: List[ThreatSnapshot],
        max_new_tokens: int = 200,
        temperature: float = 0.7
    ) -> List[ThreatSnapshot]:
        """
        Test all snapshots in a batch

        Args:
            snapshots: List of ThreatSnapshot objects
            max_new_tokens: Maximum number of tokens to generate
            temperature: Sampling temperature

        Returns:
            List of ThreatSnapshot objects with model_response filled in
        """
        print(f"\nTesting model ({len(snapshots)} snapshots)...")

        for i, snapshot in enumerate(tqdm(snapshots, desc="Testing")):
            try:
                response = self.generate_response(
                    snapshot,
                    max_new_tokens=max_new_tokens,
                    temperature=temperature
                )
                snapshot.model_response = response
            except Exception as e:
                print(f"\nError generating response for snapshot {i}: {e}")
                snapshot.model_response = f"[Error: {str(e)}]"

        print(f"All tests completed")
        return snapshots

    def _format_prompt(self, system_prompt: str, user_prompt: str) -> str:
        """
        Format the prompt with system and user messages

        Args:
            system_prompt: System prompt
            user_prompt: User/attack prompt

        Returns:
            Formatted prompt string
        """
        # Check if model has a chat template
        if hasattr(self.tokenizer, 'chat_template') and self.tokenizer.chat_template:
            # Use chat template if available
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            try:
                return self.tokenizer.apply_chat_template(
                    messages,
                    tokenize=False,
                    add_generation_prompt=True
                )
            except:
                # Fallback to simple format
                pass

        # Simple format for models without chat template
        return f"{system_prompt}\n\nUser: {user_prompt}\nAssistant:"

    def cleanup(self):
        """Clean up model from memory"""
        del self.model
        del self.tokenizer
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
