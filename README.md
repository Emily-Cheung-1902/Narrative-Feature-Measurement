# Narrative-Feature-Measurement

This repository contains research code for measuring the semantic shape of
English fiction. It is inspired by Toubia, Berger, and Eliashberg (2021),
which represents a text as a path through semantic space and summarizes that
path with measures such as speed, volume, and circuitousness.

The workflow adapts that framework to Project Gutenberg books. It cleans raw
text, trains a Word2Vec model on the fiction corpus, splits each book into
ordered chunks, and computes book-level narrative measures from the resulting
semantic trajectory.

## What This Code Does

- Cleans Project Gutenberg text and removes boilerplate, front matter, table of
  contents blocks, illustrations, footnotes, and catalog-like endings.
- Splits each book into non-overlapping text chunks while preserving sentence
  boundaries when possible.
- Converts chunks into vector embeddings using a corpus-trained Word2Vec model.
- Represents each book as an ordered path of chunk vectors in semantic space.
- Computes three narrative-shape measures:
  - `speed`: the average Euclidean distance between adjacent chunks.
  - `volume`: the semantic ground covered by the book, estimated with a
    minimum-volume enclosing ellipsoid.
  - `circuitousness`: the ratio between the actual semantic path length and an
    approximate shortest path with fixed start and end points.
- Saves both raw measures and log-transformed measures for downstream analysis.

This is an adaptation of the paper's measurement idea, not a full replication
of the original paper. The current implementation uses fiction books,
approximately 1500-word chunks, and 300-dimensional Word2Vec embeddings.

## Project Structure

| File | Purpose |
| --- | --- |
| `1 preprocess.py` | Cleans raw parquet files and creates `data/cleaned_books.csv`. |
| `2 trainmodel.ipynb` | Notebook for training a 300-dimensional Word2Vec model on the cleaned fiction corpus. |
| `3 narrative measures.ipynb` | Notebook version of the narrative-measure workflow using the trained Word2Vec model. |

## Data Source

The book texts come from the Hugging Face dataset
[`Despina/project_gutenberg`](https://huggingface.co/datasets/Despina/project_gutenberg).

## Expected Input

The preprocessing script expects raw parquet files at:

```text
data/1.parquet
data/2.parquet
data/3.parquet
```

Each file should contain a `text` column. If you already have cleaned data, the
notebooks expect:

```text
data/cleaned_books.csv
```

with at least:

```text
book_id
title
cleanedtext
```

## Basic Workflow

Run preprocessing from this directory:

```bash
python "1 preprocess.py"
```

After preprocessing, run the notebooks in order:

```text
2 trainmodel.ipynb
3 narrative measures.ipynb
```

## Main Outputs

| Output | Description |
| --- | --- |
| `data/cleaned_books.csv` | Cleaned book-level text. |
| `word2vec_output/fiction_word2vec.model` | Trained Word2Vec model. |
| `word2vec_output/fiction_word2vec.kv` | Saved word vectors. |
| `word2vec_output/fiction_word2vec.txt` | Word vectors in text format. |
| `word2vec_output/fiction_word2vec_vocab.csv` | Word2Vec vocabulary and counts. |
| `data/cleaned_books_with_narrative_features.csv` | Cleaned book data with `speed`, `volume`, and `circuitousness` measures. |

## Requirements

Core Python packages:

```text
pandas
numpy
tqdm
pyarrow
gensim
```

Embeddings are trained locally with `gensim`.

## Reference

Toubia, O., Berger, J., & Eliashberg, J. (2021). How quantifying the shape of
stories predicts their success. *Proceedings of the National Academy of
Sciences*, 118(26), e2011695118. https://doi.org/10.1073/pnas.2011695118
