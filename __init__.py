from .wildcard_processor import VladWildcardProcessor
from .wildcard_filename import VladWildcardFilename
from .prompt_handler import register_prompt_handler


register_prompt_handler()




NODE_CLASS_MAPPINGS = {
    "VladWildcardProcessor": VladWildcardProcessor,
    "VladWildcardFilename": VladWildcardFilename,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "VladWildcardProcessor": "Vlad Wildcard Processor",
    "VladWildcardFilename": "Vlad Wildcard Filename",
}

WEB_DIRECTORY = "./js"
