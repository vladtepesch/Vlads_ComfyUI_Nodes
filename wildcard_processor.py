import logging
import os
import re
from fractions import Fraction
from math import factorial, lcm, perm

import yaml


WILDCARDS_PATH = os.path.join(os.path.dirname(__file__), "wildcards")
WILDCARD_QUANTIFIER = re.compile(r"(?P<quantifier>\d+)#__(?P<keyword>[\w.\-+/*\\]+?)__", re.IGNORECASE)
WILDCARD_PATTERN = re.compile(r"__([\w.\-+/*\\]+?)__")
OPTION_PATTERN = re.compile(r"(?<!\\)\{((?:[^{}]|(?<=\\)[{}])*?)(?<!\\)\}")
WEIGHT_PATTERN = re.compile(r"^\s*(-?(?:\d*\.?\d+|\d+\.?\d*))::")
RANGE_PATTERN = re.compile(r"^\s*(\d+)(?:-(\d+))?\s*$")
OPEN_RANGE_PATTERN = re.compile(r"^\s*-(\d+)\s*$")


def _normalize(key):
    return key.replace("\\", "/").replace(" ", "-").lower()


def _read_text(path):
    try:
        with open(path, "r", encoding="utf-8-sig") as file:
            return file.read()
    except UnicodeDecodeError:
        with open(path, "r", encoding="ISO-8859-1") as file:
            return file.read()


def _add_yaml_values(values, key, value):
    key = _normalize(key)
    if isinstance(value, dict):
        for child_key, child_value in value.items():
            _add_yaml_values(values, f"{key}/{child_key}", child_value)
    elif isinstance(value, list):
        values[key] = [str(option) for option in value if option is not None]
    elif isinstance(value, (str, int, float)):
        values[key] = [str(value)]


def _load_wildcards():
    values = {}
    if not os.path.isdir(WILDCARDS_PATH):
        return values

    for root, directories, files in os.walk(WILDCARDS_PATH):
        directories[:] = sorted(directory for directory in directories if directory not in (".git", ".github"))
        for filename in sorted(files):
            extension = os.path.splitext(filename)[1].lower()
            if extension not in (".txt", ".yaml", ".yml"):
                continue

            path = os.path.join(root, filename)
            relative_path = os.path.relpath(path, WILDCARDS_PATH)
            key = _normalize(os.path.splitext(relative_path)[0])
            try:
                if extension == ".txt":
                    values[key] = [
                        line for line in _read_text(path).splitlines()
                        if line.strip() and not line.strip().startswith("#")
                    ]
                else:
                    data = yaml.safe_load(_read_text(path))
                    if isinstance(data, dict):
                        for item_key, item_value in data.items():
                            _add_yaml_values(values, item_key, item_value)
                    elif isinstance(data, list):
                        values[key] = [str(option) for option in data if option is not None]
                    elif data is not None:
                        values[key] = [str(data)]
            except (OSError, yaml.YAMLError) as error:
                logging.warning("[Vlad Wildcard Processor] Could not load %s: %s", path, error)

    return values


def get_wildcard_list():
    return [f"__{key}__" for key in sorted(_load_wildcards())]


def _resolve_options(keyword, wildcards):
    keyword = _normalize(keyword)
    if keyword in wildcards:
        return wildcards[keyword]
    if keyword.endswith((".txt", ".yaml", ".yml")):
        extensionless_key = os.path.splitext(keyword)[0]
        if extensionless_key in wildcards:
            return wildcards[extensionless_key]

    if "*" in keyword:
        if keyword.startswith("*/"):
            base_name = keyword[2:]
            matching_keys = [
                key for key in sorted(wildcards)
                if key == base_name or key.endswith("/" + base_name)
                or key.startswith(base_name + "/") or ("/" + base_name + "/") in key
            ]
        else:
            pattern = re.compile("^" + re.escape(keyword).replace(r"\*", ".*"))
            matching_keys = [key for key in sorted(wildcards) if pattern.match(key) or pattern.match(key + "/")]
        return [option for key in matching_keys for option in wildcards[key]]

    return None


def _option_weight(option):
    match = WEIGHT_PATTERN.match(str(option))
    return Fraction(match.group(1)) if match else Fraction(1)


def _weights(options):
    weights = [max(_option_weight(option), Fraction(0)) for option in options]
    if not any(weights):
        return [1] * len(options)

    denominator = lcm(*(weight.denominator for weight in weights))
    return [int(weight * denominator) for weight in weights]


def _strip_weight(option):
    return WEIGHT_PATTERN.sub("", str(option), count=1)


