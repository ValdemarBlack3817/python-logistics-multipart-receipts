from unittest.mock import Mock

from src.receipt_sender import ProofOfDelivery, upload_receipt


def test_delivered_event_records_proof_key_and_parts() -> None:
    client = Mock()
    client.create_multipart.return_value = {"upload_id": "upload-7"}
    client.presign_part.side_effect = [{"part_number": 1}, {"part_number": 2}]
    client.complete_multipart.return_value = {"key": "stored"}

    result = upload_receipt(client, "media", ProofOfDelivery("S-42", "E-9", "video/mp4", (10, 20)))

    assert result["status"] == "recorded"
    assert result["key"] == "shipments/S-42/events/E-9/proof"
    client.complete_multipart.assert_called_once_with("upload-7", [{"part_number": 1}, {"part_number": 2}])
