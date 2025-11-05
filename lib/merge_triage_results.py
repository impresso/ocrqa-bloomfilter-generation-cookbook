#!/usr/bin/env python3
"""
Merge Triage Results

This script merges the newly curated words from triage with existing lexicon files
and displays diffs of the changes. It's designed to replace the repetitive shell
commands in the triage Makefile target.

Usage:
    python merge_triage_results.py <file1> <file2> ... [options]

Arguments:
    files: One or more lexicon file paths to process

Options:
    --diff-tool TOOL: Diff tool to use (default: diff -u)
                     Examples: 'diff -u', 'git diff --no-index --color'
    --no-diff: Skip showing diffs
    --keep-backup: Keep .old backup files (default: remove after diff)
    --quiet: Don't print progress messages

Example:
    python merge_triage_results.py \\
        lex/fr/unclear_words.txt \\
        lex/fr/ocr_errors.nw.txt \\
        lex/fr/realword_ocr_errors.nw.txt

The script expects each file to have a corresponding .new file with new entries.
It will:
1. Create a .old backup of the original file
2. Merge the original with .new entries (sorted, deduplicated)
3. Remove the .new file
4. Show diff between .old and updated file
"""

import argparse
import subprocess
import sys
from pathlib import Path
from typing import List


def merge_and_diff(
    filepath: Path,
    diff_tool: List[str],
    show_diff: bool = True,
    keep_backup: bool = False,
    quiet: bool = False,
) -> bool:
    """
    Merge new entries into a lexicon file and optionally show diff.

    Args:
        filepath: Path to the lexicon file
        diff_tool: Command to use for diff (as list of args)
        show_diff: Whether to display diff
        keep_backup: Whether to keep .old backup file
        quiet: Whether to suppress progress messages

    Returns:
        True if processing succeeded, False otherwise
    """
    if not quiet:
        print(f"Processing {filepath}...")

    old_path = filepath.with_suffix(filepath.suffix + ".old")
    new_path = filepath.with_suffix(filepath.suffix + ".new")

    # Check if .new file exists
    if not new_path.exists():
        if not quiet:
            print(f"  ⚠️  Warning: {new_path} not found, skipping")
        return True

    # Create backup
    if filepath.exists():
        try:
            old_path.write_text(filepath.read_text(), encoding="utf-8")
        except Exception as e:
            print(f"  ❌ Error creating backup: {e}", file=sys.stderr)
            return False
    else:
        # Create empty backup if original doesn't exist
        old_path.write_text("", encoding="utf-8")
        if not quiet:
            print("  ℹ️  Original file doesn't exist, creating new")

    # Merge files: read both, combine, sort, deduplicate
    try:
        old_lines = set()
        if old_path.exists() and old_path.stat().st_size > 0:
            old_text = old_path.read_text(encoding="utf-8")
            old_lines = set(
                line.strip() for line in old_text.splitlines() if line.strip()
            )

        new_lines = set()
        if new_path.exists() and new_path.stat().st_size > 0:
            new_text = new_path.read_text(encoding="utf-8")
            new_lines = set(
                line.strip() for line in new_text.splitlines() if line.strip()
            )

        # Combine and sort
        merged = sorted(old_lines | new_lines)

        # Write merged result
        if merged:
            filepath.write_text("\n".join(merged) + "\n", encoding="utf-8")
        else:
            filepath.write_text("", encoding="utf-8")

        # Count changes
        added = len(new_lines - old_lines)
        if added > 0 and not quiet:
            print(f"  ✅ Added {added} new word{'s' if added != 1 else ''}")
        elif not quiet:
            print("  ℹ️  No new words added")

    except Exception as e:
        print(f"  ❌ Error merging files: {e}", file=sys.stderr)
        return False

    # Remove .new file
    try:
        new_path.unlink()
    except Exception as e:
        print(f"  ⚠️  Warning: couldn't remove {new_path}: {e}", file=sys.stderr)

    # Show diff if requested
    if show_diff:
        try:
            # Run diff tool (exit code ignored, diff returns 1 when differ)
            subprocess.run(
                diff_tool + [str(old_path), str(filepath)],
                capture_output=False,
                check=False,
            )
        except FileNotFoundError:
            msg = f"  ⚠️  Warning: diff tool '{diff_tool[0]}' not found"
            print(msg, file=sys.stderr)
        except Exception as e:
            print(f"  ⚠️  Warning: diff failed: {e}", file=sys.stderr)

    # Remove backup if requested
    if not keep_backup:
        try:
            old_path.unlink()
        except Exception as e:
            msg = f"  ⚠️  Warning: couldn't remove backup {old_path}: {e}"
            print(msg, file=sys.stderr)

    return True


def main():
    parser = argparse.ArgumentParser(
        description="Merge triage results and show diffs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process French lexicon files
  python merge_triage_results.py \\
      lex/fr/unclear_words.txt \\
      lex/fr/ocr_errors.nw.txt

  # Use colored git diff
  python merge_triage_results.py --diff-tool "git diff --no-index --color" \\
      lex/de/unclear_words.txt

  # Keep backup files
  python merge_triage_results.py --keep-backup lex/fr/*.txt

  # Process without showing diffs
  python merge_triage_results.py --no-diff lex/fr/unclear_words.txt
""",
    )

    parser.add_argument(
        "files",
        nargs="+",
        type=Path,
        help="Lexicon files to process (must have corresponding .new files)",
    )

    parser.add_argument(
        "--diff-tool",
        default="diff -u",
        help='Diff tool command to use (default: "diff -u")',
    )

    parser.add_argument("--no-diff", action="store_true", help="Don't show diffs")

    parser.add_argument(
        "--keep-backup",
        action="store_true",
        help="Keep .old backup files (default: remove after processing)",
    )

    parser.add_argument(
        "--quiet", action="store_true", help="Don't print progress messages"
    )

    args = parser.parse_args()

    # Parse diff tool command
    diff_tool = args.diff_tool.split()

    # Process each file
    success_count = 0
    error_count = 0

    for filepath in args.files:
        if merge_and_diff(
            filepath,
            diff_tool=diff_tool,
            show_diff=not args.no_diff,
            keep_backup=args.keep_backup,
            quiet=args.quiet,
        ):
            success_count += 1
        else:
            error_count += 1

    # Summary
    if not args.quiet:
        print(f"\n📊 Summary: {success_count} file(s) processed successfully", end="")
        if error_count > 0:
            print(f", {error_count} error(s)")
        else:
            print()

    # Exit with error if any files failed
    if error_count > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
