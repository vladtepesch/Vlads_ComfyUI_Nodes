import re
import datetime

class VladWildcardFilename:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "filename_template": ("STRING", {"default": "%_", "multiline": False}),
                "option_identifiers": ("*", {"forceInput": True}),
            },
        }

    CATEGORY = "Vlad/Wildcards"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("filename",)
    INPUT_IS_LIST = True
    FUNCTION = "build_filename"

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        import time
        return time.time()
    
    def build_filename(self, filename_template, option_identifiers):
        print(
            f"[Vlad Wildcard Filename] filename_template: {filename_template}, "
            f"option_identifiers: {option_identifiers}"
        )
        filename_template = filename_template[0]

        #first replace the datetime placeholders to avoid issues with the regex replacement of %1, %2, etc.
        now = datetime.datetime.now(datetime.timezone.utc)

        filename_template = filename_template.replace("%datetime%", "%year%-%month%-%day%T%hour%-%minute%-%second%.%millisecond%")
        filename_template = filename_template.replace("%time%", "%hour%-%minute%-%second%.%millisecond%")
        filename_template = filename_template.replace("%year%", str(now.year))
        filename_template = filename_template.replace("%month%", str(now.month).zfill(2))
        filename_template = filename_template.replace("%day%", str(now.day).zfill(2))
        filename_template = filename_template.replace("%hour%", str(now.hour).zfill(2))
        filename_template = filename_template.replace("%minute%", str(now.minute).zfill(2))
        filename_template = filename_template.replace("%second%", str(now.second).zfill(2))
        filename_template = filename_template.replace("%millisecond%", str(now.microsecond // 1000).zfill(3))
        filename_template = filename_template.replace("%microsecond%", str(now.microsecond).zfill(6))

        all_indices = [f"%{index}" for index in range(1, len(option_identifiers))]
        all_indices.append("%0")
        filename_template = filename_template.replace("%_", "_".join(all_indices))

        

        def replace_index(match):
            index = int(match.group(1))
            if index >= len(option_identifiers):
                return match.group(0)
            return str(option_identifiers[index])

        filename = re.sub(r"%(\d+)", replace_index, filename_template)
        return (filename,)
