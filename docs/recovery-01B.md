# AVA-SEC-01B | Native synthetic Core recovery contract

Private single-operator Linux lab only, from accepted [01A](staging-01A.md) at `00b78607ebb1ba637220ad5e92e2c628e9589c35`. No live, shared, Docker or Windows sets. No activation, in-place recovery, legacy archive, deployment or unattended service changes.

## Custody

Use a trusted non-root account and the 01A toolchain with PostgreSQL 17 and OpenSSL 3.5 CMS. Age was absent. OpenSSL CMS recipient encryption uses AES-256-GCM authenticated envelopes with RSA-OAEP. Use a dedicated, independently verified public RSA certificate (3072 bits or stronger) and protect its matching PEM private key offline. The unattended lab interface expects a mode 0600 unencrypted key on separately protected storage. It never generates operator keys. No credential values on the command line.

Protect a separate exact byte copy of the source .env as the matching configuration. Protect the recovery key separately from that file and the archive. Use absolute canonical paths outside Git, private owned 0700 containing directories and individual owned 0600 files. Separate output, config and identity directories. No symlink, hardlink or existing output. Keep the archive SHA-256 from the trusted backup session in an independent protected record. Anyone with the public certificate can create a ciphertext. A checksum received alongside a suspect file cannot establish its origin.

## Commands from repository root

Use an already running, quiescent synthetic 01A set. The backup uses a read-only logical snapshot of ava_core. The receipt on stdout contains the archive digest. Record it separately at creation. Shell variables below are paths and the trusted digest only.

```bash
python -B core/ops/recovery.py backup --source "$source_set" --recipient "$public_cert" --archive "$new_archive"
```

Stop the native supervisor normally before recovery. Explicitly select a non-existent new directory under an owned private parent. Supply the independent configuration, identity and trusted lowercase SHA-256.

```bash
python -B core/ops/recovery.py recover --archive "$archive" --expected-sha256 "$trusted_digest" --identity "$private_key" --config "$protected_config" --new-set "$new_set"
```

Recovery leaves the new set stopped. To examine it deliberately use `bash core/ops/stack.sh stage-up "$new_set"` and stop with Ctrl+C. Keep the original untouched. On failure preserve the original, check the trusted receipt, permissions and key/config versions. Never overwrite or reset a set to retry.

## Boundaries

Only authenticated ciphertext persists as a backup. The encrypted versioned manifest binds schema 001 through 004, the expected config hash including role grants and a fixed data inventory. Only bounded, non-executable logical row data is accepted. No SQL program, arbitrary file extraction, credential file, recovery identity, automation database, n8n state, Voice SQLite, provider credentials or system files. Source and recovered staging directories still contain local plaintext. Keep the old identity and config protected while their archives remain needed. Verify a new backup and separate recovery with the replacement recipient before retirement. Loss of either required secret or the trusted receipt blocks this procedure.

Reject missing or mismatched trust, tampering, truncation, wrong identity/config, unsupported schema, oversized or unsafe inputs before target creation or database writes. Initialize only a fresh private cluster from trusted local code. Validate persisted data and access after restart. No automatic switch. Run `python -B core/ops/test_recovery.py` for the targeted disposable gate only.

See [OpenSSL CMS](https://docs.openssl.org/3.5/man1/openssl-cms/) and [PostgreSQL 17 COPY](https://www.postgresql.org/docs/17/sql-copy.html).
