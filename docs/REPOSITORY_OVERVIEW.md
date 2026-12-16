# OCR Quality Assessment - Repository Overview

This document provides an overview of the four interconnected repositories that together form the complete OCR Quality Assessment ecosystem for the Impresso project.

## Repository Architecture

```mermaid
flowchart TB
    subgraph GitHub["fa:fa-github GitHub Repositories"]
        LEX[["ocrqa-bloomfilter-generation-cookbook<br/>🏗️ Bloom Filter Creation<br/>📚 Vocabulary Management<br/>✏️ Lexicon Curation<br/>✅ Quality Checks"]]

        PIPE[["impresso-pipelines<br/>🔌 Low-Code Pipeline API<br/>🔧 Normalization & Tokenization<br/>📦 Wrapper Functions"]]

        PROC[["impresso-language-identification-cookbook<br/>⚙️ Make-based Corpus Processing<br/>🏭 Language identification + OCR QA"]]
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

## The Repositories

| Repository | Where | Role |
| ---------- | ----- | ---- |
| `ocrqa-bloomfilter-generation-cookbook` (this one) | [GitHub](https://github.com/impresso/ocrqa-bloomfilter-generation-cookbook) | Builds the filters from Wikipedia frequencies and curated lists; curation tools |
| `OCR-quality-assessment-unigram` | [HuggingFace](https://huggingface.co/impresso-project/OCR-quality-assessment-unigram) (submodule here) | Stores the published filter versions |
| `impresso-pipelines` | [GitHub](https://github.com/impresso/impresso-pipelines), PyPI | Normalization and tokenization (`ocrqa_pipeline.subtokens`) used for building and applying filters; OCR QA pipeline API |
| `impresso-language-identification-cookbook` | [GitHub](https://github.com/impresso/impresso-language-identification-cookbook) | Applies the filters to the Impresso collection on S3 together with language identification (`langidentocrqa` configs) |

Filters and pipeline must use the same normalization version; this repository
pins the `impresso-pipelines` version in `pyproject.toml`.

## Data Flow

### Development Workflow

```
Wikipedia/Corpora Data
    ↓
ocrqa-bloomfilter-generation-cookbook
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
impresso-language-identification-cookbook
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
Verbose OCR QA output
    ↓
ocrqa-bloomfilter-generation-cookbook
    ├─ Extract unknown words
    ├─ Curate new vocabulary
    ├─ Rebuild Bloom filters
    ↓
Deploy improved filters to HuggingFace
    ↓
impresso-language-identification-cookbook uses updated filters
```

## Contact

For questions about:

- **Bloom filter creation**: See `ocrqa-bloomfilter-generation-cookbook` repository
- **Pipeline usage**: See `impresso-pipelines` documentation
- **Production processing**: See `impresso-language-identification-cookbook` repository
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