def _option_text_and_identifier(option, index):
    option_text = _strip_weight(option)
    text, separator, identifier = option_text.rpartition(":")
    identifier = identifier.strip()
    if separator and identifier and re.fullmatch(r"[\w.-]+", identifier):
        return text.rstrip(), identifier
    return option_text, index


def _remove_comments(text):
    lines = []
    join_next = False
    for line in text.split("\n"):
        if line.lstrip().startswith("#"):
            join_next = True
            continue
        if not lines:
            lines.append(line)
        elif join_next:
            lines[-1] += " " + line
            join_next = False
        else:
            lines.append(line)
    return "\n".join(lines)


def process_with_option_identifiers(text, seed=None, multiplicity=1):
    """Expand wildcard syntax and return indices and selected option identifiers."""
    if type(multiplicity) is not int or multiplicity < 1:
        raise ValueError("Multiplicity must be a positive integer.")

    remaining_seed = int(seed or 0) & 0xFFFFFFFFFFFFFFFF
    wildcards = _load_wildcards()
    option_indices = [remaining_seed % multiplicity]
    option_identifiers = [option_indices[0]]
    remaining_seed //= multiplicity

    def take_index(radix):
        nonlocal remaining_seed
        if radix <= 1:
            return 0
        index = remaining_seed % radix
        remaining_seed //= radix
        return index

    def choose_index(options):
        weights = _weights(options)
        ticket = take_index(sum(weights))
        for index, weight in enumerate(weights):
            if ticket < weight:
                return index
            ticket -= weight
        return len(options) - 1

    def options_in(text_value):
        options = []
        for match in WILDCARD_PATTERN.findall(text_value):
            resolved = _resolve_options(match, wildcards)
            if resolved:
                options.extend(resolved)
        return options

    def replace_options(text_value):
        replaced = False

        def replace_option(match):
            nonlocal replaced
            options = match.group(1).split("|")
            multi_select = options[0].split("$$")
            select_range = None
            separator = " "

            if len(multi_select) > 1:
                range_match = RANGE_PATTERN.match(multi_select[0])
                if range_match:
                    minimum = int(range_match.group(1))
                    maximum = int(range_match.group(2) or minimum)
                    select_range = (minimum, maximum)
                else:
                    range_match = OPEN_RANGE_PATTERN.match(multi_select[0])
                    if range_match:
                        select_range = (1, int(range_match.group(1)))

                if select_range is not None:
                    if len(multi_select) == 3:
                        separator = multi_select[1]
                        option_text = multi_select[2]
                    elif len(multi_select) == 2:
                        option_text = multi_select[1]
                    else:
                        option_text = None

                    if option_text is not None:
                        wildcard_options = options_in(option_text)
                        if len(options) == 1 and wildcard_options:
                            options = wildcard_options
                        else:
                            options[0] = option_text

            if not options:
                return match.group(0)

            if select_range is None:
                select_count = 1
            else:
                minimum, maximum = select_range
                maximum = min(maximum, len(options))
                minimum = min(minimum, maximum)
                select_count = minimum + take_index(maximum - minimum + 1)

            remaining_indices = list(range(len(options)))
            selected = []
            for _ in range(min(select_count, len(remaining_indices))):
                remaining_options = [options[index] for index in remaining_indices]
                selected_position = choose_index(remaining_options)
                selected_index = remaining_indices.pop(selected_position)
                option_indices.append(selected_index)
                option_text, identifier = _option_text_and_identifier(options[selected_index], selected_index)
                option_identifiers.append(identifier)
                selected.append(option_text)

            replaced = True
            return separator.join(selected)

        return OPTION_PATTERN.sub(replace_option, text_value), replaced

    def replace_wildcards(text_value):
        matches = WILDCARD_PATTERN.findall(text_value)
        resolved = [
            (match, _resolve_options(match, wildcards))
            for match in matches
        ]
        replaced = False

        for match, options in resolved:
            if options:
                selected_index = choose_index(options)
                option_indices.append(selected_index)
                selected, identifier = _option_text_and_identifier(options[selected_index], selected_index)
                option_identifiers.append(identifier)
                text_value = text_value.replace(f"__{match}__", selected, 1)
                replaced = True
            elif "/" not in _normalize(match) and "*" not in match:
                text_value = text_value.replace(f"__{match}__", f"__*/{match}__", 1)
                replaced = True

        return text_value, replaced

    text = _remove_comments(text)
    for _ in range(99):
        def expand_quantifier(match):
            keyword = match.group("keyword")
            return "__" + "__|__".join([keyword] * int(match.group("quantifier"))) + "__"

        text = WILDCARD_QUANTIFIER.sub(expand_quantifier, text)

        text, options_replaced = replace_options(text)
        while options_replaced:
            text, options_replaced = replace_options(text)

        text, wildcards_replaced = replace_wildcards(text)
        if not options_replaced and not wildcards_replaced:
            return text, option_indices, option_identifiers

    logging.warning("[Vlad Wildcard Processor] Wildcard expansion limit reached; check for circular references.")
    return text, option_indices, option_identifiers


