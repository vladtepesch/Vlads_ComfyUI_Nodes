from .wildcard_processor import VladWildcardProcessor
from .wildcard_filename import VladWildcardFilename
from .image_upscale_by import VladImageUpscaleBy
from .prompt_handler import register_prompt_handler


register_prompt_handler()




NODE_CLASS_MAPPINGS = {
    "VladWildcardProcessor": VladWildcardProcessor,
    "VladWildcardFilename": VladWildcardFilename,
    "VladImageUpscaleBy": VladImageUpscaleBy,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "VladWildcardProcessor": "Vlad Wildcard Processor",
    "VladWildcardFilename": "Vlad Wildcard Filename",
    "VladImageUpscaleBy": "Vlad Image Upscale By",
}

WEB_DIRECTORY = "./js"
