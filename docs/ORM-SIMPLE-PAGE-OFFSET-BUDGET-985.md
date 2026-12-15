# Validate simple pagination offsets before database execution

Simple pagination rejects offsets outside signed 64-bit database range while preserving its bounded extra-row fetch and existing response contract.
