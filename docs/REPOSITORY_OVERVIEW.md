# OCR Quality Assessment - Repository Overview

This document provides an overview of the four interconnected repositories that together form the complete OCR Quality Assessment ecosystem for the Impresso project.

## Repository Architecture

```mermaid
flowchart TB
    subgraph GitHub["fa:fa-github GitHub Repositories"]
        LEX[["ocr-qa-lex-generation<br/>🏗️ Bloom Filter Creation<br/>📚 Vocabulary Management<br/>✏️ Lexicon Curation<br/>✅ Quality Checks"]]

        PIPE[["impresso-pipelines<br/>🔌 Low-Code Pipeline API<br/>🔧 Normalization & Tokenization<br/>📦 Wrapper Functions"]]

        PROC[["impresso-ocr-qa-unigram<br/>⚙️ Make-based Build Procedure<br/>🏭 Mass Document Processing"]]
    end

    subgraph HuggingFace["🤗 HuggingFace Hub"]
        HF[["OCR-quality-assessment-unigram<br/>💾 Bloom Filter Storage<br/>🎯 Version Management<br/>📝 Basic Wrapper Code"]]
    end

    subgraph PyPI["fa:fa-python PyPI Package"]
        PYPI(["impresso-pipelines<br/>Packaged for easy installation"])
    end

    subgraph S3["☁️ S3 Switch Object Storage"]
        CONTENT[("📄 Impresso Content Items<br/>Millions of historical media items<br/>Input data and OCRQA output data")]
    end

    LEX -.->|pushes .bloom files| HF
    PIPE -->| provides normalization and tokenization| LEX
    HF ==>|provides bloom filters| PIPE
    PIPE ==>|packaged as| PYPI
    PYPI ==>|uses| PROC
    HF ==>|provides bloom filters| PROC
    PIPE ==>|provides normalization and tokenization| PROC
    PROC ==>|processes| CONTENT
    CONTENT -.->|provides application data and analytics| LEX

    classDef github fill:#f0f0ff,stroke:#333,stroke-width:2px
    classDef huggingface fill:#fff5e6,stroke:#ff9900,stroke-width:2px
    classDef pypi fill:#e6f3ff,stroke:#0066cc,stroke-width:2px
    classDef s3 fill:#fff0e6,stroke:#ff9900,stroke-width:2px
    classDef content fill:#e6ffe6,stroke:#009900,stroke-width:2px

    class LEX,PIPE,PROC github
    class HF huggingface
    class PYPI pypi
    class S3 s3
    class CONTENT content
```

## Repository Details

### 1. ocr-qa-lex-generation (GitHub)

**Location:** `https://github.com/impresso/ocr-qa-lex-generation`

**Primary Purpose:** Development and creation of Bloom filter lexicons

**Core Functionality:**

- 🏗️ **Bloom Filter Creation**: Build efficient Bloom filters from vocabulary lists
- 📚 **Vocabulary Management**: Store and manage word lists and frequency data
- ✏️ **Lexicon Curation**: Interactive tools for manual word classification
- 🔧 **Quality Checks**: Test and validate Bloom filter coverage
- 📊 **Frequency Analysis**: Process Wikipedia and other corpus data

**Key Features:**

- Adaptive frequency thresholds (v2.0.0+)
- Multiple normalization strategies (v1 legacy, v2 enhanced)
- Support for multiple languages (German, French, English, Luxembourgish)
- Configuration management for reproducible builds
- Integration with impresso-pipelines for tokenization

**File Types:**

- `*.rw.txt`: Words to include in Bloom filters
- `*.nw.txt`: Words to exclude from Bloom filters
- `*.freq.tsv`: Frequency data from corpora
- `*.bloom`: Generated Bloom filter files
- `*.bloom.json`: Bloom filter metadata

**Dependencies:**

- Uses normalization/tokenization from `impresso-pipelines`
- Uploads generated Bloom filters to HuggingFace Hub

---

### 2. OCR-quality-assessment-unigram (HuggingFace)

**Location:** `https://huggingface.co/impresso-project/OCR-quality-assessment-unigram`

**Primary Purpose:** Distribution and storage of production Bloom filters

**Core Functionality:**

- 💾 **Bloom Filter Storage**: Host production-ready `.bloom` files
- 🎯 **Version Management**: Maintain multiple versions (v1.0.6, v2.0.0, etc.)
- 📝 **Basic Wrapper Code**: Simple examples for using Bloom filters
- 📚 **Documentation**: Usage instructions and model metadata

**Available Models:**

