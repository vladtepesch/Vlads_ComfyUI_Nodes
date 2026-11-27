import comfy.utils
from comfy_extras.nodes_upscale_model import ImageUpscaleWithModel


class VladImageUpscaleBy:
    upscale_methods = ["nearest-exact", "bilinear", "area", "bicubic", "lanczos"]

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "upscale_model": ("UPSCALE_MODEL",),
                "image": ("IMAGE",),
                "loop_upscale": ("BOOLEAN", {"default": True}),
                "upscale_method": (cls.upscale_methods,{"default": "bilinear"}),
                "scale_by": ("FLOAT", {"default": 1.0, "min": 0.01, "max": 8.0, "step": 0.01}),
            },
        }

    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "upscale_to_scale"
    CATEGORY = "Vlad/image_upscaling"

    def upscale_to_scale(self, upscale_model, image, loop_upscale, upscale_method, scale_by):
        samples = image.movedim(-1, 1)
        target_width = max(1, round(samples.shape[3] * scale_by))
        target_height = max(1, round(samples.shape[2] * scale_by))

        previous_size = None
        while True:
            image = ImageUpscaleWithModel.execute(upscale_model, image).args[0]
            samples = image.movedim(-1, 1)
            current_size = (samples.shape[3], samples.shape[2])

            if not loop_upscale or (
                current_size[0] >= target_width and current_size[1] >= target_height
            ):
                break
            if current_size == previous_size:
                raise RuntimeError(
                    "The upscale model did not increase the image dimensions enough to reach the requested scale."
                )
            previous_size = current_size

        samples = comfy.utils.common_upscale(
            samples,
            target_width,
            target_height,
            upscale_method,
            "disabled",
        )
        return (samples.movedim(1, -1),)
