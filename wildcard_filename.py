import re


class VladWildcardFilename:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "filename_template": ("STRING", {"default": "%_", "multiline": False}),
                "values": ("STRING", {"default": "", "multiline": True, "dynamicPrompts": False}),
                "indices": ("INT", {"forceInput": True}),
            },
        }

    CATEGORY = "Vlad/Wildcards"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("filename",)
    INPUT_IS_LIST = True
    FUNCTION = "build_filename"

    def build_filename(self, filename_template, values, indices):
        print(f"[Vlad Wildcard Filename] filename_template: {filename_template}, values: {values}, indices: {indices}")
        filename_template = filename_template[0]
        value_lines = values[0].splitlines()
        all_indices = [f"%{index}" for index in range(1, len(indices))]
        all_indices.append("%0")
        filename_template = filename_template.replace("%_", "_".join(all_indices))

        def replace_index(match):
            line_number = int(match.group(1))
            if line_number >= len(indices):
                return match.group(0)

            selected_index = indices[line_number]
            if line_number == 0:
                return str(selected_index)

            value_line = line_number - 1
            if value_line >= len(value_lines) or not value_lines[value_line].strip():
                return str(selected_index)

            options = [option.strip() for option in value_lines[value_line].split(",")]
            if selected_index < 0 or selected_index >= len(options):
                return str(selected_index)
            return options[selected_index]

        filename = re.sub(r"%(\d+)", replace_index, filename_template)
        return (filename,)