- `ocrqa-wp_v2.0.0-{de,fr,en,lb}.bloom` (v2 normalization)
- `ocrqa-wp_v1.0.6-{de,fr}.bloom` (v1 normalization - legacy)
- Comprehensive `.log` and `.json` metadata files

**Model Naming Convention:**

```

ocrqa-{model}-v{version}-{language}.bloom
↑ ↑ ↑ ↑
| | | └─ Language code (de, fr, en, lb)
| | └──────────── Version (1.0.6, 2.0.0, etc.)
| └───────────────────── Model name (wp = Wikipedia)
└───────────────────────────── OCR QA identifier

```

**Used By:**

- `impresso-pipelines` (downloads filters on demand)
- `impresso-ocr-qa-unigram` (downloads filters for processing)
- External users via HuggingFace Hub API

---

### 3. impresso-pipelines (GitHub + PyPI)

**Location:**

- GitHub: `https://github.com/impresso/impresso-pipelines`
- PyPI: `https://pypi.org/project/impresso-pipelines/`

**Primary Purpose:** Reusable low-code pipeline for OCR quality assessment

**Core Functionality:**

- 🔌 **Pipeline API**: Simple, high-level interface for OCR QA
- 🔧 **Normalization**: Text normalization (v1 and v2 strategies)
- ✂️ **Tokenization**: Consistent tokenization across all tools
- 📦 **Wrapper Functions**: Convenient access to Bloom filters
- 🎯 **Scoring**: Calculate quality scores from token analysis

**Key Components:**

```python
from impresso_pipelines.ocrqa import OCRQAPipeline

# Initialize pipeline
pipeline = OCRQAPipeline()

# Process text
result = pipeline(text, language="de")
# Output: {'language': 'de', 'score': 0.95}
```

**Features:**

- Automatic Bloom filter download from HuggingFace
- Version-aware normalization (matches Bloom filter version)
- Language detection support
- Diagnostic mode for detailed token analysis
- Configurable score precision

**Used By:**

- `ocr-qa-lex-generation`: For consistent normalization in builds
- `impresso-ocr-qa-unigram`: As processing engine
- External users: Via pip install

**Provides To:**

- `ocr-qa-lex-generation`: Normalization and tokenization functions
- All repositories: Consistent text processing logic

---

### 4. impresso-ocr-qa-unigram (GitHub)

**Location:** `https://github.com/impresso/impresso-ocr-qa-unigram`

**Primary Purpose:** Production-scale processing orchestration

**Core Functionality:**

- ⚙️ **Make-based Orchestration**: Complex build pipelines using Makefiles
- 🏭 **Mass Processing**: Handle millions of Impresso content items
- 📋 **Systematic Procedures**: Reproducible batch processing workflows
- 📊 **Result Aggregation**: Collect and organize OCR QA results
- ☁️ **S3 Integration**: Upload/download from AWS S3 storage

**Processing Workflow:**

1. Download content items from S3
2. Apply OCR QA using `impresso-pipelines`
3. Generate quality scores and diagnostics
4. Upload results back to S3
5. Track processing status and errors

**Key Features:**

- Parallel processing capabilities
- Incremental updates (skip already processed items)
- Language-specific configurations
- Integration with Impresso production infrastructure
- Support for different newspapers and collections

**Scale:**

- Processes millions of historical newspaper pages
- Handles multiple languages simultaneously
- Manages large-scale distributed processing

**Dependencies:**

- `impresso-pipelines`: Core processing engine (via pip)
- HuggingFace Hub: Bloom filter downloads
- AWS S3: Data storage and retrieval

---

## Data Flow

### Development Workflow

```
Wikipedia/Corpora Data
    ↓
ocr-qa-lex-generation
    ├─ Extract frequencies
    ├─ Curate word lists
    ├─ Build Bloom filters (using impresso-pipelines normalization)
    ↓
Upload to HuggingFace Hub
    ↓
OCR-quality-assessment-unigram
    └─ Store production models
```

### Production Workflow

```
Impresso Content (S3)
    ↓
impresso-ocr-qa-unigram
    ├─ Download content
    ├─ Use impresso-pipelines API
    │   └─ Download Bloom filters from HuggingFace
    ├─ Process items
    ├─ Generate quality scores
    ↓
Upload results to S3
```

### Feedback Loop

```
Production Results (S3)
    ↓
ocr-qa-lex-generation
    ├─ Extract unknown words
    ├─ Curate new vocabulary
    ├─ Rebuild Bloom filters
    ↓
Deploy improved filters to HuggingFace
    ↓
impresso-ocr-qa-unigram uses updated filters
```

