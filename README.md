# Bloom Word Unigram Filter Dictionary Generation

This project builds bloom filter dictionaries that include the following metadata:

- **Version:** A specific version identifier.
- **Language:** The language the dictionary is built for.
- **Model Name:** A short identifier (e.g., "wp" for Wikipedia).
- **False Positive Probability:** The target probability for false positive bloom filter hits.

The dictionaries are initially built in the `BUILD_DIR`. After building, they are automatically copied into a submodule that serves as a HuggingFace model repository. This setup ensures a modular workflow that separates the build artifacts from the versioned model repository.

## Prerequisites

- Python 3.x
- Make
- AWS CLI (for S3 operations)
- Git

## Installation

1. Clone the repository:

   ```sh
   git clone <repository-url>
   cd <repository-directory>
   ```

2. Install the required Python packages:

   ```sh
   pip install -r requirements.txt
   ```

3. Set up your AWS credentials for S3 access:
   ```sh
   aws configure
   ```

## Usage

### Building Bloom Filters

To build the bloom filters, run:

```sh
make all-blooms
```
