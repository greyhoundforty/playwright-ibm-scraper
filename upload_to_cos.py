"""
IBM Cloud Object Storage Upload Script

Uploads Excel pricing files to IBM Cloud Object Storage using boto3 (S3-compatible API).
Supports both environment variables and command-line arguments for configuration.

Usage:
    # Using environment variables
    export IBM_COS_ENDPOINT="https://s3.us-south.cloud-object-storage.appdomain.cloud"
    export IBM_COS_ACCESS_KEY_ID="your_access_key"
    export IBM_COS_SECRET_ACCESS_KEY="your_secret_key"
    export IBM_COS_BUCKET_NAME="pricing-data"
    python upload_to_cos.py file1.xlsx file2.xlsx

    # Or with command-line arguments
    python upload_to_cos.py --endpoint $ENDPOINT --access-key $KEY --secret-key $SECRET --bucket $BUCKET file.xlsx
"""

import os
import sys
import argparse
import logging
from pathlib import Path
from typing import List, Optional
import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class COSUploader:
    """Handles uploads to IBM Cloud Object Storage."""

    def __init__(
        self,
        endpoint: str,
        access_key_id: str,
        secret_access_key: str,
        bucket_name: str
    ):
        """
        Initialize COS uploader.

        Args:
            endpoint: IBM COS endpoint URL (e.g., https://s3.us-south.cloud-object-storage.appdomain.cloud)
            access_key_id: HMAC access key ID
            secret_access_key: HMAC secret access key
            bucket_name: Target bucket name
        """
        self.bucket_name = bucket_name
        self.endpoint = endpoint

        # Initialize boto3 S3 client for IBM COS
        self.client = boto3.client(
            's3',
            endpoint_url=endpoint,
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key
        )

        logger.info(f"Initialized COS client for bucket: {bucket_name}")
        logger.info(f"Endpoint: {endpoint}")

    def upload_file(
        self,
        file_path: str,
        object_name: Optional[str] = None,
        metadata: Optional[dict] = None
    ) -> bool:
        """
        Upload a file to IBM COS.

        Args:
            file_path: Local path to file to upload
            object_name: S3 object name (defaults to filename)
            metadata: Optional metadata dict to attach to object

        Returns:
            True if upload successful, False otherwise
        """
        if not os.path.exists(file_path):
            logger.error(f"File not found: {file_path}")
            return False

        # Default object name to filename if not specified
        if object_name is None:
            object_name = os.path.basename(file_path)

        # Add default metadata
        if metadata is None:
            metadata = {}

        metadata.update({
            'uploaded_at': datetime.utcnow().isoformat(),
            'uploaded_by': 'github-actions-scraper'
        })

        try:
            file_size = os.path.getsize(file_path)
            logger.info(f"Uploading {file_path} ({file_size:,} bytes) as {object_name}")

            # Upload file with metadata
            self.client.upload_file(
                file_path,
                self.bucket_name,
                object_name,
                ExtraArgs={'Metadata': metadata}
            )

            logger.info(f"✓ Successfully uploaded: {object_name}")
            return True

        except NoCredentialsError:
            logger.error("Credentials not available or invalid")
            return False
        except ClientError as e:
            logger.error(f"Upload failed: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error during upload: {e}")
            return False

    def list_objects(self, prefix: str = "") -> List[str]:
        """
        List objects in bucket with optional prefix filter.

        Args:
            prefix: Filter objects by prefix (e.g., "vpc/" for VPC pricing files)

        Returns:
            List of object keys
        """
        try:
            response = self.client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix
            )

            if 'Contents' not in response:
                return []

            return [obj['Key'] for obj in response['Contents']]

        except ClientError as e:
            logger.error(f"Failed to list objects: {e}")
            return []

    def check_bucket_access(self) -> bool:
        """
        Verify bucket exists and is accessible.

        Returns:
            True if bucket accessible, False otherwise
        """
        try:
            self.client.head_bucket(Bucket=self.bucket_name)
            logger.info(f"✓ Bucket '{self.bucket_name}' is accessible")
            return True
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == '404':
                logger.error(f"Bucket '{self.bucket_name}' does not exist")
            elif error_code == '403':
                logger.error(f"Access denied to bucket '{self.bucket_name}'")
            else:
                logger.error(f"Error accessing bucket: {e}")
            return False