def process_with_indices(text, seed=None, multiplicity=1):
    """Expand wildcard syntax and return selected zero-based option indices."""
    processed_text, option_indices, _ = process_with_option_identifiers(text, seed, multiplicity)
    return processed_text, option_indices


def process(text, seed=None, multiplicity=1):
    """Expand wildcard syntax using seed digits as mixed-radix choice indices."""
    return process_with_indices(text, seed, multiplicity)[0]


class CombinationCountTooComplex(Exception):
    pass


def count_combinations(text, max_states=10000, multiplicity=1):
    """Count all selectable expansion paths, including nested choices."""
    if type(multiplicity) is not int or multiplicity < 1:
        raise ValueError("Multiplicity must be a positive integer.")

    wildcards = _load_wildcards()
    memo = {}
    states = 0

    def visit():
        nonlocal states
        states += 1
        if states > max_states:
            raise CombinationCountTooComplex(
                f"Counting exceeded the {max_states:,}-state limit."
            )

    def wildcard_options_in(value):
        options = []
        for keyword in WILDCARD_PATTERN.findall(value):
            resolved = _resolve_options(keyword, wildcards)
            if resolved:
                options.extend(resolved)
        return options

    def parse_option_group(group):
        options = group.split("|")
        multi_select = options[0].split("$$")
        selection_range = None
        separator = " "

        if len(multi_select) > 1:
            range_match = RANGE_PATTERN.match(multi_select[0])
            if range_match:
                minimum = int(range_match.group(1))
                maximum = int(range_match.group(2) or minimum)
                selection_range = (minimum, maximum)
            else:
                range_match = OPEN_RANGE_PATTERN.match(multi_select[0])
                if range_match:
                    selection_range = (1, int(range_match.group(1)))

            if selection_range is not None:
                if len(multi_select) == 3:
                    separator = multi_select[1]
                    option_text = multi_select[2]
                elif len(multi_select) == 2:
                    option_text = multi_select[1]
                else:
                    option_text = None

                if option_text is not None:
                    expanded_options = wildcard_options_in(option_text)
                    if len(options) == 1 and expanded_options:
                        options = expanded_options
                    else:
                        options[0] = option_text

        return options, selection_range, separator

    def active_indices(options):
        weights = _weights(options)
        return [index for index, weight in enumerate(weights) if weight > 0]

    def has_selection_syntax(value):
        return OPTION_PATTERN.search(value) is not None or WILDCARD_PATTERN.search(value) is not None

    def selection_paths(options, selection_count):
        positive_count = len(active_indices(options))
        zero_count = len(options) - positive_count
        if selection_count <= positive_count:
            return perm(positive_count, selection_count)
        return factorial(positive_count) * perm(zero_count, selection_count - positive_count)

    def first_selection(options, selection_count):
        remaining = list(range(len(options)))
        selected = []
        for _ in range(selection_count):
            available = active_indices([options[index] for index in remaining])
            option_index = remaining.pop(available[0])
            selected.append(_option_text_and_identifier(options[option_index], option_index)[0])
        return selected

    def count_option_selections(options, selection_range, separator, continuation):
        if selection_range is None:
            indices = active_indices(options)
            selection_counts = (1,)
        else:
            indices = list(range(len(options)))
            minimum, maximum = selection_range
            maximum = min(maximum, len(options))
            minimum = min(minimum, maximum)
            selection_counts = range(minimum, maximum + 1)

        total = 0
        for selection_count in selection_counts:
            if not any(
                has_selection_syntax(_option_text_and_identifier(option, index)[0])
                for index, option in enumerate(options)
            ) and not has_selection_syntax(separator):
                visit()
                paths = selection_paths(options, selection_count)
                replacement = separator.join(first_selection(options, selection_count))
                total += paths * continuation(replacement)
                continue

            if selection_count == 0:
                visit()
                total += continuation(separator.join([]))
                continue

            def choose(remaining, selected):
                if len(selected) == selection_count:
                    visit()
                    return continuation(separator.join(selected))

                count = 0
                available = active_indices([options[index] for index in remaining])
                for position in available:
                    option_index = remaining[position]
                    visit()
                    next_remaining = [index for index in remaining if index != option_index]
                    option_text = _option_text_and_identifier(options[option_index], option_index)[0]
                    next_selected = selected + [option_text]
                    count += choose(next_remaining, next_selected)
                return count

            total += choose(indices, [])
        return total

    def count(text_value, depth=0):
        nonlocal states
        key = (text_value, depth)
        if key in memo:
            return memo[key]
        visit()
        if depth >= 99:
            return 1

        text_value = _remove_comments(text_value)

        def expand_quantifier(match):
            keyword = match.group("keyword")
            return "__" + "__|__".join([keyword] * int(match.group("quantifier"))) + "__"

        text_value = WILDCARD_QUANTIFIER.sub(expand_quantifier, text_value)
        option_matches = list(OPTION_PATTERN.finditer(text_value))
        if option_matches:
            def count_option_batch(index, cursor, prefix):
                if index == len(option_matches):
                    return count(prefix + text_value[cursor:], depth)

                match = option_matches[index]
                options, selection_range, separator = parse_option_group(match.group(1))
                before = prefix + text_value[cursor:match.start()]

                def continue_with(replacement):
                    return count_option_batch(
                        index + 1,
                        match.end(),
                        before + replacement,
                    )

                return count_option_selections(
                    options,
                    selection_range,
                    separator,
                    continue_with,
                )

            result = count_option_batch(0, 0, "")
            memo[key] = result
            return result

        wildcard_matches = list(WILDCARD_PATTERN.finditer(text_value))
        resolved = [
            (match, _resolve_options(match.group(1), wildcards))
            for match in wildcard_matches
        ]
        if not resolved:
            memo[key] = 1
            return 1

        def count_wildcard_batch(index, cursor, prefix, changed):
            if index == len(resolved):
                if changed:
                    return count(prefix + text_value[cursor:], depth + 1)
                return 1

            match, options = resolved[index]
            before = prefix + text_value[cursor:match.start()]

            def continue_with(replacement, did_change):
                return count_wildcard_batch(
                    index + 1,
                    match.end(),
                    before + replacement,
                    changed or did_change,
                )

            if options:
                plain_options = all(
                    not has_selection_syntax(_option_text_and_identifier(option, option_index)[0])
                    for option_index, option in enumerate(options)
                )
                if plain_options:
                    option_indices = active_indices(options)
                    visit()
                    result = count_wildcard_batch(
                        index + 1,
                        match.end(),
                        before + _option_text_and_identifier(
                            options[option_indices[0]], option_indices[0]
                        )[0],
                        True,
                    )
                    return result * len(option_indices)

                result = 0
                for option_index in active_indices(options):
                    visit()
                    option_text = _option_text_and_identifier(options[option_index], option_index)[0]
                    result += continue_with(option_text, True)
                return result

            keyword = match.group(1)
            if "/" not in _normalize(keyword) and "*" not in keyword:
                visit()
                return continue_with(f"__*/{keyword}__", True)

            return continue_with(match.group(0), False)

        result = count_wildcard_batch(0, 0, "", False)
        memo[key] = result
        return result

    return count(text) * multiplicity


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
                "multiplicity": ("INT", {
                    "default": 1,
                    "min": 1,
                    "step": 1,
                    "tooltip": "Repeats each combination for this many consecutive seed values.",
                }),
            },
            "hidden": {"prompt": "PROMPT", "unique_id": "UNIQUE_ID"},
        }

    CATEGORY = "Vlad/Wildcards"
    DESCRIPTION = "Processes wildcard prompts using deterministic seed-indexed selections."
    RETURN_TYPES = ("STRING", "INT", "*")
    RETURN_NAMES = ("processed text", "option indices", "option identifiers")
    OUTPUT_IS_LIST = (False, True, True)
    FUNCTION = "doit"

    @staticmethod
    def process(**kwargs):
        return process(**kwargs)

    def doit(self, *args, **kwargs):
        mode = kwargs["mode"]
        prompt = kwargs["prompt"]
        node = prompt.get(kwargs["unique_id"], {})
        node_inputs = node.get("inputs", {}) if isinstance(node, dict) else {}
        preprocessed_indices = node_inputs.get("_vlad_option_indices")
        preprocessed_identifiers = node_inputs.get("_vlad_option_identifiers")

        if mode == "reproduce" and isinstance(preprocessed_indices, list):
            processed_text = kwargs["populated_text"]
            option_indices = preprocessed_indices
            option_identifiers = preprocessed_identifiers
        else:
            text = kwargs["wildcard_text"] if mode == "populate" or mode is True else kwargs["populated_text"]
            processed_text, option_indices, option_identifiers = process_with_option_identifiers(
                text=text,
                seed=kwargs["seed"],
                multiplicity=kwargs.get("multiplicity", 1),
            )
        if not isinstance(option_identifiers, list):
            option_identifiers = option_indices.copy()
        print(f"[Vlad Wildcard Processor] option indices: {option_indices}")
        return (processed_text, option_indices, option_identifiers)
