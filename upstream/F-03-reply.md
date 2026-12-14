Thanks, all three addressed in 08e7fa2:

- big ints: number conversion is now inside the parser boundary, so 5,000 digits is rejected with no raise. Ordinary ints still parse; both are tests
- one selection: the behavior profile's `parser_plugin_selection` is the only decision now. Source precedence records it in the adapter normalization metadata, and the runtime inline step and `normalize_provider_response` reuse it instead of looking at the model name. Your `local-alias`/gemma and `google/gemma`/explicit gemini cases are tests on both paths, plus the OpenRouter adapter → runtime chain with a stubbed response
- description refreshed to this head, scope stated as parsing/normalization only, plain Validation

The `gemma` family in `resolve_model_family` is still my proposal. If you'd rather not add a family, I can switch it to an explicit opt-in on the identity instead. Just say which.
