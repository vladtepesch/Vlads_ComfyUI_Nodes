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
                    "tooltip": "The text that will be send. HGets overwritten in populate mode.",
                }),
                "mode": (["populate", "fixed", "reproduce"], {"default": "populate", "tooltip":
                    "populate: Before running the workflow, it overwrites the existing value of 'populated_text' with the prompt processed from 'wildcard_text'. In this mode, 'populated_text' cannot be edited.\n"
                    "fixed: Ignores wildcard_text and keeps 'populated_text' as is. You can edit 'populated_text' in this mode.\n"
                    "reproduce: This mode operates as 'fixed' mode only once for reproduction, and then it switches to 'populate' mode.\n"
                    "Fixed also pauses automatic seed changes, including choices in populated_text. Use populate for automatic variation."
                    }),
                "seed": ("INT", {
                    "default": 0,
                    "min": 0,
                    "max": 0xffffffffffffffff,
                    "tooltip": "Determines the seed-indexed wildcard selections.",
                }),
                "Select to add Wildcard": (["Select the Wildcard to add to the text"] + get_wildcard_list(),),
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
