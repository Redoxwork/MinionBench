Both controls reproduced, fixed in fab9b16:

- a reply that starts with Gemma call syntax is now owned by the Gemma parser. If it's rejected it returns an error and the fallback chain stops, so `call:respond{answer:}{...json...}` gives no calls instead of the json_fallback rescue
- nesting is capped at 32, so the 600-list input is rejected with no exception

Selection now goes through the existing model-family contract instead of a substring check in the registry: `resolve_model_family` gets a `gemma` family (google/gemma-* used to land on `gemini`) and the behavior resolver passes the resolved family through, so an explicit `provider_identity.model_family` wins.

Both of your cases are tests now, plus a JSON neighbour for a Gemma model. Description is updated to fab9b16 with the grammar moved into a header comment in the module and a plain Validation section, and it states it's parser/normalization only.
