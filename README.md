# Vlad Wildcard Processor

Modification of the comfyUI-impact-packs ImpactWildcardProcessor.
The seed in this directly corresponds to a combination of the wildcards.
So incrementing seed by 1 is guaranteed to give the next combination without repitition until the number of possible combinations is reaced.

For example "portrait {photography|pencil drawing} of {man|woman|dog} {sitting at a chair|standing in front of house}" has 2 * 3 * 2 = 12 possibilities, so so each (seed mod 12) is mapped to a unique combination.

Adding 12 jobs with setting seed generation to "increment" guarantees to create a job for each combination.

The read-only Combination count field includes nested expansions and refreshes after you stop typing.

The node's `option indices` output contains the zero-based option indices selected during processing, in selection order. It includes inline option groups and wildcard lists; multi-select groups contribute one index per selected option.