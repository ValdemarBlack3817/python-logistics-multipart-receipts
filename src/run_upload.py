"""Runnable command for the logistics receipt example."""

import json
import os

from .infrai_storage import StorageClient
from .receipt_sender import ProofOfDelivery, upload_receipt


def main() -> None:
    bucket = os.environ.get("INFRAI_BUCKET", "logistics-media")
    client = StorageClient.from_environment()
    client.create_bucket(bucket)
    receipt = ProofOfDelivery("shipment-1042", "event-delivered", "image/jpeg", (5_000_000, 2_000_000))
    print(json.dumps(upload_receipt(client, bucket, receipt), indent=2))


if __name__ == "__main__":
    main()
