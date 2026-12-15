# Support explicit environment file selection and environment-only settings loading

Settings.load accepts env_file to select an explicit dotenv path, or None for environment-only operation. Existing process environment variables take precedence; default behavior remains .env loading.
