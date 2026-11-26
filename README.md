# Vlad Wildcard Processor

Modification of the comfyUI-impact-packs ImpactWildcardProcessor.
The seed maps deterministically to a combination of the wildcards. At the default multiplicity of 1, incrementing the seed by 1 visits the next combination without repetition until all combinations are used.

For example "portrait {photography|pencil drawing} of {man|woman|dog} {sitting at a chair|standing in front of house}" has 2 * 3 * 2 = 12 possibilities, so so each (seed mod 12) is mapped to a unique combination.

At multiplicity 1, adding 12 jobs with seed generation set to "increment" creates a job for each combination.

The read-only Combination count field includes nested expansions and refreshes after you stop typing.

The node's `option indices` output contains the zero-based option indices selected during processing, in selection order. It includes inline option groups and wildcard lists; multi-select groups contribute one index per selected option.

The `option identifiers` output starts with the zero-based multiplicity index, followed by each selected option's identifier. Add an identifier to an option with a colon suffix, for example `{male:m|female:f}`; the rendered prompt uses `male` or `female`, while the output uses `m` or `f`. Options without an identifier use their zero-based option index. This output is a generic list and can contain both integers and strings.

`multiplicity` repeats each selection for that many consecutive seed values. Its zero-based repetition index is the first entry in `option indices`, and the Combination count is multiplied by the same value.

`Vlad Wildcard Filename` accepts the index list. `%0` inserts the multiplicity index; `%1`, `%2`, and so on select a trimmed comma-separated value from the corresponding line in `values`. If a line or selected value is missing, the numeric index is used. `%_` expands to all option placeholders followed by `%0`, joined with underscores.