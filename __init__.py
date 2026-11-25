from .wildcard_processor import VladWildcardProcessor
from .prompt_handler import register_prompt_handler


register_prompt_handler()




NODE_CLASS_MAPPINGS = {
    "VladWildcardProcessor": VladWildcardProcessor,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "VladWildcardProcessor": "Vlad Wildcard Processor",
}

WEB_DIRECTORY = "./js"
