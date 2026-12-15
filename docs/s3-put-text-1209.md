# Implement bounded UTF-8 S3 text uploads

Upload strict UTF-8 text with the existing bounded S3 transfer path and an explicit media type. Exceeding the byte limit prevents the upload.
