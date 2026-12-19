A Hedera address such as 0.0.123 is easy to mistype, and the five-letter checksum depends on the ledger id.

![Checks](https://github.com/bde-labs/hedera-addr-check/actions/workflows/checks.yml/badge.svg) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/hedera-addr-check hedera-addr-check samples/clean.txt
pipx install git+https://github.com/bde-labs/hedera-addr-check
python3 -B -m hedera_addr_check samples/clean.txt
```

The last command prints:

```text
hedera 0x00 0.0.123-vfmkw
```

## What it checks

The input is one ledger id in lowercase hexadecimal, one space, and one numeric address, optionally followed by its five-letter checksum. The checker validates the record and prints the address with its checksum, or an error code.

## Scope and non-goals

This offline checker does not look up accounts, support aliases or a second record, or fold upper-case input to lowercase. A valid checksum does not establish that an account exists.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` before submitting changes.
