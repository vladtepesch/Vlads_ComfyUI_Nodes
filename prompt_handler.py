from aiohttp import web
from server import PromptServer

from .wildcard_processor import (
    CombinationCountTooComplex,
    count_combinations,
    process_with_option_identifiers,
)


def _constant_text(value, prompt):
    if isinstance(value, str):
        return value
    if not isinstance(value, list) or len(value) != 2 or type(value[1]) is not int or value[1] != 0:
        return None
    source = prompt.get(value[0], {})
    if source.get("class_type") not in ("PrimitiveString", "PrimitiveStringMultiline"):
        return None
    text = source.get("inputs", {}).get("value")
    return text if isinstance(text, str) else None


def _constant_int(value, prompt):
    if type(value) is int:
        return value
    if not isinstance(value, list) or len(value) != 2:
        return None
    source = prompt.get(value[0], {})
    for key in ("seed", "int", "value"):
        seed = source.get("inputs", {}).get(key)
        if type(seed) is int:
            return seed
    return None


def _update_workflow(json_data, node_id, populated_text, mode):
    workflow_nodes = json_data.get("extra_data", {}).get("extra_pnginfo", {}).get("workflow", {}).get("nodes", [])
    for workflow_node in workflow_nodes:
        if str(workflow_node.get("id")) != str(node_id):
            continue
        widget_values = workflow_node.get("widgets_values")
        if isinstance(widget_values, list) and len(widget_values) > 2:
            widget_values[1] = populated_text
            widget_values[2] = mode
        named_values = workflow_node.get("widgets_values_named")
        if isinstance(named_values, dict):
            named_values.update(populated_text=populated_text, mode=mode)
        return


def on_prompt(json_data):
    prompt = json_data.get("prompt")
    if not isinstance(prompt, dict):
        return json_data

    for node_id, node in prompt.items():
        if node.get("class_type") != "VladWildcardProcessor":
            continue

        inputs = node["inputs"]
        mode = inputs["mode"]
        if isinstance(mode, bool):
            mode = "populate" if mode else "fixed"
            inputs["mode"] = mode

        if mode == "populate":
            text = _constant_text(inputs["wildcard_text"], prompt)
            seed = _constant_int(inputs["seed"], prompt)
            multiplicity = _constant_int(inputs.get("multiplicity", 1), prompt)
            if text is not None and seed is not None and multiplicity is not None:
                (
                    inputs["populated_text"],
                    inputs["_vlad_option_indices"],
                    inputs["_vlad_option_identifiers"],
                ) = process_with_option_identifiers(text, seed, multiplicity)
                inputs["mode"] = "reproduce"
                PromptServer.instance.send_sync(
                    "vlad-wildcard-feedback",
                    {"node_id": node_id, "widget_name": "populated_text", "value": inputs["populated_text"]},
                )
                _update_workflow(json_data, node_id, inputs["populated_text"], "populate")
        elif mode == "reproduce":
            PromptServer.instance.send_sync(
                "vlad-wildcard-feedback",
                {"node_id": node_id, "widget_name": "mode", "value": "populate"},
            )
            _update_workflow(json_data, node_id, inputs["populated_text"], "populate")

    return json_data


def register_prompt_handler():
    PromptServer.instance.add_on_prompt_handler(on_prompt)
    PromptServer.instance.routes.post("/vlad_wildcard/combinations")(count_combinations_endpoint)


async def count_combinations_endpoint(request):
    data = await request.json()
    text = data.get("text") if isinstance(data, dict) else None
    if not isinstance(text, str):
        return web.json_response({"error": "Prompt text must be a string."}, status=400)
    multiplicity = data.get("multiplicity", 1)
    if type(multiplicity) is not int or multiplicity < 1:
        return web.json_response({"error": "Multiplicity must be a positive integer."}, status=400)

    try:
        count = count_combinations(text, multiplicity=multiplicity)
    except CombinationCountTooComplex as error:
        return web.json_response({"error": str(error)}, status=422)
    return web.json_response({"count": str(count)})
