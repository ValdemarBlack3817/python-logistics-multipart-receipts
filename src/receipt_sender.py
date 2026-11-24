"""Shipment proof-of-delivery upload workflow."""

from dataclasses import dataclass

from .infrai_storage import StorageClient


@dataclass(frozen=True)
class ProofOfDelivery:
    shipment_id: str
    event_id: str
    content_type: str
    part_sizes: tuple[int, ...]


def upload_receipt(client: StorageClient, bucket: str, receipt: ProofOfDelivery) -> dict[str, object]:
    if not receipt.part_sizes or any(size <= 0 for size in receipt.part_sizes):
        raise ValueError("proof-of-delivery must contain positive-sized parts")
    key = f"shipments/{receipt.shipment_id}/events/{receipt.event_id}/proof"
    created = client.create_multipart(bucket, key, receipt.content_type)
    upload_id = str(created["upload_id"])
    parts = [client.presign_part(upload_id, number) for number, _ in enumerate(receipt.part_sizes, 1)]
    result = client.complete_multipart(upload_id, parts)
    return {"shipment_id": receipt.shipment_id, "event_id": receipt.event_id, "key": key, "status": "recorded", "result": result}
