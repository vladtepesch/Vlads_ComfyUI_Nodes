import re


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

    def build_filename(self, filename_template, option_identifiers):
        print(
            f"[Vlad Wildcard Filename] filename_template: {filename_template}, "
            f"option_identifiers: {option_identifiers}"
        )
        filename_template = filename_template[0]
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
