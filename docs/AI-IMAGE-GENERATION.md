# Implement bounded image generation with validated PNG output

Request a compatible model that supports PNG output_format. Only inline bounded base64 results are accepted; remote URLs are never downloaded. The adapter validates PNG signature and dimensions, not the entire image codec. Decode with a reviewed image library before publishing. Provider-specific model/size support and live billing remain unverified. API reference: https://developers.openai.com/api/reference/resources/images/methods/generate.
