# Bloom Filter Dictionary Generation

This project builds bloom filter dictionaries that include the following metadata:

- **Version:** A specific version identifier.
- **Language:** The language the dictionary is built for.
- **Model Name:** A short identifier (e.g., "wp" for Wikipedia).
- **False Positive Probability:** The target probability for false positive bloom filter hits.

The dictionaries are initially built in the `BUILD_DIR`. After building, they are automatically copied into a submodule that serves as a HuggingFace model repository.

This setup ensures a modular workflow that separates the build artifacts from the versioned model repository.