## Key Relationships

### Shared Normalization Logic

- **Source**: `impresso-pipelines` (`impresso_pipelines.ocrqa.normalization`)
- **Used by**:
  - `ocr-qa-lex-generation`: When building Bloom filters
  - `impresso-ocr-qa-unigram`: When processing content
- **Ensures**: Consistent text processing across development and production

### Bloom Filter Lifecycle

1. **Creation** (ocr-qa-lex-generation)

   - Build from curated word lists
   - Apply normalization from impresso-pipelines
   - Generate metadata and documentation

2. **Distribution** (OCR-quality-assessment-unigram)

   - Store versioned Bloom filters
   - Provide download access via HuggingFace Hub
   - Maintain historical versions

3. **Application** (impresso-pipelines)

   - Download filters on demand
   - Provide convenient API for scoring
   - Handle version compatibility

4. **Deployment** (impresso-ocr-qa-unigram)

   - Process at scale using impresso-pipelines
   - Generate production OCR quality assessments
   - Store results for analysis

5. **Improvement** (back to ocr-qa-lex-generation)
   - Analyze production results
   - Identify gaps in vocabulary
   - Create improved versions

## Version Compatibility

| Component            | v1.0.6 (Legacy)           | v2.0.0 (Current)                         |
| -------------------- | ------------------------- | ---------------------------------------- |
| **Normalization**    | Simple punctuation→spaces | Enhanced OCR artifact detection          |
| **Languages**        | de, fr, en                | de, fr, en, lb                           |
| **Special Handling** | None                      | Luxembourgish apostrophes, OCR artifacts |
| **Bloom Filters**    | HuggingFace Hub           | HuggingFace Hub                          |
| **Pipeline Support** | Yes                       | Yes (version-aware)                      |

## Getting Started

### For Developers (Building Bloom Filters)

```bash
# Clone development repository
git clone --recursive https://github.com/impresso/ocr-qa-lex-generation.git
cd ocr-qa-lex-generation

# Setup environment
PIPENV_VENV_IN_PROJECT=enabled make setup

# Build Bloom filters
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk fr-bloom

# Upload to HuggingFace (requires credentials)
make CONFIG_LOCAL_MAKE=configs/config-ocrqa-wp_v2.0.0-fr.mk deploy-fr-bloom
```

### For Users (Applying OCR QA)

```bash
# Install pipeline package
pip install impresso-pipelines

# Use in Python
from impresso_pipelines.ocrqa import OCRQAPipeline
pipeline = OCRQAPipeline()
result = pipeline("Your OCR text here", language="de")
print(result)  # {'language': 'de', 'score': 0.95}
```

### For Production (Mass Processing)

```bash
# Clone processing repository
git clone --recursive https://github.com/impresso/impresso-ocr-qa-unigram.git
cd impresso-ocr-qa-unigram

# Setup environment
make setup

# Run OCR QA on newspaper collection
python lib/ocrqa_bloom.py \
    --input input.jsonl \
    --bloomdicts hf://impresso-project/OCR-quality-assessment-unigram/ocrqa-wp_v2.0.0-de.bloom \
    --languages de \
    --output results.jsonl
```

## Contact

For questions about:

- **Bloom filter creation**: See `ocr-qa-lex-generation` repository
- **Pipeline usage**: See `impresso-pipelines` documentation
- **Production processing**: See `impresso-ocr-qa-unigram` repository
- **Bloom filter downloads**: Visit HuggingFace Hub

**Project Contact:** [simon.clematide@uzh.ch](mailto:simon.clematide@uzh.ch)

---

## About Impresso

[Impresso - Media Monitoring of the Past](https://impresso-project.ch) is an interdisciplinary research project that aims to develop and consolidate tools for processing and exploring large collections of media archives across modalities, time, languages and national borders.

**Funding:**

- Phase 1 (2017-2021): Swiss National Science Foundation (SNSF) grant [CRSII5_173719](http://p3.snf.ch/project-173719)
- Phase 2 (2023-2027): SNSF grant [CRSII5_213585](https://data.snf.ch/grants/grant/213585) and Luxembourg National Research Fund grant 17498891

**Copyright:** (C) 2018-2025 The Impresso team

**License:** [GNU Affero General Public License v3](https://github.com/impresso/impresso-pyindexation/blob/master/LICENSE)

---

<p align="center">
  <img src="https://github.com/impresso/impresso.github.io/blob/master/assets/images/3x1--Yellow-Impresso-Black-on-White--transparent.png?raw=true" width="350" alt="Impresso Project Logo"/>
</p>
