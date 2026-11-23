from .wildcard_processor import get_wildcard_list, process
from .prompt_handler import register_prompt_handler


register_prompt_handler()


class VladWildcardProcessor:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "wildcard_text": ("STRING", {
                    "multiline": True,
                    "dynamicPrompts": False,
                    "tooltip": "Enter a prompt using wildcard syntax.",
                }),
                "populated_text": ("STRING", {
                    "multiline": True,
                    "dynamicPrompts": False,
                    "tooltip": "The text used in fixed and reproduce modes. Wildcard syntax is supported.",
                }),
                "mode": (["populate", "fixed", "reproduce"], {
                    "default": "populate",
                    "tooltip": (
                        "populate: Process wildcard_text.\n"
                        "fixed: Process populated_text.\n"
                        "reproduce: Process populated_text for reproducing a saved result."
                    ),
                }),
                "seed": ("INT", {
                    "default": 0,
                    "min": 0,
                    "max": 0xffffffffffffffff,
                    "tooltip": "Determines the seed-indexed wildcard selections.",
                }),
                "Select to add Wildcard": (["Select the Wildcard to add to the text"] + get_wildcard_list(),),
                "Combination count": ("STRING", {
                    "default": "1",
                    "tooltip": "Number of possible selections in the current prompt, including nested wildcards.",
                }),
            },
            "hidden": {"prompt": "PROMPT", "unique_id": "UNIQUE_ID"},
        }

    CATEGORY = "Vlad/Wildcards"
    DESCRIPTION = "Processes wildcard prompts using deterministic seed-indexed selections."
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("processed text",)
    FUNCTION = "doit"

    @staticmethod
    def process(**kwargs):
        return process(**kwargs)

    def doit(self, *args, **kwargs):
        mode = kwargs["mode"]
        text = kwargs["wildcard_text"] if mode == "populate" or mode is True else kwargs["populated_text"]
        return (process(text=text, seed=kwargs["seed"]),)


NODE_CLASS_MAPPINGS = {
    "VladWildcardProcessor": VladWildcardProcessor,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "VladWildcardProcessor": "Vlad Wildcard Processor",
}

WEB_DIRECTORY = "./js"
