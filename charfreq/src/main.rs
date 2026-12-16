use std::collections::BTreeMap;
use std::env;
use std::fs::File;
use std::io::{self, Read, Write};
use std::process;
use std::time::Instant;

/// Size of each chunk read from input (8 MiB): counting only needs a small
/// streaming buffer, so memory stays bounded regardless of input size.
const CHUNK_SIZE: usize = 8 * 1024 * 1024;
/// One counter per Unicode scalar value (U+0000..=U+10FFFF).
const UNICODE_CAP: usize = 0x11_0000;

fn count(s: &str, freq: &mut [u64]) {
    for ch in s.chars() {
        freq[ch as usize] += 1;
    }
}

fn invalid(offset: u64) -> ! {
    eprintln!("\nerror: invalid UTF-8 at byte offset {}", offset);
    process::exit(1);
}

fn main() -> io::Result<()> {
    // Read from the file given as first argument, otherwise from stdin
    let args: Vec<String> = env::args().collect();
    let mut input: Box<dyn Read> = if args.len() > 1 {
        Box::new(File::open(&args[1])?)
    } else {
        Box::new(io::stdin())
    };

    let mut freq = vec![0u64; UNICODE_CAP];
    // buf[..pending] holds an incomplete UTF-8 sequence carried over from
    // the previous read (at most 3 bytes); new data is read after it.
    let mut buf = vec![0u8; CHUNK_SIZE + 4];
    let mut pending = 0usize;
    let mut total_bytes = 0u64;
    let start = Instant::now();
    let mut last_report = Instant::now();

    loop {
        let n = input.read(&mut buf[pending..pending + CHUNK_SIZE])?;
        if n == 0 {
            if pending > 0 {
                // Truncated sequence at end of input
                invalid(total_bytes - pending as u64);
            }
            break;
        }
        let len = pending + n;
        // Offset in the input of buf[0]
        let base = total_bytes - pending as u64;
        total_bytes += n as u64;

        match std::str::from_utf8(&buf[..len]) {
            Ok(s) => {
                count(s, &mut freq);
                pending = 0;
            }
            Err(e) => {
                let valid = e.valid_up_to();
                if e.error_len().is_some() {
                    // A genuinely invalid sequence, not a split character
                    invalid(base + valid as u64);
                }
                // Incomplete sequence at the end of the chunk: count the
                // valid prefix and carry the tail over to the next read.
                let s = unsafe { std::str::from_utf8_unchecked(&buf[..valid]) };
                count(s, &mut freq);
                buf.copy_within(valid..len, 0);
                pending = len - valid;
            }
        }

        if last_report.elapsed().as_millis() > 500 {
            eprint!(
                "\r... read {:>8} MiB: {:>8.2} s",
                total_bytes / (1024 * 1024),
                start.elapsed().as_secs_f64()
            );
            io::stderr().flush().ok();
            last_report = Instant::now();
        }
    }

    eprintln!(
        "\r... read {:>8} MiB: {:>8.2} s",
        total_bytes / (1024 * 1024),
        start.elapsed().as_secs_f64()
    );

    // Collect non-zero frequencies into a sorted map and output as JSON
    let mut result: BTreeMap<String, u64> = BTreeMap::new();
    for (codepoint, &count) in freq.iter().enumerate().filter(|&(_, &c)| c > 0) {
        if let Some(ch) = std::char::from_u32(codepoint as u32) {
            result.insert(ch.to_string(), count);
        }
    }

    serde_json::to_writer_pretty(io::stdout(), &result).expect("failed to write JSON");

    Ok(())
}
