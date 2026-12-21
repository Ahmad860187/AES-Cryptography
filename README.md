# AES Again

AES encryption and decryption in five block cipher modes (ECB, CBC, CFB, OFB, CTR), usable from a Python command line tool, a Streamlit app, or a static page that runs entirely in the browser.

The mode logic (chaining, feedback, counter increment, padding) is written by hand in Python on top of a single-block AES primitive, and the outputs are checked against the NIST SP 800-38A and FIPS-197 test vectors.

Live demo (static browser UI): https://relaxed-kataifi-de071e.netlify.app/

## How it works

```mermaid
flowchart LR
    CLI[runner.py<br/>cli.py] --> Modes
    ST[ui/app.py<br/>Streamlit] --> Modes
    subgraph Python package: src/aes_again
        Modes[modes/ ecb, cbc, cfb, ofb, ctr] --> Block[aes_block.py<br/>one 16-byte block]
        Modes --> Pad[padding.py]
        Modes --> Utils[utils.py<br/>key/counter parsing, counter increment]
    end
    Block --> PyC[PyCryptodome AES-ECB]
    Web[ui/web-ui/index.html<br/>browser only] --> CJS[CryptoJS]
```

There are two separate implementations that produce the same output:

**Python package (`src/aes_again`)**

- `aes_block.py` wraps PyCryptodome's AES as a raw block function (`encrypt_block` / `decrypt_block` on 16 bytes). The AES rounds themselves come from PyCryptodome.
- Everything above the block level is implemented in this repo:
  - `modes/ecb.py`, `modes/cbc.py`: pad, then process 16-byte blocks; CBC XORs each block with the previous ciphertext.
  - `modes/cfb.py`, `modes/ofb.py`: keystream modes, no padding, handle a partial final block.
  - `modes/ctr.py` + `utils.inc_ctr`: encrypts a 16-byte big-endian counter and increments it per block with carry.
  - `padding.py`: a "zero-count" scheme. The data is filled with `0x00` bytes and the last byte stores the pad length (similar to ANSI X.923). Unpadding validates both the length byte and the zeros.
- `cli.py` reads from a file or stdin, optionally parses hex input, and writes raw bytes or hex.

**Browser UI (`ui/web-ui/`)**

A single HTML page that does the same operations with CryptoJS (`padding: NoPadding`) plus a JavaScript port of the same zero-count padding, so a CBC ciphertext from the web page decrypts with the Python CLI and the other way round. It supports text and multi-file input (results downloaded as a ZIP via JSZip), optional IV, hex/text/base64 output, saved keys and presets in `localStorage`, and a share link / QR code that pre-fills the form. Nothing is sent to a server.

`aes-again-netlify-fixed/` is a larger version of the same page that adds password-based keys (PBKDF2-SHA256, 100,000 iterations, through Web Crypto), a sign-up/login flow with email verification codes sent through EmailJS, history and saved keys stored in an in-browser SQLite database (sql.js persisted to IndexedDB), and PDF export with jsPDF.

## Running it locally

Python 3.9+:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt    # pycryptodome, pytest, streamlit
```

Command line:

```bash
# CBC, 128-bit key, file in and out
python runner.py --mode cbc --op enc --key 2b7e151628aed2a6abf7158809cf4f3c \
  --in demo/sample.txt --out sample.cbc
python runner.py --mode cbc --op dec --key 2b7e151628aed2a6abf7158809cf4f3c \
  --in sample.cbc --out sample.dec.txt

# CTR needs a 16-byte counter (32 hex characters)
python runner.py --mode ctr --op enc --key 2b7e151628aed2a6abf7158809cf4f3c \
  --ctr f0f1f2f3f4f5f6f7f8f9fafbfcfdfeff --in demo/sample.txt --hex-out

# stdin to hex
cat demo/sample.txt | python runner.py --mode ecb --op enc \
  --key 2b7e151628aed2a6abf7158809cf4f3c --hex-out
```

| Flag | Meaning |
| --- | --- |
| `--mode` | `ecb`, `cbc`, `cfb`, `ofb` or `ctr` (required) |
| `--op` | `enc` or `dec` (required) |
| `--key` | hex key: 32, 48 or 64 hex characters for AES-128/192/256 (required) |
| `--ctr` | 16-byte counter in hex, CTR mode only |
| `--in`, `--out` | input and output files; default to stdin and stdout |
| `--hex-in`, `--hex-out` | read or write hex instead of raw bytes |

Streamlit app:

```bash
streamlit run ui/app.py
```

`run_ui.sh` and `Run AES UI.command` do the venv setup and start Streamlit on port 8501 (macOS).

Browser UI: open `ui/web-ui/index.html` directly. It loads CryptoJS, JSZip and qrcode.js from cdnjs, so it needs a network connection the first time.

## Tests

```bash
pytest -q
```

- `tests/test_known_answer.py` checks the block wrapper against FIPS-197 Appendix C (AES-128, 192, 256) and the hand-written modes against NIST SP 800-38A Appendix F (ECB, CBC, CFB128, OFB, CTR with AES-128). CBC, CFB and OFB always use a zero IV in this code, so the test substitutes the SP 800-38A IV with `monkeypatch` rather than changing the implementation.
- The other test files are encrypt/decrypt round trips per mode, and padding round trips for every length from 0 to 63 bytes.
- `demo/` has edge-case inputs (empty, 1, 15, 16 and 17 bytes) for trying padding by hand.

## Limitations

This is a learning project for seeing how block cipher modes behave. Don't use it to protect real data.

- CBC, CFB and OFB always use an all-zero IV in the Python code (`utils.zero_iv`), and the web UI falls back to zeros when the IV or counter field is empty. Encrypting two messages with the same key leaks which ones share a prefix (CBC/CFB) or reuses the keystream outright (OFB, and CTR with a repeated counter).
- ECB is included to show why it is weak: identical plaintext blocks give identical ciphertext blocks.
- No integrity check. There is no MAC or authenticated mode (such as GCM), so ciphertext can be modified without detection.
- The "Generate key" buttons in the web UI use `Math.random()`, which is not a cryptographic random source. `crypto.getRandomValues` would be the right call.
- In `aes-again-netlify-fixed/`, PBKDF2 uses a fixed salt, account passwords are stored in plaintext in the browser's IndexedDB, and verification codes come from `Math.random()`. Saved keys and share links (which put the key in the URL fragment) are also stored or sent in the clear.

## Project structure

```
src/aes_again/
  aes_block.py         single-block AES (PyCryptodome)
  modes/               ecb, cbc, cfb, ofb, ctr
  padding.py           zero-count padding
  utils.py             hex/key/counter helpers
  cli.py               argument parsing and I/O
runner.py              CLI entry point (adds src/ to the path)
ui/app.py              Streamlit app
ui/web-ui/             static browser UI (CryptoJS)
aes-again-netlify-fixed/   extended static UI with accounts, PBKDF2, sql.js
tests/                 pytest suite
demo/                  sample inputs
```

## Author

Written by Ahmad Karnib ([@Ahmad860187](https://github.com/Ahmad860187)).
