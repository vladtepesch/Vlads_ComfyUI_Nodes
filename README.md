# Vlad Wildcard Processor

Modification of the comfyUI-impact-packs ImpactWildcardProcessor.
The seed maps deterministically to a combination of the wildcards. At the default multiplicity of 1, incrementing the seed by 1 visits the next combination without repetition until all combinations are used.

For example "portrait {photography|pencil drawing} of {man|woman|dog} {sitting at a chair|standing in front of house}" has 2 * 3 * 2 = 12 possibilities, so so each (seed mod 12) is mapped to a unique combination.

At multiplicity 1, adding 12 jobs with seed generation set to "increment" creates a job for each combination.

The read-only Combination count field includes nested expansions and refreshes after you stop typing.

The `option identifiers` output starts with the zero-based multiplicity index, followed by each selected option's identifier. Add an identifier to an option with a colon suffix, for example `{male:m|female:f}`; the rendered prompt uses `male` or `female`, while the output uses `m` or `f`. Options without an identifier use their zero-based option index. This output is a generic list and can contain both integers and strings.

`multiplicity` repeats each selection for that many consecutive seed values. Its zero-based repetition index is the first entry in `option identifiers`, and the Combination count is multiplied by the same value.


# Vlad Wildcard Filename

This node assists in building a filename based on the chosen options from the `Vlad Wildcard Processor`.

`Vlad Wildcard Filename` accepts the `option identifiers` list from the processor. `%0` inserts the multiplicity index; `%1`, `%2`, and so on insert the corresponding option identifier (see the notes on `option identifiers` on the processor node). `%_` expands to all option placeholders followed by `%0`, joined with underscores.

Additionally the node evaluates the following placeholders: 

  - `%datetime%`:     shorthand for %year%-%month%-%day%T%hour%-%minute%-%second%.%millisecond%
  - `%time%`:         shorthand for %hour%-%minute%-%second%.%millisecond%
  - `%year%`:         inserts the current year
  - `%month%`:        inserts the current month
  - `%day%`:          inserts the current day
  - `%hour%`:         inserts the current hour
  - `%minute%`:       inserts the current minute
  - `%second%`:       inserts the current second
  - `%millisecond%`:  inserts the current millisecond 
  - `%microsecond%`:  inserts the current microsecond

# Vlad Image Upscale By

This node applies an upscale model and resizes the result to the exact target dimensions using the selected ImageScaleBy-style interpolation method. If `loop_upscale` is enabled the model upscale is repeated until  requested scale is reached or exceeded and then downscaled (with the selected method) to the exact requested scale; if disabled the model upscale is executed once and the selected scaling method is used for the resizing to the target scale.