def get_config_from_env() -> dict:
    """
    Load configuration from environment variables.

    Returns:
        Dict with endpoint, access_key_id, secret_access_key, bucket_name
    """
    return {
        'endpoint': os.getenv('IBM_COS_ENDPOINT'),
        'access_key_id': os.getenv('IBM_COS_ACCESS_KEY_ID'),
        'secret_access_key': os.getenv('IBM_COS_SECRET_ACCESS_KEY'),
        'bucket_name': os.getenv('IBM_COS_BUCKET_NAME')
    }


def validate_config(config: dict) -> bool:
    """
    Validate required configuration values are present.

    Args:
        config: Configuration dictionary

    Returns:
        True if valid, False otherwise
    """
    required_keys = ['endpoint', 'access_key_id', 'secret_access_key', 'bucket_name']
    missing = [key for key in required_keys if not config.get(key)]

    if missing:
        logger.error(f"Missing required configuration: {', '.join(missing)}")
        return False

    return True


def main():
    """Main entry point for upload script."""
    parser = argparse.ArgumentParser(
        description='Upload pricing files to IBM Cloud Object Storage'
    )
    parser.add_argument(
        'files',
        nargs='+',
        help='Files to upload'
    )
    parser.add_argument(
        '--endpoint',
        help='IBM COS endpoint URL (or set IBM_COS_ENDPOINT env var)'
    )
    parser.add_argument(
        '--access-key',
        help='HMAC access key ID (or set IBM_COS_ACCESS_KEY_ID env var)'
    )
    parser.add_argument(
        '--secret-key',
        help='HMAC secret access key (or set IBM_COS_SECRET_ACCESS_KEY env var)'
    )
    parser.add_argument(
        '--bucket',
        help='Bucket name (or set IBM_COS_BUCKET_NAME env var)'
    )
    parser.add_argument(
        '--prefix',
        default='',
        help='Optional prefix for uploaded files (e.g., "vpc/" or "k8s/")'
    )
    parser.add_argument(
        '--list',
        action='store_true',
        help='List existing objects in bucket before uploading'
    )

    args = parser.parse_args()

    # Load config from env vars first, then override with CLI args
    config = get_config_from_env()
    if args.endpoint:
        config['endpoint'] = args.endpoint
    if args.access_key:
        config['access_key_id'] = args.access_key
    if args.secret_key:
        config['secret_access_key'] = args.secret_key
    if args.bucket:
        config['bucket_name'] = args.bucket

    # Validate config
    if not validate_config(config):
        logger.error("Please provide configuration via environment variables or CLI arguments")
        sys.exit(1)

    # Initialize uploader
    try:
        uploader = COSUploader(**config)
    except Exception as e:
        logger.error(f"Failed to initialize COS uploader: {e}")
        sys.exit(1)

    # Check bucket access
    if not uploader.check_bucket_access():
        logger.error("Cannot access bucket, aborting upload")
        sys.exit(1)

    # List existing objects if requested
    if args.list:
        logger.info("Listing existing objects in bucket:")
        objects = uploader.list_objects(prefix=args.prefix)
        if objects:
            for obj in objects:
                logger.info(f"  - {obj}")
        else:
            logger.info("  (empty)")

    # Upload files
    success_count = 0
    fail_count = 0

    for file_path in args.files:
        object_name = args.prefix + os.path.basename(file_path)

        if uploader.upload_file(file_path, object_name):
            success_count += 1
        else:
            fail_count += 1

    # Summary
    logger.info(f"\n{'='*60}")
    logger.info(f"Upload Summary:")
    logger.info(f"  Successful: {success_count}")
    logger.info(f"  Failed: {fail_count}")
    logger.info(f"{'='*60}")

    sys.exit(0 if fail_count == 0 else 1)


if __name__ == '__main__':
    main()
