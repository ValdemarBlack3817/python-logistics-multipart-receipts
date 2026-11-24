# Recording Large Proof-of-Delivery Files

This repository shows a narrow migration step for a logistics service moving from incumbent s3 multipart calls to Infrai multipart storage. The command models a shipment event, creates a private media bucket, and prepares a proof-of-delivery object in parts. The example keeps the storage boundary small: one `INFRAI_API_KEY`, plain REST requests, and typed Python inputs.

## Start with the command

Set the key and run the executable module:

```bash
export INFRAI_API_KEY=your-key
export INFRAI_BUCKET=logistics-media
python3 -m src.run_upload
```

The service creates `INFRAI_BUCKET` at startup. This is an intentional setup step for a new account. The printed result contains `shipment_id`, `event_id`, the object `key`, and `status: "recorded"`.

The runnable sample prepares the multipart calls; the returned part URLs are the locations where the media bytes are uploaded with `PUT`. A production worker would perform those PUTs, retain each returned part record, and then submit the complete request.

## The business boundary

`ProofOfDelivery` is the request model. It requires a shipment ID, event ID, media type, and positive part sizes. `upload_receipt` turns that input into this stable object key:

```text
shipments/{shipment_id}/events/{event_id}/proof
```

The workflow is explicit in `src/receipt_sender.py`:

1. Create a multipart upload with `key` and `content_type`.
2. Presign one request for each numbered part.
3. Complete the upload with the collected `parts`.

Every write carries an idempotency key. The client reads the `{ok, data, error, metadata}` envelope before interpreting the HTTP result, and backs off on HTTP 429. This keeps a retry a request decision rather than a second shipment record.

## Migration cutover

Before directing traffic to this path, check these items:

- create the bucket in the target account and confirm its name in `INFRAI_BUCKET`;
- send one non-production receipt and verify the returned object key;
- compare the incumbent manifest with the `parts` passed to completion;
- enable the new sender for one shipment-event consumer;
- watch completion responses before expanding the consumer set.

Rollback is a configuration change: stop the new consumer, leave the recorded event intact, and route new proof files back through the incumbent sender. Do not delete the target bucket during rollback; it remains the destination for files already recorded.

## Verification

The focused test uses shipment `S-42`, event `E-9`, and two parts. It expects status `recorded` and the key `shipments/S-42/events/E-9/proof`:

```bash
python3 -m pytest -q tests/test_receipt_sender.py
```

No network call is made by the test. The runnable path is `python3 -m src.run_upload`.

## Setting up for real use: Python Logistics Multipart Receipts

Quick start is above. For a real deployment you'll also need: The details below apply to Python Logistics Multipart Receipts.

**Account & key**

**Python Logistics Multipart Receipts:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Python Logistics Multipart Receipts: Storage**
- **Python Logistics Multipart Receipts:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Python Logistics Multipart Receipts:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
