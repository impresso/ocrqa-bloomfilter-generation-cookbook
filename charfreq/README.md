# charfreq

`charfreq` is a high-performance Rust command-line tool for counting Unicode character frequencies in large text files, optimized for memory and speed. It streams input in 8 MiB chunks, fails on invalid UTF-8, and outputs a JSON dictionary mapping each character to its count.

---

## 🚀 Features

- Handles very large files efficiently using streaming I/O
- Fully Unicode-compliant (all code points up to U+10FFFF)
- Outputs character frequencies as JSON
- Progress diagnostics (MiB processed) on stderr
- Optimized with a fixed-size frequency table (no hashing overhead)

---

## 🛠️ Prerequisites

- [Rust](https://www.rust-lang.org/tools/install) (via `brew install rust` or `rustup`)
- `cargo` (included with Rust)

---

## 📦 Installation

Clone the repository and build the tool:

```bash
cd charfreq
cargo build --release
```

The compiled binary will be located at:

```
./target/release/charfreq
```

---

## ⚙️ Usage

### From a file

```bash
./target/release/charfreq path/to/largefile.txt > output.json
```

### From a compressed stream

```bash
zcat path/to/largefile.txt.gz | ./target/release/charfreq > output.json
```

Output is a JSON dictionary like:

```json
{
  "a": 124395,
  "e": 113929,
  " ": 802394,
  "—": 421
}
```

---

## ⚡ Compilation Optimization

To build with full native CPU optimizations and link-time optimization, use:

```bash
RUSTFLAGS="-C target-cpu=native" cargo build --release
```

Or add this in `.cargo/config.toml`:

```toml
[build]
rustflags = ["-C", "target-cpu=native"]
```

And in `Cargo.toml` under `[profile.release]`:

```toml
[profile.release]
opt-level = 3
lto = true
codegen-units = 1
panic = "abort"
strip = true
```

---

## 📝 License

MIT License.
