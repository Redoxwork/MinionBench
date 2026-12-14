Thanks. Done in 582f9ba:

- inlined the `_recorded_parser_plugin_selection` lookup at its one caller in `runtime/client.py`. Same contract: list -> list of str, anything else -> None, so no recorded selection still means no Gemma parsing
- dropped the duplicate "stops the chain" / model-scoped comments in `registry.py`. The grammar header in `gemma_call.py` is the one place that describes it now
- description is now on this head (the earlier refresh hadn't been posted, my bad). It no longer mentions b141b2f, the eight-test count or global registration

`tests/test_tool_calling_gemma.py` 36 passed, ruff check/format clean. Understood that this is parsing/component evidence only and the family inference and core hold stay as they are.
