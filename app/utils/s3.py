"""Shared AWS S3 utility: client, bucket, and presigned-URL helper.

`generate_presigned_url` is reused across the product, brands, skintone and
tryon modules to convert stored S3 object URLs into time-limited signed download
URLs. The boto3 client and bucket are configured from centralized settings.
"""

import boto3
from botocore.exceptions import NoCredentialsError

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

s3_client = boto3.client(
    "s3",
    aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
    region_name=settings.AWS_REGION,
)

BUCKET_NAME = "awstonefitai"


def generate_presigned_url(s3_url: str) -> str:
    """Convert a stored S3 object URL into a time-limited signed download URL.

    Returns the input unchanged (or a placeholder image) when the value is empty
    or is not an S3 URL, and falls back to the original URL on any signing error.
    Generated links expire in 604800 seconds (7 days).
    """
    logger.debug("Processing URL: %s", s3_url)

    if not s3_url or "amazonaws.com/" not in s3_url:
        return s3_url or "https://via.placeholder.com/150"

    try:
        # Object key is everything after the "amazonaws.com/" host segment,
        # with any leading slash stripped (e.g. "Party_Wear/dress.jpg").
        object_key = s3_url.split("amazonaws.com/")[-1].lstrip("/")
        logger.debug("Extracted key: %s", object_key)

        presigned_url = s3_client.generate_presigned_url(
            "get_object",
            Params={"Bucket": BUCKET_NAME, "Key": object_key},
            ExpiresIn=604800,
        )
        logger.debug("Presigned URL generated")
        return presigned_url
    except Exception as e:
        logger.error("Error generating presigned URL: %s", e)
        return s3_url
