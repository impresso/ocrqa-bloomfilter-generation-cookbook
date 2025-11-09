use std::collections::BTreeMap;
use std::env;
use std::fs::File;
use std::io::{self, BufReader, Read, Write};
use std::time::Instant;

/// Size of each chunk to read from input (1 GB)
const CHUNK_SIZE: usize = 1024 * 1024 * 1024;
/// Maximum Unicode codepoint to track (covers most practical use cases)
const UNICODE_CAP: usize = 160_000;

fn main() -> io::Result<()> {
    // Parse command-line arguments: read from file if specified, otherwise stdin
    let args: Vec<String> = env::args().collect();
    let input: Box<dyn Read> = if args.len() > 1 {
        Box::new(File::open(&args[1])?)
    } else {
        Box::new(io::stdin())
    };

    // Initialize buffers and tracking variables
    let mut reader = BufReader::with_capacity(CHUNK_SIZE, input);
    let mut buf = Vec::with_capacity(CHUNK_SIZE + 4);
    let mut freq = vec![0u64; UNICODE_CAP];
    let mut leftover = Vec::new(); // Holds incomplete UTF-8 sequences across chunks
    let mut temp = vec![0; CHUNK_SIZE]; // Reusable buffer for reading
    let mut total_elapsed = std::time::Duration::ZERO;
    let mut total_bytes = 0u64;
    let mut last_report_time = Instant::now();

    loop {
        let start_time = Instant::now();
        
        // Prepend any leftover bytes from the previous iteration
        buf.clear();
        buf.extend_from_slice(&leftover);
        leftover.clear();

        // Read next chunk of data
        let bytes_read = reader.read(&mut temp)?;
        if bytes_read == 0 {
            // EOF reached: process any remaining bytes already staged in `buf`
            if !buf.is_empty() {
                if let Ok(s) = std::str::from_utf8(&buf) {
                    for ch in s.chars() {
                        let cp = ch as usize;
                        if cp < UNICODE_CAP {
                            freq[cp] += 1;
                        }
                    }
                }
            }
            break;
        }
        buf.extend_from_slice(&temp[..bytes_read]);

        // Find the last valid UTF-8 boundary in the buffer
        // This ensures we don't split multi-byte characters
        let mut valid_up_to = buf.len();
        while valid_up_to > 0 {
            if std::str::from_utf8(&buf[..valid_up_to]).is_ok() {
                break;
            }
            valid_up_to -= 1;
        }

        // Split buffer into valid UTF-8 chunk and leftover bytes
        let valid_chunk = &buf[..valid_up_to];
        let rest = &buf[valid_up_to..];
        leftover.extend_from_slice(rest);

        // Count character frequencies in the valid chunk
        let s = unsafe { std::str::from_utf8_unchecked(valid_chunk) };
        for ch in s.chars() {
            let cp = ch as usize;
            if cp < UNICODE_CAP {
                freq[cp] += 1;
            }
        }

        // Update progress tracking
        total_bytes += bytes_read as u64;
        total_elapsed += start_time.elapsed();

        // Report progress periodically to avoid flickering
        if last_report_time.elapsed().as_millis() > 500 {
            let gb_processed = total_bytes / CHUNK_SIZE as u64;
            eprint!(
                "\r... read {:>4} GB: {:>6.2} ms",
                gb_processed,
                total_elapsed.as_secs_f64() * 1000.0
            );
            io::stderr().flush().ok();
            last_report_time = Instant::now();
        }
    }

    // Print final statistics
    let gb_processed = total_bytes / CHUNK_SIZE as u64;
    eprintln!(
        "\r... read {:>4} GB: {:>6.2} ms",
        gb_processed,
        total_elapsed.as_secs_f64() * 1000.0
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
