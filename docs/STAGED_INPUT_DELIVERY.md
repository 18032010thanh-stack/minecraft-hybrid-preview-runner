# Staged private input delivery

The R7 workers started before the controller could deliver their input. This
extension moves bulk encryption/upload before workflow launch. It preserves the
existing CMS AES-256-GCM / RSA-OAEP-SHA256 packer and v1 receiver support.

## Controller sequence

1. Prepare the exact input folder layout expected by the renderer from the
   recovered cache. Do not regenerate the cache.
2. Prepare once in a new private directory outside the public checkout:

       python tools/stage_private_input.py prepare --source PRIVATE_INPUT_DIR --stage-dir NEW_PRIVATE_STAGE_DIR --task-id transfer-canary --task-id v04-b000 --task-id v04-b001 --task-id v04-b002

3. Upload every ciphertext chunk with the authorized GitHub connector. Read a
   chunk using the command below and forward its base64 directly to create_blob;
   do not print bulk bytes in chat. Check the returned remote SHA against that
   chunk's git_blob_sha1, preserve actual upload receipts, and verify remote
   presence before launch. A local calculated SHA is not proof of upload.

       python tools/stage_private_input.py chunk --stage-dir PRIVATE_STAGE_DIR --index N

4. Commit the exact bytes of staged_input.json under
   control/staged_inputs/NAME.json. Set staged_manifest on each allowed task.
   Do not reserialize the descriptor after binding its SHA-256.
5. Start one bounded transport/render canary. After downloading its real challenge
   artifact, create the tiny key delivery:

       python tools/stage_private_input.py deliver --stage-dir PRIVATE_STAGE_DIR --challenge-dir CHALLENGE_DIR --output NEW_DELIVERY_JSON --expected-run-id RUN_ID --expected-source-commit COMMIT_SHA

6. Commit the delivery JSON at the returned control_path on the authorized
   branch. It contains only a CMS-encrypted key envelope bound inside and outside
   the ciphertext to the run, task, source commit, nonce, certificate and pinned
   descriptor. No bulk media is uploaded while the runner waits.
7. Inspect actual transfer metrics and rendered output. Expand to the explicit
   task allowlist only after the canary passes. Reuse the verified bulk
   ciphertext; issue a fresh tiny envelope for each fresh challenge.

## Workflow integration

The job initializes its fresh ephemeral challenge as before. Receive input before
installing Blender with these options:

    --staged-manifest PATH --timeout 300 --manifest-timeout 120 --metrics outputs/input_transfer_metrics.json

The receiver fails after the bounded manifest wait, keeps waiting/download/key
unwrap/decryption timings separate, and destroys its job key on success/failure.
The pinned descriptor is read only from control/staged_inputs in the checked-out
source. All restored data and transient private keys stay under RUNNER_TEMP.
The existing private_artifact.py key-exclusion guard is unchanged.

The prepared stage directory contains a **new bundle private key**. Keep that
directory private and checkpoint it through authorized private storage if it
must survive workspace loss. Never publish or substitute the standing output
recovery key. Public data is limited to ciphertext, certificates and receipts.
Uncommitted Git blobs alone are not a durable recovery checkpoint.

## Verification

    python -m unittest discover -s tests -p 'test_*private*.py' -v

Tests use synthetic bytes and real OpenSSL: bulk pack, tiny key wrap, unwrap,
full restore, all challenge bindings, pinned descriptor, tampered ciphertext,
size/path boundaries, private-key permissions, and missing-manifest early
failure metrics. Tests do not render, use production assets, or contact GitHub.
A passing unit test is not a production transport benchmark; record actual
controller upload and runner download metrics separately.
