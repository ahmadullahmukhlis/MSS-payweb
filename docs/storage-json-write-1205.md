# Implement atomic strict JSON file publication

Serialize strict JSON as UTF-8 through the existing atomic bounded storage writer; reject nonfinite numbers and preserve the destination if encoding or byte-budget validation fails.
